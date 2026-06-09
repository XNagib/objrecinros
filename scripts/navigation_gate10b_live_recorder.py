#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
from typing import Any

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import BatteryState, Image
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage

from perception_msgs.msg import ArucoDetections


ZERO_EPS = 1e-9


class Gate10BLiveRecorder(Node):
    def __init__(
        self,
        *,
        image_topic: str,
        detections_topic: str,
        status_topic: str,
        test_cmd_vel_topic: str,
        real_cmd_vel_topic: str,
        odom_topic: str,
        battery_topic: str,
        tf_topic: str,
        tf_static_topic: str,
        output_dir: Path,
        save_images: bool,
        image_save_period_sec: float,
        max_saved_images: int,
        image_reliability: str,
    ) -> None:
        super().__init__("navigation_gate10b_live_recorder")
        self.image_topic = image_topic
        self.detections_topic = detections_topic
        self.status_topic = status_topic
        self.test_cmd_vel_topic = test_cmd_vel_topic
        self.real_cmd_vel_topic = real_cmd_vel_topic
        self.odom_topic = odom_topic
        self.battery_topic = battery_topic
        self.tf_topic = tf_topic
        self.tf_static_topic = tf_static_topic
        self.output_dir = output_dir
        self.frames_dir = output_dir / "frames"
        self.save_images = save_images
        self.image_save_period_ns = int(max(0.1, image_save_period_sec) * 1_000_000_000)
        self.max_saved_images = max(0, max_saved_images)
        self.last_saved_image_ros_ns: int | None = None

        self.statuses: list[dict[str, Any]] = []
        self.invalid_statuses: list[str] = []
        self.detections: list[dict[str, Any]] = []
        self.images: list[dict[str, Any]] = []
        self.test_cmd_vels: list[dict[str, Any]] = []
        self.real_cmd_vels: list[dict[str, Any]] = []
        self.odom: list[dict[str, Any]] = []
        self.battery: list[dict[str, Any]] = []
        self.tf: list[dict[str, Any]] = []
        self.tf_static: list[dict[str, Any]] = []

        image_qos = QoSProfile(
            reliability=_reliability_policy(image_reliability),
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
        )
        best_effort_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
        )
        tf_static_qos = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
        )
        default_qos = 10

        self.create_subscription(Image, image_topic, self.image_callback, image_qos)
        self.create_subscription(ArucoDetections, detections_topic, self.detections_callback, default_qos)
        self.create_subscription(String, status_topic, self.status_callback, default_qos)
        self.create_subscription(Twist, test_cmd_vel_topic, self.test_cmd_vel_callback, default_qos)
        self.create_subscription(Twist, real_cmd_vel_topic, self.real_cmd_vel_callback, default_qos)
        self.create_subscription(Odometry, odom_topic, self.odom_callback, best_effort_qos)
        self.create_subscription(BatteryState, battery_topic, self.battery_callback, best_effort_qos)
        self.create_subscription(TFMessage, tf_topic, self.tf_callback, best_effort_qos)
        self.create_subscription(TFMessage, tf_static_topic, self.tf_static_callback, tf_static_qos)

    def image_callback(self, msg: Image) -> None:
        now_ns = self.get_clock().now().nanoseconds
        record = {
            "received_ros_ns": now_ns,
            "header_stamp_sec": int(msg.header.stamp.sec),
            "header_stamp_nanosec": int(msg.header.stamp.nanosec),
            "frame_id": str(msg.header.frame_id),
            "height": int(msg.height),
            "width": int(msg.width),
            "encoding": str(msg.encoding),
            "step": int(msg.step),
            "saved_path": None,
        }
        if self._should_save_image(now_ns):
            saved_path = self._save_image(msg, len([item for item in self.images if item.get("saved_path")]))
            record["saved_path"] = str(saved_path) if saved_path is not None else None
            self.last_saved_image_ros_ns = now_ns
        self.images.append(record)

    def detections_callback(self, msg: ArucoDetections) -> None:
        now_ns = self.get_clock().now().nanoseconds
        decoded = [det for det in msg.detections if bool(det.decoded) and int(det.id) >= 0]
        undecoded = [det for det in msg.detections if not bool(det.decoded) or int(det.id) < 0]
        self.detections.append({
            "received_ros_ns": now_ns,
            "header_stamp_sec": int(msg.header.stamp.sec),
            "header_stamp_nanosec": int(msg.header.stamp.nanosec),
            "frame_id": str(msg.header.frame_id),
            "image_width": int(msg.image_width),
            "image_height": int(msg.image_height),
            "detections_count": len(msg.detections),
            "decoded_count": len(decoded),
            "undecoded_count": len(undecoded),
            "ids": [int(det.id) for det in decoded],
            "decode_statuses": [str(det.decode_status) for det in msg.detections],
            "detections": [_detection_record(det) for det in msg.detections],
        })

    def status_callback(self, msg: String) -> None:
        try:
            status = json.loads(msg.data)
        except json.JSONDecodeError:
            self.invalid_statuses.append(msg.data)
            return
        if isinstance(status, dict):
            status["_received_ros_ns"] = self.get_clock().now().nanoseconds
            self.statuses.append(status)
        else:
            self.invalid_statuses.append(msg.data)

    def test_cmd_vel_callback(self, msg: Twist) -> None:
        self.test_cmd_vels.append(_twist_record(msg, self.get_clock().now().nanoseconds, self.test_cmd_vel_topic))

    def real_cmd_vel_callback(self, msg: Twist) -> None:
        self.real_cmd_vels.append(_twist_record(msg, self.get_clock().now().nanoseconds, self.real_cmd_vel_topic))

    def odom_callback(self, msg: Odometry) -> None:
        self.odom.append({
            "received_ros_ns": self.get_clock().now().nanoseconds,
            "header_stamp_sec": int(msg.header.stamp.sec),
            "header_stamp_nanosec": int(msg.header.stamp.nanosec),
            "frame_id": str(msg.header.frame_id),
            "child_frame_id": str(msg.child_frame_id),
            "x": float(msg.pose.pose.position.x),
            "y": float(msg.pose.pose.position.y),
            "linear_x": float(msg.twist.twist.linear.x),
            "angular_z": float(msg.twist.twist.angular.z),
        })

    def battery_callback(self, msg: BatteryState) -> None:
        self.battery.append({
            "received_ros_ns": self.get_clock().now().nanoseconds,
            "header_stamp_sec": int(msg.header.stamp.sec),
            "header_stamp_nanosec": int(msg.header.stamp.nanosec),
            "voltage": float(msg.voltage),
            "current": float(msg.current),
            "percentage": float(msg.percentage),
            "temperature": float(msg.temperature),
            "present": bool(msg.present),
        })

    def tf_callback(self, msg: TFMessage) -> None:
        self.tf.append(_tf_record(msg, self.get_clock().now().nanoseconds, self.tf_topic))

    def tf_static_callback(self, msg: TFMessage) -> None:
        self.tf_static.append(_tf_record(msg, self.get_clock().now().nanoseconds, self.tf_static_topic))

    def _should_save_image(self, now_ns: int) -> bool:
        if not self.save_images or self.max_saved_images <= 0:
            return False
        saved_count = len([item for item in self.images if item.get("saved_path")])
        if saved_count >= self.max_saved_images:
            return False
        if self.last_saved_image_ros_ns is None:
            return True
        return now_ns - self.last_saved_image_ros_ns >= self.image_save_period_ns

    def _save_image(self, msg: Image, index: int) -> Path | None:
        try:
            import cv2  # type: ignore
            import numpy as np
        except Exception as exc:  # pragma: no cover - depends on ROS environment
            self.get_logger().warning(f"cannot save image frame because cv2/numpy import failed: {exc}")
            return None

        encoding = str(msg.encoding).lower()
        try:
            if encoding in {"bgr8", "rgb8"}:
                array = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width, 3))
                if encoding == "rgb8":
                    array = cv2.cvtColor(array, cv2.COLOR_RGB2BGR)
            elif encoding in {"mono8", "8uc1"}:
                array = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width))
            else:
                self.get_logger().warning(f"unsupported image encoding for PNG save: {msg.encoding}")
                return None
        except Exception as exc:
            self.get_logger().warning(f"cannot convert image frame: {exc}")
            return None

        self.frames_dir.mkdir(parents=True, exist_ok=True)
        path = self.frames_dir / f"frame_{index:04d}_{msg.header.stamp.sec}_{msg.header.stamp.nanosec}.png"
        ok = cv2.imwrite(str(path), array)
        return path if ok else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Record and evaluate Navigation Gate 10B live dry-run evidence.")
    parser.add_argument(
        "--scenario",
        required=True,
        choices=[
            "no_marker",
            "non_target_825",
            "target_826",
            "undecoded_candidate",
            "sequence_825_then_826",
            "mixed_observation",
        ],
    )
    parser.add_argument("--duration-sec", type=float, default=20.0)
    parser.add_argument("--output-dir", default="experiments/navigation_gate_10/live_sut_dry_run")
    parser.add_argument("--image-topic", default="/camera/color/image_raw")
    parser.add_argument("--detections-topic", default="/sut_aruconet/detections")
    parser.add_argument("--status-topic", default="/room_navigation/status")
    parser.add_argument("--test-cmd-vel-topic", default="/gate10b/cmd_vel_test")
    parser.add_argument("--real-cmd-vel-topic", default="/cmd_vel")
    parser.add_argument("--odom-topic", default="/odom")
    parser.add_argument("--battery-topic", default="/battery_state")
    parser.add_argument("--tf-topic", default="/tf")
    parser.add_argument("--tf-static-topic", default="/tf_static")
    parser.add_argument("--save-images", action="store_true")
    parser.add_argument("--image-save-period-sec", type=float, default=1.0)
    parser.add_argument("--max-saved-images", type=int, default=30)
    parser.add_argument("--image-reliability", choices=["best_effort", "reliable"], default="reliable")
    args = parser.parse_args()

    root_dir = Path(args.output_dir)
    scenario_dir = root_dir / args.scenario
    scenario_dir.mkdir(parents=True, exist_ok=True)
    _write_graph_snapshot(scenario_dir)

    rclpy.init()
    node = Gate10BLiveRecorder(
        image_topic=args.image_topic,
        detections_topic=args.detections_topic,
        status_topic=args.status_topic,
        test_cmd_vel_topic=args.test_cmd_vel_topic,
        real_cmd_vel_topic=args.real_cmd_vel_topic,
        odom_topic=args.odom_topic,
        battery_topic=args.battery_topic,
        tf_topic=args.tf_topic,
        tf_static_topic=args.tf_static_topic,
        output_dir=scenario_dir,
        save_images=args.save_images,
        image_save_period_sec=args.image_save_period_sec,
        max_saved_images=args.max_saved_images,
        image_reliability=args.image_reliability,
    )
    try:
        deadline_ns = node.get_clock().now().nanoseconds + int(max(1.0, args.duration_sec) * 1_000_000_000)
        while rclpy.ok() and node.get_clock().now().nanoseconds < deadline_ns:
            rclpy.spin_once(node, timeout_sec=0.1)
    finally:
        node.destroy_node()
        rclpy.shutdown()

    paths = _write_records(scenario_dir, node)
    result = evaluate_scenario(
        args.scenario,
        node.statuses,
        node.invalid_statuses,
        node.detections,
        node.images,
        node.test_cmd_vels,
        node.real_cmd_vels,
    )
    result.update({
        "scenario": args.scenario,
        "duration_sec": args.duration_sec,
        "image_topic": args.image_topic,
        "detections_topic": args.detections_topic,
        "status_topic": args.status_topic,
        "test_cmd_vel_topic": args.test_cmd_vel_topic,
        "real_cmd_vel_topic": args.real_cmd_vel_topic,
        "status_count": len(node.statuses),
        "invalid_status_count": len(node.invalid_statuses),
        "detection_message_count": len(node.detections),
        "image_message_count": len(node.images),
        "saved_image_count": len([item for item in node.images if item.get("saved_path")]),
        "test_cmd_vel_count": len(node.test_cmd_vels),
        "real_cmd_vel_count": len(node.real_cmd_vels),
        "odom_count": len(node.odom),
        "battery_count": len(node.battery),
        "tf_count": len(node.tf),
        "tf_static_count": len(node.tf_static),
        "logs": paths,
    })
    scenario_summary_path = scenario_dir / "summary.json"
    scenario_summary_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _update_root_summary(root_dir, result)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] in {"PASS", "OBSERVED_NOT_REQUIRED"} else 1


def evaluate_scenario(
    scenario: str,
    statuses: list[dict[str, Any]],
    invalid_statuses: list[str],
    detections: list[dict[str, Any]],
    images: list[dict[str, Any]],
    test_cmd_vels: list[dict[str, Any]],
    real_cmd_vels: list[dict[str, Any]],
) -> dict[str, Any]:
    failures: list[str] = []
    observations: list[str] = []

    if invalid_statuses:
        failures.append(f"{len(invalid_statuses)} invalid status JSON messages")
    if not images:
        failures.append("no camera images received")
    if not detections:
        failures.append("no SUT detection messages received")
    if not statuses:
        failures.append("no room navigation status messages received")
    if not test_cmd_vels:
        failures.append("no /gate10b/cmd_vel_test messages received from controller")
    if real_cmd_vels:
        failures.append(f"real /cmd_vel received {len(real_cmd_vels)} messages; Gate 10B must not use real /cmd_vel")

    nonzero_test_linear = [record for record in test_cmd_vels if abs(float(record.get("linear_x", 0.0))) > ZERO_EPS]
    if nonzero_test_linear:
        failures.append("test cmd_vel contained nonzero linear.x; Gate 10B forbids forward motion")

    if scenario == "no_marker":
        if any(_is_target_found(status) for status in statuses):
            failures.append("target_found appeared during no-marker scenario")
        if any(_action(status) == "approach" for status in statuses):
            failures.append("approach appeared during no-marker scenario")
        if not any(_state(status) in {"no_detection", "searching"} and _action(status) == "rotate_search" for status in statuses):
            failures.append("no no_detection/searching rotate_search status observed")
        else:
            observations.append("no marker produced rotate_search")
    elif scenario == "non_target_825":
        failures.extend(_non_target_failures(statuses, 825))
        if _stable_non_target_indices(statuses, 825):
            observations.append("decoded 825 stayed non-target with continue_search")
    elif scenario == "target_826":
        target_candidate = _target_candidate_indices(statuses, 826)
        target_found = _target_found_indices(statuses, 826)
        if not target_candidate:
            failures.append("target 826 did not produce target_candidate before stability")
        else:
            observations.append("decoded target 826 produced target_candidate before stability")
        if not target_found:
            failures.append("target 826 did not reach target_found/stop")
        else:
            observations.append("decoded target 826 reached target_found/stop")
    elif scenario == "undecoded_candidate":
        undecoded = _undecoded_candidate_indices(statuses)
        if not undecoded:
            failures.append("no undecoded_marker_visible/center_unknown status observed")
        else:
            observations.append("undecoded marker candidate produced center_unknown")
    elif scenario == "sequence_825_then_826":
        failures.extend(_non_target_failures(statuses, 825))
        non_target_indices = _stable_non_target_indices(statuses, 825)
        target_indices = _target_found_indices(statuses, 826)
        if not target_indices:
            failures.append("target 826 did not reach target_found/stop after 825")
        if non_target_indices and target_indices and min(target_indices) <= min(non_target_indices):
            failures.append("826 target_found appeared before stable 825 observation")
        if non_target_indices and target_indices:
            observations.append("825 stayed non-target before 826 reached target_found")
    elif scenario == "mixed_observation":
        observations.extend(_mixed_observations(statuses))
    else:
        failures.append(f"unsupported scenario {scenario}")

    scenario_counts = {
        "no_detection_rotate_search": sum(
            1 for status in statuses if _state(status) in {"no_detection", "searching"} and _action(status) == "rotate_search"
        ),
        "non_target_continue_search": sum(
            1 for status in statuses if str(status.get("route_role")) == "non_target" and _action(status) == "continue_search"
        ),
        "target_candidate": sum(1 for status in statuses if str(status.get("route_role")) == "target_candidate"),
        "target_found": sum(1 for status in statuses if _state(status) == "target_found"),
        "undecoded_center_unknown": sum(1 for status in statuses if _state(status) == "undecoded_marker_visible" and _action(status) == "center_unknown"),
    }

    return {
        "status": "FAIL" if failures else "PASS",
        "failures": failures,
        "observations": observations,
        "scenario_counts": scenario_counts,
        "decoded_ids_observed": sorted({tag for record in detections for tag in record.get("ids", [])}),
        "undecoded_detection_messages": sum(1 for record in detections if int(record.get("undecoded_count", 0)) > 0),
        "max_abs_test_linear_x": _max_abs(test_cmd_vels, "linear_x"),
        "max_abs_test_angular_z": _max_abs(test_cmd_vels, "angular_z"),
        "real_cmd_vel_messages": len(real_cmd_vels),
        "nonzero_real_cmd_vel_count": sum(1 for record in real_cmd_vels if not _is_zero_twist(record)),
    }


def _write_records(scenario_dir: Path, node: Gate10BLiveRecorder) -> dict[str, str]:
    paths = {
        "status_jsonl": scenario_dir / "status.jsonl",
        "invalid_status_jsonl": scenario_dir / "invalid_status.jsonl",
        "detections_jsonl": scenario_dir / "detections.jsonl",
        "image_manifest_jsonl": scenario_dir / "image_manifest.jsonl",
        "cmd_vel_test_jsonl": scenario_dir / "cmd_vel_test.jsonl",
        "real_cmd_vel_jsonl": scenario_dir / "real_cmd_vel.jsonl",
        "odom_jsonl": scenario_dir / "odom.jsonl",
        "battery_jsonl": scenario_dir / "battery.jsonl",
        "tf_jsonl": scenario_dir / "tf.jsonl",
        "tf_static_jsonl": scenario_dir / "tf_static.jsonl",
    }
    _write_jsonl(paths["status_jsonl"], node.statuses)
    _write_jsonl(paths["invalid_status_jsonl"], [{"data": data} for data in node.invalid_statuses])
    _write_jsonl(paths["detections_jsonl"], node.detections)
    _write_jsonl(paths["image_manifest_jsonl"], node.images)
    _write_jsonl(paths["cmd_vel_test_jsonl"], node.test_cmd_vels)
    _write_jsonl(paths["real_cmd_vel_jsonl"], node.real_cmd_vels)
    _write_jsonl(paths["odom_jsonl"], node.odom)
    _write_jsonl(paths["battery_jsonl"], node.battery)
    _write_jsonl(paths["tf_jsonl"], node.tf)
    _write_jsonl(paths["tf_static_jsonl"], node.tf_static)
    return {key: str(path) for key, path in paths.items()}


def _write_graph_snapshot(scenario_dir: Path) -> None:
    commands = {
        "topic_list.txt": ["ros2", "topic", "list", "-t", "--no-daemon"],
        "node_list.txt": ["ros2", "node", "list", "--no-daemon"],
        "cmd_vel_info.txt": ["ros2", "topic", "info", "-v", "/cmd_vel"],
        "test_cmd_vel_info.txt": ["ros2", "topic", "info", "-v", "/gate10b/cmd_vel_test"],
        "sut_detections_info.txt": ["ros2", "topic", "info", "-v", "/sut_aruconet/detections"],
        "status_info.txt": ["ros2", "topic", "info", "-v", "/room_navigation/status"],
    }
    for filename, command in commands.items():
        path = scenario_dir / filename
        try:
            completed = subprocess.run(command, text=True, capture_output=True, timeout=10, check=False)
            path.write_text(completed.stdout + completed.stderr, encoding="utf-8")
        except Exception as exc:
            path.write_text(f"failed to run {' '.join(command)}: {exc}\n", encoding="utf-8")


def _update_root_summary(root_dir: Path, scenario_result: dict[str, Any]) -> None:
    summary_path = root_dir / "summary.json"
    if summary_path.exists():
        try:
            root_summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            root_summary = {}
    else:
        root_summary = {}
    scenarios = root_summary.setdefault("scenarios", {})
    scenarios[str(scenario_result["scenario"])] = scenario_result
    root_summary["status"] = "PASS" if scenarios and all(item.get("status") == "PASS" for item in scenarios.values()) else "IN_PROGRESS"
    root_summary["real_cmd_vel_used"] = any(item.get("real_cmd_vel_messages", 0) > 0 for item in scenarios.values())
    root_summary["test_cmd_vel_topic"] = scenario_result.get("test_cmd_vel_topic")
    root_summary["notes"] = (
        "Gate 10B live dry-run evidence. The controller output is remapped to /gate10b/cmd_vel_test; "
        "real /cmd_vel must have no publishers/messages from this test."
    )
    summary_path.write_text(json.dumps(root_summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(record, sort_keys=True) + "\n" for record in records), encoding="utf-8")


def _detection_record(det) -> dict[str, Any]:
    return {
        "id": int(det.id),
        "decoded": bool(det.decoded),
        "decode_status": str(det.decode_status),
        "candidate_id": int(det.candidate_id),
        "hamming_distance": int(det.hamming_distance),
        "detection_confidence": float(det.detection_confidence),
        "decoder_confidence": float(det.decoder_confidence),
        "detect_ms": float(det.detect_ms),
        "callback_ms": float(det.callback_ms),
        "end_to_end_ms": float(det.end_to_end_ms),
        "center_x": float(det.center_x),
        "center_y": float(det.center_y),
        "corners": [float(value) for value in det.corners],
    }


def _tf_record(msg: TFMessage, received_ros_ns: int, topic: str) -> dict[str, Any]:
    transforms = []
    for transform in msg.transforms:
        transforms.append({
            "header_stamp_sec": int(transform.header.stamp.sec),
            "header_stamp_nanosec": int(transform.header.stamp.nanosec),
            "frame_id": str(transform.header.frame_id),
            "child_frame_id": str(transform.child_frame_id),
            "translation_x": float(transform.transform.translation.x),
            "translation_y": float(transform.transform.translation.y),
            "translation_z": float(transform.transform.translation.z),
            "rotation_x": float(transform.transform.rotation.x),
            "rotation_y": float(transform.transform.rotation.y),
            "rotation_z": float(transform.transform.rotation.z),
            "rotation_w": float(transform.transform.rotation.w),
        })
    return {
        "topic": topic,
        "received_ros_ns": received_ros_ns,
        "transform_count": len(transforms),
        "transforms": transforms,
    }


def _twist_record(msg: Twist, received_ros_ns: int, topic: str) -> dict[str, Any]:
    return {
        "topic": topic,
        "received_ros_ns": received_ros_ns,
        "linear_x": float(msg.linear.x),
        "linear_y": float(msg.linear.y),
        "linear_z": float(msg.linear.z),
        "angular_x": float(msg.angular.x),
        "angular_y": float(msg.angular.y),
        "angular_z": float(msg.angular.z),
    }


def _is_zero_twist(record: dict[str, Any]) -> bool:
    return (
        abs(float(record.get("linear_x", 0.0))) <= ZERO_EPS
        and abs(float(record.get("linear_y", 0.0))) <= ZERO_EPS
        and abs(float(record.get("linear_z", 0.0))) <= ZERO_EPS
        and abs(float(record.get("angular_x", 0.0))) <= ZERO_EPS
        and abs(float(record.get("angular_y", 0.0))) <= ZERO_EPS
        and abs(float(record.get("angular_z", 0.0))) <= ZERO_EPS
    )


def _non_target_failures(statuses: list[dict[str, Any]], tag_id: int) -> list[str]:
    failures: list[str] = []
    tag_statuses = [status for status in statuses if _nearest_tag(status) == tag_id]
    if not tag_statuses:
        failures.append(f"tag {tag_id} was not observed")
        return failures
    if any(_is_target_found(status) for status in tag_statuses):
        failures.append(f"tag {tag_id} produced target_found")
    if any(_action(status) == "approach" for status in tag_statuses):
        failures.append(f"tag {tag_id} produced approach")
    if not _stable_non_target_indices(statuses, tag_id):
        failures.append(f"tag {tag_id} did not reach stable non_target/continue_search")
    return failures


def _stable_non_target_indices(statuses: list[dict[str, Any]], tag_id: int) -> list[int]:
    return [
        index
        for index, status in enumerate(statuses)
        if _nearest_tag(status) == tag_id
        and bool(status.get("stable")) is True
        and str(status.get("route_role", "")) == "non_target"
        and _action(status) == "continue_search"
        and not bool(status.get("is_target"))
    ]


def _target_candidate_indices(statuses: list[dict[str, Any]], tag_id: int) -> list[int]:
    return [
        index
        for index, status in enumerate(statuses)
        if _nearest_tag(status) == tag_id
        and str(status.get("route_role", "")) == "target_candidate"
        and _action(status) == "continue_search"
    ]


def _target_found_indices(statuses: list[dict[str, Any]], tag_id: int) -> list[int]:
    return [
        index
        for index, status in enumerate(statuses)
        if _nearest_tag(status) == tag_id
        and _state(status) == "target_found"
        and str(status.get("route_role", "")) == "target"
        and _action(status) == "stop"
        and bool(status.get("is_target")) is True
    ]


def _undecoded_candidate_indices(statuses: list[dict[str, Any]]) -> list[int]:
    return [
        index
        for index, status in enumerate(statuses)
        if _state(status) == "undecoded_marker_visible"
        and str(status.get("route_role", "")) == "undecoded_candidate"
        and _action(status) == "center_unknown"
    ]


def _mixed_observations(statuses: list[dict[str, Any]]) -> list[str]:
    observations: list[str] = []
    if any(_state(status) in {"no_detection", "searching"} and _action(status) == "rotate_search" for status in statuses):
        observations.append("no_detection/searching rotate_search observed")
    if any(str(status.get("route_role")) == "non_target" for status in statuses):
        observations.append("decoded non-target observed")
    if any(str(status.get("route_role")) == "target_candidate" for status in statuses):
        observations.append("decoded target_candidate observed")
    if any(_state(status) == "target_found" for status in statuses):
        observations.append("target_found observed")
    if _undecoded_candidate_indices(statuses):
        observations.append("undecoded_marker_visible center_unknown observed")
    return observations


def _nearest_tag(status: dict[str, Any]) -> int | None:
    value = status.get("nearest_tag_id")
    if value is None:
        return None
    return int(value)


def _state(status: dict[str, Any]) -> str:
    return str(status.get("state", ""))


def _action(status: dict[str, Any]) -> str:
    return str(status.get("proposed_action", ""))


def _is_target_found(status: dict[str, Any]) -> bool:
    return _state(status) == "target_found" or bool(status.get("is_target"))


def _max_abs(records: list[dict[str, Any]], key: str) -> float:
    if not records:
        return 0.0
    values = []
    for record in records:
        value = float(record.get(key, 0.0))
        if math.isfinite(value):
            values.append(abs(value))
    return max(values) if values else 0.0


def _reliability_policy(value: str) -> ReliabilityPolicy:
    if str(value).strip().lower() == "reliable":
        return ReliabilityPolicy.RELIABLE
    return ReliabilityPolicy.BEST_EFFORT


if __name__ == "__main__":
    raise SystemExit(main())

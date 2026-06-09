#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import BatteryState, Image
from std_msgs.msg import String

from perception_msgs.msg import ArucoDetections


ZERO_EPS = 1e-9


class Gate13ALiveRecorder(Node):
    def __init__(self, args: argparse.Namespace, output_dir: Path) -> None:
        super().__init__("navigation_gate13a_live_recorder")
        self.args = args
        self.output_dir = output_dir
        self.images: list[dict[str, Any]] = []
        self.detections: list[dict[str, Any]] = []
        self.statuses: list[dict[str, Any]] = []
        self.invalid_statuses: list[str] = []
        self.safety_statuses: list[dict[str, Any]] = []
        self.command_statuses: list[dict[str, Any]] = []
        self.gate_statuses: list[dict[str, Any]] = []
        self.proposed_cmds: list[dict[str, Any]] = []
        self.safe_cmds: list[dict[str, Any]] = []
        self.real_cmds: list[dict[str, Any]] = []
        self.odom: list[dict[str, Any]] = []
        self.battery: list[dict[str, Any]] = []

        image_qos = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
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

        self.create_subscription(Image, args.image_topic, self.image_callback, image_qos)
        self.create_subscription(ArucoDetections, args.detections_topic, self.detections_callback, 10)
        self.create_subscription(String, args.status_topic, lambda msg: self._json_callback(msg, self.statuses, self.invalid_statuses), 10)
        self.create_subscription(String, args.safety_status_topic, lambda msg: self._json_callback(msg, self.safety_statuses), 10)
        self.create_subscription(String, args.approach_status_topic, lambda msg: self._json_callback(msg, self.command_statuses), 10)
        self.create_subscription(String, args.gate_status_topic, lambda msg: self._json_callback(msg, self.gate_statuses), 10)
        self.create_subscription(Twist, args.proposed_cmd_vel_topic, lambda msg: self.proposed_cmds.append(_twist_record(msg, self.get_clock().now().nanoseconds, args.proposed_cmd_vel_topic)), 10)
        self.create_subscription(Twist, args.safe_cmd_vel_topic, lambda msg: self.safe_cmds.append(_twist_record(msg, self.get_clock().now().nanoseconds, args.safe_cmd_vel_topic)), 10)
        self.create_subscription(Twist, args.real_cmd_vel_topic, lambda msg: self.real_cmds.append(_twist_record(msg, self.get_clock().now().nanoseconds, args.real_cmd_vel_topic)), 10)
        self.create_subscription(Odometry, args.odom_topic, self.odom_callback, best_effort_qos)
        self.create_subscription(BatteryState, args.battery_topic, self.battery_callback, best_effort_qos)

    def image_callback(self, msg: Image) -> None:
        self.images.append({
            "received_ros_ns": self.get_clock().now().nanoseconds,
            "header_stamp_sec": int(msg.header.stamp.sec),
            "header_stamp_nanosec": int(msg.header.stamp.nanosec),
            "frame_id": str(msg.header.frame_id),
            "height": int(msg.height),
            "width": int(msg.width),
            "encoding": str(msg.encoding),
        })

    def detections_callback(self, msg: ArucoDetections) -> None:
        decoded = [det for det in msg.detections if bool(det.decoded) and int(det.id) >= 0]
        undecoded = [det for det in msg.detections if not bool(det.decoded) or int(det.id) < 0]
        self.detections.append({
            "received_ros_ns": self.get_clock().now().nanoseconds,
            "header_stamp_sec": int(msg.header.stamp.sec),
            "header_stamp_nanosec": int(msg.header.stamp.nanosec),
            "frame_id": str(msg.header.frame_id),
            "image_width": int(msg.image_width),
            "image_height": int(msg.image_height),
            "detections_count": len(msg.detections),
            "decoded_count": len(decoded),
            "undecoded_count": len(undecoded),
            "ids": [int(det.id) for det in decoded],
            "detections": [
                {
                    "id": int(det.id),
                    "decoded": bool(det.decoded),
                    "decode_status": str(det.decode_status),
                    "detection_confidence": float(det.detection_confidence),
                    "decoder_confidence": float(det.decoder_confidence),
                    "center_x": float(det.center_x),
                    "center_y": float(det.center_y),
                    "corners": [float(value) for value in det.corners],
                }
                for det in msg.detections
            ],
        })

    def odom_callback(self, msg: Odometry) -> None:
        self.odom.append({
            "received_ros_ns": self.get_clock().now().nanoseconds,
            "x": float(msg.pose.pose.position.x),
            "y": float(msg.pose.pose.position.y),
            "linear_x": float(msg.twist.twist.linear.x),
            "angular_z": float(msg.twist.twist.angular.z),
        })

    def battery_callback(self, msg: BatteryState) -> None:
        self.battery.append({
            "received_ros_ns": self.get_clock().now().nanoseconds,
            "voltage": float(msg.voltage),
            "current": float(msg.current),
            "percentage": float(msg.percentage),
            "temperature": float(msg.temperature),
        })

    def _json_callback(self, msg: String, target: list[dict[str, Any]], invalid_target: list[str] | None = None) -> None:
        try:
            payload = json.loads(msg.data)
        except json.JSONDecodeError:
            if invalid_target is not None:
                invalid_target.append(msg.data)
            return
        if isinstance(payload, dict):
            payload["_received_ros_ns"] = self.get_clock().now().nanoseconds
            target.append(payload)
        elif invalid_target is not None:
            invalid_target.append(msg.data)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration-sec", type=float, default=60.0)
    parser.add_argument("--output-dir", default="experiments/navigation_gate_13/tag_approach_visual_servo_dry_run/live")
    parser.add_argument("--image-topic", default="/camera/color/image_raw")
    parser.add_argument("--detections-topic", default="/sut_aruconet/detections")
    parser.add_argument("--status-topic", default="/room_navigation/status")
    parser.add_argument("--safety-status-topic", default="/robot_safety/status")
    parser.add_argument("--approach-status-topic", default="/gate13a/tag_approach_status")
    parser.add_argument("--gate-status-topic", default="/gate13a/cmd_gate_status")
    parser.add_argument("--proposed-cmd-vel-topic", default="/gate13a/cmd_vel_proposed_test")
    parser.add_argument("--safe-cmd-vel-topic", default="/gate13a/cmd_vel_safe_test")
    parser.add_argument("--real-cmd-vel-topic", default="/cmd_vel")
    parser.add_argument("--odom-topic", default="/odom")
    parser.add_argument("--battery-topic", default="/battery_state")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rclpy.init()
    node = Gate13ALiveRecorder(args, output_dir)
    try:
        deadline_ns = node.get_clock().now().nanoseconds + int(max(1.0, args.duration_sec) * 1_000_000_000)
        while rclpy.ok() and node.get_clock().now().nanoseconds < deadline_ns:
            rclpy.spin_once(node, timeout_sec=0.1)
    finally:
        node.destroy_node()
        rclpy.shutdown()

    _write_jsonl(output_dir / "live_status.jsonl", node.statuses)
    _write_jsonl(output_dir / "invalid_status.jsonl", [{"data": item} for item in node.invalid_statuses])
    _write_jsonl(output_dir / "detections.jsonl", node.detections)
    _write_jsonl(output_dir / "safety_status.jsonl", node.safety_statuses)
    _write_jsonl(output_dir / "tag_approach_status.jsonl", node.command_statuses)
    _write_jsonl(output_dir / "cmd_gate_status.jsonl", node.gate_statuses)
    _write_jsonl(output_dir / "cmd_vel_proposed_test.jsonl", node.proposed_cmds)
    _write_jsonl(output_dir / "cmd_vel_safe_test.jsonl", node.safe_cmds)
    _write_jsonl(output_dir / "real_cmd_vel.jsonl", node.real_cmds)
    _write_jsonl(output_dir / "image_manifest.jsonl", node.images)
    _write_jsonl(output_dir / "odom.jsonl", node.odom)
    _write_jsonl(output_dir / "battery_state.jsonl", node.battery)

    summary = {
        "status": "PASS" if not node.real_cmds and node.images and node.detections and node.statuses and node.proposed_cmds and node.safe_cmds else "INCOMPLETE",
        "duration_sec": args.duration_sec,
        "image_count": len(node.images),
        "detections_count": len(node.detections),
        "status_count": len(node.statuses),
        "safety_status_count": len(node.safety_statuses),
        "proposed_cmd_count": len(node.proposed_cmds),
        "safe_cmd_count": len(node.safe_cmds),
        "real_cmd_vel_messages": len(node.real_cmds),
        "nonzero_real_cmd_vel_count": sum(1 for item in node.real_cmds if not _is_zero_twist(item)),
        "decisions": _count_by_key(node.command_statuses, "decision"),
        "gate_decisions": _count_by_key(node.gate_statuses, "decision"),
        "navigation_states": _count_by_key(node.statuses, "state"),
        "route_roles": _count_by_key(node.statuses, "route_role"),
        "decoded_ids_observed": sorted({tag for record in node.detections for tag in record.get("ids", [])}),
        "undecoded_detection_messages": sum(1 for item in node.detections if int(item.get("undecoded_count", 0)) > 0),
        "max_abs_proposed_linear_x": _max_abs(node.proposed_cmds, "linear_x"),
        "max_abs_proposed_angular_z": _max_abs(node.proposed_cmds, "angular_z"),
        "max_abs_safe_linear_x": _max_abs(node.safe_cmds, "linear_x"),
        "max_abs_safe_angular_z": _max_abs(node.safe_cmds, "angular_z"),
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["status"] == "PASS" else 1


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


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(record, sort_keys=True) + "\n" for record in records), encoding="utf-8")


def _is_zero_twist(record: dict[str, Any]) -> bool:
    return (
        abs(float(record.get("linear_x", 0.0))) <= ZERO_EPS
        and abs(float(record.get("linear_y", 0.0))) <= ZERO_EPS
        and abs(float(record.get("linear_z", 0.0))) <= ZERO_EPS
        and abs(float(record.get("angular_x", 0.0))) <= ZERO_EPS
        and abs(float(record.get("angular_y", 0.0))) <= ZERO_EPS
        and abs(float(record.get("angular_z", 0.0))) <= ZERO_EPS
    )


def _max_abs(records: list[dict[str, Any]], key: str) -> float:
    values = [abs(float(record.get(key, 0.0))) for record in records]
    return max(values) if values else 0.0


def _count_by_key(records: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        value = str(record.get(key))
        counts[value] = counts.get(value, 0) + 1
    return counts


if __name__ == "__main__":
    raise SystemExit(main())

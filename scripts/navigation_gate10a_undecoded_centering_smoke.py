#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

from geometry_msgs.msg import Twist
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from perception_msgs.msg import ArucoDetection, ArucoDetections
from room_navigation.room_motion_controller_node import RoomMotionControllerNode
from room_navigation.room_tag_navigator_node import RoomTagNavigatorNode


IMAGE_WIDTH = 640
IMAGE_HEIGHT = 480
TARGET_ID = 826
NON_TARGET_ID = 825


def main() -> int:
    parser = argparse.ArgumentParser(description="Navigation Gate 10A undecoded-marker centering smoke tests.")
    parser.add_argument("--output-dir", default="experiments/navigation_gate_10/undecoded_centering_smoke")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rclpy.init()
    try:
        results = [
            run_navigation_scenario(
                "decoded_target_candidate_then_target_found",
                output_dir,
                [[decoded_detection(TARGET_ID, center_x=220.0)]],
                expect_target_candidate_then_found,
            ),
            run_navigation_scenario(
                "decoded_non_target_continue_search",
                output_dir,
                [[decoded_detection(NON_TARGET_ID, center_x=220.0)]],
                expect_non_target_continue_search,
            ),
            run_navigation_scenario(
                "undecoded_detection_center_unknown",
                output_dir,
                [[undecoded_detection(center_x=120.0, confidence=0.88)]],
                expect_undecoded_center_unknown,
            ),
            run_navigation_scenario(
                "no_detection_rotate_search",
                output_dir,
                [[]],
                expect_no_detection_rotate_search,
            ),
            run_stale_detection_scenario(output_dir),
            run_controller_centering_check(output_dir),
        ]
    finally:
        rclpy.shutdown()

    failed = [result for result in results if result["status"] != "PASS"]
    summary = {
        "status": "FAIL" if failed else "PASS",
        "results": results,
        "real_cmd_vel_used": False,
        "cmd_vel_topic": "/gate10/cmd_vel_test",
        "notes": (
            "Synthetic dry-run/test-topic only. Undecoded detections are centered angular-only; "
            "no real /cmd_vel publisher and no forward motion toward unknown markers."
        ),
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 1 if failed else 0


def run_navigation_scenario(name: str, output_dir: Path, sequence: list[list[ArucoDetection]], expected) -> dict:
    detections_topic = f"/gate10/{name}/detections"
    status_topic = f"/gate10/{name}/status"
    statuses: list[dict] = []

    navigator = RoomTagNavigatorNode(parameter_overrides=navigator_params(detections_topic, status_topic, max_age=999.0))
    test_node = Node(f"gate10_nav_test_{name}")
    publisher = test_node.create_publisher(ArucoDetections, detections_topic, 10)
    test_node.create_subscription(String, status_topic, lambda msg: statuses.append(json.loads(msg.data)), 10)

    executor = SingleThreadedExecutor()
    executor.add_node(navigator)
    executor.add_node(test_node)
    try:
        spin_for(executor, 0.4)
        for detections in sequence:
            publish_detection_msg(test_node, publisher, detections)
            spin_for(executor, 0.2)
            publish_detection_msg(test_node, publisher, detections)
            spin_for(executor, 0.4)
        spin_for(executor, 0.3)
    finally:
        executor.remove_node(navigator)
        executor.remove_node(test_node)
        navigator.destroy_node()
        test_node.destroy_node()

    status_path = output_dir / f"{name}_statuses.jsonl"
    status_path.write_text("".join(json.dumps(status, sort_keys=True) + "\n" for status in statuses), encoding="utf-8")
    try:
        reason = expected(statuses)
    except AssertionError as exc:
        return {"name": name, "status": "FAIL", "reason": str(exc), "statuses": str(status_path)}
    return {"name": name, "status": "PASS", "reason": reason, "statuses": str(status_path)}


def run_stale_detection_scenario(output_dir: Path) -> dict:
    name = "stale_detection_stop"
    detections_topic = f"/gate10/{name}/detections"
    status_topic = f"/gate10/{name}/status"
    statuses: list[dict] = []

    navigator = RoomTagNavigatorNode(parameter_overrides=navigator_params(detections_topic, status_topic, max_age=0.1))
    test_node = Node(f"gate10_nav_test_{name}")
    publisher = test_node.create_publisher(ArucoDetections, detections_topic, 10)
    test_node.create_subscription(String, status_topic, lambda msg: statuses.append(json.loads(msg.data)), 10)

    executor = SingleThreadedExecutor()
    executor.add_node(navigator)
    executor.add_node(test_node)
    try:
        spin_for(executor, 0.4)
        msg = make_msg(test_node, [decoded_detection(TARGET_ID, center_x=320.0)])
        msg.header.stamp.sec = 1
        msg.header.stamp.nanosec = 0
        publisher.publish(msg)
        spin_for(executor, 0.5)
    finally:
        executor.remove_node(navigator)
        executor.remove_node(test_node)
        navigator.destroy_node()
        test_node.destroy_node()

    status_path = output_dir / f"{name}_statuses.jsonl"
    status_path.write_text("".join(json.dumps(status, sort_keys=True) + "\n" for status in statuses), encoding="utf-8")
    try:
        stale = last_status(statuses, state="stale")
        assert stale["proposed_action"] == "stop", "stale detection did not publish stop"
    except AssertionError as exc:
        return {"name": name, "status": "FAIL", "reason": str(exc), "statuses": str(status_path)}
    return {"name": name, "status": "PASS", "reason": "stale detection published stop", "statuses": str(status_path)}


def run_controller_centering_check(output_dir: Path) -> dict:
    status_topic = "/gate10/controller_status"
    cmd_vel_topic = "/gate10/cmd_vel_test"
    commands: list[Twist] = []

    controller = RoomMotionControllerNode(parameter_overrides=[
        Parameter("status_topic", Parameter.Type.STRING, status_topic),
        Parameter("cmd_vel_topic", Parameter.Type.STRING, cmd_vel_topic),
        Parameter("motion_enabled", Parameter.Type.BOOL, True),
        Parameter("dry_run", Parameter.Type.BOOL, False),
        Parameter("max_linear_speed", Parameter.Type.DOUBLE, 0.04),
        Parameter("max_angular_speed", Parameter.Type.DOUBLE, 0.10),
        Parameter("status_timeout_sec", Parameter.Type.DOUBLE, 2.0),
        Parameter("publish_period_sec", Parameter.Type.DOUBLE, 0.1),
        Parameter("log_every_n_commands", Parameter.Type.INTEGER, 0),
        Parameter("center_unknown_gain", Parameter.Type.DOUBLE, 0.001),
        Parameter("center_unknown_deadband_px", Parameter.Type.DOUBLE, 20.0),
    ])
    test_node = Node("gate10_centering_controller_test")
    publisher = test_node.create_publisher(String, status_topic, 10)
    test_node.create_subscription(Twist, cmd_vel_topic, lambda msg: commands.append(msg), 10)

    executor = SingleThreadedExecutor()
    executor.add_node(controller)
    executor.add_node(test_node)

    cases = [
        ("centered", 0.0),
        ("left", -100.0),
        ("right", 100.0),
        ("stop", None),
    ]
    snapshots: dict[str, dict] = {}
    real_cmd_vel_publishers = []
    try:
        spin_for(executor, 0.4)
        for name, error_px in cases:
            start = len(commands)
            status = {
                "state": "undecoded_marker_visible",
                "proposed_action": "center_unknown",
                "route_role": "undecoded_candidate",
                "dry_run": False,
                "center_error_px": error_px,
            }
            if error_px is None:
                status = {"state": "target_found", "proposed_action": "stop", "dry_run": False}
            msg = String()
            msg.data = json.dumps(status)
            publisher.publish(msg)
            spin_for(executor, 0.35)
            new_commands = commands[start:]
            snapshots[name] = summarize_commands(new_commands)
        real_cmd_vel_publishers = test_node.get_publishers_info_by_topic("/cmd_vel")
    finally:
        executor.remove_node(controller)
        executor.remove_node(test_node)
        controller.destroy_node()
        test_node.destroy_node()

    command_path = output_dir / "controller_center_unknown_cmd_vel_test.jsonl"
    command_path.write_text(
        "".join(
            json.dumps({"linear_x": float(cmd.linear.x), "angular_z": float(cmd.angular.z)}, sort_keys=True) + "\n"
            for cmd in commands
        ),
        encoding="utf-8",
    )

    try:
        assert not real_cmd_vel_publishers, "unexpected real /cmd_vel publisher exists"
        assert abs(snapshots["centered"]["max_abs_linear_x"]) < 1e-9, "centered command had linear motion"
        assert abs(snapshots["centered"]["max_abs_angular_z"]) < 1e-9, "centered command was not zero"
        assert abs(snapshots["left"]["max_abs_linear_x"]) < 1e-9, "left centering had linear motion"
        assert snapshots["left"]["max_angular_z"] > 0.0, "left marker did not command positive angular.z"
        assert abs(snapshots["right"]["max_abs_linear_x"]) < 1e-9, "right centering had linear motion"
        assert snapshots["right"]["min_angular_z"] < 0.0, "right marker did not command negative angular.z"
        assert abs(snapshots["stop"]["max_abs_linear_x"]) < 1e-9, "stop had linear motion"
        assert abs(snapshots["stop"]["max_abs_angular_z"]) < 1e-9, "stop had angular motion"
    except AssertionError as exc:
        return {
            "name": "controller_center_unknown_cmd_vel_test",
            "status": "FAIL",
            "reason": str(exc),
            "commands": str(command_path),
            "snapshots": snapshots,
        }

    return {
        "name": "controller_center_unknown_cmd_vel_test",
        "status": "PASS",
        "reason": "center_unknown produced angular-only test-topic commands with correct direction; real /cmd_vel publisher count was zero",
        "commands": str(command_path),
        "snapshots": snapshots,
    }


def navigator_params(detections_topic: str, status_topic: str, *, max_age: float) -> list[Parameter]:
    return [
        Parameter("detections_topic", Parameter.Type.STRING, detections_topic),
        Parameter("status_topic", Parameter.Type.STRING, status_topic),
        Parameter("target_tag_id", Parameter.Type.INTEGER, TARGET_ID),
        Parameter("stable_frames", Parameter.Type.INTEGER, 2),
        Parameter("max_detection_age_sec", Parameter.Type.DOUBLE, max_age),
        Parameter("max_inter_detection_gap_sec", Parameter.Type.DOUBLE, 999.0),
        Parameter("publish_period_sec", Parameter.Type.DOUBLE, 0.2),
        Parameter("dry_run", Parameter.Type.BOOL, True),
        Parameter("log_every_n_status", Parameter.Type.INTEGER, 0),
        Parameter("route_policy_enabled", Parameter.Type.BOOL, False),
        Parameter("non_target_action", Parameter.Type.STRING, "continue_search"),
    ]


def publish_detection_msg(node: Node, publisher, detections: list[ArucoDetection]) -> None:
    publisher.publish(make_msg(node, detections))


def make_msg(node: Node, detections: list[ArucoDetection]) -> ArucoDetections:
    msg = ArucoDetections()
    msg.header.stamp = node.get_clock().now().to_msg()
    msg.header.frame_id = "gate10_synthetic_camera"
    msg.image_width = IMAGE_WIDTH
    msg.image_height = IMAGE_HEIGHT
    msg.detections = detections
    return msg


def decoded_detection(tag_id: int, *, center_x: float, confidence: float = 0.99) -> ArucoDetection:
    det = base_detection(center_x=center_x, confidence=confidence)
    det.id = int(tag_id)
    det.decoded = True
    det.decode_status = "ok"
    det.candidate_id = int(tag_id)
    det.hamming_distance = 0
    det.decoder_confidence = 1.0
    return det


def undecoded_detection(*, center_x: float, confidence: float = 0.8) -> ArucoDetection:
    det = base_detection(center_x=center_x, confidence=confidence)
    det.id = -1
    det.decoded = False
    det.decode_status = "decode_failed"
    det.candidate_id = -1
    det.hamming_distance = -1
    det.decoder_confidence = 0.0
    return det


def base_detection(*, center_x: float, confidence: float) -> ArucoDetection:
    det = ArucoDetection()
    det.detection_confidence = float(confidence)
    det.detect_ms = 1.0
    det.callback_ms = 1.0
    det.end_to_end_ms = 1.0
    det.center_x = float(center_x)
    det.center_y = 240.0
    size = 80.0
    x = det.center_x - size / 2.0
    y = det.center_y - size / 2.0
    det.corners = [x, y, x + size, y, x + size, y + size, x, y + size]
    return det


def expect_target_candidate_then_found(statuses: list[dict]) -> str:
    candidate = first_status(statuses, nearest_tag_id=TARGET_ID, route_role="target_candidate")
    assert candidate["state"] == "tag_visible", "decoded target candidate did not remain tag_visible before stability"
    target = last_status(statuses, nearest_tag_id=TARGET_ID, state="target_found")
    assert target["route_role"] == "target", "stable decoded target did not become route_role=target"
    assert target["proposed_action"] == "stop", "stable decoded target did not stop"
    return "decoded target was target_candidate before stability, then target_found"


def expect_non_target_continue_search(statuses: list[dict]) -> str:
    non_target = last_status(statuses, nearest_tag_id=NON_TARGET_ID)
    assert non_target["route_role"] == "non_target", "decoded non-target did not become non_target"
    assert non_target["proposed_action"] == "continue_search", "decoded non-target did not continue_search"
    assert non_target["state"] != "target_found", "decoded non-target became target_found"
    return "decoded non-target remained non_target/continue_search"


def expect_undecoded_center_unknown(statuses: list[dict]) -> str:
    status = last_status(statuses, state="undecoded_marker_visible")
    assert status["route_role"] == "undecoded_candidate", "undecoded detection was not route_role=undecoded_candidate"
    assert status["proposed_action"] == "center_unknown", "undecoded detection did not request center_unknown"
    assert status["nearest_tag_id"] is None, "undecoded detection published a nearest decoded tag"
    assert status["center_x"] == 120.0, "undecoded center_x was not preserved"
    assert status["center_error_px"] == -200.0, "undecoded center_error_px was wrong"
    assert status["area_px"] and status["area_px"] > 0.0, "undecoded area_px missing"
    assert status["detection_confidence"] == 0.88, "undecoded detection_confidence missing"
    return "undecoded marker candidate requested center_unknown with center/error/area/confidence"


def expect_no_detection_rotate_search(statuses: list[dict]) -> str:
    status = last_status(statuses, state="no_detection")
    assert status["proposed_action"] == "rotate_search", "no detection did not rotate_search"
    assert status["route_role"] == "none", "no detection route_role was not none"
    return "no detections kept rotate_search"


def first_status(statuses: list[dict], *, nearest_tag_id: int, route_role: str) -> dict:
    for status in statuses:
        if status.get("nearest_tag_id") == nearest_tag_id and status.get("route_role") == route_role:
            return status
    raise AssertionError(f"no status found for nearest_tag_id={nearest_tag_id}, route_role={route_role}")


def last_status(
    statuses: list[dict],
    *,
    nearest_tag_id: int | None = None,
    state: str | None = None,
) -> dict:
    for status in reversed(statuses):
        if nearest_tag_id is not None and status.get("nearest_tag_id") != nearest_tag_id:
            continue
        if state is not None and status.get("state") != state:
            continue
        return status
    raise AssertionError(f"no status found for nearest_tag_id={nearest_tag_id}, state={state}")


def summarize_commands(commands: list[Twist]) -> dict:
    if not commands:
        return {
            "count": 0,
            "max_abs_linear_x": 0.0,
            "max_abs_angular_z": 0.0,
            "max_angular_z": 0.0,
            "min_angular_z": 0.0,
        }
    linear = [float(cmd.linear.x) for cmd in commands]
    angular = [float(cmd.angular.z) for cmd in commands]
    return {
        "count": len(commands),
        "max_abs_linear_x": max(abs(value) for value in linear),
        "max_abs_angular_z": max(abs(value) for value in angular),
        "max_angular_z": max(angular),
        "min_angular_z": min(angular),
    }


def spin_for(executor: SingleThreadedExecutor, duration_sec: float) -> None:
    deadline = time.monotonic() + duration_sec
    while time.monotonic() < deadline:
        executor.spin_once(timeout_sec=0.05)


if __name__ == "__main__":
    raise SystemExit(main())

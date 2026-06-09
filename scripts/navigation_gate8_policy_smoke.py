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


def main() -> int:
    parser = argparse.ArgumentParser(description="Navigation Gate 8A target-aware policy smoke tests.")
    parser.add_argument("--output-dir", default="experiments/navigation_gate_8/policy_smoke")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    repo_root = Path(__file__).resolve().parents[1]
    default_config = repo_root / "src" / "room_navigation" / "config" / "rooms.json"
    waypoint_config = repo_root / "src" / "room_navigation" / "config" / "rooms_gate8_waypoint_approach.json"

    rclpy.init()
    try:
        results = [
            run_navigation_scenario(
                name="no_detection_then_826_target_found",
                output_dir=output_dir,
                config_file=default_config,
                route_policy_enabled=False,
                sequence=[[], [826]],
                expected=expect_target_found,
            ),
            run_navigation_scenario(
                name="no_detection_then_825_only_route_disabled",
                output_dir=output_dir,
                config_file=default_config,
                route_policy_enabled=False,
                sequence=[[], [825]],
                expected=expect_825_non_target_no_approach,
            ),
            run_navigation_scenario(
                name="no_detection_825_then_826_route_disabled",
                output_dir=output_dir,
                config_file=default_config,
                route_policy_enabled=False,
                sequence=[[], [825], [826]],
                expected=expect_825_non_target_then_826_target,
            ),
            run_navigation_scenario(
                name="no_detection_825_then_825_and_826_route_disabled",
                output_dir=output_dir,
                config_file=default_config,
                route_policy_enabled=False,
                sequence=[[], [825], [826, 825]],
                expected=expect_825_non_target_then_826_target,
            ),
            run_navigation_scenario(
                name="no_detection_825_then_826_route_enabled",
                output_dir=output_dir,
                config_file=waypoint_config,
                route_policy_enabled=True,
                sequence=[[], [825], [826]],
                expected=expect_825_waypoint_then_826_target,
            ),
        ]
        results.append(run_controller_dry_run_check(output_dir))
    finally:
        rclpy.shutdown()

    failed = [result for result in results if result["status"] != "PASS"]
    summary = {
        "status": "FAIL" if failed else "PASS",
        "results": results,
        "real_cmd_vel_used": False,
        "cmd_vel_topic": "/gate8/cmd_vel_test",
        "notes": "Synthetic dry-run only; no physical motion and no real /cmd_vel publisher.",
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 1 if failed else 0


def run_navigation_scenario(
    *,
    name: str,
    output_dir: Path,
    config_file: Path,
    route_policy_enabled: bool,
    sequence: list[list[int]],
    expected,
) -> dict:
    detections_topic = f"/gate8/{name}/detections"
    status_topic = f"/gate8/{name}/status"
    statuses: list[dict] = []

    navigator = RoomTagNavigatorNode(parameter_overrides=[
        Parameter("detections_topic", Parameter.Type.STRING, detections_topic),
        Parameter("status_topic", Parameter.Type.STRING, status_topic),
        Parameter("config_file", Parameter.Type.STRING, str(config_file)),
        Parameter("target_tag_id", Parameter.Type.INTEGER, 826),
        Parameter("stable_frames", Parameter.Type.INTEGER, 2),
        Parameter("max_detection_age_sec", Parameter.Type.DOUBLE, 999.0),
        Parameter("max_inter_detection_gap_sec", Parameter.Type.DOUBLE, 999.0),
        Parameter("publish_period_sec", Parameter.Type.DOUBLE, 0.2),
        Parameter("dry_run", Parameter.Type.BOOL, True),
        Parameter("log_every_n_status", Parameter.Type.INTEGER, 0),
        Parameter("route_policy_enabled", Parameter.Type.BOOL, route_policy_enabled),
        Parameter("non_target_action", Parameter.Type.STRING, "continue_search"),
    ])
    test_node = Node(f"gate8_policy_test_{name}")
    publisher = test_node.create_publisher(ArucoDetections, detections_topic, 10)
    test_node.create_subscription(String, status_topic, lambda msg: statuses.append(json.loads(msg.data)), 10)

    executor = SingleThreadedExecutor()
    executor.add_node(navigator)
    executor.add_node(test_node)
    try:
        spin_for(executor, 0.5)
        for ids in sequence:
            publish_detections(test_node, publisher, ids)
            spin_for(executor, 0.15)
            publish_detections(test_node, publisher, ids)
            spin_for(executor, 0.35)
        spin_for(executor, 0.5)
    finally:
        executor.remove_node(navigator)
        executor.remove_node(test_node)
        navigator.destroy_node()
        test_node.destroy_node()

    status_path = output_dir / f"{name}_statuses.jsonl"
    status_path.write_text("".join(json.dumps(status, sort_keys=True) + "\n" for status in statuses), encoding="utf-8")

    try:
        assertion = expected(statuses)
    except AssertionError as exc:
        return {
            "name": name,
            "status": "FAIL",
            "reason": str(exc),
            "statuses": str(status_path),
        }
    return {
        "name": name,
        "status": "PASS",
        "reason": assertion,
        "statuses": str(status_path),
    }


def publish_detections(node: Node, publisher, tag_ids: list[int]) -> None:
    msg = ArucoDetections()
    msg.header.stamp = node.get_clock().now().to_msg()
    msg.header.frame_id = "gate8_synthetic_camera"
    msg.image_width = IMAGE_WIDTH
    msg.image_height = IMAGE_HEIGHT
    for index, tag_id in enumerate(tag_ids):
        msg.detections.append(make_detection(tag_id, index))
    publisher.publish(msg)


def make_detection(tag_id: int, index: int) -> ArucoDetection:
    det = ArucoDetection()
    det.id = int(tag_id)
    det.decoded = True
    det.decode_status = "ok"
    det.candidate_id = int(tag_id)
    det.hamming_distance = 0
    det.detection_confidence = 0.99
    det.decoder_confidence = 1.0
    det.detect_ms = 1.0
    det.callback_ms = 1.0
    det.end_to_end_ms = 1.0
    det.center_x = 100.0 + index * 120.0
    det.center_y = 120.0
    size = 40.0 + index * 4.0
    x = det.center_x - size / 2.0
    y = det.center_y - size / 2.0
    det.corners = [x, y, x + size, y, x + size, y + size, x, y + size]
    return det


def expect_target_found(statuses: list[dict]) -> str:
    target = last_status_with(statuses, nearest_tag_id=826, state="target_found")
    assert target["proposed_action"] == "stop", "target 826 did not publish stop"
    assert target["route_role"] == "target", "target 826 did not report route_role=target"
    return "826 reached target_found and stop"


def expect_825_non_target_no_approach(statuses: list[dict]) -> str:
    assert not any(status.get("state") == "target_found" for status in statuses), "825 caused target_found"
    status = last_status_with(statuses, nearest_tag_id=825)
    assert status["state"] == "tag_visible", "825 did not remain tag_visible"
    assert status["proposed_action"] != "approach", "825 caused approach without route policy"
    assert status["route_role"] == "non_target", "825 did not report route_role=non_target"
    return "825 stayed non-target and did not approach"


def expect_825_non_target_then_826_target(statuses: list[dict]) -> str:
    non_target = last_status_with(statuses, nearest_tag_id=825)
    assert non_target["proposed_action"] != "approach", "825 caused approach with route disabled"
    assert non_target["route_role"] == "non_target", "825 did not report route_role=non_target"
    target = last_status_with(statuses, nearest_tag_id=826, state="target_found")
    assert target["proposed_action"] == "stop", "826 did not publish stop"
    return "825 did not approach; 826 reached target_found"


def expect_825_waypoint_then_826_target(statuses: list[dict]) -> str:
    waypoint = last_status_with(statuses, nearest_tag_id=825, state="waypoint_visible")
    assert waypoint["route_role"] == "waypoint", "825 did not report route_role=waypoint"
    assert waypoint["is_waypoint"] is True, "825 did not set is_waypoint=true"
    assert waypoint["proposed_action"] == "approach", "825 waypoint did not use explicit approach action"
    assert waypoint["is_target"] is False, "825 waypoint was incorrectly marked target"
    target = last_status_with(statuses, nearest_tag_id=826, state="target_found")
    assert target["proposed_action"] == "stop", "826 did not publish stop"
    return "825 became explicit waypoint only; 826 reached target_found"


def run_controller_dry_run_check(output_dir: Path) -> dict:
    status_topic = "/gate8/controller_status"
    cmd_vel_topic = "/gate8/cmd_vel_test"
    commands: list[Twist] = []

    controller = RoomMotionControllerNode(parameter_overrides=[
        Parameter("status_topic", Parameter.Type.STRING, status_topic),
        Parameter("cmd_vel_topic", Parameter.Type.STRING, cmd_vel_topic),
        Parameter("motion_enabled", Parameter.Type.BOOL, True),
        Parameter("dry_run", Parameter.Type.BOOL, True),
        Parameter("max_linear_speed", Parameter.Type.DOUBLE, 0.04),
        Parameter("max_angular_speed", Parameter.Type.DOUBLE, 0.08),
        Parameter("status_timeout_sec", Parameter.Type.DOUBLE, 2.0),
        Parameter("publish_period_sec", Parameter.Type.DOUBLE, 0.1),
        Parameter("log_every_n_commands", Parameter.Type.INTEGER, 0),
    ])
    test_node = Node("gate8_controller_dry_run_test")
    publisher = test_node.create_publisher(String, status_topic, 10)
    test_node.create_subscription(Twist, cmd_vel_topic, lambda msg: commands.append(msg), 10)

    executor = SingleThreadedExecutor()
    executor.add_node(controller)
    executor.add_node(test_node)
    try:
        spin_for(executor, 0.5)
        for status in [
            {"state": "tag_visible", "proposed_action": "approach", "dry_run": False},
            {"state": "searching", "proposed_action": "rotate_search", "dry_run": False},
            {"state": "target_found", "proposed_action": "stop", "dry_run": False},
        ]:
            msg = String()
            msg.data = json.dumps(status)
            publisher.publish(msg)
            spin_for(executor, 0.4)
    finally:
        executor.remove_node(controller)
        executor.remove_node(test_node)
        controller.destroy_node()
        test_node.destroy_node()

    command_path = output_dir / "controller_dry_run_cmd_vel_test.jsonl"
    command_path.write_text(
        "".join(
            json.dumps({"linear_x": float(cmd.linear.x), "angular_z": float(cmd.angular.z)}, sort_keys=True) + "\n"
            for cmd in commands
        ),
        encoding="utf-8",
    )
    nonzero = [
        cmd for cmd in commands
        if abs(float(cmd.linear.x)) > 1e-9 or abs(float(cmd.angular.z)) > 1e-9
    ]
    return {
        "name": "controller_dry_run_cmd_vel_test",
        "status": "FAIL" if nonzero else "PASS",
        "reason": "dry-run controller published only zero Twist" if not nonzero else "dry-run controller published nonzero Twist",
        "statuses": str(command_path),
        "cmd_vel_topic": cmd_vel_topic,
    }


def last_status_with(statuses: list[dict], *, nearest_tag_id: int, state: str | None = None) -> dict:
    for status in reversed(statuses):
        if status.get("nearest_tag_id") != nearest_tag_id:
            continue
        if state is not None and status.get("state") != state:
            continue
        return status
    raise AssertionError(f"no status found for nearest_tag_id={nearest_tag_id}, state={state}")


def spin_for(executor: SingleThreadedExecutor, duration_sec: float) -> None:
    deadline = time.monotonic() + duration_sec
    while time.monotonic() < deadline:
        executor.spin_once(timeout_sec=0.05)


if __name__ == "__main__":
    raise SystemExit(main())

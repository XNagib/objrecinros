#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

from perception_msgs.msg import ArucoDetection, ArucoDetections
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from rclpy.node import Node
from std_msgs.msg import String

from room_navigation.room_tag_navigator_node import RoomTagNavigatorNode


IMAGE_WIDTH = 640
IMAGE_HEIGHT = 480


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="experiments/navigation_gate_13/tag_approach_visual_servo_dry_run")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    repo_root = Path(__file__).resolve().parents[1]
    ordered_config = repo_root / "src" / "room_navigation" / "config" / "rooms_ordered_wall_example.json"

    rclpy.init()
    try:
        results = [
            run_route_scenario(
                name="ordered_wall_start_before_target_move_right",
                output_dir=output_dir,
                config_file=ordered_config,
                tag_id=825,
                expected=expect_move_right,
            ),
            run_route_scenario(
                name="ordered_wall_start_after_target_move_left",
                output_dir=output_dir,
                config_file=ordered_config,
                tag_id=827,
                expected=expect_move_left,
            ),
            run_route_scenario(
                name="ordered_wall_start_at_target_stop",
                output_dir=output_dir,
                config_file=ordered_config,
                tag_id=826,
                expected=expect_target_stop,
            ),
            run_route_scenario(
                name="ordered_wall_unknown_tag_ignored",
                output_dir=output_dir,
                config_file=ordered_config,
                tag_id=999,
                expected=expect_unknown_ignored,
            ),
            run_invalid_config_case(
                name="ordered_wall_target_not_in_list_preflight_failure",
                output_dir=output_dir,
                config_payload={
                    "target_tag_id": 999,
                    "ordered_wall_tags": [823, 824, 825, 826],
                    "tags": [{"id": item, "room_name": f"tag_{item}"} for item in [823, 824, 825, 826, 999]],
                },
                expected_message="active target_tag_id must be present",
            ),
            run_invalid_config_case(
                name="ordered_wall_too_short_preflight_failure",
                output_dir=output_dir,
                config_payload={
                    "target_tag_id": 826,
                    "ordered_wall_tags": [824, 825, 826],
                    "tags": [{"id": item, "room_name": f"tag_{item}"} for item in [824, 825, 826]],
                },
                expected_message="list length must be >= 4",
            ),
        ]
    finally:
        rclpy.shutdown()

    failed = [item for item in results if item["status"] != "PASS"]
    summary = {
        "status": "FAIL" if failed else "PASS",
        "results": results,
        "ordered_wall_tags_rule": "length >= 4; current index < target index -> move_right; current index > target index -> move_left; target index equal -> stop; unknown tag ignored",
        "real_cmd_vel_used": False,
    }
    (output_dir / "ordered_wall_route_test_results.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 1 if failed else 0


def run_route_scenario(*, name: str, output_dir: Path, config_file: Path, tag_id: int, expected) -> dict:
    detections_topic = f"/gate13a/{name}/detections"
    status_topic = f"/gate13a/{name}/status"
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
        Parameter("route_policy_enabled", Parameter.Type.BOOL, True),
        Parameter("non_target_action", Parameter.Type.STRING, "continue_search"),
    ])
    test_node = Node(f"gate13a_ordered_wall_test_{name}")
    publisher = test_node.create_publisher(ArucoDetections, detections_topic, 10)
    test_node.create_subscription(String, status_topic, lambda msg: statuses.append(json.loads(msg.data)), 10)

    executor = SingleThreadedExecutor()
    executor.add_node(navigator)
    executor.add_node(test_node)
    try:
        spin_for(executor, 0.4)
        publish_detections(test_node, publisher, [tag_id])
        spin_for(executor, 0.15)
        publish_detections(test_node, publisher, [tag_id])
        spin_for(executor, 0.45)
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


def run_invalid_config_case(*, name: str, output_dir: Path, config_payload: dict, expected_message: str) -> dict:
    path = output_dir / f"{name}.json"
    path.write_text(json.dumps(config_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    try:
        node = RoomTagNavigatorNode(parameter_overrides=[
            Parameter("config_file", Parameter.Type.STRING, str(path)),
            Parameter("route_policy_enabled", Parameter.Type.BOOL, True),
            Parameter("log_every_n_status", Parameter.Type.INTEGER, 0),
        ])
    except RuntimeError as exc:
        observed = str(exc)
        return {
            "name": name,
            "status": "PASS" if expected_message in observed else "FAIL",
            "reason": observed,
            "config": str(path),
        }
    else:
        node.destroy_node()
        return {
            "name": name,
            "status": "FAIL",
            "reason": "invalid ordered wall config unexpectedly started",
            "config": str(path),
        }


def publish_detections(node: Node, publisher, tag_ids: list[int]) -> None:
    msg = ArucoDetections()
    msg.header.stamp = node.get_clock().now().to_msg()
    msg.header.frame_id = "gate13a_ordered_wall_synthetic_camera"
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
    det.center_x = 320.0 + index * 10.0
    det.center_y = 240.0
    size = 80.0
    x = det.center_x - size / 2.0
    y = det.center_y - size / 2.0
    det.corners = [x, y, x + size, y, x + size, y + size, x, y + size]
    return det


def expect_move_right(statuses: list[dict]) -> str:
    status = last_status(statuses, 825)
    assert status["state"] == "waypoint_visible", "825 did not become ordered wall waypoint"
    assert status["route_role"] == "ordered_wall_waypoint", "825 route role was not ordered_wall_waypoint"
    assert status["proposed_action"] == "move_right", "825 before target did not propose move_right"
    assert status["ordered_wall_direction"] == "right", "825 direction was not right"
    assert status["ordered_wall_current_index"] < status["ordered_wall_target_index"], "825 index was not before target"
    return "current index before target index produced move_right"


def expect_move_left(statuses: list[dict]) -> str:
    status = last_status(statuses, 827)
    assert status["state"] == "waypoint_visible", "827 did not become ordered wall waypoint"
    assert status["route_role"] == "ordered_wall_waypoint", "827 route role was not ordered_wall_waypoint"
    assert status["proposed_action"] == "move_left", "827 after target did not propose move_left"
    assert status["ordered_wall_direction"] == "left", "827 direction was not left"
    assert status["ordered_wall_current_index"] > status["ordered_wall_target_index"], "827 index was not after target"
    return "current index after target index produced move_left"


def expect_target_stop(statuses: list[dict]) -> str:
    status = last_status(statuses, 826)
    assert status["state"] == "target_found", "826 did not produce target_found"
    assert status["route_role"] == "target", "826 route role was not target"
    assert status["proposed_action"] == "stop", "826 did not stop"
    assert status["ordered_wall_direction"] == "at_target", "826 did not report at_target"
    return "current index equal target index produced stop/success"


def expect_unknown_ignored(statuses: list[dict]) -> str:
    status = last_status(statuses, 999)
    assert status["state"] == "tag_visible", "unknown tag changed route state"
    assert status["route_role"] == "non_target", "unknown tag was not kept as non_target"
    assert status["proposed_action"] == "continue_search", "unknown tag produced route movement"
    assert status["ordered_wall_direction"] == "unknown_tag", "unknown tag direction was not unknown_tag"
    assert status["ordered_wall_route_step"] == "ignore_unknown", "unknown tag counted as route progress"
    return "unknown tag did not count as route progress"


def last_status(statuses: list[dict], tag_id: int) -> dict:
    for status in reversed(statuses):
        if status.get("nearest_tag_id") == tag_id:
            return status
    raise AssertionError(f"no status found for tag {tag_id}")


def spin_for(executor: SingleThreadedExecutor, duration_sec: float) -> None:
    deadline = time.monotonic() + duration_sec
    while time.monotonic() < deadline:
        executor.spin_once(timeout_sec=0.05)


if __name__ == "__main__":
    raise SystemExit(main())

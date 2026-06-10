#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

from geometry_msgs.msg import Twist
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from std_msgs.msg import String

REPO_ROOT = Path(__file__).resolve().parents[1]
for relative in ("src/room_navigation", "src/robot_safety"):
    src_path = REPO_ROOT / relative
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))

from robot_safety.cmd_vel_gate_node import CmdVelSafetyGateNode  # noqa: E402
from room_navigation.tag_approach_controller_node import TagApproachControllerNode  # noqa: E402


FAR_AREA_RATIO = 0.0017
NEAR_AREA_RATIO = 0.008


COMMAND_SCENARIOS = [
    {
        "name": "decoded_target_left_rotate_left",
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": -100.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.10, "decision": "center"},
    },
    {
        "name": "decoded_target_right_rotate_right",
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 100.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": -0.10, "decision": "center"},
    },
    {
        "name": "decoded_target_centered_far_forward",
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.05, "angular_z": 0.0, "decision": "approach"},
    },
    {
        "name": "decoded_target_centered_close_area_stop",
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": 0.22},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "stop"},
    },
    {
        "name": "decoded_target_centered_live_calibrated_area_stop",
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": NEAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "stop"},
    },
    {
        "name": "decoded_target_centered_close_pose_stop",
        "status": {
            "state": "tag_visible",
            "route_role": "target_candidate",
            "center_error_px": 0.0,
            "area_ratio": FAR_AREA_RATIO,
            "pose_distance_m": 0.30,
        },
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "stop"},
    },
    {
        "name": "decoded_target_off_center_far_no_forward",
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 80.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": -0.08, "decision": "center"},
    },
    {
        "name": "decoded_target_large_error_clamped",
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": -300.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.15, "decision": "center"},
    },
    {
        "name": "stale_status_stop",
        "status": {"state": "stale", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "stop"},
    },
    {
        "name": "target_found_stop",
        "status": {"state": "target_found", "route_role": "target", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "stop"},
    },
    {
        "name": "no_detection_search_rotate",
        "status": {"state": "no_detection", "route_role": "none", "center_error_px": None, "area_ratio": None},
        "expected": {"linear_x": 0.0, "angular_z": 0.03, "decision": "search"},
    },
    {
        "name": "searching_search_rotate",
        "status": {"state": "searching", "route_role": "none", "center_error_px": None, "area_ratio": None},
        "expected": {"linear_x": 0.0, "angular_z": 0.03, "decision": "search"},
    },
    {
        "name": "decoded_non_target_stop",
        "status": {"state": "tag_visible", "route_role": "non_target", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "stop"},
    },
    {
        "name": "undecoded_left_center_only",
        "status": {
            "state": "undecoded_marker_visible",
            "route_role": "undecoded_candidate",
            "center_error_px": -60.0,
            "area_ratio": FAR_AREA_RATIO,
        },
        "expected": {"linear_x": 0.0, "angular_z": 0.06, "decision": "center"},
    },
    {
        "name": "undecoded_centered_hold_default",
        "status": {
            "state": "undecoded_marker_visible",
            "route_role": "undecoded_candidate",
            "center_error_px": 0.0,
            "area_ratio": FAR_AREA_RATIO,
        },
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "centered_hold"},
    },
]

SAFETY_SCENARIOS = [
    {
        "name": "clear_forward_pass",
        "safety": {"safety_state": "clear", "stop_required": False, "reasons": []},
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.05, "angular_z": 0.0, "decision": "pass"},
    },
    {
        "name": "blocked_forward_zero",
        "safety": {"safety_state": "blocked", "stop_required": True, "reasons": ["hazard:BUMP"]},
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "zero"},
    },
    {
        "name": "stale_safety_zero",
        "safety": {"safety_state": "stale", "stop_required": True, "reasons": ["stale:hazard_detection"]},
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "zero"},
    },
    {
        "name": "warning_rotation_only",
        "safety": {"safety_state": "warning", "stop_required": False, "warnings": ["hazard:OBJECT_PROXIMITY"]},
        "status": {"state": "tag_visible", "route_role": "target_candidate", "center_error_px": -60.0, "area_ratio": FAR_AREA_RATIO},
        "expected": {"linear_x": 0.0, "angular_z": 0.06, "decision": "warning_rotation_only"},
    },
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="experiments/navigation_gate_13/tag_approach_visual_servo_dry_run")
    parser.add_argument("--status-topic", default="/gate13a/smoke/room_navigation_status")
    parser.add_argument("--safety-topic", default="/gate13a/smoke/robot_safety_status")
    parser.add_argument("--proposed-topic", default="/gate13a/cmd_vel_proposed_test")
    parser.add_argument("--safe-topic", default="/gate13a/cmd_vel_safe_test")
    parser.add_argument("--approach-status-topic", default="/gate13a/tag_approach_status")
    parser.add_argument("--gate-status-topic", default="/gate13a/cmd_gate_status")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rclpy.init()
    controller = TagApproachControllerNode(
        parameter_overrides=[
            Parameter("status_topic", Parameter.Type.STRING, args.status_topic),
            Parameter("cmd_vel_topic", Parameter.Type.STRING, args.proposed_topic),
            Parameter("command_status_topic", Parameter.Type.STRING, args.approach_status_topic),
            Parameter("center_deadband_px", Parameter.Type.DOUBLE, 35.0),
            Parameter("angular_gain", Parameter.Type.DOUBLE, 0.001),
            Parameter("max_angular_speed", Parameter.Type.DOUBLE, 0.15),
            Parameter("max_linear_speed", Parameter.Type.DOUBLE, 0.05),
            Parameter("enable_search_rotation", Parameter.Type.BOOL, True),
            Parameter("search_angular_speed", Parameter.Type.DOUBLE, 0.03),
            Parameter("stop_area_ratio", Parameter.Type.DOUBLE, 0.0065),
            Parameter("stop_distance_m", Parameter.Type.DOUBLE, 0.35),
            Parameter("allow_undecoded_approach", Parameter.Type.BOOL, False),
            Parameter("status_timeout_sec", Parameter.Type.DOUBLE, 0.4),
            Parameter("publish_period_sec", Parameter.Type.DOUBLE, 0.05),
            Parameter("log_every_n_commands", Parameter.Type.INTEGER, 0),
        ]
    )
    gate = CmdVelSafetyGateNode(
        parameter_overrides=[
            Parameter("safety_status_topic", Parameter.Type.STRING, args.safety_topic),
            Parameter("proposed_cmd_vel_topic", Parameter.Type.STRING, args.proposed_topic),
            Parameter("safe_cmd_vel_topic", Parameter.Type.STRING, args.safe_topic),
            Parameter("gate_status_topic", Parameter.Type.STRING, args.gate_status_topic),
            Parameter("publish_period_sec", Parameter.Type.DOUBLE, 0.05),
            Parameter("safety_timeout_sec", Parameter.Type.DOUBLE, 0.4),
            Parameter("allow_rotation_in_warning", Parameter.Type.BOOL, True),
            Parameter("log_every_n_commands", Parameter.Type.INTEGER, 0),
        ]
    )
    pub_node = rclpy.create_node("gate13a_visual_servo_smoke_publisher")
    sub_node = rclpy.create_node("gate13a_visual_servo_smoke_subscriber")

    status_pub = pub_node.create_publisher(String, args.status_topic, 10)
    safety_pub = pub_node.create_publisher(String, args.safety_topic, 10)
    proposed_outputs: list[dict[str, Any]] = []
    safe_outputs: list[dict[str, Any]] = []
    approach_statuses: list[dict[str, Any]] = []
    gate_statuses: list[dict[str, Any]] = []

    sub_node.create_subscription(Twist, args.proposed_topic, lambda msg: proposed_outputs.append(_twist_dict(msg)), 10)
    sub_node.create_subscription(Twist, args.safe_topic, lambda msg: safe_outputs.append(_twist_dict(msg)), 10)
    sub_node.create_subscription(String, args.approach_status_topic, lambda msg: _append_json(approach_statuses, msg), 10)
    sub_node.create_subscription(String, args.gate_status_topic, lambda msg: _append_json(gate_statuses, msg), 10)

    executor = SingleThreadedExecutor()
    for node in (controller, gate, pub_node, sub_node):
        executor.add_node(node)

    command_results: list[dict[str, Any]] = []
    safety_results: list[dict[str, Any]] = []
    proposed_jsonl: list[dict[str, Any]] = []
    safe_jsonl: list[dict[str, Any]] = []
    gate_jsonl: list[dict[str, Any]] = []

    try:
        safety_pub.publish(String(data=json.dumps({"safety_state": "clear", "stop_required": False, "reasons": []})))
        _spin_for(executor, 0.15)

        for scenario in COMMAND_SCENARIOS:
            proposed_outputs.clear()
            approach_statuses.clear()
            status_pub.publish(String(data=json.dumps(_status(scenario["status"]), sort_keys=True)))
            _spin_for(executor, 0.22)
            observed_twist = proposed_outputs[-1] if proposed_outputs else {}
            observed_status = approach_statuses[-1] if approach_statuses else {}
            proposed_jsonl.extend({"scenario": scenario["name"], **item} for item in proposed_outputs)
            passed = _matches(observed_twist, scenario["expected"]) and observed_status.get("decision") == scenario["expected"]["decision"]
            command_results.append({
                "name": scenario["name"],
                "passed": passed,
                "expected": scenario["expected"],
                "observed_twist": observed_twist,
                "observed_status": observed_status,
            })

        for scenario in SAFETY_SCENARIOS:
            proposed_outputs.clear()
            safe_outputs.clear()
            gate_statuses.clear()
            safety_pub.publish(String(data=json.dumps(scenario["safety"], sort_keys=True)))
            status_pub.publish(String(data=json.dumps(_status(scenario["status"]), sort_keys=True)))
            _spin_for(executor, 0.25)
            observed_safe = safe_outputs[-1] if safe_outputs else {}
            observed_gate = gate_statuses[-1] if gate_statuses else {}
            safe_jsonl.extend({"scenario": scenario["name"], **item} for item in safe_outputs)
            gate_jsonl.extend({"scenario": scenario["name"], **item} for item in gate_statuses)
            passed = _matches(observed_safe, scenario["expected"]) and observed_gate.get("decision") == scenario["expected"]["decision"]
            safety_results.append({
                "name": scenario["name"],
                "passed": passed,
                "expected": scenario["expected"],
                "observed_safe_twist": observed_safe,
                "observed_gate_status": observed_gate,
            })

        safety_pub.publish(String(data=json.dumps({"safety_state": "clear", "stop_required": False, "reasons": []})))
        status_pub.publish(String(data=json.dumps(_status({"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO}), sort_keys=True)))
        _spin_for(executor, 0.15)
        _spin_for(executor, 0.55)
        timeout_safe = safe_outputs[-1] if safe_outputs else {}
        timeout_gate = gate_statuses[-1] if gate_statuses else {}
        timeout_passed = (
            abs(float(timeout_safe.get("linear_x", 999))) < 1e-6
            and abs(float(timeout_safe.get("angular_z", 999))) < 1e-6
            and timeout_gate.get("safety_state") == "stale"
        )
        safety_results.append({
            "name": "safety_timeout_zero",
            "passed": timeout_passed,
            "expected": {"linear_x": 0.0, "angular_z": 0.0, "safety_state": "stale"},
            "observed_safe_twist": timeout_safe,
            "observed_gate_status": timeout_gate,
        })

        status_pub.publish(String(data=json.dumps(_status({"state": "tag_visible", "route_role": "target_candidate", "center_error_px": 0.0, "area_ratio": FAR_AREA_RATIO}), sort_keys=True)))
        _spin_for(executor, 0.15)
        _spin_for(executor, 0.50)
        timeout_proposed = proposed_outputs[-1] if proposed_outputs else {}
        timeout_status = approach_statuses[-1] if approach_statuses else {}
        status_timeout_passed = (
            abs(float(timeout_proposed.get("linear_x", 999))) < 1e-6
            and abs(float(timeout_proposed.get("angular_z", 999))) < 1e-6
            and timeout_status.get("reason") == "status_timeout"
        )
        command_results.append({
            "name": "status_timeout_stop",
            "passed": status_timeout_passed,
            "expected": {"linear_x": 0.0, "angular_z": 0.0, "reason": "status_timeout"},
            "observed_twist": timeout_proposed,
            "observed_status": timeout_status,
        })

        summary = {
            "status": "PASS" if all(item["passed"] for item in command_results + safety_results) else "FAIL",
            "real_cmd_vel_used": False,
            "proposed_topic": args.proposed_topic,
            "safe_topic": args.safe_topic,
            "steering_sign_convention": "center_error_px = center_x - image_center_x; negative means tag left and produces positive angular.z",
            "max_linear_speed": 0.05,
            "max_angular_speed": 0.15,
            "stop_area_ratio": 0.0065,
            "stop_distance_m": 0.35,
            "allow_undecoded_approach": False,
            "command_results": command_results,
            "safety_results": safety_results,
        }
        _write_json(output_dir / "test_results.json", summary)
        _write_jsonl(output_dir / "cmd_vel_proposed_test.jsonl", proposed_jsonl)
        _write_jsonl(output_dir / "cmd_vel_safe_test.jsonl", safe_jsonl)
        _write_jsonl(output_dir / "cmd_gate_status.jsonl", gate_jsonl)
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if summary["status"] == "PASS" else 1
    finally:
        for node in (controller, gate, pub_node, sub_node):
            executor.remove_node(node)
            node.destroy_node()
        rclpy.shutdown()


def _status(overrides: dict[str, Any]) -> dict[str, Any]:
    status = {
        "state": "tag_visible",
        "proposed_action": "continue_search",
        "dry_run": True,
        "route_role": "target_candidate",
        "target_tag_id": 826,
        "nearest_tag_id": 826,
        "center_error_px": 0.0,
        "area_ratio": FAR_AREA_RATIO,
        "pose_distance_m": None,
        "message_age_ms": 10.0,
        "decoded_count": 1,
        "detections_count": 1,
    }
    status.update(overrides)
    return status


def _spin_for(executor: SingleThreadedExecutor, duration_sec: float) -> None:
    deadline = time.monotonic() + duration_sec
    while time.monotonic() < deadline:
        executor.spin_once(timeout_sec=0.02)


def _append_json(items: list[dict[str, Any]], msg: String) -> None:
    try:
        parsed = json.loads(msg.data)
    except json.JSONDecodeError:
        parsed = {"invalid_json": msg.data}
    items.append(parsed if isinstance(parsed, dict) else {"invalid_json": msg.data})


def _matches(observed: dict[str, Any], expected: dict[str, Any]) -> bool:
    for key in ("linear_x", "angular_z"):
        if key in expected and abs(float(observed.get(key, 999)) - float(expected[key])) > 1e-6:
            return False
    return True


def _twist_dict(msg: Twist) -> dict[str, float]:
    return {
        "linear_x": float(msg.linear.x),
        "linear_y": float(msg.linear.y),
        "linear_z": float(msg.linear.z),
        "angular_x": float(msg.angular.x),
        "angular_y": float(msg.angular.y),
        "angular_z": float(msg.angular.z),
    }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_jsonl(path: Path, items: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(item, sort_keys=True) + "\n" for item in items), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())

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
SRC_PATH = REPO_ROOT / "src" / "robot_safety"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from robot_safety.cmd_vel_gate_node import CmdVelSafetyGateNode  # noqa: E402
from robot_safety.safety_monitor_node import RobotSafetyMonitorNode, TopicState  # noqa: E402


SCENARIOS = [
    {
        "name": "clear_forward_pass",
        "safety": {"safety_state": "clear", "stop_required": False, "reasons": []},
        "cmd": {"linear_x": 0.04, "angular_z": 0.0},
        "expected": {"linear_x": 0.04, "angular_z": 0.0, "decision": "pass"},
    },
    {
        "name": "blocked_forward_zero",
        "safety": {"safety_state": "blocked", "stop_required": True, "reasons": ["hazard:BUMP"]},
        "cmd": {"linear_x": 0.04, "angular_z": 0.0},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "zero"},
    },
    {
        "name": "stale_status_zero",
        "safety": {"safety_state": "stale", "stop_required": True, "reasons": ["stale:hazard_detection"]},
        "cmd": {"linear_x": 0.04, "angular_z": 0.0},
        "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "zero"},
    },
    {
        "name": "warning_rotation_allowed",
        "safety": {"safety_state": "warning", "stop_required": False, "warnings": ["hazard:OBJECT_PROXIMITY"]},
        "cmd": {"linear_x": 0.0, "angular_z": 0.12},
        "expected": {"linear_x": 0.0, "angular_z": 0.12, "decision": "warning_rotation_only"},
    },
    {
        "name": "warning_forward_blocked_rotation_preserved",
        "safety": {"safety_state": "warning", "stop_required": False, "warnings": ["hazard:OBJECT_PROXIMITY"]},
        "cmd": {"linear_x": 0.04, "angular_z": 0.10},
        "expected": {"linear_x": 0.0, "angular_z": 0.10, "decision": "warning_rotation_only"},
    },
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="experiments/navigation_gate_12/obstacle_safety_monitor")
    parser.add_argument("--safety-topic", default="/gate12a/safety_status_test")
    parser.add_argument("--proposed-topic", default="/gate12a/cmd_vel_proposed")
    parser.add_argument("--safe-topic", default="/gate12a/cmd_vel_safe_test")
    parser.add_argument("--gate-status-topic", default="/gate12a/cmd_gate_status_test")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rclpy.init()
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
    pub_node = rclpy.create_node("gate12a_safety_smoke_publisher")
    safety_pub = pub_node.create_publisher(String, args.safety_topic, 10)
    proposed_pub = pub_node.create_publisher(Twist, args.proposed_topic, 10)

    safe_outputs: list[dict[str, Any]] = []
    all_safe_outputs: list[dict[str, Any]] = []
    gate_statuses: list[dict[str, Any]] = []

    def safe_callback(msg: Twist) -> None:
        safe_outputs.append({"received_monotonic": time.monotonic(), **_twist_dict(msg)})

    def gate_status_callback(msg: String) -> None:
        try:
            gate_statuses.append(json.loads(msg.data))
        except json.JSONDecodeError:
            gate_statuses.append({"invalid": msg.data})

    sub_node = rclpy.create_node("gate12a_safety_smoke_subscriber")
    sub_node.create_subscription(Twist, args.safe_topic, safe_callback, 10)
    sub_node.create_subscription(String, args.gate_status_topic, gate_status_callback, 10)

    executor = SingleThreadedExecutor()
    executor.add_node(gate)
    executor.add_node(pub_node)
    executor.add_node(sub_node)

    results: list[dict[str, Any]] = []
    try:
        for scenario in SCENARIOS:
            safe_outputs.clear()
            gate_statuses.clear()
            safety_msg = String()
            safety_msg.data = json.dumps(scenario["safety"], sort_keys=True)
            safety_pub.publish(safety_msg)
            proposed_pub.publish(_twist(scenario["cmd"]["linear_x"], scenario["cmd"]["angular_z"]))
            _spin_for(executor, 0.35)
            observed_twist = safe_outputs[-1] if safe_outputs else {}
            all_safe_outputs.extend({"scenario": scenario["name"], **item} for item in safe_outputs)
            observed_gate = gate_statuses[-1] if gate_statuses else {}
            passed = (
                abs(float(observed_twist.get("linear_x", 999)) - scenario["expected"]["linear_x"]) < 1e-6
                and abs(float(observed_twist.get("angular_z", 999)) - scenario["expected"]["angular_z"]) < 1e-6
                and observed_gate.get("decision") == scenario["expected"]["decision"]
            )
            results.append({
                "name": scenario["name"],
                "passed": passed,
                "expected": scenario["expected"],
                "observed_twist": observed_twist,
                "observed_gate_status": observed_gate,
            })

        safe_outputs.clear()
        gate_statuses.clear()
        safety_pub.publish(String(data=json.dumps({"safety_state": "clear", "stop_required": False})))
        proposed_pub.publish(_twist(0.04, 0.0))
        _spin_for(executor, 0.15)
        _spin_for(executor, 0.65)
        observed_twist = safe_outputs[-1] if safe_outputs else {}
        all_safe_outputs.extend({"scenario": "safety_status_timeout_zero", **item} for item in safe_outputs)
        observed_gate = gate_statuses[-1] if gate_statuses else {}
        timeout_passed = (
            abs(float(observed_twist.get("linear_x", 999))) < 1e-6
            and abs(float(observed_twist.get("angular_z", 999))) < 1e-6
            and observed_gate.get("decision") == "zero"
            and observed_gate.get("safety_state") == "stale"
        )
        results.append({
            "name": "safety_status_timeout_zero",
            "passed": timeout_passed,
            "expected": {"linear_x": 0.0, "angular_z": 0.0, "decision": "zero", "safety_state": "stale"},
            "observed_twist": observed_twist,
            "observed_gate_status": observed_gate,
        })

        gate.warning_policy = "pass"
        safe_outputs.clear()
        gate_statuses.clear()
        safety_pub.publish(String(data=json.dumps({"safety_state": "warning", "stop_required": False, "warn_reasons": ["stale:battery_state"]})))
        proposed_pub.publish(_twist(0.04, 0.0))
        _spin_for(executor, 0.35)
        observed_twist = safe_outputs[-1] if safe_outputs else {}
        all_safe_outputs.extend({"scenario": "demo_warning_passes_limited_forward", **item} for item in safe_outputs)
        observed_gate = gate_statuses[-1] if gate_statuses else {}
        demo_warning_passed = (
            abs(float(observed_twist.get("linear_x", 999)) - 0.04) < 1e-6
            and abs(float(observed_twist.get("angular_z", 999))) < 1e-6
            and observed_gate.get("decision") == "warning_pass"
            and observed_gate.get("warn_reasons") == ["stale:battery_state"]
        )
        results.append({
            "name": "demo_warning_passes_limited_forward",
            "passed": demo_warning_passed,
            "expected": {"linear_x": 0.04, "angular_z": 0.0, "decision": "warning_pass"},
            "observed_twist": observed_twist,
            "observed_gate_status": observed_gate,
        })
        gate.warning_policy = "rotation_only"

        monitor_results = _run_monitor_smoke()
        summary = {
            "status": "PASS" if all(item["passed"] for item in results) else "FAIL",
            "cmd_vel_topic": args.safe_topic,
            "real_cmd_vel_used": False,
            "safety_monitor_results": monitor_results,
            "results": results,
        }
        if not all(item["passed"] for item in monitor_results):
            summary["status"] = "FAIL"
        (output_dir / "test_results.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (output_dir / "cmd_vel_safe_test.jsonl").write_text(
            "".join(json.dumps(item, sort_keys=True) + "\n" for item in all_safe_outputs),
            encoding="utf-8",
        )
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if summary["status"] == "PASS" else 1
    finally:
        executor.remove_node(gate)
        executor.remove_node(pub_node)
        executor.remove_node(sub_node)
        gate.destroy_node()
        pub_node.destroy_node()
        sub_node.destroy_node()
        rclpy.shutdown()


def _spin_for(executor: SingleThreadedExecutor, duration_sec: float) -> None:
    deadline = time.monotonic() + duration_sec
    while time.monotonic() < deadline:
        executor.spin_once(timeout_sec=0.02)


def _twist(linear_x: float, angular_z: float) -> Twist:
    msg = Twist()
    msg.linear.x = float(linear_x)
    msg.angular.z = float(angular_z)
    return msg


def _twist_dict(msg: Twist) -> dict[str, float]:
    return {
        "linear_x": float(msg.linear.x),
        "linear_y": float(msg.linear.y),
        "linear_z": float(msg.linear.z),
        "angular_x": float(msg.angular.x),
        "angular_y": float(msg.angular.y),
        "angular_z": float(msg.angular.z),
    }


def _run_monitor_smoke() -> list[dict[str, Any]]:
    monitor = RobotSafetyMonitorNode(
        parameter_overrides=[
            Parameter("status_topic", Parameter.Type.STRING, "/gate12a/monitor_status_test"),
            Parameter("required_topics", Parameter.Type.STRING, "stop_status,kidnap_status,slip_status,wheel_status,battery_state,odom"),
            Parameter("stale_timeout_sec", Parameter.Type.DOUBLE, 0.4),
            Parameter("log_every_n_status", Parameter.Type.INTEGER, 0),
        ]
    )
    try:
        now_ns = monitor.get_clock().now().nanoseconds
        clear_states = {
            "stop_status": {"is_stopped": False},
            "kidnap_status": {"is_kidnapped": False},
            "slip_status": {"is_slipping": False},
            "wheel_status": {"wheels_enabled": True, "current_ma_left": 0, "current_ma_right": 0, "pwm_left": 0, "pwm_right": 0},
            "battery_state": {"percentage": 0.9, "voltage": 16.4, "temperature": 40.0, "current": 0.0, "power_supply_status": 0},
            "odom": {"x": 0.0, "y": 0.0, "linear_x": 0.0, "angular_z": 0.0},
        }

        def set_states(states: dict[str, dict[str, Any]], received_ns: int = now_ns) -> None:
            monitor.states = {
                topic: TopicState(received_ns=received_ns, summary=summary)
                for topic, summary in states.items()
            }

        results: list[dict[str, Any]] = []

        set_states(clear_states)
        status = monitor.compute_status()
        results.append({
            "name": "monitor_clear_state",
            "passed": status["safety_state"] == "clear" and status["stop_required"] is False,
            "observed": status,
        })

        blocked_states = dict(clear_states)
        blocked_states["hazard_detection"] = {"count": 1, "detections": [{"type": "BUMP", "frame_id": "base_link"}]}
        set_states(blocked_states)
        status = monitor.compute_status()
        results.append({
            "name": "monitor_blocked_hazard_state",
            "passed": status["safety_state"] == "blocked" and status["stop_required"] is True and "hazard:BUMP" in status["reasons"],
            "observed": status,
        })

        set_states(clear_states, received_ns=now_ns - 1_000_000_000)
        status = monitor.compute_status()
        results.append({
            "name": "monitor_stale_state",
            "passed": status["safety_state"] == "stale" and status["stop_required"] is True,
            "observed": status,
        })

        demo_monitor = RobotSafetyMonitorNode(
            parameter_overrides=[
                Parameter("status_topic", Parameter.Type.STRING, "/gate12a/demo_monitor_status_test"),
                Parameter("safety_profile", Parameter.Type.STRING, "demo_supervised"),
                Parameter("required_topics", Parameter.Type.STRING, "stop_status,kidnap_status,slip_status,wheel_status,battery_state,dock_status,odom"),
                Parameter("stale_timeout_sec", Parameter.Type.DOUBLE, 0.4),
                Parameter("hazard_block_latch_sec", Parameter.Type.DOUBLE, 0.4),
                Parameter("log_every_n_status", Parameter.Type.INTEGER, 0),
            ]
        )
        try:
            demo_states = dict(clear_states)
            demo_states["dock_status"] = {"is_docked": False, "dock_visible": False}
            demo_monitor.states = {
                topic: TopicState(
                    received_ns=now_ns - 1_000_000_000 if topic in {"battery_state", "dock_status", "odom"} else now_ns,
                    summary=summary,
                )
                for topic, summary in demo_states.items()
            }
            status = demo_monitor.compute_status()
            results.append({
                "name": "demo_supervised_aux_stale_warning",
                "passed": (
                    status["safety_state"] == "warning"
                    and status["stop_required"] is False
                    and "stale:battery_state" in status["warn_reasons"]
                    and "stale:dock_status" in status["warn_reasons"]
                    and "stale:odom" in status["warn_reasons"]
                ),
                "observed": status,
            })

            demo_states["hazard_detection"] = {
                "count": 1,
                "detections": [{"type": "BACKUP_LIMIT", "frame_id": "base_link"}],
            }
            demo_monitor.states = {
                topic: TopicState(
                    received_ns=now_ns - 1_000_000_000 if topic in {"battery_state", "dock_status", "odom", "hazard_detection"} else now_ns,
                    summary=summary,
                )
                for topic, summary in demo_states.items()
            }
            status = demo_monitor.compute_status()
            results.append({
                "name": "demo_supervised_stale_hazard_warning_not_block",
                "passed": (
                    status["safety_state"] == "warning"
                    and status["stop_required"] is False
                    and "hazard:BACKUP_LIMIT" not in status["block_reasons"]
                    and "stale_hazard:BACKUP_LIMIT" in status["warn_reasons"]
                ),
                "observed": status,
            })
        finally:
            demo_monitor.destroy_node()
        return results
    finally:
        monitor.destroy_node()


if __name__ == "__main__":
    raise SystemExit(main())

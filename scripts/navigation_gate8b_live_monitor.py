#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


ZERO_EPS = 1e-9


class Gate8BLiveMonitor(Node):
    def __init__(self, *, status_topic: str, test_cmd_vel_topic: str, real_cmd_vel_topic: str) -> None:
        super().__init__("navigation_gate8b_live_monitor")
        self.status_topic = status_topic
        self.test_cmd_vel_topic = test_cmd_vel_topic
        self.real_cmd_vel_topic = real_cmd_vel_topic
        self.statuses: list[dict[str, Any]] = []
        self.invalid_statuses: list[str] = []
        self.test_cmd_vels: list[dict[str, Any]] = []
        self.real_cmd_vels: list[dict[str, Any]] = []
        self.create_subscription(String, status_topic, self.status_callback, 10)
        self.create_subscription(Twist, test_cmd_vel_topic, self.test_cmd_vel_callback, 10)
        self.create_subscription(Twist, real_cmd_vel_topic, self.real_cmd_vel_callback, 10)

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


def main() -> int:
    parser = argparse.ArgumentParser(description="Record and evaluate Navigation Gate 8B live policy status.")
    parser.add_argument(
        "--scenario",
        required=True,
        choices=["no_marker", "non_target_825", "target_826", "sequence_825_then_826"],
    )
    parser.add_argument("--duration-sec", type=float, default=20.0)
    parser.add_argument("--output-dir", default="experiments/navigation_gate_8/live_sut_dry_run")
    parser.add_argument("--status-topic", default="/room_navigation/status")
    parser.add_argument("--test-cmd-vel-topic", default="/gate8b/cmd_vel_test")
    parser.add_argument("--real-cmd-vel-topic", default="/cmd_vel")
    args = parser.parse_args()

    scenario_dir = Path(args.output_dir) / args.scenario
    scenario_dir.mkdir(parents=True, exist_ok=True)

    rclpy.init()
    node = Gate8BLiveMonitor(
        status_topic=args.status_topic,
        test_cmd_vel_topic=args.test_cmd_vel_topic,
        real_cmd_vel_topic=args.real_cmd_vel_topic,
    )
    try:
        deadline_ns = node.get_clock().now().nanoseconds + int(max(1.0, args.duration_sec) * 1_000_000_000)
        while rclpy.ok() and node.get_clock().now().nanoseconds < deadline_ns:
            rclpy.spin_once(node, timeout_sec=0.1)
    finally:
        node.destroy_node()
        rclpy.shutdown()

    status_path = scenario_dir / "status_monitor.jsonl"
    status_path.write_text(
        "".join(json.dumps(status, sort_keys=True) + "\n" for status in node.statuses),
        encoding="utf-8",
    )
    (scenario_dir / "invalid_status_messages.jsonl").write_text(
        "".join(json.dumps({"data": data}) + "\n" for data in node.invalid_statuses),
        encoding="utf-8",
    )
    test_cmd_path = scenario_dir / "cmd_vel_test_monitor.jsonl"
    test_cmd_path.write_text(
        "".join(json.dumps(record, sort_keys=True) + "\n" for record in node.test_cmd_vels),
        encoding="utf-8",
    )
    real_cmd_path = scenario_dir / "real_cmd_vel_monitor.jsonl"
    real_cmd_path.write_text(
        "".join(json.dumps(record, sort_keys=True) + "\n" for record in node.real_cmd_vels),
        encoding="utf-8",
    )

    result = evaluate_scenario(
        args.scenario,
        node.statuses,
        node.invalid_statuses,
        node.test_cmd_vels,
        node.real_cmd_vels,
    )
    result.update({
        "scenario": args.scenario,
        "duration_sec": args.duration_sec,
        "status_topic": args.status_topic,
        "test_cmd_vel_topic": args.test_cmd_vel_topic,
        "real_cmd_vel_topic": args.real_cmd_vel_topic,
        "status_count": len(node.statuses),
        "invalid_status_count": len(node.invalid_statuses),
        "test_cmd_vel_count": len(node.test_cmd_vels),
        "real_cmd_vel_count": len(node.real_cmd_vels),
        "status_log": str(status_path),
        "test_cmd_vel_log": str(test_cmd_path),
        "real_cmd_vel_log": str(real_cmd_path),
    })
    (scenario_dir / "summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


def evaluate_scenario(
    scenario: str,
    statuses: list[dict[str, Any]],
    invalid_statuses: list[str],
    test_cmd_vels: list[dict[str, Any]],
    real_cmd_vels: list[dict[str, Any]],
) -> dict[str, Any]:
    failures: list[str] = []
    observations: list[str] = []

    if invalid_statuses:
        failures.append(f"{len(invalid_statuses)} invalid status JSON messages")
    if not statuses:
        failures.append("no /room_navigation/status messages received")
    if not test_cmd_vels:
        failures.append("no test cmd_vel messages received; dry-run controller evidence missing")

    if any(not _is_zero_twist(record) for record in test_cmd_vels):
        failures.append("test cmd_vel topic contained a nonzero Twist")
    if any(not _is_zero_twist(record) for record in real_cmd_vels):
        failures.append("real /cmd_vel topic contained a nonzero Twist")

    if scenario == "no_marker":
        if any(_is_target_found(status) for status in statuses):
            failures.append("target_found appeared during no-marker scenario")
        if any(_action(status) == "approach" for status in statuses):
            failures.append("approach appeared during no-marker scenario")
        if not any(_state(status) in {"no_detection", "searching"} and _action(status) == "rotate_search" for status in statuses):
            failures.append("no no_detection/searching rotate_search status observed")
        else:
            observations.append("no visible marker produced rotate_search")
    elif scenario == "non_target_825":
        failures.extend(_non_target_825_failures(statuses))
        if _stable_non_target_825_indices(statuses):
            observations.append("stable 825 stayed non-target with continue_search")
    elif scenario == "target_826":
        if not _target_826_indices(statuses):
            failures.append("target 826 did not reach target_found/stop")
        else:
            observations.append("target 826 reached target_found/stop")
    elif scenario == "sequence_825_then_826":
        failures.extend(_non_target_825_failures(statuses))
        non_target_indices = _stable_non_target_825_indices(statuses)
        target_indices = _target_826_indices(statuses)
        if not non_target_indices:
            failures.append("sequence did not observe stable non-target 825")
        if not target_indices:
            failures.append("sequence did not observe target_found/stop for 826")
        if non_target_indices and target_indices and min(target_indices) <= min(non_target_indices):
            failures.append("826 target_found appeared before stable 825 observation in sequence")
        if non_target_indices and target_indices:
            observations.append("825 stayed non-target before 826 reached target_found")
    else:
        failures.append(f"unsupported scenario {scenario}")

    return {
        "status": "FAIL" if failures else "PASS",
        "failures": failures,
        "observations": observations,
        "nonzero_test_cmd_vel_count": sum(1 for record in test_cmd_vels if not _is_zero_twist(record)),
        "nonzero_real_cmd_vel_count": sum(1 for record in real_cmd_vels if not _is_zero_twist(record)),
        "max_abs_test_linear_x": _max_abs(test_cmd_vels, "linear_x"),
        "max_abs_test_angular_z": _max_abs(test_cmd_vels, "angular_z"),
        "max_abs_real_linear_x": _max_abs(real_cmd_vels, "linear_x"),
        "max_abs_real_angular_z": _max_abs(real_cmd_vels, "angular_z"),
    }


def _non_target_825_failures(statuses: list[dict[str, Any]]) -> list[str]:
    failures: list[str] = []
    tag_825_statuses = [status for status in statuses if _nearest_tag(status) == 825]
    if not tag_825_statuses:
        failures.append("tag 825 was not observed")
        return failures
    if any(_is_target_found(status) for status in tag_825_statuses):
        failures.append("tag 825 produced target_found")
    if any(_action(status) == "approach" for status in tag_825_statuses):
        failures.append("tag 825 produced approach")
    if not _stable_non_target_825_indices(statuses):
        failures.append("tag 825 did not reach stable non-target/continue_search")
    return failures


def _stable_non_target_825_indices(statuses: list[dict[str, Any]]) -> list[int]:
    return [
        index
        for index, status in enumerate(statuses)
        if _nearest_tag(status) == 825
        and bool(status.get("stable")) is True
        and str(status.get("route_role", "")) == "non_target"
        and _action(status) == "continue_search"
        and not bool(status.get("is_target"))
    ]


def _target_826_indices(statuses: list[dict[str, Any]]) -> list[int]:
    return [
        index
        for index, status in enumerate(statuses)
        if _nearest_tag(status) == 826
        and _state(status) == "target_found"
        and str(status.get("route_role", "")) == "target"
        and _action(status) == "stop"
        and bool(status.get("is_target")) is True
    ]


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


def _max_abs(records: list[dict[str, Any]], key: str) -> float:
    if not records:
        return 0.0
    return max(abs(float(record.get(key, 0.0))) for record in records)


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


if __name__ == "__main__":
    raise SystemExit(main())

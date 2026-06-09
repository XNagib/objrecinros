#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
from typing import Any

from action_msgs.msg import GoalStatus
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy

try:
    from irobot_create_msgs.action import Dock, Undock
    from irobot_create_msgs.msg import DockStatus
except ImportError:  # pragma: no cover - depends on Pi/Create 3 runtime.
    Dock = None
    Undock = None
    DockStatus = None

try:
    from rosidl_runtime_py.convert import message_to_ordereddict
except ImportError:  # pragma: no cover
    message_to_ordereddict = None


class Gate11DockUndock(Node):
    def __init__(self, output_dir: Path) -> None:
        super().__init__("gate11_dock_undock_runner")
        if Dock is None or Undock is None or DockStatus is None:
            raise RuntimeError("irobot_create_msgs is required for dock/undock validation")
        self.output_dir = output_dir
        self.dock_status_records: list[dict[str, Any]] = []
        dock_status_qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(DockStatus, "/dock_status", self._dock_status_callback, dock_status_qos)
        self.dock_client = ActionClient(self, Dock, "/dock")
        self.undock_client = ActionClient(self, Undock, "/undock")

    def _dock_status_callback(self, msg: DockStatus) -> None:
        self.dock_status_records.append({"received_monotonic": time.monotonic(), "message": _msg_to_dict(msg)})

    def wait_for_dock_status(self, timeout_sec: float) -> dict[str, Any] | None:
        start_count = len(self.dock_status_records)
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
            if len(self.dock_status_records) > start_count:
                return self.dock_status_records[-1]
        return self.dock_status_records[-1] if self.dock_status_records else None

    def wait_for_dock_state(self, expected_is_docked: bool, timeout_sec: float) -> dict[str, Any] | None:
        deadline = time.monotonic() + timeout_sec
        latest = self.dock_status_records[-1] if self.dock_status_records else None
        while time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.2)
            if self.dock_status_records:
                latest = self.dock_status_records[-1]
                if _is_docked(latest) is expected_is_docked:
                    return latest
        return latest

    def wait_for_action_servers(self, timeout_sec: float) -> bool:
        dock_ready = self.dock_client.wait_for_server(timeout_sec=timeout_sec)
        undock_ready = self.undock_client.wait_for_server(timeout_sec=timeout_sec)
        return bool(dock_ready and undock_ready)

    def send_goal_and_wait(self, name: str, timeout_sec: float) -> dict[str, Any]:
        client = self.undock_client if name == "undock" else self.dock_client
        goal_type = Undock if name == "undock" else Dock
        started = time.monotonic()
        goal_future = client.send_goal_async(goal_type.Goal())
        rclpy.spin_until_future_complete(self, goal_future, timeout_sec=timeout_sec)
        if not goal_future.done():
            return {"name": name, "accepted": False, "status": "TIMEOUT_SENDING_GOAL", "duration_sec": time.monotonic() - started}

        goal_handle = goal_future.result()
        if not goal_handle.accepted:
            return {"name": name, "accepted": False, "status": "REJECTED", "duration_sec": time.monotonic() - started}

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future, timeout_sec=timeout_sec)
        if not result_future.done():
            return {"name": name, "accepted": True, "status": "TIMEOUT_WAITING_RESULT", "duration_sec": time.monotonic() - started}

        result = result_future.result()
        status_code = int(result.status)
        return {
            "name": name,
            "accepted": True,
            "status": status_code,
            "status_label": _goal_status_label(status_code),
            "succeeded": status_code == GoalStatus.STATUS_SUCCEEDED,
            "result": _msg_to_dict(result.result),
            "duration_sec": time.monotonic() - started,
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="experiments/navigation_gate_11/create3_support_live")
    parser.add_argument("--execute", action="store_true", help="Actually send /undock and /dock goals.")
    parser.add_argument("--skip-undock", action="store_true")
    parser.add_argument("--skip-dock", action="store_true")
    parser.add_argument("--no-final-dock", action="store_true")
    parser.add_argument("--action-timeout-sec", type=float, default=90.0)
    parser.add_argument("--status-timeout-sec", type=float, default=20.0)
    parser.add_argument("--post-dock-settle-sec", type=float, default=8.0)
    parser.add_argument("--post-undock-settle-sec", type=float, default=3.0)
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not args.execute:
        summary = {
            "status": "SKIPPED",
            "reason": "Run with --execute only after the robot is near the dock, area is clear, and power cutoff is accessible.",
        }
        (output_dir / "dock_undock_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0

    rclpy.init()
    node = Gate11DockUndock(output_dir)
    try:
        cmd_vel_publishers = node.get_publishers_info_by_topic("/cmd_vel")
        before = node.wait_for_dock_status(args.status_timeout_sec)
        actions_ready = node.wait_for_action_servers(5.0)
        start_is_docked = _is_docked(before)

        results: list[dict[str, Any]] = []
        status_checks: list[dict[str, Any]] = []
        after_undock = None
        after_initial_dock = None
        after_dock = None
        sequence: list[str] = []

        if actions_ready and start_is_docked is None:
            status_checks.append({
                "phase": "before",
                "passed": False,
                "expected_is_docked": "known true/false",
                "observed_is_docked": None,
                "reason": "initial dock state was unknown; no dock/undock action was sent",
            })

        if actions_ready and start_is_docked is not None:
            if start_is_docked is False and not args.skip_dock:
                sequence.append("initial_dock")
                result = node.send_goal_and_wait("dock", args.action_timeout_sec)
                result["phase"] = "initial_dock"
                results.append(result)
                after_initial_dock = node.wait_for_dock_state(True, args.status_timeout_sec)
                status_checks.append(_status_check("after_initial_dock", after_initial_dock, True))

            can_undock = start_is_docked is True or _is_docked(after_initial_dock) is True
            if not args.skip_undock and can_undock:
                _spin_sleep(node, args.post_dock_settle_sec)
                sequence.append("undock")
                result = node.send_goal_and_wait("undock", args.action_timeout_sec)
                result["phase"] = "undock"
                results.append(result)
                _spin_sleep(node, args.post_undock_settle_sec)
                after_undock = node.wait_for_dock_state(False, args.status_timeout_sec)
                status_checks.append(_status_check("after_undock", after_undock, False))
            elif not args.skip_undock:
                status_checks.append({
                    "phase": "after_undock",
                    "passed": False,
                    "expected_is_docked": False,
                    "observed_is_docked": _is_docked(after_initial_dock),
                    "reason": "undock not attempted because robot was not verified docked first",
                })

            final_dock_needed = not args.no_final_dock and not args.skip_dock and _is_docked(after_undock) is False
            if final_dock_needed:
                sequence.append("final_dock")
                result = node.send_goal_and_wait("dock", args.action_timeout_sec)
                result["phase"] = "final_dock"
                results.append(result)
                after_dock = node.wait_for_dock_state(True, args.status_timeout_sec)
                status_checks.append(_status_check("after_dock", after_dock, True))

        summary = {
            "status": "PASS",
            "actions_ready": actions_ready,
            "cmd_vel_publishers_before": len(cmd_vel_publishers),
            "start_is_docked": start_is_docked,
            "sequence": sequence,
            "dock_status_before": before,
            "dock_status_after_initial_dock": after_initial_dock,
            "dock_status_after_undock": after_undock,
            "dock_status_after_dock": after_dock,
            "status_checks": status_checks,
            "action_results": results,
        }
        if len(cmd_vel_publishers) != 0:
            summary["status"] = "FAIL"
        if not actions_ready or any(not result.get("accepted") or not result.get("succeeded") for result in results):
            summary["status"] = "FAIL"
        if any(not check.get("passed") for check in status_checks):
            summary["status"] = "FAIL"
        if not any(result.get("phase") == "undock" for result in results):
            summary["status"] = "FAIL"
        if not any(result.get("phase") in {"initial_dock", "final_dock"} for result in results):
            summary["status"] = "FAIL"
        if not results:
            summary["status"] = "FAIL"

        _write_jsonl(output_dir / "dock_status_before.jsonl", [before] if before else [])
        _write_jsonl(output_dir / "dock_status_after_initial_dock.jsonl", [after_initial_dock] if after_initial_dock else [])
        _write_jsonl(output_dir / "dock_status_after_undock.jsonl", [after_undock] if after_undock else [])
        _write_jsonl(output_dir / "dock_status_after_dock.jsonl", [after_dock] if after_dock else [])
        _write_jsonl(output_dir / "dock_undock_action_results.jsonl", results)
        _write_jsonl(output_dir / "dock_undock_status_checks.jsonl", status_checks)
        (output_dir / "dock_undock_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if summary["status"] == "PASS" else 1
    finally:
        node.destroy_node()
        rclpy.shutdown()


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(record, sort_keys=True) + "\n" for record in records), encoding="utf-8")


def _msg_to_dict(msg: Any) -> dict[str, Any]:
    if message_to_ordereddict is not None:
        return dict(message_to_ordereddict(msg))
    return {"repr": repr(msg)}


def _is_docked(record: dict[str, Any] | None) -> bool | None:
    if not record:
        return None
    message = record.get("message", {})
    if isinstance(message, dict) and "is_docked" in message:
        return bool(message["is_docked"])
    return None


def _status_check(phase: str, record: dict[str, Any] | None, expected_is_docked: bool) -> dict[str, Any]:
    observed = _is_docked(record)
    return {
        "phase": phase,
        "expected_is_docked": expected_is_docked,
        "observed_is_docked": observed,
        "passed": observed is expected_is_docked,
        "dock_status": record,
    }


def _goal_status_label(status_code: int) -> str:
    labels = {
        GoalStatus.STATUS_UNKNOWN: "STATUS_UNKNOWN",
        GoalStatus.STATUS_ACCEPTED: "STATUS_ACCEPTED",
        GoalStatus.STATUS_EXECUTING: "STATUS_EXECUTING",
        GoalStatus.STATUS_CANCELING: "STATUS_CANCELING",
        GoalStatus.STATUS_SUCCEEDED: "STATUS_SUCCEEDED",
        GoalStatus.STATUS_CANCELED: "STATUS_CANCELED",
        GoalStatus.STATUS_ABORTED: "STATUS_ABORTED",
    }
    return labels.get(status_code, f"UNKNOWN_{status_code}")


def _spin_sleep(node: Node, duration_sec: float) -> None:
    deadline = time.monotonic() + max(0.0, duration_sec)
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=min(0.2, max(0.0, deadline - time.monotonic())))


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from std_msgs.msg import String

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = REPO_ROOT / "src" / "create3_support"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from create3_support.feedback_node import Create3FeedbackNode, _create_msgs_available  # noqa: E402


SCENARIOS: list[dict[str, Any]] = [
    {
        "name": "searching",
        "status": {"state": "searching", "proposed_action": "rotate_search", "route_role": "none", "dry_run": True},
        "expected_event": "searching",
    },
    {
        "name": "non_target",
        "status": {
            "state": "tag_visible",
            "proposed_action": "continue_search",
            "route_role": "non_target",
            "is_target": False,
            "dry_run": True,
        },
        "expected_event": "non_target",
    },
    {
        "name": "target_candidate",
        "status": {
            "state": "tag_visible",
            "proposed_action": "stop",
            "route_role": "target_candidate",
            "is_target": True,
            "dry_run": True,
        },
        "expected_event": "target_candidate",
    },
    {
        "name": "target_found",
        "status": {"state": "target_found", "proposed_action": "stop", "route_role": "target", "dry_run": True},
        "expected_event": "target_found",
    },
    {
        "name": "stale",
        "status": {"state": "stale", "proposed_action": "stop", "route_role": "none", "dry_run": True},
        "expected_event": "stale_or_stop",
    },
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="experiments/navigation_gate_11/create3_support_live")
    parser.add_argument("--status-topic", default="/room_navigation/status")
    parser.add_argument("--cmd-audio-topic", default="/cmd_audio")
    parser.add_argument("--cmd-lightring-topic", default="/cmd_lightring")
    parser.add_argument("--enable-audio", action="store_true")
    parser.add_argument("--enable-lightring", action="store_true")
    parser.add_argument("--event-cooldown-sec", type=float, default=0.0)
    parser.add_argument("--auto-release-lightring-sec", type=float, default=0.8)
    parser.add_argument("--scenario-gap-sec", type=float, default=1.5)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rclpy.init()
    feedback = Create3FeedbackNode(
        parameter_overrides=[
            Parameter("status_topic", Parameter.Type.STRING, args.status_topic),
            Parameter("cmd_audio_topic", Parameter.Type.STRING, args.cmd_audio_topic),
            Parameter("cmd_lightring_topic", Parameter.Type.STRING, args.cmd_lightring_topic),
            Parameter("enable_audio", Parameter.Type.BOOL, args.enable_audio),
            Parameter("enable_lightring", Parameter.Type.BOOL, args.enable_lightring),
            Parameter("event_cooldown_sec", Parameter.Type.DOUBLE, args.event_cooldown_sec),
            Parameter("auto_release_lightring_sec", Parameter.Type.DOUBLE, args.auto_release_lightring_sec),
            Parameter("release_lightring_on_shutdown", Parameter.Type.BOOL, True),
            Parameter("dry_run", Parameter.Type.BOOL, args.dry_run),
            Parameter("log_every_n_events", Parameter.Type.INTEGER, 1),
        ]
    )
    pub_node = rclpy.create_node("gate11_feedback_live_publisher")
    pub = pub_node.create_publisher(String, args.status_topic, 10)

    executor = SingleThreadedExecutor()
    executor.add_node(feedback)
    executor.add_node(pub_node)

    scenario_results: list[dict[str, Any]] = []
    try:
        for scenario in SCENARIOS:
            start_count = len(feedback.event_history)
            msg = String()
            msg.data = json.dumps(scenario["status"], sort_keys=True)
            pub.publish(msg)

            deadline = time.monotonic() + max(0.5, args.scenario_gap_sec)
            while time.monotonic() < deadline:
                executor.spin_once(timeout_sec=0.05)
                if len(feedback.event_history) > start_count and time.monotonic() > deadline - 0.25:
                    break

            event = feedback.event_history[-1]["event"] if len(feedback.event_history) > start_count else None
            scenario_results.append(
                {
                    "name": scenario["name"],
                    "expected_event": scenario["expected_event"],
                    "observed_event": event,
                    "passed": event == scenario["expected_event"],
                }
            )

        feedback.release_lightring("gate11_feedback_script_end")
        for _ in range(5):
            executor.spin_once(timeout_sec=0.05)

        audio_publishers = pub_node.get_publishers_info_by_topic(args.cmd_audio_topic)
        lightring_publishers = pub_node.get_publishers_info_by_topic(args.cmd_lightring_topic)
        cmd_vel_publishers = pub_node.get_publishers_info_by_topic("/cmd_vel")

        summary = {
            "status": "PASS",
            "dry_run": feedback.dry_run,
            "create_msgs_available": _create_msgs_available(),
            "enable_audio": feedback.enable_audio,
            "enable_lightring": feedback.enable_lightring,
            "scenarios": scenario_results,
            "event_count": feedback.event_count,
            "audio_publish_count": feedback.audio_publish_count,
            "lightring_publish_count": feedback.lightring_publish_count,
            "lightring_release_count": feedback.lightring_release_count,
            "audio_topic_publishers": len(audio_publishers),
            "lightring_topic_publishers": len(lightring_publishers),
            "cmd_vel_publishers": len(cmd_vel_publishers),
        }
        if not all(item["passed"] for item in scenario_results):
            summary["status"] = "FAIL"
        if not args.dry_run and (args.enable_audio or args.enable_lightring) and not _create_msgs_available():
            summary["status"] = "FAIL"
        if cmd_vel_publishers:
            summary["status"] = "FAIL"

        (output_dir / "feedback_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (output_dir / "feedback_events.jsonl").write_text(
            "".join(json.dumps(event, sort_keys=True) + "\n" for event in feedback.event_history),
            encoding="utf-8",
        )
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if summary["status"] == "PASS" else 1
    finally:
        executor.remove_node(pub_node)
        executor.remove_node(feedback)
        pub_node.destroy_node()
        feedback.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from std_msgs.msg import String

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = REPO_ROOT / "src" / "create3_support"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from create3_support.feedback_node import Create3FeedbackNode  # noqa: E402


SCENARIOS = [
    {
        "name": "no_detection",
        "status": {"state": "no_detection", "proposed_action": "rotate_search", "route_role": "none", "dry_run": True},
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
        "name": "approach_status_searching",
        "status": {
            "state": "searching",
            "route_role": "none",
            "decision": "search",
            "reason": "search_rotation_no_target",
            "dry_run": True,
        },
        "expected_event": "searching",
    },
    {
        "name": "approach_status_detected_centering",
        "status": {
            "state": "tag_visible",
            "route_role": "target_candidate",
            "decision": "center",
            "reason": "off_center_angular_only",
            "dry_run": True,
        },
        "expected_event": "detected",
    },
    {
        "name": "approach_status_navigating_closer",
        "status": {
            "state": "tag_visible",
            "route_role": "target_candidate",
            "decision": "approach",
            "reason": "centered_far_slow_forward",
            "dry_run": True,
        },
        "expected_event": "navigating_closer",
    },
    {
        "name": "target_found",
        "status": {"state": "target_found", "proposed_action": "stop", "route_role": "target", "dry_run": True},
        "expected_event": "target_found",
    },
    {
        "name": "approach_close_enough",
        "status": {
            "state": "tag_visible",
            "route_role": "target_candidate",
            "decision": "stop",
            "reason": "close_enough",
            "close_enough": True,
            "dry_run": True,
        },
        "expected_event": "arrived",
    },
    {
        "name": "stale",
        "status": {"state": "stale", "proposed_action": "stop", "route_role": "none", "dry_run": True},
        "expected_event": "stale_or_stop",
    },
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="experiments/navigation_gate_9/feedback_smoke")
    parser.add_argument("--status-topic", default="/gate9/status")
    parser.add_argument("--cmd-audio-topic", default="/gate9/cmd_audio")
    parser.add_argument("--cmd-lightring-topic", default="/gate9/cmd_lightring")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rclpy.init()
    feedback = Create3FeedbackNode(
        parameter_overrides=[
            Parameter("status_topic", Parameter.Type.STRING, args.status_topic),
            Parameter("cmd_audio_topic", Parameter.Type.STRING, args.cmd_audio_topic),
            Parameter("cmd_lightring_topic", Parameter.Type.STRING, args.cmd_lightring_topic),
            Parameter("enable_audio", Parameter.Type.BOOL, True),
            Parameter("enable_lightring", Parameter.Type.BOOL, True),
            Parameter("event_cooldown_sec", Parameter.Type.DOUBLE, 0.0),
            Parameter("dry_run", Parameter.Type.BOOL, True),
            Parameter("log_every_n_events", Parameter.Type.INTEGER, 1),
        ]
    )
    pub_node = rclpy.create_node("gate9_feedback_smoke_publisher")
    pub = pub_node.create_publisher(String, args.status_topic, 10)

    executor = SingleThreadedExecutor()
    executor.add_node(feedback)
    executor.add_node(pub_node)

    observed = []
    try:
        for scenario in SCENARIOS:
            msg = String()
            msg.data = json.dumps(scenario["status"], sort_keys=True)
            pub.publish(msg)
            deadline = time.monotonic() + 1.0
            start_count = len(feedback.event_history)
            while time.monotonic() < deadline and len(feedback.event_history) == start_count:
                executor.spin_once(timeout_sec=0.05)
            event = feedback.event_history[-1]["event"] if feedback.event_history else None
            observed.append({
                "name": scenario["name"],
                "expected_event": scenario["expected_event"],
                "observed_event": event,
                "passed": event == scenario["expected_event"],
            })

        for _ in range(5):
            executor.spin_once(timeout_sec=0.05)

        audio_publishers = pub_node.get_publishers_info_by_topic(args.cmd_audio_topic)
        lightring_publishers = pub_node.get_publishers_info_by_topic(args.cmd_lightring_topic)
        cmd_vel_publishers = pub_node.get_publishers_info_by_topic("/cmd_vel")

        summary = {
            "status": "PASS",
            "dry_run": feedback.dry_run,
            "scenarios": observed,
            "dry_run_event_count": feedback.dry_run_event_count,
            "audio_publish_count": feedback.audio_publish_count,
            "lightring_publish_count": feedback.lightring_publish_count,
            "audio_topic_publishers": len(audio_publishers),
            "lightring_topic_publishers": len(lightring_publishers),
            "cmd_vel_publishers": len(cmd_vel_publishers),
        }
        if not all(item["passed"] for item in observed):
            summary["status"] = "FAIL"
        if feedback.audio_publish_count != 0 or feedback.lightring_publish_count != 0:
            summary["status"] = "FAIL"
        if audio_publishers or lightring_publishers or cmd_vel_publishers:
            summary["status"] = "FAIL"

        (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (output_dir / "events.jsonl").write_text(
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

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
import json
from typing import Any

from builtin_interfaces.msg import Duration
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from std_msgs.msg import String

try:
    from irobot_create_msgs.msg import AudioNote, AudioNoteVector, LedColor, LightringLeds
except ImportError:  # pragma: no cover - exercised on systems without Create 3 msgs installed.
    AudioNote = None
    AudioNoteVector = None
    LedColor = None
    LightringLeds = None


@dataclass(frozen=True)
class FeedbackCue:
    event: str
    label: str
    color_rgb: tuple[int, int, int] | None
    notes_hz: tuple[int, ...]
    note_duration_ms: int


CUES: dict[str, FeedbackCue] = {
    "searching": FeedbackCue("searching", "neutral search light", (24, 32, 64), (), 0),
    "non_target": FeedbackCue("non_target", "amber non-target cue", (255, 128, 0), (440,), 120),
    "detected": FeedbackCue("detected", "cyan detected/centering cue", (0, 255, 255), (659,), 100),
    "navigating_closer": FeedbackCue("navigating_closer", "blue-green approach cue", (0, 128, 255), (659, 784), 90),
    "arrived": FeedbackCue("arrived", "green arrived cue", (0, 255, 0), (784, 1047), 120),
    "target_candidate": FeedbackCue("target_candidate", "cyan target candidate cue", (0, 255, 255), (659,), 100),
    "target_found": FeedbackCue("target_found", "green success cue", (0, 255, 0), (784, 1047), 120),
    "stale_or_stop": FeedbackCue("stale_or_stop", "red/neutral warning cue", (96, 0, 0), (220,), 160),
    "waypoint": FeedbackCue("waypoint", "blue waypoint cue", (0, 96, 255), (523,), 120),
}


class Create3FeedbackNode(Node):
    def __init__(self, parameter_overrides=None) -> None:
        super().__init__("create3_feedback_node", parameter_overrides=parameter_overrides)

        self.declare_parameter("status_topic", "/room_navigation/status")
        self.declare_parameter("cmd_audio_topic", "/cmd_audio")
        self.declare_parameter("cmd_lightring_topic", "/cmd_lightring")
        self.declare_parameter("enable_audio", False, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("enable_lightring", False, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("event_cooldown_sec", 2.0, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("dry_run", True, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("log_every_n_events", 1, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("release_lightring_on_shutdown", True, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("auto_release_lightring_sec", 1.0, ParameterDescriptor(dynamic_typing=True))

        self.status_topic = str(self.get_parameter("status_topic").value)
        self.cmd_audio_topic = str(self.get_parameter("cmd_audio_topic").value)
        self.cmd_lightring_topic = str(self.get_parameter("cmd_lightring_topic").value)
        self.enable_audio = _param_bool(self.get_parameter("enable_audio").value)
        self.enable_lightring = _param_bool(self.get_parameter("enable_lightring").value)
        self.event_cooldown_sec = max(0.0, _param_float(self.get_parameter("event_cooldown_sec").value))
        self.dry_run = _param_bool(self.get_parameter("dry_run").value)
        self.log_every_n_events = _param_int(self.get_parameter("log_every_n_events").value)
        self.release_lightring_on_shutdown = _param_bool(self.get_parameter("release_lightring_on_shutdown").value)
        self.auto_release_lightring_sec = max(0.0, _param_float(self.get_parameter("auto_release_lightring_sec").value))

        self.last_event: str | None = None
        self.last_event_ns: int | None = None
        self.last_lightring_override_ns: int | None = None
        self.event_count = 0
        self.dry_run_event_count = 0
        self.audio_publish_count = 0
        self.lightring_publish_count = 0
        self.lightring_release_count = 0
        self.event_history: list[dict[str, Any]] = []

        self.audio_pub = None
        self.lightring_pub = None
        if self.dry_run:
            self.get_logger().info("Create 3 feedback dry_run=true; no audio or lightring publishers will be created.")
        else:
            self._create_optional_publishers()

        self.status_sub = self.create_subscription(String, self.status_topic, self.status_callback, 10)
        self.release_timer = self.create_timer(0.25, self._release_timer_callback)

        self.get_logger().info(
            "Create 3 feedback node started: "
            f"status_topic={self.status_topic}, cmd_audio_topic={self.cmd_audio_topic}, "
            f"cmd_lightring_topic={self.cmd_lightring_topic}, enable_audio={self.enable_audio}, "
            f"enable_lightring={self.enable_lightring}, event_cooldown_sec={self.event_cooldown_sec}, "
            f"dry_run={self.dry_run}, release_lightring_on_shutdown={self.release_lightring_on_shutdown}, "
            f"auto_release_lightring_sec={self.auto_release_lightring_sec}, "
            f"irobot_create_msgs_available={_create_msgs_available()}"
        )

    def status_callback(self, msg: String) -> None:
        status = self._parse_status(msg.data)
        cue = CUES[self._event_from_status(status)]
        now_ns = self.get_clock().now().nanoseconds
        if self._cooldown_active(cue.event, now_ns):
            return

        self.last_event = cue.event
        self.last_event_ns = now_ns
        self.event_count += 1

        entry = {
            "event": cue.event,
            "label": cue.label,
            "state": status.get("state"),
            "proposed_action": status.get("proposed_action"),
            "route_role": status.get("route_role"),
            "dry_run": self.dry_run,
            "audio_enabled": self.enable_audio,
            "lightring_enabled": self.enable_lightring,
        }
        self.event_history.append(entry)

        if self.dry_run:
            self.dry_run_event_count += 1
            self._log_event(cue, status, "dry_run_intended_only")
            return

        published = []
        if self.enable_lightring and self.lightring_pub is not None and cue.color_rgb is not None:
            self.lightring_pub.publish(_lightring_msg(cue.color_rgb))
            self.lightring_publish_count += 1
            self.last_lightring_override_ns = now_ns
            published.append("lightring")
        if self.enable_audio and self.audio_pub is not None and cue.notes_hz:
            self.audio_pub.publish(_audio_msg(cue.notes_hz, cue.note_duration_ms))
            self.audio_publish_count += 1
            published.append("audio")
        self._log_event(cue, status, "published=" + ",".join(published) if published else "no_enabled_output")

    def _create_optional_publishers(self) -> None:
        if not _create_msgs_available():
            self.get_logger().error(
                "irobot_create_msgs is not installed. Real Create 3 feedback publishing is disabled; "
                "install ros-jazzy-irobot-create-msgs or run with dry_run=true."
            )
            return

        if self.enable_lightring:
            lightring_qos = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT)
            self.lightring_pub = self.create_publisher(LightringLeds, self.cmd_lightring_topic, lightring_qos)
        if self.enable_audio:
            audio_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE)
            self.audio_pub = self.create_publisher(AudioNoteVector, self.cmd_audio_topic, audio_qos)

    def _parse_status(self, raw: str) -> dict[str, Any]:
        try:
            decoded = json.loads(raw)
        except json.JSONDecodeError as exc:
            self.get_logger().warning(f"Invalid room_navigation/status JSON; using stale cue: {exc}")
            return {"state": "stale", "proposed_action": "stop", "route_role": "none"}
        if not isinstance(decoded, dict):
            self.get_logger().warning("room_navigation/status JSON was not an object; using stale cue")
            return {"state": "stale", "proposed_action": "stop", "route_role": "none"}
        return decoded

    def _event_from_status(self, status: dict[str, Any]) -> str:
        state = str(status.get("state", "unknown"))
        action = str(status.get("proposed_action", "stop"))
        route_role = str(status.get("route_role", "none"))
        decision = str(status.get("decision", ""))
        reason = str(status.get("reason", ""))

        if status.get("close_enough") is True or (decision == "stop" and reason == "close_enough"):
            return "arrived"
        if decision == "search" or reason == "search_rotation_no_target":
            return "searching"
        if decision == "approach":
            return "navigating_closer"
        if decision in {"center", "centered_hold"}:
            return "detected"
        if state == "target_found" or route_role == "target":
            return "target_found"
        if route_role == "target_candidate" or state == "target_candidate":
            return "target_candidate"
        if route_role == "waypoint":
            return "waypoint"
        if route_role == "non_target" or (state == "tag_visible" and status.get("is_target") is False):
            return "non_target"
        if state in {"no_detection", "searching"} or action in {"rotate_search", "continue_search"}:
            return "searching"
        if state == "stale" or action == "stop":
            return "stale_or_stop"
        return "stale_or_stop"

    def _cooldown_active(self, event: str, now_ns: int) -> bool:
        if self.last_event_ns is None:
            return False
        elapsed_sec = (now_ns - self.last_event_ns) / 1_000_000_000.0
        return event == self.last_event and elapsed_sec < self.event_cooldown_sec

    def _log_event(self, cue: FeedbackCue, status: dict[str, Any], outcome: str) -> None:
        if self.log_every_n_events <= 0 or self.event_count % self.log_every_n_events != 0:
            return
        self.get_logger().info(
            "Create 3 feedback: "
            f"event={cue.event}, label={cue.label}, outcome={outcome}, "
            f"state={status.get('state')}, action={status.get('proposed_action')}, "
            f"route_role={status.get('route_role')}, dry_run={self.dry_run}, "
            f"enable_audio={self.enable_audio}, enable_lightring={self.enable_lightring}"
        )

    def _release_timer_callback(self) -> None:
        if self.last_lightring_override_ns is None or self.auto_release_lightring_sec <= 0.0:
            return
        elapsed_sec = (self.get_clock().now().nanoseconds - self.last_lightring_override_ns) / 1_000_000_000.0
        if elapsed_sec >= self.auto_release_lightring_sec:
            self.release_lightring("auto_release")

    def release_lightring(self, reason: str = "manual") -> bool:
        if self.dry_run or not self.enable_lightring or self.lightring_pub is None:
            return False
        self.lightring_pub.publish(_lightring_release_msg())
        self.lightring_release_count += 1
        self.last_lightring_override_ns = None
        self.get_logger().info(f"Create 3 feedback: lightring released, reason={reason}")
        return True


def _create_msgs_available() -> bool:
    return AudioNote is not None and AudioNoteVector is not None and LedColor is not None and LightringLeds is not None


def _lightring_msg(color_rgb: tuple[int, int, int]):
    red, green, blue = [int(max(0, min(255, value))) for value in color_rgb]
    msg = LightringLeds()
    msg.override_system = True
    msg.leds = [LedColor(red=red, green=green, blue=blue) for _ in range(6)]
    return msg


def _lightring_release_msg():
    msg = LightringLeds()
    msg.override_system = False
    msg.leds = [LedColor(red=0, green=0, blue=0) for _ in range(6)]
    return msg


def _audio_msg(notes_hz: tuple[int, ...], duration_ms: int):
    msg = AudioNoteVector()
    msg.append = False
    duration = Duration(sec=int(duration_ms // 1000), nanosec=int((duration_ms % 1000) * 1_000_000))
    msg.notes = [AudioNote(frequency=int(freq), max_runtime=duration) for freq in notes_hz]
    return msg


def _param_int(value: Any) -> int:
    return int(float(value))


def _param_float(value: Any) -> float:
    return float(value)


def _param_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = Create3FeedbackNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node.release_lightring_on_shutdown:
            with suppress(KeyboardInterrupt, Exception):
                node.release_lightring("shutdown")
                rclpy.spin_once(node, timeout_sec=0.1)
        with suppress(KeyboardInterrupt, Exception):
            node.destroy_node()
        with suppress(KeyboardInterrupt, Exception):
            if rclpy.ok():
                rclpy.shutdown()

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
import json
import math
from typing import Any

from geometry_msgs.msg import Twist
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


STOP_STATES = {"stale", "target_found"}
SEARCH_STATES = {"no_detection", "searching"}
TARGET_ROLES = {"target_candidate", "target"}
UNDECODED_ROLES = {"undecoded_candidate"}


@dataclass(frozen=True)
class ApproachDecision:
    linear_x: float
    angular_z: float
    decision: str
    reason: str
    centered: bool
    close_enough: bool
    eligible: bool
    status_age_sec: float | None


class TagApproachControllerNode(Node):
    def __init__(self, parameter_overrides=None) -> None:
        super().__init__("tag_approach_controller", parameter_overrides=parameter_overrides)

        self.declare_parameter("status_topic", "/room_navigation/status")
        self.declare_parameter("cmd_vel_topic", "/gate13a/cmd_vel_proposed_test")
        self.declare_parameter("command_status_topic", "/gate13a/tag_approach_status")
        self.declare_parameter("center_deadband_px", 35.0, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("angular_gain", 0.001, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("max_angular_speed", 0.15, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("max_linear_speed", 0.05, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("enable_search_rotation", False, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("search_angular_speed", 0.03, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("stop_area_ratio", 0.0065, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("stop_distance_m", 0.35, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("allow_undecoded_approach", False, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("require_status_dry_run_false", False, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("status_timeout_sec", 1.5, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("publish_period_sec", 0.1, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("log_every_n_commands", 10, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("allow_real_cmd_vel_topic", False, ParameterDescriptor(dynamic_typing=True))

        self.status_topic = str(self.get_parameter("status_topic").value)
        self.cmd_vel_topic = str(self.get_parameter("cmd_vel_topic").value)
        self.command_status_topic = str(self.get_parameter("command_status_topic").value)
        self.center_deadband_px = max(0.0, _param_float(self.get_parameter("center_deadband_px").value))
        self.angular_gain = max(0.0, _param_float(self.get_parameter("angular_gain").value))
        self.max_angular_speed = max(0.0, _param_float(self.get_parameter("max_angular_speed").value))
        self.max_linear_speed = max(0.0, _param_float(self.get_parameter("max_linear_speed").value))
        self.enable_search_rotation = _param_bool(self.get_parameter("enable_search_rotation").value)
        self.search_angular_speed = _param_float(self.get_parameter("search_angular_speed").value)
        self.stop_area_ratio = max(0.0, _param_float(self.get_parameter("stop_area_ratio").value))
        self.stop_distance_m = max(0.0, _param_float(self.get_parameter("stop_distance_m").value))
        self.allow_undecoded_approach = _param_bool(self.get_parameter("allow_undecoded_approach").value)
        self.require_status_dry_run_false = _param_bool(self.get_parameter("require_status_dry_run_false").value)
        self.status_timeout_sec = max(0.0, _param_float(self.get_parameter("status_timeout_sec").value))
        self.publish_period_sec = max(0.05, _param_float(self.get_parameter("publish_period_sec").value))
        self.log_every_n_commands = _param_int(self.get_parameter("log_every_n_commands").value)
        self.allow_real_cmd_vel_topic = _param_bool(self.get_parameter("allow_real_cmd_vel_topic").value)

        if self.cmd_vel_topic == "/cmd_vel" and not self.allow_real_cmd_vel_topic:
            raise RuntimeError(
                "tag_approach_controller refuses to publish to /cmd_vel unless "
                "allow_real_cmd_vel_topic:=true is explicitly set"
            )

        self.last_status: dict[str, Any] | None = None
        self.last_status_ros_ns: int | None = None
        self.command_count = 0

        self.cmd_pub = self.create_publisher(Twist, self.cmd_vel_topic, 10)
        self.command_status_pub = self.create_publisher(String, self.command_status_topic, 10)
        self.status_sub = self.create_subscription(String, self.status_topic, self.status_callback, 10)
        self.timer = self.create_timer(self.publish_period_sec, self.timer_callback)

        self.get_logger().info(
            "Tag approach controller started: "
            f"status_topic={self.status_topic}, cmd_vel_topic={self.cmd_vel_topic}, "
            f"command_status_topic={self.command_status_topic}, center_deadband_px={self.center_deadband_px}, "
            f"angular_gain={self.angular_gain}, max_angular_speed={self.max_angular_speed}, "
            f"max_linear_speed={self.max_linear_speed}, enable_search_rotation={self.enable_search_rotation}, "
            f"search_angular_speed={self.search_angular_speed}, stop_area_ratio={self.stop_area_ratio}, "
            f"stop_distance_m={self.stop_distance_m}, "
            f"allow_undecoded_approach={self.allow_undecoded_approach}, "
            f"require_status_dry_run_false={self.require_status_dry_run_false}, "
            f"status_timeout_sec={self.status_timeout_sec}"
        )

    def status_callback(self, msg: String) -> None:
        try:
            parsed = json.loads(msg.data)
        except json.JSONDecodeError as exc:
            self.get_logger().error(f"Invalid room navigation status JSON: {exc}")
            self.last_status = {"state": "invalid", "route_role": "none"}
        else:
            self.last_status = parsed if isinstance(parsed, dict) else {"state": "invalid", "route_role": "none"}
        self.last_status_ros_ns = self.get_clock().now().nanoseconds

    def timer_callback(self) -> None:
        decision = self.compute_command(self.last_status, self._status_age_sec())
        twist = Twist()
        twist.linear.x = float(decision.linear_x)
        twist.angular.z = float(decision.angular_z)
        self.cmd_pub.publish(twist)

        status_msg = String()
        status_msg.data = json.dumps(self._decision_status(decision, twist), sort_keys=True)
        self.command_status_pub.publish(status_msg)

        self.command_count += 1
        if self.log_every_n_commands > 0 and self.command_count % self.log_every_n_commands == 0:
            self.get_logger().info(
                "Tag approach command: "
                f"decision={decision.decision}, reason={decision.reason}, centered={decision.centered}, "
                f"close_enough={decision.close_enough}, eligible={decision.eligible}, "
                f"linear_x={twist.linear.x:.3f}, angular_z={twist.angular.z:.3f}"
            )

    def compute_command(self, status: dict[str, Any] | None, status_age_sec: float | None) -> ApproachDecision:
        if status is None:
            return _decision(0.0, 0.0, "stop", "no_status", False, False, False, status_age_sec)
        if status_age_sec is None or status_age_sec > self.status_timeout_sec:
            return _decision(0.0, 0.0, "stop", "status_timeout", False, False, False, status_age_sec)
        if self.require_status_dry_run_false and status.get("dry_run") is not False:
            return _decision(0.0, 0.0, "stop", "status_dry_run_not_false", False, self._is_close(status), False, status_age_sec)

        state = str(status.get("state", "unknown"))
        route_role = str(status.get("route_role", "none"))
        if state in STOP_STATES:
            return _decision(0.0, 0.0, "stop", f"stop_state:{state}", False, self._is_close(status), False, status_age_sec)
        if state in SEARCH_STATES:
            if self.enable_search_rotation:
                angular_z = _clamp(self.search_angular_speed, -self.max_angular_speed, self.max_angular_speed)
                return _decision(0.0, angular_z, "search", "search_rotation_no_target", False, False, True, status_age_sec)
            return _decision(0.0, 0.0, "stop", f"stop_state:{state}", False, self._is_close(status), False, status_age_sec)
        if route_role in {"non_target", "non_target_candidate", "waypoint", "none"}:
            return _decision(0.0, 0.0, "stop", f"not_approach_role:{route_role}", False, self._is_close(status), False, status_age_sec)

        target_candidate = route_role in TARGET_ROLES
        undecoded_candidate = route_role in UNDECODED_ROLES or state == "undecoded_marker_visible"
        if not target_candidate and not undecoded_candidate:
            return _decision(0.0, 0.0, "stop", f"unsupported_role:{route_role}", False, self._is_close(status), False, status_age_sec)

        center_error_px = _finite_float(status.get("center_error_px"))
        if center_error_px is None:
            return _decision(0.0, 0.0, "stop", "missing_center_error_px", False, self._is_close(status), False, status_age_sec)

        centered = abs(center_error_px) <= self.center_deadband_px
        close_enough = self._is_close(status)
        angular_z = self._steering_angular_z(center_error_px)
        if close_enough:
            return _decision(0.0, 0.0, "stop", "close_enough", centered, True, True, status_age_sec)
        if not centered:
            return _decision(0.0, angular_z, "center", "off_center_angular_only", False, False, True, status_age_sec)
        if undecoded_candidate and not self.allow_undecoded_approach:
            return _decision(0.0, 0.0, "centered_hold", "undecoded_approach_disabled", True, False, True, status_age_sec)
        return _decision(self.max_linear_speed, 0.0, "approach", "centered_far_slow_forward", True, False, True, status_age_sec)

    def _steering_angular_z(self, center_error_px: float) -> float:
        if abs(center_error_px) <= self.center_deadband_px:
            return 0.0
        # Image x increases to the right. Positive angular.z rotates left, so invert the image error.
        return _clamp(-self.angular_gain * center_error_px, -self.max_angular_speed, self.max_angular_speed)

    def _is_close(self, status: dict[str, Any]) -> bool:
        pose_distance_m = _finite_float(status.get("pose_distance_m"))
        if pose_distance_m is not None and self.stop_distance_m > 0.0:
            return pose_distance_m <= self.stop_distance_m
        area_ratio = _finite_float(status.get("area_ratio"))
        if area_ratio is not None and self.stop_area_ratio > 0.0:
            return area_ratio >= self.stop_area_ratio
        return False

    def _status_age_sec(self) -> float | None:
        if self.last_status_ros_ns is None:
            return None
        now_ns = self.get_clock().now().nanoseconds
        return (now_ns - self.last_status_ros_ns) / 1_000_000_000.0

    def _decision_status(self, decision: ApproachDecision, twist: Twist) -> dict[str, Any]:
        source_status = self.last_status if isinstance(self.last_status, dict) else {}
        return {
            "decision": decision.decision,
            "reason": decision.reason,
            "centered": decision.centered,
            "close_enough": decision.close_enough,
            "eligible": decision.eligible,
            "status_age_sec": _round_or_none(decision.status_age_sec),
            "state": source_status.get("state"),
            "route_role": source_status.get("route_role"),
            "target_tag_id": source_status.get("target_tag_id"),
            "nearest_tag_id": source_status.get("nearest_tag_id"),
            "center_error_px": source_status.get("center_error_px"),
            "area_ratio": source_status.get("area_ratio"),
            "pose_distance_m": source_status.get("pose_distance_m"),
            "allow_undecoded_approach": self.allow_undecoded_approach,
            "enable_search_rotation": self.enable_search_rotation,
            "search_angular_speed": self.search_angular_speed,
            "require_status_dry_run_false": self.require_status_dry_run_false,
            "status_dry_run": source_status.get("dry_run"),
            "cmd_vel_topic": self.cmd_vel_topic,
            "linear_x": float(twist.linear.x),
            "angular_z": float(twist.angular.z),
        }


def _decision(
    linear_x: float,
    angular_z: float,
    decision: str,
    reason: str,
    centered: bool,
    close_enough: bool,
    eligible: bool,
    status_age_sec: float | None,
) -> ApproachDecision:
    return ApproachDecision(
        linear_x=float(linear_x),
        angular_z=float(angular_z),
        decision=decision,
        reason=reason,
        centered=bool(centered),
        close_enough=bool(close_enough),
        eligible=bool(eligible),
        status_age_sec=status_age_sec,
    )


def _clamp(value: float, lower: float, upper: float) -> float:
    if not math.isfinite(value):
        return 0.0
    return min(max(float(value), lower), upper)


def _finite_float(value: Any) -> float | None:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def _round_or_none(value: float | None) -> float | None:
    if value is None or not math.isfinite(float(value)):
        return None
    return round(float(value), 6)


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
    node = TagApproachControllerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        with suppress(KeyboardInterrupt, Exception):
            node.destroy_node()
        with suppress(KeyboardInterrupt, Exception):
            if rclpy.ok():
                rclpy.shutdown()


if __name__ == "__main__":
    main()

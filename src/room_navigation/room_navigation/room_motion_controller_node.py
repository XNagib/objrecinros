from __future__ import annotations

from contextlib import suppress
import json
import math
from typing import Any

from geometry_msgs.msg import Twist
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


ZERO_ACTIONS = {"stop"}
ROTATE_ACTIONS = {"rotate_search", "continue_search"}
CENTER_ACTIONS = {"center_unknown"}
APPROACH_ACTIONS = {"approach"}
STOP_STATES = {"stale", "target_found"}
ROTATE_STATES = {"searching", "no_detection"}


class RoomMotionControllerNode(Node):
    def __init__(self, parameter_overrides=None) -> None:
        super().__init__("room_motion_controller", parameter_overrides=parameter_overrides)

        self.declare_parameter("status_topic", "/room_navigation/status")
        self.declare_parameter("cmd_vel_topic", "/cmd_vel")
        self.declare_parameter("motion_enabled", False, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("dry_run", True, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("max_linear_speed", 0.04, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("max_angular_speed", 0.15, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("status_timeout_sec", 2.0, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("publish_period_sec", 0.2, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("log_every_n_commands", 5, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("center_unknown_gain", 0.001, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("center_unknown_deadband_px", 20.0, ParameterDescriptor(dynamic_typing=True))

        self.status_topic = str(self.get_parameter("status_topic").value)
        self.cmd_vel_topic = str(self.get_parameter("cmd_vel_topic").value)
        self.motion_enabled = _param_bool(self.get_parameter("motion_enabled").value)
        self.dry_run = _param_bool(self.get_parameter("dry_run").value)
        self.max_linear_speed = max(0.0, _param_float(self.get_parameter("max_linear_speed").value))
        self.max_angular_speed = max(0.0, _param_float(self.get_parameter("max_angular_speed").value))
        self.status_timeout_sec = max(0.0, _param_float(self.get_parameter("status_timeout_sec").value))
        self.publish_period_sec = max(0.05, _param_float(self.get_parameter("publish_period_sec").value))
        self.log_every_n_commands = _param_int(self.get_parameter("log_every_n_commands").value)
        self.center_unknown_gain = max(0.0, _param_float(self.get_parameter("center_unknown_gain").value))
        self.center_unknown_deadband_px = max(0.0, _param_float(self.get_parameter("center_unknown_deadband_px").value))

        self.last_status: dict[str, Any] | None = None
        self.last_status_ros_ns: int | None = None
        self.command_count = 0

        self.cmd_pub = self.create_publisher(Twist, self.cmd_vel_topic, 10)
        self.status_sub = self.create_subscription(String, self.status_topic, self.status_callback, 10)
        self.timer = self.create_timer(self.publish_period_sec, self.timer_callback)

        self.get_logger().info(
            "Room motion controller started: "
            f"status_topic={self.status_topic}, cmd_vel_topic={self.cmd_vel_topic}, "
            f"motion_enabled={self.motion_enabled}, dry_run={self.dry_run}, "
            f"max_linear_speed={self.max_linear_speed}, max_angular_speed={self.max_angular_speed}, "
            f"status_timeout_sec={self.status_timeout_sec}, "
            f"center_unknown_gain={self.center_unknown_gain}, "
            f"center_unknown_deadband_px={self.center_unknown_deadband_px}"
        )
        if self.motion_enabled and self.dry_run:
            self.get_logger().warning("motion_enabled=true but dry_run=true; actual /cmd_vel remains zero.")
        if self.motion_enabled and not self.dry_run:
            if self.cmd_vel_topic == "/cmd_vel":
                self.get_logger().warning("REAL MOTION ENABLED. Verify the robot is safe before continuing.")
            else:
                self.get_logger().warning(
                    f"Non-dry-run controller output is enabled on test/nonstandard topic {self.cmd_vel_topic}."
                )

    def status_callback(self, msg: String) -> None:
        try:
            status = json.loads(msg.data)
        except json.JSONDecodeError as exc:
            self.get_logger().error(f"Invalid room navigation status JSON: {exc}")
            self.last_status = {"state": "invalid", "proposed_action": "stop"}
        else:
            self.last_status = status if isinstance(status, dict) else {"state": "invalid", "proposed_action": "stop"}
        self.last_status_ros_ns = self.get_clock().now().nanoseconds

    def timer_callback(self) -> None:
        proposed_linear, proposed_angular, state, action, reason = self._propose_command()
        status_dry_run = self._status_dry_run_value()
        actual_linear, actual_angular, zero_reason = self._actual_command(
            proposed_linear,
            proposed_angular,
            reason,
            status_dry_run,
        )

        msg = Twist()
        msg.linear.x = float(actual_linear)
        msg.angular.z = float(actual_angular)
        self.cmd_pub.publish(msg)

        self.command_count += 1
        if self.log_every_n_commands > 0 and self.command_count % self.log_every_n_commands == 0:
            self.get_logger().info(
                "Motion safety: "
                f"state={state}, action={action}, proposal_reason={reason}, zero_reason={zero_reason}, "
                f"motion_enabled={self.motion_enabled}, controller_dry_run={self.dry_run}, "
                f"status_dry_run={_status_dry_run_log(status_dry_run)}, "
                f"proposed_linear={proposed_linear:.3f}, proposed_angular={proposed_angular:.3f}, "
                f"published_linear={actual_linear:.3f}, published_angular={actual_angular:.3f}"
            )

    def _propose_command(self) -> tuple[float, float, str, str, str]:
        if self.last_status is None:
            return 0.0, 0.0, "no_status", "stop", "watchdog_no_status"

        age_sec = self._status_age_sec()
        if age_sec is None or age_sec > self.status_timeout_sec:
            return 0.0, 0.0, "status_timeout", "stop", "watchdog_timeout"

        state = str(self.last_status.get("state", "unknown"))
        action = str(self.last_status.get("proposed_action", "stop"))

        if state in STOP_STATES or action in ZERO_ACTIONS:
            return 0.0, 0.0, state, action, "stop_state_or_action"
        if state in ROTATE_STATES or action in ROTATE_ACTIONS:
            return 0.0, self.max_angular_speed, state, action, "search_rotate_proposal"
        if action in CENTER_ACTIONS:
            angular = self._center_unknown_angular_z()
            return 0.0, angular, state, action, "center_unknown_angular_only_proposal"
        if action in APPROACH_ACTIONS:
            return self.max_linear_speed, 0.0, state, action, "approach_proposal"

        return 0.0, 0.0, state, action, "unknown_state_or_action"

    def _actual_command(
        self,
        proposed_linear: float,
        proposed_angular: float,
        reason: str,
        status_dry_run: bool | None,
    ) -> tuple[float, float, str]:
        if reason in {"watchdog_no_status", "watchdog_timeout"}:
            return 0.0, 0.0, reason
        if proposed_linear == 0.0 and proposed_angular == 0.0:
            return 0.0, 0.0, reason
        if not self.motion_enabled:
            return 0.0, 0.0, "motion_disabled"
        if self.dry_run:
            return 0.0, 0.0, "controller_dry_run_true"
        if status_dry_run is None:
            return 0.0, 0.0, "status_dry_run_missing_or_invalid"
        if status_dry_run:
            return 0.0, 0.0, "status_dry_run_true"
        actual_linear = _clamp(proposed_linear, -self.max_linear_speed, self.max_linear_speed)
        actual_angular = _clamp(proposed_angular, -self.max_angular_speed, self.max_angular_speed)
        zero_reason = "none" if actual_linear != 0.0 or actual_angular != 0.0 else "clamped_to_zero"
        return (
            actual_linear,
            actual_angular,
            zero_reason,
        )

    def _status_dry_run_value(self) -> bool | None:
        if not isinstance(self.last_status, dict):
            return None
        value = self.last_status.get("dry_run")
        if isinstance(value, bool):
            return value
        return None

    def _status_age_sec(self) -> float | None:
        if self.last_status_ros_ns is None:
            return None
        now_ns = self.get_clock().now().nanoseconds
        return (now_ns - self.last_status_ros_ns) / 1_000_000_000.0

    def _center_unknown_angular_z(self) -> float:
        if not isinstance(self.last_status, dict):
            return 0.0
        try:
            center_error_px = float(self.last_status.get("center_error_px"))
        except (TypeError, ValueError):
            return 0.0
        if not math.isfinite(center_error_px) or abs(center_error_px) <= self.center_unknown_deadband_px:
            return 0.0

        # Image x increases to the right. Positive angular.z rotates left, so the sign is inverted.
        angular_z = -self.center_unknown_gain * center_error_px
        return _clamp(angular_z, -self.max_angular_speed, self.max_angular_speed)


def _clamp(value: float, lower: float, upper: float) -> float:
    if not math.isfinite(value):
        return 0.0
    return min(max(float(value), lower), upper)


def _status_dry_run_log(value: bool | None) -> str:
    if value is None:
        return "missing_or_invalid"
    return str(value)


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
    node = RoomMotionControllerNode()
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

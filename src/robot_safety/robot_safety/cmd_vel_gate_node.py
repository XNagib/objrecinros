from __future__ import annotations

import json
from typing import Any

from geometry_msgs.msg import Twist
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Bool
from std_msgs.msg import String


class CmdVelSafetyGateNode(Node):
    def __init__(self, **kwargs) -> None:
        super().__init__("cmd_vel_safety_gate_node", **kwargs)

        self.declare_parameter("safety_status_topic", "/robot_safety/status")
        self.declare_parameter("proposed_cmd_vel_topic", "/gate12a/cmd_vel_proposed")
        self.declare_parameter("safe_cmd_vel_topic", "/gate12a/cmd_vel_safe_test")
        self.declare_parameter("gate_status_topic", "/robot_safety/cmd_gate_status")
        self.declare_parameter("publish_period_sec", 0.1)
        self.declare_parameter("safety_timeout_sec", 1.0)
        self.declare_parameter("proposed_cmd_timeout_sec", 0.5)
        self.declare_parameter("abort_topic", "/robot_safety/abort")
        self.declare_parameter("allow_rotation_in_warning", True)
        self.declare_parameter("warning_policy", "rotation_only")
        self.declare_parameter("max_linear_speed", 0.05)
        self.declare_parameter("max_angular_speed", 0.15)
        self.declare_parameter("log_every_n_commands", 10)
        self.declare_parameter("allow_real_cmd_vel_topic", False)

        self.safety_status_topic = str(self.get_parameter("safety_status_topic").value)
        self.proposed_cmd_vel_topic = str(self.get_parameter("proposed_cmd_vel_topic").value)
        self.safe_cmd_vel_topic = str(self.get_parameter("safe_cmd_vel_topic").value)
        self.gate_status_topic = str(self.get_parameter("gate_status_topic").value)
        self.publish_period_sec = max(0.05, float(self.get_parameter("publish_period_sec").value))
        self.safety_timeout_sec = max(0.1, float(self.get_parameter("safety_timeout_sec").value))
        self.proposed_cmd_timeout_sec = max(0.05, float(self.get_parameter("proposed_cmd_timeout_sec").value))
        self.abort_topic = str(self.get_parameter("abort_topic").value)
        self.allow_rotation_in_warning = _param_bool(self.get_parameter("allow_rotation_in_warning").value)
        self.warning_policy = str(self.get_parameter("warning_policy").value)
        self.max_linear_speed = max(0.0, float(self.get_parameter("max_linear_speed").value))
        self.max_angular_speed = max(0.0, float(self.get_parameter("max_angular_speed").value))
        self.log_every_n_commands = int(self.get_parameter("log_every_n_commands").value)
        self.allow_real_cmd_vel_topic = _param_bool(self.get_parameter("allow_real_cmd_vel_topic").value)

        if self.safe_cmd_vel_topic == "/cmd_vel" and not self.allow_real_cmd_vel_topic:
            raise RuntimeError(
                "cmd_vel_safety_gate_node refuses to publish to /cmd_vel unless "
                "allow_real_cmd_vel_topic:=true is explicitly set"
            )

        self.latest_safety: dict[str, Any] | None = None
        self.latest_safety_received_ns: int | None = None
        self.latest_proposed = Twist()
        self.latest_proposed_received_ns: int | None = None
        self.abort_requested = False
        self.publish_count = 0

        self.create_subscription(String, self.safety_status_topic, self.safety_callback, 10)
        self.create_subscription(Twist, self.proposed_cmd_vel_topic, self.proposed_callback, 10)
        self.create_subscription(Bool, self.abort_topic, self.abort_callback, 10)
        self.safe_pub = self.create_publisher(Twist, self.safe_cmd_vel_topic, 10)
        self.status_pub = self.create_publisher(String, self.gate_status_topic, 10)
        self.timer = self.create_timer(self.publish_period_sec, self.publish_safe_command)

        self.get_logger().info(
            "CmdVel safety gate started: "
            f"safety_status_topic={self.safety_status_topic}, proposed_cmd_vel_topic={self.proposed_cmd_vel_topic}, "
            f"safe_cmd_vel_topic={self.safe_cmd_vel_topic}, allow_rotation_in_warning={self.allow_rotation_in_warning}, "
            f"warning_policy={self.warning_policy}, "
            f"proposed_cmd_timeout_sec={self.proposed_cmd_timeout_sec}, max_linear_speed={self.max_linear_speed}, "
            f"max_angular_speed={self.max_angular_speed}, abort_topic={self.abort_topic}, "
            f"allow_real_cmd_vel_topic={self.allow_real_cmd_vel_topic}"
        )

    def safety_callback(self, msg: String) -> None:
        try:
            parsed = json.loads(msg.data)
        except json.JSONDecodeError as exc:
            self.latest_safety = {"safety_state": "stale", "stop_required": True, "reasons": [f"invalid_json:{exc}"]}
        else:
            self.latest_safety = parsed if isinstance(parsed, dict) else {"safety_state": "stale", "stop_required": True}
        self.latest_safety_received_ns = self.get_clock().now().nanoseconds

    def proposed_callback(self, msg: Twist) -> None:
        self.latest_proposed = msg
        self.latest_proposed_received_ns = self.get_clock().now().nanoseconds

    def abort_callback(self, msg: Bool) -> None:
        self.abort_requested = bool(msg.data)

    def publish_safe_command(self) -> None:
        safe_cmd, gate_status = self.compute_safe_command(self.latest_proposed)
        self.safe_pub.publish(safe_cmd)
        status_msg = String()
        status_msg.data = json.dumps(gate_status, sort_keys=True)
        self.status_pub.publish(status_msg)

        self.publish_count += 1
        if self.log_every_n_commands > 0 and self.publish_count % self.log_every_n_commands == 0:
            self.get_logger().info(
                "CmdVel gate: "
                f"decision={gate_status['decision']}, safety_state={gate_status['safety_state']}, "
                f"reason={gate_status['reason']}, output_linear_x={safe_cmd.linear.x:.3f}, "
                f"output_angular_z={safe_cmd.angular.z:.3f}"
            )

    def compute_safe_command(self, proposed: Twist) -> tuple[Twist, dict[str, Any]]:
        safety_state, stop_required, reason = self._current_safety_decision()
        proposed_fresh, proposed_reason, proposed_age_sec = self._proposed_command_freshness()
        output = Twist()
        decision = "zero"
        limit_reasons: list[str] = []

        if self.abort_requested:
            decision = "zero"
            reason = "explicit_abort"
            safety_state = "blocked"
            stop_required = True
        elif not proposed_fresh:
            decision = "zero"
            reason = proposed_reason
        elif safety_state == "clear" and not stop_required:
            output, limit_reasons = _limited_twist(proposed, self.max_linear_speed, self.max_angular_speed)
            decision = "pass"
            reason = "clear"
        elif safety_state == "warning" and not stop_required:
            if self.warning_policy == "pass":
                output, limit_reasons = _limited_twist(proposed, self.max_linear_speed, self.max_angular_speed)
                decision = "warning_pass"
                reason = "warning_allows_limited_motion"
            elif self.warning_policy == "rotation_only" or self.allow_rotation_in_warning:
                rotation_only = Twist()
                rotation_only.angular.z = proposed.angular.z
                output, limit_reasons = _limited_twist(rotation_only, self.max_linear_speed, self.max_angular_speed)
                decision = "warning_rotation_only"
                reason = "warning_allows_rotation_only"
            else:
                decision = "warning_zero"
                reason = "warning_blocks_all_motion"
        else:
            decision = "zero"

        gate_status = {
            "decision": decision,
            "reason": reason,
            "safety_state": safety_state,
            "stop_required": stop_required,
            "abort_requested": self.abort_requested,
            "proposed_cmd_age_sec": round(proposed_age_sec, 6) if proposed_age_sec is not None else None,
            "proposed_cmd_fresh": proposed_fresh,
            "proposed_cmd_timeout_sec": self.proposed_cmd_timeout_sec,
            "limit_reasons": limit_reasons,
            "max_linear_speed": self.max_linear_speed,
            "max_angular_speed": self.max_angular_speed,
            "block_reasons": self._latest_list("block_reasons", "reasons"),
            "warn_reasons": self._latest_list("warn_reasons", "warnings"),
            "proposed": _twist_dict(proposed),
            "output": _twist_dict(output),
        }
        return output, gate_status

    def _current_safety_decision(self) -> tuple[str, bool, str]:
        if self.latest_safety is None or self.latest_safety_received_ns is None:
            return "stale", True, "no_safety_status"
        age_sec = (self.get_clock().now().nanoseconds - self.latest_safety_received_ns) / 1_000_000_000.0
        if age_sec > self.safety_timeout_sec:
            return "stale", True, f"safety_status_timeout:{age_sec:.3f}s"
        safety_state = str(self.latest_safety.get("safety_state", "stale"))
        stop_required = _param_bool(self.latest_safety.get("stop_required", True))
        reasons = self.latest_safety.get("reasons") or self.latest_safety.get("warnings") or []
        reason = ",".join(str(item) for item in reasons) if isinstance(reasons, list) else str(reasons)
        return safety_state, stop_required, reason or safety_state

    def _proposed_command_freshness(self) -> tuple[bool, str, float | None]:
        if self.latest_proposed_received_ns is None:
            return False, "no_proposed_cmd", None
        age_sec = (self.get_clock().now().nanoseconds - self.latest_proposed_received_ns) / 1_000_000_000.0
        if age_sec > self.proposed_cmd_timeout_sec:
            return False, f"proposed_cmd_timeout:{age_sec:.3f}s", age_sec
        return True, "proposed_cmd_fresh", age_sec

    def _latest_list(self, preferred_key: str, fallback_key: str) -> list[str]:
        if not isinstance(self.latest_safety, dict):
            return []
        values = self.latest_safety.get(preferred_key)
        if values is None:
            values = self.latest_safety.get(fallback_key, [])
        if isinstance(values, list):
            return [str(item) for item in values]
        return [str(values)] if values else []


def _limited_twist(msg: Twist, max_linear_speed: float, max_angular_speed: float) -> tuple[Twist, list[str]]:
    output = Twist()
    limit_reasons: list[str] = []
    output.linear.x = _clamp(msg.linear.x, -max_linear_speed, max_linear_speed)
    output.angular.z = _clamp(msg.angular.z, -max_angular_speed, max_angular_speed)
    if abs(output.linear.x - msg.linear.x) > 1e-9:
        limit_reasons.append("linear_x_clamped")
    if abs(output.angular.z - msg.angular.z) > 1e-9:
        limit_reasons.append("angular_z_clamped")
    if any(abs(value) > 1e-9 for value in (msg.linear.y, msg.linear.z, msg.angular.x, msg.angular.y)):
        limit_reasons.append("unsupported_axes_zeroed")
    return output, limit_reasons


def _clamp(value: float, lower: float, upper: float) -> float:
    return min(max(float(value), float(lower)), float(upper))


def _twist_dict(msg: Twist) -> dict[str, float]:
    return {
        "linear_x": float(msg.linear.x),
        "linear_y": float(msg.linear.y),
        "linear_z": float(msg.linear.z),
        "angular_x": float(msg.angular.x),
        "angular_y": float(msg.angular.y),
        "angular_z": float(msg.angular.z),
    }


def _param_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = CmdVelSafetyGateNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

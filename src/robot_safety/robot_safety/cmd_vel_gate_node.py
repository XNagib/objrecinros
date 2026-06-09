from __future__ import annotations

import json
from typing import Any

from geometry_msgs.msg import Twist
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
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
        self.declare_parameter("allow_rotation_in_warning", True)
        self.declare_parameter("log_every_n_commands", 10)
        self.declare_parameter("allow_real_cmd_vel_topic", False)

        self.safety_status_topic = str(self.get_parameter("safety_status_topic").value)
        self.proposed_cmd_vel_topic = str(self.get_parameter("proposed_cmd_vel_topic").value)
        self.safe_cmd_vel_topic = str(self.get_parameter("safe_cmd_vel_topic").value)
        self.gate_status_topic = str(self.get_parameter("gate_status_topic").value)
        self.publish_period_sec = max(0.05, float(self.get_parameter("publish_period_sec").value))
        self.safety_timeout_sec = max(0.1, float(self.get_parameter("safety_timeout_sec").value))
        self.allow_rotation_in_warning = _param_bool(self.get_parameter("allow_rotation_in_warning").value)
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
        self.publish_count = 0

        self.create_subscription(String, self.safety_status_topic, self.safety_callback, 10)
        self.create_subscription(Twist, self.proposed_cmd_vel_topic, self.proposed_callback, 10)
        self.safe_pub = self.create_publisher(Twist, self.safe_cmd_vel_topic, 10)
        self.status_pub = self.create_publisher(String, self.gate_status_topic, 10)
        self.timer = self.create_timer(self.publish_period_sec, self.publish_safe_command)

        self.get_logger().info(
            "CmdVel safety gate started: "
            f"safety_status_topic={self.safety_status_topic}, proposed_cmd_vel_topic={self.proposed_cmd_vel_topic}, "
            f"safe_cmd_vel_topic={self.safe_cmd_vel_topic}, allow_rotation_in_warning={self.allow_rotation_in_warning}, "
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
        output = Twist()
        decision = "zero"

        if safety_state == "clear" and not stop_required:
            output = _copy_twist(proposed)
            decision = "pass"
            reason = "clear"
        elif safety_state == "warning" and not stop_required:
            if self.allow_rotation_in_warning:
                output.angular.z = proposed.angular.z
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


def _copy_twist(msg: Twist) -> Twist:
    output = Twist()
    output.linear.x = msg.linear.x
    output.linear.y = msg.linear.y
    output.linear.z = msg.linear.z
    output.angular.x = msg.angular.x
    output.angular.y = msg.angular.y
    output.angular.z = msg.angular.z
    return output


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

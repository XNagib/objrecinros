from __future__ import annotations

from dataclasses import dataclass
import json
import math
from typing import Any

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from std_msgs.msg import String

try:
    from irobot_create_msgs.msg import (
        DockStatus,
        HazardDetection,
        HazardDetectionVector,
        IrIntensityVector,
        IrOpcode,
        KidnapStatus,
        SlipStatus,
        StopStatus,
        WheelStatus,
    )
except ImportError:  # pragma: no cover - exercised only outside Create 3 runtimes.
    DockStatus = None
    HazardDetection = None
    HazardDetectionVector = None
    IrIntensityVector = None
    IrOpcode = None
    KidnapStatus = None
    SlipStatus = None
    StopStatus = None
    WheelStatus = None

from nav_msgs.msg import Odometry
from sensor_msgs.msg import BatteryState


HAZARD_NAMES = {
    0: "BACKUP_LIMIT",
    1: "BUMP",
    2: "CLIFF",
    3: "STALL",
    4: "WHEEL_DROP",
    5: "OBJECT_PROXIMITY",
}

BLOCKING_HAZARDS = {"BACKUP_LIMIT", "BUMP", "CLIFF", "STALL", "WHEEL_DROP"}
WARNING_HAZARDS = {"OBJECT_PROXIMITY"}

IR_OPCODE_NAMES = {
    161: "CODE_IR_FORCE_FIELD",
    162: "CODE_IR_VIRTUAL_WALL",
    164: "CODE_IR_BUOY_GREEN",
    168: "CODE_IR_BUOY_RED",
    172: "CODE_IR_BUOY_BOTH",
    244: "CODE_IR_EVAC_GREEN_FIELD",
    248: "CODE_IR_EVAC_RED_FIELD",
    252: "CODE_IR_EVAC_BOTH_FIELD",
}

BASE_DOCK_OPCODES = {
    "CODE_IR_BUOY_GREEN",
    "CODE_IR_BUOY_RED",
    "CODE_IR_BUOY_BOTH",
    "CODE_IR_EVAC_GREEN_FIELD",
    "CODE_IR_EVAC_RED_FIELD",
    "CODE_IR_EVAC_BOTH_FIELD",
}


@dataclass
class TopicState:
    received_ns: int
    summary: dict[str, Any]


class RobotSafetyMonitorNode(Node):
    def __init__(self, **kwargs) -> None:
        super().__init__("robot_safety_monitor_node", **kwargs)

        self.declare_parameter("status_topic", "/robot_safety/status")
        self.declare_parameter("publish_period_sec", 0.2)
        self.declare_parameter("stale_timeout_sec", 5.0)
        self.declare_parameter("safety_profile", "standard")
        self.declare_parameter(
            "required_topics",
            "stop_status,kidnap_status,slip_status,wheel_status,battery_state,odom",
        )
        self.declare_parameter(
            "optional_warning_topics",
            "dock_status,ir_intensity,ir_opcode,cliff_intensity,hazard_detection",
        )
        self.declare_parameter(
            "demo_warning_stale_topics",
            "battery_state,dock_status,ir_intensity,ir_opcode,cliff_intensity,hazard_detection,odom",
        )
        self.declare_parameter("battery_warning_percentage", 0.20)
        self.declare_parameter("battery_block_percentage", 0.10)
        self.declare_parameter("ir_intensity_warning_threshold", -1)
        self.declare_parameter("cliff_intensity_warning_threshold", -1)
        self.declare_parameter("block_on_stop_status", False)
        self.declare_parameter("hazard_block_latch_sec", 0.0)
        self.declare_parameter("log_every_n_status", 10)

        self.status_topic = str(self.get_parameter("status_topic").value)
        self.publish_period_sec = max(0.05, float(self.get_parameter("publish_period_sec").value))
        self.stale_timeout_sec = max(0.1, float(self.get_parameter("stale_timeout_sec").value))
        self.safety_profile = str(self.get_parameter("safety_profile").value)
        self.required_topics = {
            item.strip() for item in str(self.get_parameter("required_topics").value).split(",") if item.strip()
        }
        self.optional_warning_topics = {
            item.strip() for item in str(self.get_parameter("optional_warning_topics").value).split(",") if item.strip()
        }
        self.demo_warning_stale_topics = {
            item.strip() for item in str(self.get_parameter("demo_warning_stale_topics").value).split(",") if item.strip()
        }
        self.battery_warning_percentage = float(self.get_parameter("battery_warning_percentage").value)
        self.battery_block_percentage = float(self.get_parameter("battery_block_percentage").value)
        self.ir_intensity_warning_threshold = int(self.get_parameter("ir_intensity_warning_threshold").value)
        self.cliff_intensity_warning_threshold = int(self.get_parameter("cliff_intensity_warning_threshold").value)
        self.block_on_stop_status = _param_bool(self.get_parameter("block_on_stop_status").value)
        self.hazard_block_latch_sec = max(0.0, float(self.get_parameter("hazard_block_latch_sec").value))
        self.log_every_n_status = int(self.get_parameter("log_every_n_status").value)

        self.states: dict[str, TopicState] = {}
        self.publish_count = 0

        self.status_pub = self.create_publisher(String, self.status_topic, 10)
        self._create_subscriptions()
        self.timer = self.create_timer(self.publish_period_sec, self.publish_status)

        self.get_logger().info(
            "Robot safety monitor started: "
            f"status_topic={self.status_topic}, stale_timeout_sec={self.stale_timeout_sec}, "
            f"safety_profile={self.safety_profile}, required_topics={sorted(self.required_topics)}, "
            f"optional_warning_topics={sorted(self.optional_warning_topics)}, "
            f"block_on_stop_status={self.block_on_stop_status}, "
            f"hazard_block_latch_sec={self.hazard_block_latch_sec}"
        )

    def _create_subscriptions(self) -> None:
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        if not _create_msgs_available():
            self.get_logger().error("irobot_create_msgs is unavailable; Create 3 safety subscriptions are disabled.")
            return

        self.create_subscription(HazardDetectionVector, "/hazard_detection", self.hazard_callback, qos)
        self.create_subscription(StopStatus, "/stop_status", self.stop_callback, qos)
        self.create_subscription(IrIntensityVector, "/cliff_intensity", self.cliff_callback, qos)
        self.create_subscription(IrIntensityVector, "/ir_intensity", self.ir_intensity_callback, qos)
        self.create_subscription(IrOpcode, "/ir_opcode", self.ir_opcode_callback, qos)
        self.create_subscription(DockStatus, "/dock_status", self.dock_callback, qos)
        self.create_subscription(KidnapStatus, "/kidnap_status", self.kidnap_callback, qos)
        self.create_subscription(SlipStatus, "/slip_status", self.slip_callback, qos)
        self.create_subscription(WheelStatus, "/wheel_status", self.wheel_callback, qos)
        self.create_subscription(BatteryState, "/battery_state", self.battery_callback, qos)
        self.create_subscription(Odometry, "/odom", self.odom_callback, qos)

    def hazard_callback(self, msg) -> None:
        detections = []
        for detection in msg.detections:
            hazard_name = HAZARD_NAMES.get(int(detection.type), f"UNKNOWN_{int(detection.type)}")
            detections.append({"type": hazard_name, "frame_id": detection.header.frame_id})
        self._update("hazard_detection", {"count": len(detections), "detections": detections})

    def stop_callback(self, msg) -> None:
        self._update("stop_status", {"is_stopped": bool(msg.is_stopped)})

    def cliff_callback(self, msg) -> None:
        self._update("cliff_intensity", _intensity_summary(msg))

    def ir_intensity_callback(self, msg) -> None:
        self._update("ir_intensity", _intensity_summary(msg))

    def ir_opcode_callback(self, msg) -> None:
        opcode_name = IR_OPCODE_NAMES.get(int(msg.opcode), f"UNKNOWN_{int(msg.opcode)}")
        self._update(
            "ir_opcode",
            {
                "opcode": int(msg.opcode),
                "opcode_name": opcode_name,
                "sensor": int(msg.sensor),
                "is_base_or_dock_beacon": opcode_name in BASE_DOCK_OPCODES,
                "is_virtual_wall_or_force_field": opcode_name in {"CODE_IR_FORCE_FIELD", "CODE_IR_VIRTUAL_WALL"},
            },
        )

    def dock_callback(self, msg) -> None:
        self._update("dock_status", {"dock_visible": bool(msg.dock_visible), "is_docked": bool(msg.is_docked)})

    def kidnap_callback(self, msg) -> None:
        self._update("kidnap_status", {"is_kidnapped": bool(msg.is_kidnapped)})

    def slip_callback(self, msg) -> None:
        self._update("slip_status", {"is_slipping": bool(msg.is_slipping)})

    def wheel_callback(self, msg) -> None:
        self._update(
            "wheel_status",
            {
                "wheels_enabled": bool(msg.wheels_enabled),
                "current_ma_left": int(msg.current_ma_left),
                "current_ma_right": int(msg.current_ma_right),
                "pwm_left": int(msg.pwm_left),
                "pwm_right": int(msg.pwm_right),
            },
        )

    def battery_callback(self, msg) -> None:
        self._update(
            "battery_state",
            {
                "percentage": _finite_float(msg.percentage),
                "voltage": _finite_float(msg.voltage),
                "temperature": _finite_float(msg.temperature),
                "current": _finite_float(msg.current),
                "power_supply_status": int(msg.power_supply_status),
            },
        )

    def odom_callback(self, msg) -> None:
        self._update(
            "odom",
            {
                "x": _finite_float(msg.pose.pose.position.x),
                "y": _finite_float(msg.pose.pose.position.y),
                "linear_x": _finite_float(msg.twist.twist.linear.x),
                "angular_z": _finite_float(msg.twist.twist.angular.z),
            },
        )

    def _update(self, topic_key: str, summary: dict[str, Any]) -> None:
        self.states[topic_key] = TopicState(received_ns=self.get_clock().now().nanoseconds, summary=summary)

    def publish_status(self) -> None:
        status = self.compute_status()
        msg = String()
        msg.data = json.dumps(status, sort_keys=True)
        self.status_pub.publish(msg)

        self.publish_count += 1
        if self.log_every_n_status > 0 and self.publish_count % self.log_every_n_status == 0:
            self.get_logger().info(
                "Safety status: "
                f"state={status['safety_state']}, stop_required={status['stop_required']}, "
                f"block_reasons={status['block_reasons']}, warn_reasons={status['warn_reasons']}"
            )

    def compute_status(self) -> dict[str, Any]:
        now_ns = self.get_clock().now().nanoseconds
        reasons: list[str] = []
        warnings: list[str] = []
        stale_topics: list[str] = []
        stale_warning_topics: list[str] = []
        ages: dict[str, float] = {}

        for topic in sorted(self.required_topics):
            state = self.states.get(topic)
            if state is None:
                if self._stale_topic_is_warning(topic):
                    stale_warning_topics.append(topic)
                else:
                    stale_topics.append(topic)
                continue
            age_sec = (now_ns - state.received_ns) / 1_000_000_000.0
            ages[topic] = round(age_sec, 3)
            if age_sec > self.stale_timeout_sec:
                if self._stale_topic_is_warning(topic):
                    stale_warning_topics.append(topic)
                else:
                    stale_topics.append(topic)

        if self.safety_profile == "demo_supervised":
            for topic in sorted(self.optional_warning_topics - self.required_topics):
                state = self.states.get(topic)
                if state is None:
                    stale_warning_topics.append(topic)
                    continue
                age_sec = (now_ns - state.received_ns) / 1_000_000_000.0
                ages[topic] = round(age_sec, 3)
                if age_sec > self.stale_timeout_sec:
                    stale_warning_topics.append(topic)

        if stale_topics:
            reasons.extend(f"stale:{topic}" for topic in stale_topics)
        if stale_warning_topics:
            warnings.extend(f"stale:{topic}" for topic in stale_warning_topics)

        hazard_summary = self._summary("hazard_detection", {"count": 0, "detections": []})
        hazard_active = self._hazard_summary_is_active(now_ns)
        for detection in hazard_summary.get("detections", []):
            hazard_type = str(detection.get("type"))
            if hazard_type in BLOCKING_HAZARDS:
                if hazard_active:
                    reasons.append(f"hazard:{hazard_type}")
                else:
                    warnings.append(f"stale_hazard:{hazard_type}")
            elif hazard_type in WARNING_HAZARDS:
                warnings.append(f"hazard:{hazard_type}")

        stop = self._summary("stop_status", {})
        if self.block_on_stop_status and stop.get("is_stopped"):
            reasons.append("stop_status:is_stopped")

        kidnap = self._summary("kidnap_status", {})
        if kidnap.get("is_kidnapped"):
            reasons.append("kidnap_status:is_kidnapped")

        slip = self._summary("slip_status", {})
        if slip.get("is_slipping"):
            reasons.append("slip_status:is_slipping")

        wheel = self._summary("wheel_status", {})
        if wheel.get("wheels_enabled") is False:
            reasons.append("wheel_status:wheels_disabled")

        battery = self._summary("battery_state", {})
        battery_pct = battery.get("percentage")
        if isinstance(battery_pct, (int, float)):
            if battery_pct <= self.battery_block_percentage:
                reasons.append("battery:critical")
            elif battery_pct <= self.battery_warning_percentage:
                warnings.append("battery:low")

        ir_opcode = self._summary("ir_opcode", {})
        if ir_opcode.get("is_virtual_wall_or_force_field"):
            warnings.append(f"ir_opcode:{ir_opcode.get('opcode_name')}")

        ir_intensity = self._summary("ir_intensity", {})
        if self.ir_intensity_warning_threshold >= 0 and _max_value(ir_intensity) >= self.ir_intensity_warning_threshold:
            warnings.append("ir_intensity:high")

        cliff_intensity = self._summary("cliff_intensity", {})
        if self.cliff_intensity_warning_threshold >= 0 and _max_value(cliff_intensity) >= self.cliff_intensity_warning_threshold:
            warnings.append("cliff_intensity:high")

        if stale_topics:
            safety_state = "stale"
        elif reasons:
            safety_state = "blocked"
        elif warnings:
            safety_state = "warning"
        else:
            safety_state = "clear"

        return {
            "safety_state": safety_state,
            "stop_required": safety_state in {"blocked", "stale"},
            "reasons": reasons,
            "warnings": warnings,
            "block_reasons": reasons,
            "warn_reasons": warnings,
            "message_ages_sec": ages,
            "stale_topics": stale_topics,
            "stale_warning_topics": stale_warning_topics,
            "safety_profile": self.safety_profile,
            "summaries": {
                "hazard_detection": hazard_summary,
                "stop_status": stop,
                "cliff_intensity": cliff_intensity,
                "ir_intensity": ir_intensity,
                "ir_opcode": ir_opcode,
                "dock_status": self._summary("dock_status", {}),
                "kidnap_status": kidnap,
                "slip_status": slip,
                "wheel_status": wheel,
                "battery_state": battery,
                "odom": self._summary("odom", {}),
            },
        }

    def _summary(self, topic_key: str, default: dict[str, Any]) -> dict[str, Any]:
        state = self.states.get(topic_key)
        return state.summary if state is not None else default

    def _hazard_summary_is_active(self, now_ns: int) -> bool:
        if self.hazard_block_latch_sec <= 0.0:
            return True
        state = self.states.get("hazard_detection")
        if state is None:
            return False
        age_sec = (now_ns - state.received_ns) / 1_000_000_000.0
        return age_sec <= self.hazard_block_latch_sec

    def _stale_topic_is_warning(self, topic: str) -> bool:
        return self.safety_profile == "demo_supervised" and topic in self.demo_warning_stale_topics


def _create_msgs_available() -> bool:
    return all(
        item is not None
        for item in (
            DockStatus,
            HazardDetection,
            HazardDetectionVector,
            IrIntensityVector,
            IrOpcode,
            KidnapStatus,
            SlipStatus,
            StopStatus,
            WheelStatus,
        )
    )


def _intensity_summary(msg) -> dict[str, Any]:
    readings = [{"frame_id": reading.header.frame_id, "value": int(reading.value)} for reading in msg.readings]
    values = [reading["value"] for reading in readings]
    return {
        "count": len(readings),
        "min": min(values) if values else None,
        "max": max(values) if values else None,
        "mean": round(sum(values) / len(values), 3) if values else None,
        "readings": readings,
    }


def _max_value(summary: dict[str, Any]) -> int:
    value = summary.get("max")
    return int(value) if isinstance(value, (int, float)) else -1


def _finite_float(value: float) -> float | None:
    return float(value) if math.isfinite(float(value)) else None


def _param_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = RobotSafetyMonitorNode()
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

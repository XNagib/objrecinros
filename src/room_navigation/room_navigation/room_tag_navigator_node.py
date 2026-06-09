from __future__ import annotations

from collections import deque
from contextlib import suppress
from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

from ament_index_python.packages import get_package_share_directory
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from perception_msgs.msg import ArucoDetection, ArucoDetections


VALID_ACTIONS = {"stop", "rotate_search", "approach", "continue_search", "center_unknown", "move_left", "move_right"}
VALID_NON_TARGET_ACTIONS = {"stop", "continue_search"}
VALID_STATES = {
    "searching",
    "tag_visible",
    "waypoint_visible",
    "target_found",
    "stale",
    "no_detection",
    "undecoded_marker_visible",
}


@dataclass(frozen=True)
class RoomTag:
    tag_id: int
    room_name: str
    target_tag_id: int | None = None
    target_room_name: str | None = None
    notes: str = ""


@dataclass
class Candidate:
    detection: ArucoDetection
    area_px: float
    area_ratio: float
    pose_distance_m: float | None
    selection_metric: float
    selection_mode: str


@dataclass(frozen=True)
class RouteWaypoint:
    tag_id: int
    action: str = "continue_search"
    notes: str = ""


@dataclass(frozen=True)
class OrderedWallDecision:
    current_index: int | None
    target_index: int | None
    direction: str
    action: str
    route_role: str
    reason: str


class RoomTagNavigatorNode(Node):
    def __init__(self, parameter_overrides=None) -> None:
        super().__init__("room_tag_navigator", parameter_overrides=parameter_overrides)

        self.declare_parameter("detections_topic", "/sut_aruconet/detections")
        self.declare_parameter("status_topic", "/room_navigation/status")
        self.declare_parameter("config_file", "")
        self.declare_parameter("target_tag_id", -1, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("stable_frames", 3, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("max_detection_age_sec", 1.5, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("max_inter_detection_gap_sec", 2.5, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("publish_period_sec", 1.0, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("dry_run", True, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("log_every_n_status", 1, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("route_policy_enabled", False, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("non_target_action", "continue_search")

        self.detections_topic = str(self.get_parameter("detections_topic").value)
        self.status_topic = str(self.get_parameter("status_topic").value)
        self.target_tag_id_param = _param_int(self.get_parameter("target_tag_id").value)
        self.explicit_target_tag_id = self.target_tag_id_param if self.target_tag_id_param >= 0 else None
        self.stable_frames = max(1, _param_int(self.get_parameter("stable_frames").value))
        self.max_detection_age_sec = max(0.0, _param_float(self.get_parameter("max_detection_age_sec").value))
        self.max_inter_detection_gap_sec = max(
            0.0,
            _param_float(self.get_parameter("max_inter_detection_gap_sec").value),
        )
        self.publish_period_sec = max(0.1, _param_float(self.get_parameter("publish_period_sec").value))
        self.dry_run = _param_bool(self.get_parameter("dry_run").value)
        self.log_every_n_status = _param_int(self.get_parameter("log_every_n_status").value)
        self.route_policy_enabled = _param_bool(self.get_parameter("route_policy_enabled").value)
        self.non_target_action = _param_action(
            self.get_parameter("non_target_action").value,
            VALID_NON_TARGET_ACTIONS,
            "continue_search",
        )

        self.config_file = self._resolve_config_file()
        self.rooms, self.default_target_tag_id, self.routes, self.ordered_wall_tags = self._load_config(self.config_file)
        if self.explicit_target_tag_id is not None:
            self.default_target_tag_id = self.explicit_target_tag_id
        self.ordered_wall_index = {tag_id: index for index, tag_id in enumerate(self.ordered_wall_tags)}
        self._validate_ordered_wall_route()

        self.visible_history: deque[int] = deque(maxlen=self.stable_frames)
        self.current_tag_id: int | None = None
        self.status_count = 0
        self.last_status: dict[str, Any] | None = None
        self.last_detection_msg: ArucoDetections | None = None
        self.last_msg_received_ros_ns: int | None = None
        self.last_fresh_candidate_ros_ns: int | None = None

        self.status_pub = self.create_publisher(String, self.status_topic, 10)
        self.sub = self.create_subscription(ArucoDetections, self.detections_topic, self.detections_callback, 10)
        self.timer = self.create_timer(self.publish_period_sec, self.timer_callback)

        self.get_logger().info(
            "Room tag navigator started: "
            f"detections_topic={self.detections_topic}, status_topic={self.status_topic}, "
            f"config_file={self.config_file}, target_tag_id={self.default_target_tag_id}, "
            f"stable_frames={self.stable_frames}, max_detection_age_sec={self.max_detection_age_sec}, "
            f"max_inter_detection_gap_sec={self.max_inter_detection_gap_sec}, "
            f"route_policy_enabled={self.route_policy_enabled}, non_target_action={self.non_target_action}, "
            f"ordered_wall_tags={self.ordered_wall_tags}, "
            f"dry_run={self.dry_run}"
        )
        if not self.dry_run:
            self.get_logger().warning(
                "dry_run is false, but Navigation Gate 1 does not publish /cmd_vel. "
                "This node only publishes decision status."
            )

    def detections_callback(self, msg: ArucoDetections) -> None:
        self.last_detection_msg = msg
        self.last_msg_received_ros_ns = self.get_clock().now().nanoseconds
        status = self._status_from_detections(msg)
        self._publish_status(status)

    def timer_callback(self) -> None:
        if self.last_detection_msg is None:
            self._publish_status(self._base_status("searching", "rotate_search"))
            return

        if self._message_age_state(self.last_detection_msg) == "stale":
            status = self._base_status("stale", "stop", self.last_detection_msg)
            status["reason"] = "latest detection message exceeded max_detection_age_sec"
            self._publish_status(status)

    def _status_from_detections(self, msg: ArucoDetections) -> dict[str, Any]:
        age_state = self._message_age_state(msg)
        if age_state == "stale":
            status = self._base_status("stale", "stop", msg)
            status["reason"] = "detection header stamp is stale or from the future"
            return status

        decoded_candidates = self._decoded_candidates(msg)
        if not decoded_candidates:
            self.visible_history.clear()
            self.current_tag_id = None
            undecoded = self._undecoded_candidates(msg)
            if undecoded:
                selected = self._select_nearest_candidate(undecoded)
                status = self._base_status("undecoded_marker_visible", "center_unknown", msg)
                status.update({
                    "route_role": "undecoded_candidate",
                    "selection_mode": selected.selection_mode,
                    "selection_metric": _round_or_none(selected.selection_metric),
                    "area_px": _round_or_none(selected.area_px),
                    "area_ratio": _round_or_none(selected.area_ratio),
                    "pose_distance_m": _round_or_none(selected.pose_distance_m),
                    "center_x": _round_or_none(float(selected.detection.center_x)),
                    "center_y": _round_or_none(float(selected.detection.center_y)),
                    "image_center_x": _round_or_none(float(msg.image_width) * 0.5),
                    "center_error_px": _round_or_none(float(selected.detection.center_x) - float(msg.image_width) * 0.5),
                    "detection_confidence": _round_or_none(float(selected.detection.detection_confidence)),
                    "decoder_confidence": _round_or_none(float(selected.detection.decoder_confidence)),
                    "decode_status": str(selected.detection.decode_status),
                    "candidate_id": int(selected.detection.candidate_id),
                    "reason": "marker candidate detected but no decoded marker IDs are available",
                })
                return status

            status = self._base_status("no_detection", "rotate_search", msg)
            status["reason"] = "no decoded detections or marker candidates in selected detector message"
            return status

        target_id, target_room_name = self._active_target()
        nearest = self._select_target_or_nearest_candidate(decoded_candidates, target_id)
        nearest_id = int(nearest.detection.id)
        self._reset_stability_if_gap_exceeded()
        self.visible_history.append(nearest_id)
        self.last_fresh_candidate_ros_ns = self.get_clock().now().nanoseconds
        stable = self._is_stable(nearest_id)
        if stable:
            self.current_tag_id = nearest_id
        else:
            self.current_tag_id = None

        nearest_room = self._room_for_tag(nearest_id)
        if target_id is None:
            target_id, target_room_name = self._target_for_room(nearest_room)
        target_found = stable and target_id is not None and nearest_id == target_id
        waypoint = self._route_waypoint(nearest_id, target_id)
        ordered_wall = self._ordered_wall_decision(nearest_id, target_id) if stable else None

        if target_found:
            state = "target_found"
            action = "stop"
            route_role = "target"
            reason = "stable target tag matches requested target"
        elif ordered_wall is not None and ordered_wall.route_role == "ordered_wall_waypoint":
            state = "waypoint_visible"
            action = ordered_wall.action
            route_role = ordered_wall.route_role
            reason = ordered_wall.reason
        elif stable and waypoint is not None:
            state = "waypoint_visible"
            action = waypoint.action
            route_role = "waypoint"
            reason = "stable non-target tag is an explicit route waypoint"
        elif stable:
            state = "tag_visible"
            action = self.non_target_action
            route_role = "non_target"
            reason = "stable non-target tag is not an explicit route waypoint"
        else:
            state = "tag_visible"
            action = "continue_search"
            route_role = "target_candidate" if target_id is not None and nearest_id == target_id else "non_target_candidate"
            reason = "visible tag is not stable yet"

        status = self._base_status(state, action, msg)
        status.update({
            "nearest_tag_id": nearest_id,
            "nearest_room_name": nearest_room.room_name,
            "current_tag_id": nearest_id if stable else None,
            "current_room_name": nearest_room.room_name if stable else None,
            "target_tag_id": target_id,
            "target_room_name": target_room_name,
            "stable": stable,
            "stable_count": self._stable_count(nearest_id),
            "stable_frames_required": self.stable_frames,
            "selection_mode": nearest.selection_mode,
            "selection_metric": _round_or_none(nearest.selection_metric),
            "area_px": _round_or_none(nearest.area_px),
            "area_ratio": _round_or_none(nearest.area_ratio),
            "pose_distance_m": _round_or_none(nearest.pose_distance_m),
            "detection_confidence": _round_or_none(float(nearest.detection.detection_confidence)),
            "decoder_confidence": _round_or_none(float(nearest.detection.decoder_confidence)),
            "center_x": _round_or_none(float(nearest.detection.center_x)),
            "center_y": _round_or_none(float(nearest.detection.center_y)),
            "image_center_x": _round_or_none(float(msg.image_width) * 0.5),
            "center_error_px": _round_or_none(float(nearest.detection.center_x) - float(msg.image_width) * 0.5),
            "decode_status": str(nearest.detection.decode_status),
            "candidate_id": int(nearest.detection.candidate_id),
            "notes": nearest_room.notes,
            "route_policy_enabled": self.route_policy_enabled,
            "route_role": route_role,
            "is_target": route_role == "target",
            "is_waypoint": route_role in {"waypoint", "ordered_wall_waypoint"},
            "waypoint_action": waypoint.action if waypoint is not None else None,
            "waypoint_notes": waypoint.notes if waypoint is not None else "",
            "ordered_wall_tags": self.ordered_wall_tags,
            "ordered_wall_current_index": ordered_wall.current_index if ordered_wall is not None else self.ordered_wall_index.get(nearest_id),
            "ordered_wall_target_index": ordered_wall.target_index if ordered_wall is not None else self.ordered_wall_index.get(target_id),
            "ordered_wall_direction": ordered_wall.direction if ordered_wall is not None else self._ordered_wall_direction_or_none(nearest_id, target_id),
            "ordered_wall_route_step": ordered_wall.action if ordered_wall is not None else self._ordered_wall_route_step_or_none(nearest_id, target_id),
            "reason": reason,
        })
        return status

    def _base_status(
        self,
        state: str,
        proposed_action: str,
        msg: ArucoDetections | None = None,
    ) -> dict[str, Any]:
        if state not in VALID_STATES:
            raise ValueError(f"invalid navigation state: {state}")
        if proposed_action not in VALID_ACTIONS:
            raise ValueError(f"invalid proposed action: {proposed_action}")

        now_ns = self.get_clock().now().nanoseconds
        current_tag_id = self.current_tag_id if state not in {"stale", "searching", "no_detection"} else None
        status: dict[str, Any] = {
            "state": state,
            "proposed_action": proposed_action,
            "dry_run": self.dry_run,
            "detections_topic": self.detections_topic,
            "status_topic": self.status_topic,
            "nearest_tag_id": None,
            "nearest_room_name": None,
            "current_tag_id": current_tag_id,
            "current_room_name": self._room_name_or_none(current_tag_id),
            "target_tag_id": self.default_target_tag_id,
            "target_room_name": self._room_name_or_none(self.default_target_tag_id),
            "stable": False,
            "stable_count": 0,
            "stable_frames_required": self.stable_frames,
            "selection_mode": None,
            "selection_metric": None,
            "area_px": None,
            "area_ratio": None,
            "pose_distance_m": None,
            "center_x": None,
            "center_y": None,
            "image_center_x": None,
            "center_error_px": None,
            "detection_confidence": None,
            "decoder_confidence": None,
            "decode_status": None,
            "candidate_id": None,
            "message_age_ms": None,
            "decoded_count": 0,
            "detections_count": 0,
            "image_width": 0,
            "image_height": 0,
            "header_stamp_sec": None,
            "header_stamp_nanosec": None,
            "frame_id": "",
            "node_time_ns": now_ns,
            "route_policy_enabled": self.route_policy_enabled,
            "route_role": "none",
            "is_target": False,
            "is_waypoint": False,
            "waypoint_action": None,
            "waypoint_notes": "",
            "ordered_wall_tags": self.ordered_wall_tags,
            "ordered_wall_current_index": None,
            "ordered_wall_target_index": self.ordered_wall_index.get(self.default_target_tag_id),
            "ordered_wall_direction": None,
            "ordered_wall_route_step": None,
        }
        if msg is not None:
            stamp_ns = _stamp_ns(msg.header.stamp)
            status.update({
                "message_age_ms": _round_or_none((now_ns - stamp_ns) / 1_000_000.0),
                "decoded_count": sum(1 for det in msg.detections if bool(det.decoded) and int(det.id) >= 0),
                "detections_count": len(msg.detections),
                "image_width": int(msg.image_width),
                "image_height": int(msg.image_height),
                "header_stamp_sec": int(msg.header.stamp.sec),
                "header_stamp_nanosec": int(msg.header.stamp.nanosec),
                "frame_id": str(msg.header.frame_id),
            })
        return status

    def _publish_status(self, status: dict[str, Any]) -> None:
        self.status_count += 1
        self.last_status = status
        msg = String()
        msg.data = json.dumps(status, sort_keys=True, separators=(",", ":"))
        self.status_pub.publish(msg)

        if self.log_every_n_status > 0 and self.status_count % self.log_every_n_status == 0:
            self.get_logger().info(
                "Room decision: "
                f"state={status['state']}, action={status['proposed_action']}, "
                f"nearest={status.get('nearest_tag_id')}/{status.get('nearest_room_name')}, "
                f"current={status.get('current_tag_id')}/{status.get('current_room_name')}, "
                f"target={status.get('target_tag_id')}/{status.get('target_room_name')}, "
                f"route_role={status.get('route_role')}, "
                f"stable={status.get('stable')}, mode={status.get('selection_mode')}, "
                f"metric={status.get('selection_metric')}, dry_run={self.dry_run}"
            )

    def _message_age_state(self, msg: ArucoDetections) -> str:
        if msg.header.stamp.sec == 0 and msg.header.stamp.nanosec == 0:
            return "fresh"
        now_ns = self.get_clock().now().nanoseconds
        stamp_ns = _stamp_ns(msg.header.stamp)
        age_sec = (now_ns - stamp_ns) / 1_000_000_000.0
        if age_sec > self.max_detection_age_sec or age_sec < -self.max_detection_age_sec:
            return "stale"
        return "fresh"

    def _decoded_candidates(self, msg: ArucoDetections) -> list[Candidate]:
        return self._candidates_from_detections(
            msg,
            [
                det
                for det in msg.detections
                if bool(det.decoded) and int(det.id) >= 0
            ],
        )

    def _undecoded_candidates(self, msg: ArucoDetections) -> list[Candidate]:
        return self._candidates_from_detections(
            msg,
            [
                det
                for det in msg.detections
                if not bool(det.decoded) or int(det.id) < 0
            ],
        )

    def _candidates_from_detections(
        self,
        msg: ArucoDetections,
        detections: list[ArucoDetection],
    ) -> list[Candidate]:
        image_area = float(max(1, int(msg.image_width) * int(msg.image_height)))
        candidates: list[Candidate] = []
        for det in detections:
            area_px = _polygon_area(list(det.corners))
            pose_distance = _pose_distance_if_available(det)
            if pose_distance is not None:
                selection_mode = "pose_distance"
                selection_metric = pose_distance
            else:
                selection_mode = "marker_area"
                selection_metric = area_px
            candidates.append(
                Candidate(
                    detection=det,
                    area_px=area_px,
                    area_ratio=area_px / image_area,
                    pose_distance_m=pose_distance,
                    selection_metric=selection_metric,
                    selection_mode=selection_mode,
                )
            )
        return candidates

    def _select_nearest_candidate(self, candidates: list[Candidate]) -> Candidate:
        with_pose = [candidate for candidate in candidates if candidate.pose_distance_m is not None]
        if with_pose:
            return min(with_pose, key=lambda candidate: float(candidate.pose_distance_m))
        return max(candidates, key=lambda candidate: candidate.area_px)

    def _select_target_or_nearest_candidate(
        self,
        candidates: list[Candidate],
        target_id: int | None,
    ) -> Candidate:
        if target_id is not None:
            target_candidates = [candidate for candidate in candidates if int(candidate.detection.id) == target_id]
            if target_candidates:
                return self._select_nearest_candidate(target_candidates)
        return self._select_nearest_candidate(candidates)

    def _is_stable(self, tag_id: int) -> bool:
        if len(self.visible_history) < self.stable_frames:
            return False
        return all(item == tag_id for item in self.visible_history)

    def _reset_stability_if_gap_exceeded(self) -> None:
        if self.last_fresh_candidate_ros_ns is None or self.max_inter_detection_gap_sec <= 0.0:
            return
        now_ns = self.get_clock().now().nanoseconds
        gap_sec = (now_ns - self.last_fresh_candidate_ros_ns) / 1_000_000_000.0
        if gap_sec > self.max_inter_detection_gap_sec:
            self.visible_history.clear()
            self.current_tag_id = None

    def _stable_count(self, tag_id: int) -> int:
        count = 0
        for item in reversed(self.visible_history):
            if item != tag_id:
                break
            count += 1
        return count

    def _target_for_room(self, room: RoomTag) -> tuple[int | None, str | None]:
        if self.explicit_target_tag_id is not None:
            return self.explicit_target_tag_id, self._room_name_or_none(self.explicit_target_tag_id)
        target_id = room.target_tag_id
        if target_id is None:
            target_id = self.default_target_tag_id
        return target_id, self._room_name_or_none(target_id) if target_id is not None else room.target_room_name

    def _active_target(self) -> tuple[int | None, str | None]:
        if self.explicit_target_tag_id is not None:
            return self.explicit_target_tag_id, self._room_name_or_none(self.explicit_target_tag_id)
        if self.default_target_tag_id is not None:
            return self.default_target_tag_id, self._room_name_or_none(self.default_target_tag_id)
        return None, None

    def _route_waypoint(self, tag_id: int, target_id: int | None) -> RouteWaypoint | None:
        if not self.route_policy_enabled or target_id is None or tag_id == target_id:
            return None
        return self.routes.get(target_id, {}).get(tag_id)

    def _ordered_wall_decision(self, tag_id: int, target_id: int | None) -> OrderedWallDecision | None:
        if not self.route_policy_enabled or not self.ordered_wall_tags or target_id is None or tag_id == target_id:
            return None
        current_index = self.ordered_wall_index.get(tag_id)
        target_index = self.ordered_wall_index.get(target_id)
        if current_index is None or target_index is None:
            return None
        if current_index < target_index:
            return OrderedWallDecision(
                current_index=current_index,
                target_index=target_index,
                direction="right",
                action="move_right",
                route_role="ordered_wall_waypoint",
                reason="ordered wall route: current tag index is before target index",
            )
        if current_index > target_index:
            return OrderedWallDecision(
                current_index=current_index,
                target_index=target_index,
                direction="left",
                action="move_left",
                route_role="ordered_wall_waypoint",
                reason="ordered wall route: current tag index is after target index",
            )
        return OrderedWallDecision(
            current_index=current_index,
            target_index=target_index,
            direction="at_target",
            action="stop",
            route_role="target",
            reason="ordered wall route: current tag is the target",
        )

    def _ordered_wall_direction_or_none(self, tag_id: int, target_id: int | None) -> str | None:
        if not self.ordered_wall_tags:
            return None
        current_index = self.ordered_wall_index.get(tag_id)
        target_index = self.ordered_wall_index.get(target_id)
        if current_index is None:
            return "unknown_tag"
        if target_index is None:
            return "target_not_in_route"
        if current_index < target_index:
            return "right"
        if current_index > target_index:
            return "left"
        return "at_target"

    def _ordered_wall_route_step_or_none(self, tag_id: int, target_id: int | None) -> str | None:
        direction = self._ordered_wall_direction_or_none(tag_id, target_id)
        if direction == "right":
            return "move_right"
        if direction == "left":
            return "move_left"
        if direction == "at_target":
            return "stop"
        if direction == "unknown_tag":
            return "ignore_unknown"
        if direction == "target_not_in_route":
            return "preflight_failed"
        return None

    def _validate_ordered_wall_route(self) -> None:
        if not self.ordered_wall_tags:
            return
        if len(self.ordered_wall_tags) < 4:
            raise RuntimeError(
                "ordered_wall_tags route preflight failed: list length must be >= 4"
            )
        if len(set(self.ordered_wall_tags)) != len(self.ordered_wall_tags):
            raise RuntimeError(
                "ordered_wall_tags route preflight failed: duplicate tag IDs are not allowed"
            )
        target_id = self.default_target_tag_id
        if target_id is None or target_id not in self.ordered_wall_index:
            raise RuntimeError(
                "ordered_wall_tags route preflight failed: active target_tag_id must be present in ordered_wall_tags"
            )

    def _room_for_tag(self, tag_id: int) -> RoomTag:
        room = self.rooms.get(tag_id)
        if room is not None:
            return room
        return RoomTag(tag_id=tag_id, room_name=f"tag_{tag_id}", notes="tag is not in room config")

    def _room_name_or_none(self, tag_id: int | None) -> str | None:
        if tag_id is None or tag_id < 0:
            return None
        return self._room_for_tag(tag_id).room_name

    def _resolve_config_file(self) -> Path:
        value = str(self.get_parameter("config_file").value).strip()
        if value:
            return Path(value).expanduser()
        return Path(get_package_share_directory("room_navigation")) / "config" / "rooms.json"

    def _load_config(
        self,
        path: Path,
    ) -> tuple[dict[int, RoomTag], int | None, dict[int, dict[int, RouteWaypoint]], list[int]]:
        if not path.exists():
            self.get_logger().warning(f"room config file does not exist: {path}; using empty room map")
            return {}, None, {}, []
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        default_target = data.get("target_tag_id", data.get("default_target_tag_id"))
        ordered_wall_tags = [int(tag_id) for tag_id in data.get("ordered_wall_tags", [])]
        rooms: dict[int, RoomTag] = {}
        for item in data.get("tags", []):
            tag_id = int(item["id"])
            target_tag_id = item.get("target_tag_id", item.get("next_tag_id"))
            rooms[tag_id] = RoomTag(
                tag_id=tag_id,
                room_name=str(item.get("room_name", item.get("name", f"tag_{tag_id}"))),
                target_tag_id=int(target_tag_id) if target_tag_id is not None else None,
                target_room_name=item.get("target_room_name", item.get("next_room_name")),
                notes=str(item.get("notes", "")),
            )
        routes: dict[int, dict[int, RouteWaypoint]] = {}
        for route in data.get("routes", []):
            target_tag_id = int(route["target_tag_id"])
            waypoints: dict[int, RouteWaypoint] = {}
            for item in route.get("waypoints", []):
                waypoint_id = int(item["id"])
                action = _param_action(item.get("action", "continue_search"), VALID_ACTIONS, "continue_search")
                if action == "stop":
                    self.get_logger().warning(
                        f"route waypoint {waypoint_id} for target {target_tag_id} uses action=stop; "
                        "using continue_search instead"
                    )
                    action = "continue_search"
                waypoints[waypoint_id] = RouteWaypoint(
                    tag_id=waypoint_id,
                    action=action,
                    notes=str(item.get("notes", "")),
                )
            routes[target_tag_id] = waypoints
        return rooms, int(default_target) if default_target is not None else None, routes, ordered_wall_tags


def _polygon_area(corners: list[float]) -> float:
    if len(corners) != 8:
        return 0.0
    points = [(float(corners[i]), float(corners[i + 1])) for i in range(0, 8, 2)]
    area = 0.0
    for idx, (x1, y1) in enumerate(points):
        x2, y2 = points[(idx + 1) % len(points)]
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def _pose_distance_if_available(det: ArucoDetection) -> float | None:
    for name in ("pose_distance_m", "distance_m", "pose_z", "z"):
        if hasattr(det, name):
            value = getattr(det, name)
            try:
                distance = float(value)
            except (TypeError, ValueError):
                continue
            if math.isfinite(distance) and distance >= 0.0:
                return distance
    return None


def _stamp_ns(stamp) -> int:
    return int(stamp.sec) * 1_000_000_000 + int(stamp.nanosec)


def _round_or_none(value: float | None) -> float | None:
    if value is None:
        return None
    value = float(value)
    if not math.isfinite(value):
        return None
    return round(value, 6)


def _param_int(value: Any) -> int:
    return int(float(value))


def _param_float(value: Any) -> float:
    return float(value)


def _param_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _param_action(value: Any, valid_actions: set[str], default: str) -> str:
    action = str(value).strip()
    if action in valid_actions:
        return action
    return default


def main(args=None) -> None:
    rclpy.init(args=args)
    node = RoomTagNavigatorNode()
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

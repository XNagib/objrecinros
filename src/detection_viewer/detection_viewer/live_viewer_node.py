from __future__ import annotations

from collections import OrderedDict
from contextlib import suppress
import os
from typing import Any

import cv2
from cv_bridge import CvBridge
import numpy as np
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import Image

from perception_msgs.msg import ArucoDetections


WHITE = (245, 245, 245)
RED = (0, 0, 255)
COLORS = {
    "green": (0, 220, 0),
    "blue": (255, 80, 0),
    "magenta": (220, 0, 220),
    "orange": (0, 140, 255),
    "yellow": (0, 220, 255),
}


class DetectionLiveViewerNode(Node):
    def __init__(self) -> None:
        super().__init__("detection_live_viewer_node")

        self.declare_parameter("image_topic", "/camera/color/image_raw")
        self.declare_parameter("detections_topic", "/sut_aruconet/detections")
        self.declare_parameter("overlay_topic", "/detection/live_overlay")
        self.declare_parameter("detector_label", "SUT-ArUcoNet v1")
        self.declare_parameter("overlay_color", "green")
        self.declare_parameter("show_window", True)
        self.declare_parameter("window_name", "ObjRecInROS live detections")
        self.declare_parameter("max_detection_age_sec", 0.5, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("require_matching_stamp", True, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("detection_cache_size", 30, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("image_queue_depth", 1, ParameterDescriptor(dynamic_typing=True))

        self.image_topic = str(self.get_parameter("image_topic").value)
        self.detections_topic = str(self.get_parameter("detections_topic").value)
        self.overlay_topic = str(self.get_parameter("overlay_topic").value)
        self.detector_label = str(self.get_parameter("detector_label").value)
        self.overlay_color_name = str(self.get_parameter("overlay_color").value).lower()
        self.overlay_color = COLORS.get(self.overlay_color_name, COLORS["green"])
        self.show_window = _param_bool(self.get_parameter("show_window").value)
        self.window_name = str(self.get_parameter("window_name").value)
        self.max_detection_age_sec = float(self.get_parameter("max_detection_age_sec").value)
        self.require_matching_stamp = _param_bool(self.get_parameter("require_matching_stamp").value)
        self.detection_cache_size = int(self.get_parameter("detection_cache_size").value)
        self.image_queue_depth = int(self.get_parameter("image_queue_depth").value)

        if self.show_window and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            self.get_logger().warning("No DISPLAY/WAYLAND_DISPLAY found; disabling OpenCV window.")
            self.show_window = False

        self.bridge = CvBridge()
        self.latest_detections: ArucoDetections | None = None
        self.detections_by_stamp: OrderedDict[tuple[int, int, str], ArucoDetections] = OrderedDict()
        self.latest_frame: np.ndarray | None = None
        self.latest_image_msg: Image | None = None
        self.overlay_pub = self.create_publisher(Image, self.overlay_topic, 10)
        self.image_sub = self.create_subscription(
            Image,
            self.image_topic,
            self.image_callback,
            _image_qos(self.image_queue_depth),
        )
        self.det_sub = self.create_subscription(ArucoDetections, self.detections_topic, self.detections_callback, 10)

        self.get_logger().info(
            "Detection viewer started: "
            f"image_topic={self.image_topic}, detections_topic={self.detections_topic}, "
            f"overlay_topic={self.overlay_topic}, detector_label={self.detector_label}, "
            f"overlay_color={self.overlay_color_name}, show_window={self.show_window}, "
            f"require_matching_stamp={self.require_matching_stamp}, max_detection_age_sec={self.max_detection_age_sec}"
        )

    def detections_callback(self, msg: ArucoDetections) -> None:
        self.latest_detections = msg
        key = _header_key(msg.header)
        self.detections_by_stamp[key] = msg
        self.detections_by_stamp.move_to_end(key)
        while len(self.detections_by_stamp) > max(1, self.detection_cache_size):
            self.detections_by_stamp.popitem(last=False)
        self.render_overlay()

    def image_callback(self, msg: Image) -> None:
        self.latest_frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        self.latest_image_msg = msg
        self.render_overlay()

    def render_overlay(self) -> None:
        if self.latest_frame is None or self.latest_image_msg is None:
            return

        overlay = self.latest_frame.copy()
        image_key = _header_key(self.latest_image_msg.header)
        detections = self.detections_by_stamp.get(image_key)
        match_status = "exact" if detections is not None else "waiting"
        if detections is None and not self.require_matching_stamp:
            detections = self.latest_detections
            match_status = "latest" if detections is not None else "waiting"

        count = 0
        decoded_count = 0
        avg_det_conf = 0.0
        avg_dec_conf = 0.0
        age_sec = None
        if detections is not None:
            age_sec = _stamp_delta_sec(self.latest_image_msg, detections)
            if age_sec is None or abs(age_sec) <= self.max_detection_age_sec:
                visible_detections = list(detections.detections)
                count = len(visible_detections)
                decoded_count = sum(1 for det in visible_detections if bool(getattr(det, "decoded", det.id >= 0)))
                avg_det_conf, avg_dec_conf = _average_confidences(visible_detections)
                for det in visible_detections:
                    _draw_detection(overlay, det, self.detector_label, self.overlay_color)
            else:
                match_status = "stale"

        _draw_hud(
            overlay,
            self.detector_label,
            self.overlay_color_name,
            count,
            decoded_count,
            avg_det_conf,
            avg_dec_conf,
            age_sec,
            match_status,
        )

        overlay_msg = self.bridge.cv2_to_imgmsg(overlay, encoding="bgr8")
        overlay_msg.header = self.latest_image_msg.header
        self.overlay_pub.publish(overlay_msg)

        if self.show_window:
            try:
                cv2.imshow(self.window_name, overlay)
                cv2.waitKey(1)
            except cv2.error as exc:
                self.get_logger().error(f"OpenCV window failed; disabling show_window: {exc}")
                self.show_window = False


def _draw_detection(image: np.ndarray, det, detector_label: str, color: tuple[int, int, int]) -> None:  # noqa: ANN001
    pts = np.asarray(det.corners, dtype=np.float32).reshape(4, 2).astype(np.int32)
    cv2.polylines(image, [pts], True, color, 2, cv2.LINE_AA)
    center = tuple(np.mean(pts, axis=0).astype(int))
    decoded = bool(getattr(det, "decoded", det.id >= 0))
    det_conf = float(getattr(det, "detection_confidence", 0.0))
    dec_conf = float(getattr(det, "decoder_confidence", 0.0))
    if decoded and det.id >= 0:
        label = f"{detector_label} id={det.id}"
        center_color = color
    else:
        candidate_id = int(getattr(det, "candidate_id", -1))
        label = f"{detector_label} decode_error"
        if candidate_id >= 0:
            label += f" cand={candidate_id}"
        center_color = RED
    label += f" det={det_conf:.2f} dec={dec_conf:.2f}"
    cv2.circle(image, center, 3, center_color, -1, cv2.LINE_AA)
    cv2.putText(
        image,
        label,
        (max(0, center[0] - 150), max(18, center[1] - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        color,
        2,
        cv2.LINE_AA,
    )


def _average_confidences(detections: list) -> tuple[float, float]:  # noqa: ANN001
    if not detections:
        return 0.0, 0.0
    det_conf = float(np.mean([float(getattr(det, "detection_confidence", 0.0)) for det in detections]))
    dec_conf = float(np.mean([float(getattr(det, "decoder_confidence", 0.0)) for det in detections]))
    return det_conf, dec_conf


def _draw_hud(
    image: np.ndarray,
    detector_label: str,
    color_name: str,
    count: int,
    decoded_count: int,
    avg_det_conf: float,
    avg_dec_conf: float,
    age_sec: float | None,
    match_status: str,
) -> None:
    age_text = "n/a" if age_sec is None else f"{age_sec:.2f}s"
    lines = [
        "ObjRecInROS live overlay",
        f"{detector_label} detections={count} decoded={decoded_count} decode_error={count - decoded_count}",
        f"frame_match={match_status} stamp_delta={age_text}",
        f"avg_conf det={avg_det_conf:.2f} dec={avg_dec_conf:.2f}",
        f"{color_name}={detector_label}",
    ]
    y = 24
    for line in lines:
        cv2.putText(image, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(image, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, WHITE, 1, cv2.LINE_AA)
        y += 22


def _stamp_delta_sec(image_msg: Image, detections_msg: ArucoDetections) -> float | None:
    if detections_msg.header.stamp.sec == 0 and detections_msg.header.stamp.nanosec == 0:
        return None
    image_time = Time.from_msg(image_msg.header.stamp)
    detections_time = Time.from_msg(detections_msg.header.stamp)
    return (image_time - detections_time).nanoseconds / 1e9


def _header_key(header) -> tuple[int, int, str]:  # noqa: ANN001
    return (int(header.stamp.sec), int(header.stamp.nanosec), str(header.frame_id))


def _param_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _image_qos(depth: int) -> QoSProfile:
    return QoSProfile(
        history=HistoryPolicy.KEEP_LAST,
        depth=max(1, int(depth)),
        reliability=ReliabilityPolicy.BEST_EFFORT,
    )


def main(args=None) -> None:
    rclpy.init(args=args)
    node = DetectionLiveViewerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        with suppress(KeyboardInterrupt, Exception):
            node.destroy_node()
        with suppress(KeyboardInterrupt, Exception):
            cv2.destroyAllWindows()
        with suppress(KeyboardInterrupt, Exception):
            if rclpy.ok():
                rclpy.shutdown()

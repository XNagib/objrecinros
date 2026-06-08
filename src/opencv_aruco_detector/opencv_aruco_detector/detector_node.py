from __future__ import annotations

from contextlib import suppress
from typing import Any

import cv2
from cv_bridge import CvBridge
import numpy as np
import rclpy
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import Image

from perception_msgs.msg import ArucoDetection, ArucoDetections


class OpenCvArucoDetectorNode(Node):
    def __init__(self) -> None:
        super().__init__("opencv_aruco_detector_node")

        self.declare_parameter("image_topic", "/camera/color/image_raw")
        self.declare_parameter("debug_topic", "/opencv_aruco/debug_image")
        self.declare_parameter("detections_topic", "/opencv_aruco/detections")
        self.declare_parameter("dictionary", "DICT_4X4_1000")
        self.declare_parameter("use_aruco3", False, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("image_queue_depth", 1, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("log_every_n_frames", 10, ParameterDescriptor(dynamic_typing=True))

        self.image_topic = str(self.get_parameter("image_topic").value)
        self.debug_topic = str(self.get_parameter("debug_topic").value)
        self.detections_topic = str(self.get_parameter("detections_topic").value)
        self.dictionary_name = str(self.get_parameter("dictionary").value)
        self.use_aruco3 = _param_bool(self.get_parameter("use_aruco3").value)
        self.image_queue_depth = _param_int(self.get_parameter("image_queue_depth").value)
        self.log_every_n_frames = _param_int(self.get_parameter("log_every_n_frames").value)

        self.bridge = CvBridge()
        self.dictionary = self._make_dictionary(self.dictionary_name)
        self.detector = self._make_detector(self.dictionary, self.use_aruco3)
        self.debug_pub = self.create_publisher(Image, self.debug_topic, 10)
        self.detections_pub = self.create_publisher(ArucoDetections, self.detections_topic, 10)
        self.sub = self.create_subscription(
            Image,
            self.image_topic,
            self.image_callback,
            _image_qos(self.image_queue_depth),
        )

        self.frame_count = 0
        self.get_logger().info(
            "OpenCV ArUco detector started: "
            f"image_topic={self.image_topic}, detections_topic={self.detections_topic}, "
            f"debug_topic={self.debug_topic}, dictionary={self.dictionary_name}, use_aruco3={self.use_aruco3}"
        )

    def _make_dictionary(self, name: str):
        if not hasattr(cv2, "aruco"):
            raise RuntimeError("OpenCV ArUco module is not available in this environment")
        if not hasattr(cv2.aruco, name):
            raise ValueError(f"Unknown OpenCV ArUco dictionary: {name}")
        return cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, name))

    def _make_detector(self, dictionary, use_aruco3: bool):  # noqa: ANN001
        if not hasattr(cv2.aruco, "ArucoDetector"):
            if use_aruco3:
                self.get_logger().warning("OpenCV ArucoDetector API unavailable; falling back to detectMarkers.")
            return None
        params = cv2.aruco.DetectorParameters()
        if hasattr(params, "useAruco3Detection"):
            params.useAruco3Detection = bool(use_aruco3)
        elif use_aruco3:
            self.get_logger().warning("OpenCV useAruco3Detection parameter unavailable; using standard ArUco.")
        return cv2.aruco.ArucoDetector(dictionary, params)

    def image_callback(self, msg: Image) -> None:
        self.frame_count += 1
        callback_start = self.get_clock().now()
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        debug = frame.copy()
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if self.detector is not None:
            corners, ids, _ = self.detector.detectMarkers(gray)
        else:
            corners, ids, _ = cv2.aruco.detectMarkers(gray, self.dictionary)
        after_detect = self.get_clock().now()

        detect_ms = (after_detect - callback_start).nanoseconds / 1e6
        end_to_end_ms = _end_to_end_ms(after_detect, msg)
        detections_msg = ArucoDetections()
        detections_msg.header = msg.header
        detections_msg.image_width = int(frame.shape[1])
        detections_msg.image_height = int(frame.shape[0])

        ids_list: list[int] = []
        if ids is not None and len(ids) > 0:
            cv2.aruco.drawDetectedMarkers(debug, corners, ids)
            for marker_corners, marker_id in zip(corners, ids):
                marker_id_int = int(marker_id[0])
                ids_list.append(marker_id_int)
                pts = marker_corners[0].astype(np.float32)
                center = np.mean(pts, axis=0)

                det = ArucoDetection()
                det.header = msg.header
                det.id = marker_id_int
                det.decoded = True
                det.decode_status = "decoded"
                det.candidate_id = marker_id_int
                det.hamming_distance = 0
                det.detection_confidence = 1.0
                det.decoder_confidence = 1.0
                det.detect_ms = float(detect_ms)
                det.callback_ms = 0.0
                det.end_to_end_ms = float(end_to_end_ms)
                det.center_x = float(center[0])
                det.center_y = float(center[1])
                det.corners = pts.flatten().tolist()
                detections_msg.detections.append(det)

        callback_ms = (self.get_clock().now() - callback_start).nanoseconds / 1e6
        for det in detections_msg.detections:
            det.callback_ms = float(callback_ms)

        self.detections_pub.publish(detections_msg)
        _draw_debug_hud(debug, self._detector_label(), ids_list, detect_ms, callback_ms, end_to_end_ms)
        debug_msg = self.bridge.cv2_to_imgmsg(debug, encoding="bgr8")
        debug_msg.header = msg.header
        self.debug_pub.publish(debug_msg)

        if self.log_every_n_frames > 0 and self.frame_count % self.log_every_n_frames == 0:
            log_prefix = "OpenCV ArUco3 frame " if self.use_aruco3 else "OpenCV ArUco frame "
            self.get_logger().info(
                log_prefix +
                f"{self.frame_count}: published={len(detections_msg.detections)}, decoded={len(ids_list)}, "
                f"ids={ids_list}, detect_ms={detect_ms:.1f}, callback_ms={callback_ms:.1f}, "
                f"end_to_end_ms={end_to_end_ms:.1f}"
            )

    def _detector_label(self) -> str:
        return "OpenCV ArUco3" if self.use_aruco3 else "OpenCV ArUco"


def _draw_debug_hud(
    image: np.ndarray,
    detector_label: str,
    ids_list: list[int],
    detect_ms: float,
    callback_ms: float,
    end_to_end_ms: float,
) -> None:
    ids_text = ",".join(map(str, ids_list)) if ids_list else "none"
    lines = [
        detector_label,
        f"ids={ids_text}",
        f"detect={detect_ms:.1f}ms callback={callback_ms:.1f}ms e2e={end_to_end_ms:.1f}ms",
    ]
    y = 24
    for line in lines:
        cv2.putText(image, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(image, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        y += 22


def _end_to_end_ms(now, msg: Image) -> float:
    if msg.header.stamp.sec == 0 and msg.header.stamp.nanosec == 0:
        return 0.0
    return (now - Time.from_msg(msg.header.stamp)).nanoseconds / 1e6


def _param_int(value: Any) -> int:
    return int(float(value))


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
    node = OpenCvArucoDetectorNode()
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

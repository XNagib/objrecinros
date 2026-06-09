from __future__ import annotations

from contextlib import suppress
from pathlib import Path
import time
from typing import Any

from ament_index_python.packages import get_package_share_directory
import cv2
from cv_bridge import CvBridge
import numpy as np
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import Image

from perception_msgs.msg import ArucoDetection, ArucoDetections
from sut_aruconet import SUTArUcoNet


GREEN = (0, 220, 0)
RED = (0, 0, 255)


class SutArucoNetDetectorNode(Node):
    def __init__(self) -> None:
        super().__init__("sut_aruconet_detector_node")

        self.declare_parameter("image_topic", "/camera/color/image_raw")
        self.declare_parameter("detections_topic", "/sut_aruconet/detections")
        self.declare_parameter("debug_topic", "/sut_aruconet/debug_image")
        self.declare_parameter("model_dir", "")
        self.declare_parameter("dictionary", "4x4_1000")
        self.declare_parameter("device", "0", ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("imgsz", 416)
        self.declare_parameter("conf", 0.25)
        self.declare_parameter("iou", 0.5)
        self.declare_parameter("max_hamming", 0)
        self.declare_parameter("marker_size", 0.0)
        self.declare_parameter("publish_decode_failures", True)
        self.declare_parameter("image_queue_depth", 1)
        self.declare_parameter("image_reliability", "best_effort")
        self.declare_parameter("log_every_n_frames", 10)

        self.image_topic = str(self.get_parameter("image_topic").value)
        self.detections_topic = str(self.get_parameter("detections_topic").value)
        self.debug_topic = str(self.get_parameter("debug_topic").value)
        self.dictionary = str(self.get_parameter("dictionary").value)
        self.device = str(self.get_parameter("device").value)
        self.imgsz = _param_int(self.get_parameter("imgsz").value)
        self.conf = _param_float(self.get_parameter("conf").value)
        self.iou = _param_float(self.get_parameter("iou").value)
        self.max_hamming = _param_int(self.get_parameter("max_hamming").value)
        self.marker_size = _param_float(self.get_parameter("marker_size").value)
        self.publish_decode_failures = _param_bool(self.get_parameter("publish_decode_failures").value)
        self.image_queue_depth = _param_int(self.get_parameter("image_queue_depth").value)
        self.image_reliability = str(self.get_parameter("image_reliability").value)
        self.log_every_n_frames = _param_int(self.get_parameter("log_every_n_frames").value)

        model_dir_param = str(self.get_parameter("model_dir").value)
        self.model_dir = Path(model_dir_param) if model_dir_param else _default_model_dir()
        if not self.model_dir.exists():
            raise FileNotFoundError(f"SUT-ArUcoNet model_dir does not exist: {self.model_dir}")

        self.bridge = CvBridge()
        self.model = SUTArUcoNet(self.model_dir, device=self.device)
        self.cuda_available, self.gpu_name = _torch_cuda_status()
        self.detections_pub = self.create_publisher(ArucoDetections, self.detections_topic, 10)
        self.debug_pub = self.create_publisher(Image, self.debug_topic, 10)
        self.frame_count = 0
        self.subscription = self.create_subscription(
            Image,
            self.image_topic,
            self.image_callback,
            _image_qos(self.image_queue_depth, self.image_reliability),
        )

        self.get_logger().info(
            "SUT-ArUcoNet detector started: "
            f"image_topic={self.image_topic}, detections_topic={self.detections_topic}, "
            f"debug_topic={self.debug_topic}, model_dir={self.model_dir}, device={self.device}, "
            f"actual_torch_device={self.model.torch_device}, actual_yolo_device={self.model.yolo_device}, "
            f"torch.cuda.is_available()={self.cuda_available}, gpu={self.gpu_name}, "
            f"dictionary={self.dictionary}, conf={self.conf}, iou={self.iou}, "
            f"imgsz={self.imgsz}, max_hamming={self.max_hamming}, "
            f"image_reliability={self.image_reliability}, image_queue_depth={self.image_queue_depth}"
        )

    def image_callback(self, msg: Image) -> None:
        self.frame_count += 1
        callback_start = self.get_clock().now()
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        overlay = frame.copy()

        try:
            result = self.model.detect_image(
                frame,
                dictionary=self.dictionary,
                imgsz=self.imgsz,
                conf=self.conf,
                iou=self.iou,
                max_hamming=self.max_hamming,
                marker_size=self.marker_size,
            )
        except Exception as exc:
            self.get_logger().error(f"SUT-ArUcoNet inference failed: {exc}")
            return

        detect_ms = float(result.get("runtime_ms", {}).get("total", 0.0))
        detections_msg = ArucoDetections()
        detections_msg.header = msg.header
        detections_msg.image_width = int(frame.shape[1])
        detections_msg.image_height = int(frame.shape[0])

        end_to_end_ms = _end_to_end_ms(self.get_clock().now(), msg)
        for marker in result.get("markers", []):
            decoded = bool(marker.get("decoded", marker.get("id") is not None))
            if not decoded and not self.publish_decode_failures:
                continue
            corners = _marker_corners(marker)
            if corners is None:
                continue
            marker_id = _decoded_marker_id(marker) if decoded else -1
            candidate_id = _candidate_id(marker)
            det = ArucoDetection()
            det.header = msg.header
            det.id = marker_id
            det.decoded = decoded
            det.decode_status = str(marker.get("decode_status", "decoded" if decoded else "decode_failed"))
            det.candidate_id = candidate_id
            det.hamming_distance = _hamming_distance(marker)
            det.detection_confidence = _marker_float(marker, "detection_confidence")
            det.decoder_confidence = _marker_float(marker, "decoder_confidence")
            det.detect_ms = detect_ms
            det.end_to_end_ms = float(end_to_end_ms)
            det.callback_ms = 0.0
            center = np.mean(corners, axis=0)
            det.center_x = float(center[0])
            det.center_y = float(center[1])
            det.corners = corners.astype(np.float32).flatten().tolist()
            detections_msg.detections.append(det)
            _draw_marker(overlay, corners, marker, marker_id, candidate_id)

        callback_ms = (self.get_clock().now() - callback_start).nanoseconds / 1e6
        for det in detections_msg.detections:
            det.callback_ms = float(callback_ms)

        _draw_hud(overlay, result, callback_ms, len(detections_msg.detections))
        self.detections_pub.publish(detections_msg)
        debug_msg = self.bridge.cv2_to_imgmsg(overlay, encoding="bgr8")
        debug_msg.header = msg.header
        self.debug_pub.publish(debug_msg)

        if self.log_every_n_frames > 0 and self.frame_count % self.log_every_n_frames == 0:
            decoded_count = sum(1 for det in detections_msg.detections if det.decoded)
            avg_det_conf, avg_dec_conf = _average_confidences(detections_msg.detections)
            self.get_logger().info(
                "SUT frame "
                f"{self.frame_count}: raw_boxes={int(result.get('detections', 0))}, "
                f"published={len(detections_msg.detections)}, decoded={decoded_count}, "
                f"decode_failed={len(detections_msg.detections) - decoded_count}, "
                f"avg_det_conf={avg_det_conf:.2f}, avg_dec_conf={avg_dec_conf:.2f}, total_ms={detect_ms:.1f}, "
                f"callback_ms={callback_ms:.1f}, end_to_end_ms={end_to_end_ms:.1f}"
            )


def _default_model_dir() -> Path:
    share = Path(get_package_share_directory("sut_aruconet_detector"))
    return share / "models" / "SUT-ArUcoNet-v1"


def _marker_corners(marker: dict[str, Any]) -> np.ndarray | None:
    corners = marker.get("corners") or marker.get("geometric_corners")
    if corners is None:
        return None
    arr = np.asarray(corners, dtype=np.float32).reshape(-1, 2)
    if arr.shape != (4, 2):
        return None
    return arr


def _decoded_marker_id(marker: dict[str, Any]) -> int:
    value = marker.get("id")
    return int(value) if value is not None else -1


def _candidate_id(marker: dict[str, Any]) -> int:
    value = marker.get("candidate_id")
    return int(value) if value is not None else -1


def _hamming_distance(marker: dict[str, Any]) -> int:
    value = marker.get("hamming_distance")
    return int(value) if value is not None else -1


def _marker_float(marker: dict[str, Any], key: str) -> float:
    value = marker.get(key)
    return float(value) if value is not None else 0.0


def _average_confidences(detections: list[ArucoDetection]) -> tuple[float, float]:
    if not detections:
        return 0.0, 0.0
    det_conf = float(np.mean([det.detection_confidence for det in detections]))
    dec_conf = float(np.mean([det.decoder_confidence for det in detections]))
    return det_conf, dec_conf


def _draw_marker(
    image: np.ndarray,
    corners: np.ndarray,
    marker: dict[str, Any],
    marker_id: int,
    candidate_id: int,
) -> None:
    pts = corners.astype(np.int32)
    cv2.polylines(image, [pts], True, GREEN, 2, cv2.LINE_AA)
    center = tuple(np.mean(pts, axis=0).astype(int))
    decoded = bool(marker.get("decoded", marker.get("id") is not None))
    det_conf = _marker_float(marker, "detection_confidence")
    dec_conf = _marker_float(marker, "decoder_confidence")
    if decoded:
        label = f"SUT id={marker_id}"
    else:
        label = "SUT decode_error"
        if candidate_id >= 0:
            label += f" cand={candidate_id}"
    label += f" det={det_conf:.2f} dec={dec_conf:.2f}"
    cv2.circle(image, center, 3, GREEN if decoded else RED, -1, cv2.LINE_AA)
    cv2.putText(
        image,
        label,
        (max(0, center[0] - 90), max(18, center[1] - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        GREEN,
        2,
        cv2.LINE_AA,
    )


def _draw_hud(image: np.ndarray, result: dict[str, Any], callback_ms: float, published_count: int) -> None:
    runtime = result.get("runtime_ms", {})
    lines = [
        "SUT-ArUcoNet v1",
        f"detections={result.get('detections', 0)} published={published_count}",
        f"detector={float(runtime.get('detector', 0.0)):.1f}ms total={float(runtime.get('total', 0.0)):.1f}ms callback={callback_ms:.1f}ms",
        "green=SUT-ArUcoNet v1",
    ]
    y = 24
    for line in lines:
        cv2.putText(image, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(image, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (245, 245, 245), 1, cv2.LINE_AA)
        y += 22


def _end_to_end_ms(now, msg: Image) -> float:
    if msg.header.stamp.sec == 0 and msg.header.stamp.nanosec == 0:
        return 0.0
    return (now - Time.from_msg(msg.header.stamp)).nanoseconds / 1e6


def _param_int(value: Any) -> int:
    return int(float(value))


def _param_float(value: Any) -> float:
    return float(value)


def _param_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _image_qos(depth: int, reliability: str) -> QoSProfile:
    reliability_value = ReliabilityPolicy.RELIABLE
    if str(reliability).strip().lower() in {"best_effort", "besteffort", "best-effort"}:
        reliability_value = ReliabilityPolicy.BEST_EFFORT
    return QoSProfile(
        history=HistoryPolicy.KEEP_LAST,
        depth=max(1, int(depth)),
        reliability=reliability_value,
    )


def _torch_cuda_status() -> tuple[bool, str]:
    try:
        import torch

        available = bool(torch.cuda.is_available())
        name = torch.cuda.get_device_name(0) if available else "none"
        return available, name
    except Exception as exc:  # noqa: BLE001
        return False, f"unavailable: {exc}"


def main(args=None) -> None:
    rclpy.init(args=args)
    node = SutArucoNetDetectorNode()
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

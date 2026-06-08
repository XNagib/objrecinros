from __future__ import annotations

from contextlib import suppress
from pathlib import Path
from typing import Any

from ament_index_python.packages import get_package_share_directory
import cv2
from cv_bridge import CvBridge
import numpy as np
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image

from perception_msgs.msg import ArucoDetections

from .common import (
    COLORS,
    draw_detection,
    draw_hud,
    end_to_end_ms,
    image_qos,
    make_detection,
    param_float,
    param_int,
)


class DeepArucoDetectorNode(Node):
    def __init__(self) -> None:
        super().__init__("deeparuco_detector_node")

        self.declare_parameter("image_topic", "/camera/color/image_raw")
        self.declare_parameter("debug_topic", "/deeparuco/debug_image")
        self.declare_parameter("detections_topic", "/deeparuco/detections")
        self.declare_parameter("device", "auto", ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("model_root", "")
        self.declare_parameter("dictionary", "DICT_4X4_1000")
        self.declare_parameter("imgsz", 640, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("conf", 0.03, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("iou", 0.5, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("padding", 0.2, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("image_queue_depth", 1, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("log_every_n_frames", 10, ParameterDescriptor(dynamic_typing=True))

        self.image_topic = str(self.get_parameter("image_topic").value)
        self.debug_topic = str(self.get_parameter("debug_topic").value)
        self.detections_topic = str(self.get_parameter("detections_topic").value)
        self.device_param = str(self.get_parameter("device").value)
        self.model_root = self._resolve_model_root(str(self.get_parameter("model_root").value))
        self.dictionary = str(self.get_parameter("dictionary").value)
        self.imgsz = param_int(self.get_parameter("imgsz").value)
        self.conf = param_float(self.get_parameter("conf").value)
        self.iou = param_float(self.get_parameter("iou").value)
        self.padding = param_float(self.get_parameter("padding").value)
        self.image_queue_depth = param_int(self.get_parameter("image_queue_depth").value)
        self.log_every_n_frames = param_int(self.get_parameter("log_every_n_frames").value)

        self.bridge = CvBridge()
        self.detector, self.yolo_device = self._load_detector()
        self.cuda_available, self.gpu_name = _torch_cuda_status()
        self._validate_aux_models()
        self.frame_count = 0
        self.debug_pub = self.create_publisher(Image, self.debug_topic, 10)
        self.detections_pub = self.create_publisher(ArucoDetections, self.detections_topic, 10)
        self.sub = self.create_subscription(
            Image,
            self.image_topic,
            self.image_callback,
            image_qos(self.image_queue_depth),
        )

        self.get_logger().info(
            "DeepArUco++ detector started: "
            f"image_topic={self.image_topic}, detections_topic={self.detections_topic}, "
            f"debug_topic={self.debug_topic}, model_root={self.model_root}, "
            f"device={self.device_param}->{self.yolo_device}, "
            f"torch.cuda.is_available()={self.cuda_available}, gpu={self.gpu_name}, "
            f"dictionary={self.dictionary}, "
            "mode=detection_only_for_DICT_4X4_1000"
        )

    def _resolve_model_root(self, model_root: str) -> Path:
        if model_root.strip():
            return Path(model_root).expanduser().resolve()
        share_dir = Path(get_package_share_directory("external_model_detectors"))
        return share_dir / "vendor" / "deeparuco"

    def _resolve_yolo_device(self) -> str:
        import torch

        requested = self.device_param.strip().lower()
        if requested in {"auto", ""}:
            return "0" if torch.cuda.is_available() else "cpu"
        if requested.startswith("cuda:"):
            return requested.split(":", 1)[1]
        return requested

    def _load_detector(self):  # noqa: ANN201
        from ultralytics import YOLO

        model_path = self.model_root / "models" / "det_luma_bc_n.pt"
        if not model_path.exists():
            raise FileNotFoundError(f"DeepArUco++ detector model not found: {model_path}")
        yolo_device = self._resolve_yolo_device()
        return YOLO(str(model_path)), yolo_device

    def _validate_aux_models(self) -> None:
        regressor = self.model_root / "models" / "reg_hmap_8.h5"
        decoder = self.model_root / "models" / "dec_new.h5"
        missing = [str(path) for path in (regressor, decoder) if not path.exists()]
        if missing:
            self.get_logger().warning(f"DeepArUco++ auxiliary model files missing: {missing}")
        if self.dictionary in {"DICT_4X4_1000", "4x4_1000"}:
            self.get_logger().warning(
                "DeepArUco++ publishes detection/corner proposals only for DICT_4X4_1000; "
                "decoded=false and id=-1 are intentional until a validated 4x4 decoder is added."
            )

    def image_callback(self, msg: Image) -> None:
        self.frame_count += 1
        callback_start = self.get_clock().now()
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        debug = frame.copy()

        results = self.detector.predict(
            source=frame,
            imgsz=self.imgsz,
            conf=self.conf,
            iou=self.iou,
            device=self.yolo_device,
            verbose=False,
        )
        after_detect = self.get_clock().now()
        detect_ms = (after_detect - callback_start).nanoseconds / 1e6
        end_ms = end_to_end_ms(after_detect, msg)

        detections_msg = ArucoDetections()
        detections_msg.header = msg.header
        detections_msg.image_width = int(frame.shape[1])
        detections_msg.image_height = int(frame.shape[0])

        boxes = results[0].boxes if results else None
        if boxes is not None and len(boxes) > 0:
            xyxy = boxes.xyxy.detach().cpu().numpy()
            confs = boxes.conf.detach().cpu().numpy()
            for box, score in zip(xyxy, confs):
                corners = self._box_to_corners(box, frame.shape[1], frame.shape[0])
                detections_msg.detections.append(make_detection(
                    msg=msg,
                    corners=corners,
                    marker_id=-1,
                    decoded=False,
                    decode_status="deeparuco_detection_only_no_validated_4x4_decoder",
                    candidate_id=-1,
                    hamming_distance=-1,
                    detection_confidence=float(score),
                    decoder_confidence=0.0,
                    detect_ms=detect_ms,
                    callback_ms=0.0,
                    end_to_end_ms_value=end_ms,
                ))

        callback_ms = (self.get_clock().now() - callback_start).nanoseconds / 1e6
        for det in detections_msg.detections:
            det.callback_ms = float(callback_ms)
            draw_detection(debug, det, "DeepArUco++", COLORS["deeparuco"])

        self.detections_pub.publish(detections_msg)
        draw_hud(debug, "DeepArUco++", len(detections_msg.detections), 0, detect_ms, callback_ms, end_ms)
        debug_msg = self.bridge.cv2_to_imgmsg(debug, encoding="bgr8")
        debug_msg.header = msg.header
        self.debug_pub.publish(debug_msg)

        if self.log_every_n_frames > 0 and self.frame_count % self.log_every_n_frames == 0:
            self.get_logger().info(
                "DeepArUco++ frame "
                f"{self.frame_count}: published={len(detections_msg.detections)}, decoded=0, "
                f"detect_ms={detect_ms:.1f}, callback_ms={callback_ms:.1f}, end_to_end_ms={end_ms:.1f}"
            )

    def _box_to_corners(self, box: Any, width: int, height: int) -> np.ndarray:
        x1, y1, x2, y2 = [float(value) for value in box]
        pad_x = (x2 - x1) * max(0.0, self.padding)
        pad_y = (y2 - y1) * max(0.0, self.padding)
        x1 = np.clip(x1 - pad_x, 0, width - 1)
        y1 = np.clip(y1 - pad_y, 0, height - 1)
        x2 = np.clip(x2 + pad_x, 0, width - 1)
        y2 = np.clip(y2 + pad_y, 0, height - 1)
        return np.asarray([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], dtype=np.float32)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = DeepArucoDetectorNode()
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


def _torch_cuda_status() -> tuple[bool, str]:
    try:
        import torch

        available = bool(torch.cuda.is_available())
        name = torch.cuda.get_device_name(0) if available else "none"
        return available, name
    except Exception as exc:  # noqa: BLE001
        return False, f"unavailable: {exc}"

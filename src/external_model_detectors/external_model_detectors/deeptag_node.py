from __future__ import annotations

from contextlib import suppress
import hashlib
import importlib.util
from pathlib import Path
import sys
import time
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
    normalize_corners,
    param_bool,
    param_float,
    param_int,
)


EXPECTED_DEEPTAG_ADAPTER_SHA256 = "fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2"
EXPECTED_OPENCV_4X4_CODEBOOK_SHA256 = "7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb"


class DeepTagDetectorNode(Node):
    def __init__(self) -> None:
        super().__init__("deeptag_detector_node")

        self.declare_parameter("image_topic", "/camera/color/image_raw")
        self.declare_parameter("debug_topic", "/deeptag/debug_image")
        self.declare_parameter("detections_topic", "/deeptag/detections")
        self.declare_parameter("device", "auto", ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("model_root", "")
        self.declare_parameter("dictionary", "DICT_4X4_1000")
        self.declare_parameter("hamming_dist", 0, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("min_center_score", 0.2, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("min_corner_score", 0.2, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("batch_size_stg2", 4, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("stg2_iter_num", 2, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("detect_scale", "", ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("marker_size", 0.05, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("image_queue_depth", 1, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("log_every_n_frames", 10, ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter("suppress_vendor_output", True, ParameterDescriptor(dynamic_typing=True))

        self.image_topic = str(self.get_parameter("image_topic").value)
        self.debug_topic = str(self.get_parameter("debug_topic").value)
        self.detections_topic = str(self.get_parameter("detections_topic").value)
        self.device_param = str(self.get_parameter("device").value)
        self.model_root = self._resolve_model_root(str(self.get_parameter("model_root").value))
        self.dictionary = str(self.get_parameter("dictionary").value)
        self.hamming_dist = param_int(self.get_parameter("hamming_dist").value)
        self.min_center_score = param_float(self.get_parameter("min_center_score").value)
        self.min_corner_score = param_float(self.get_parameter("min_corner_score").value)
        self.batch_size_stg2 = param_int(self.get_parameter("batch_size_stg2").value)
        self.stg2_iter_num = param_int(self.get_parameter("stg2_iter_num").value)
        self.detect_scale = _optional_float(self.get_parameter("detect_scale").value)
        self.marker_size = param_float(self.get_parameter("marker_size").value)
        self.image_queue_depth = param_int(self.get_parameter("image_queue_depth").value)
        self.log_every_n_frames = param_int(self.get_parameter("log_every_n_frames").value)
        self.suppress_vendor_output = param_bool(self.get_parameter("suppress_vendor_output").value)

        self.bridge = CvBridge()
        self.runner, self.torch_device, self.adapter_path, self.codebook_path = self._load_runner()
        self.cuda_available, self.gpu_name = _torch_cuda_status()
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
            "DeepTag detector started: "
            f"image_topic={self.image_topic}, detections_topic={self.detections_topic}, "
            f"debug_topic={self.debug_topic}, model_root={self.model_root}, "
            f"device={self.device_param}->{self.torch_device}, "
            f"torch.cuda.is_available()={self.cuda_available}, gpu={self.gpu_name}, "
            f"dictionary={self.dictionary}, "
            f"hamming_dist={self.hamming_dist}, adapter={self.adapter_path}, codebook={self.codebook_path}"
        )

    def _resolve_model_root(self, model_root: str) -> Path:
        if model_root.strip():
            return Path(model_root).expanduser().resolve()
        share_dir = Path(get_package_share_directory("external_model_detectors"))
        return share_dir / "vendor" / "deeptag"

    def _load_runner(self):  # noqa: ANN201
        if self.dictionary not in {"DICT_4X4_1000", "4x4_1000"}:
            raise ValueError(f"DeepTag robot wrapper currently supports DICT_4X4_1000 only, got {self.dictionary}")

        share_dir = Path(get_package_share_directory("external_model_detectors"))
        adapter_path = share_dir / "adapters" / "export_deeptag_predictions.py"
        codebook_path = self.model_root / "codebook" / "opencv_dict_4x4_1000.txt"
        _verify_sha256(adapter_path, EXPECTED_DEEPTAG_ADAPTER_SHA256, "DeepTag adapter")
        _verify_sha256(codebook_path, EXPECTED_OPENCV_4X4_CODEBOOK_SHA256, "DeepTag OpenCV 4x4 codebook")
        runner_cls = _load_deeptag_runner_class(adapter_path)
        runner = runner_cls(
            self.model_root,
            "aruco",
            codebook_path,
            self.hamming_dist,
            _adapter_device_arg(self.device_param),
            not self.suppress_vendor_output,
        )
        return runner, runner.device, adapter_path, codebook_path

    def image_callback(self, msg: Image) -> None:
        self.frame_count += 1
        callback_start = self.get_clock().now()
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        debug = frame.copy()
        start_perf = time.perf_counter()

        try:
            predictions = self.runner.predict(frame, self.detect_scale)
        except Exception as exc:
            self.get_logger().error(f"DeepTag inference failed on frame {self.frame_count}: {exc}")
            predictions = []
        after_detect = self.get_clock().now()

        detect_ms = (time.perf_counter() - start_perf) * 1000.0
        end_ms = end_to_end_ms(after_detect, msg)
        detections_msg = ArucoDetections()
        detections_msg.header = msg.header
        detections_msg.image_width = int(frame.shape[1])
        detections_msg.image_height = int(frame.shape[0])

        for prediction in predictions:
            corners = normalize_corners(prediction.get("corners"))
            if corners is None:
                continue
            marker_id_value = prediction.get("id")
            id_valid = bool(prediction.get("id_valid", False)) and marker_id_value is not None
            marker_id = int(marker_id_value) if id_valid else -1
            candidate_id = int(marker_id_value) if marker_id_value is not None else -1
            hamming_distance = prediction.get("hamming_distance")
            detector_confidence = prediction.get("detector_confidence")
            if detector_confidence is None:
                detector_confidence = prediction.get("confidence", 0.0)
            detections_msg.detections.append(make_detection(
                msg=msg,
                corners=corners,
                marker_id=marker_id,
                decoded=id_valid,
                decode_status="decoded" if id_valid else "deeptag_decode_failed",
                candidate_id=candidate_id,
                hamming_distance=int(hamming_distance) if hamming_distance is not None else -1,
                detection_confidence=float(detector_confidence or 0.0),
                decoder_confidence=float(prediction.get("decoder_confidence") or 0.0),
                detect_ms=detect_ms,
                callback_ms=0.0,
                end_to_end_ms_value=end_ms,
            ))

        callback_ms = (self.get_clock().now() - callback_start).nanoseconds / 1e6
        for det in detections_msg.detections:
            det.callback_ms = float(callback_ms)
            draw_detection(debug, det, "DeepTag", COLORS["deeptag"])

        self.detections_pub.publish(detections_msg)
        decoded_count = sum(1 for det in detections_msg.detections if det.decoded)
        draw_hud(debug, "DeepTag", len(detections_msg.detections), decoded_count, detect_ms, callback_ms, end_ms)
        debug_msg = self.bridge.cv2_to_imgmsg(debug, encoding="bgr8")
        debug_msg.header = msg.header
        self.debug_pub.publish(debug_msg)

        if self.log_every_n_frames > 0 and self.frame_count % self.log_every_n_frames == 0:
            self.get_logger().info(
                "DeepTag frame "
                f"{self.frame_count}: published={len(detections_msg.detections)}, decoded={decoded_count}, "
                f"detect_ms={detect_ms:.1f}, callback_ms={callback_ms:.1f}, end_to_end_ms={end_ms:.1f}"
            )


def main(args=None) -> None:
    rclpy.init(args=args)
    node = DeepTagDetectorNode()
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


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    return float(value)


def _adapter_device_arg(device_param: str) -> str | None:
    requested = device_param.strip()
    if requested.lower() in {"", "auto"}:
        return None
    if requested.isdigit():
        return f"cuda:{requested}"
    return requested


def _verify_sha256(path: Path, expected_sha256: str, label: str) -> None:
    if not path.exists():
        raise FileNotFoundError(f"{label} not found: {path}")
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual.lower() != expected_sha256.lower():
        raise RuntimeError(
            f"{label} SHA256 mismatch: expected {expected_sha256.lower()}, got {actual.lower()} at {path}"
        )


def _load_deeptag_runner_class(adapter_path: Path):  # noqa: ANN201
    spec = importlib.util.spec_from_file_location("objrec_deeptag_final_validation_adapter", adapter_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load DeepTag adapter from {adapter_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.DeepTagRunner

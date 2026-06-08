from __future__ import annotations

from contextlib import redirect_stdout, suppress
import io
import os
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
        self.marker_size = param_float(self.get_parameter("marker_size").value)
        self.image_queue_depth = param_int(self.get_parameter("image_queue_depth").value)
        self.log_every_n_frames = param_int(self.get_parameter("log_every_n_frames").value)
        self.suppress_vendor_output = param_bool(self.get_parameter("suppress_vendor_output").value)

        self.bridge = CvBridge()
        self.engine, self.torch_device = self._load_engine()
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
            f"hamming_dist={self.hamming_dist}"
        )

    def _resolve_model_root(self, model_root: str) -> Path:
        if model_root.strip():
            return Path(model_root).expanduser().resolve()
        share_dir = Path(get_package_share_directory("external_model_detectors"))
        return share_dir / "vendor" / "deeptag"

    def _resolve_device(self):
        import torch

        requested = self.device_param.strip().lower()
        if requested in {"auto", ""}:
            return torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
        if requested.isdigit():
            return torch.device(f"cuda:{requested}")
        return torch.device(requested)

    def _load_engine(self):  # noqa: ANN201
        if self.dictionary not in {"DICT_4X4_1000", "4x4_1000"}:
            raise ValueError(f"DeepTag robot wrapper currently supports DICT_4X4_1000 only, got {self.dictionary}")

        sys.path.insert(0, str(self.model_root))
        device = self._resolve_device()
        previous_cwd = Path.cwd()
        try:
            os.chdir(self.model_root)
            from deeptag_model_setting import load_deeptag_models
            from marker_dict_setting import load_marker_codebook
            from stag_decode.detection_engine import DetectionEngine

            output = io.StringIO()
            context = redirect_stdout(output) if self.suppress_vendor_output else suppress()
            with context:
                model_detector, model_decoder, device, tag_type, grid_size_cand_list = load_deeptag_models(
                    "aruco",
                    device,
                )
                codebook = load_marker_codebook("codebook/opencv_dict_4x4_1000.txt", tag_type)
                engine = DetectionEngine(
                    model_detector,
                    model_decoder,
                    device,
                    tag_type,
                    grid_size_cand_list,
                    stg2_iter_num=self.stg2_iter_num,
                    min_center_score=self.min_center_score,
                    min_corner_score=self.min_corner_score,
                    batch_size_stg2=self.batch_size_stg2,
                    hamming_dist=self.hamming_dist,
                    codebook=codebook,
                    tag_real_size_in_meter_dict={-1: self.marker_size},
                )
            return engine, device
        finally:
            os.chdir(previous_cwd)

    def image_callback(self, msg: Image) -> None:
        self.frame_count += 1
        callback_start = self.get_clock().now()
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        debug = frame.copy()
        start_perf = time.perf_counter()

        output = io.StringIO()
        context = redirect_stdout(output) if self.suppress_vendor_output else suppress()
        inference_failed = False
        try:
            with context:
                decoded_tags = self.engine.process(frame, detect_scale=None)
        except Exception as exc:
            self.get_logger().error(f"DeepTag inference failed on frame {self.frame_count}: {exc}")
            decoded_tags = []
            inference_failed = True
        after_detect = self.get_clock().now()

        detect_ms = (time.perf_counter() - start_perf) * 1000.0
        end_ms = end_to_end_ms(after_detect, msg)
        detections_msg = ArucoDetections()
        detections_msg.header = msg.header
        detections_msg.image_width = int(frame.shape[1])
        detections_msg.image_height = int(frame.shape[0])

        decoded_indices: set[int] = set()
        for idx, tag in enumerate(decoded_tags):
            if not bool(tag.get("is_valid", False)):
                continue
            corners = normalize_corners(tag.get("ordered_corners"))
            if corners is None:
                continue
            marker_id = int(tag.get("tag_id", -1))
            score = float(tag.get("score", 1.0))
            decoded_indices.add(idx)
            detections_msg.detections.append(make_detection(
                msg=msg,
                corners=corners,
                marker_id=marker_id,
                decoded=marker_id >= 0,
                decode_status="decoded" if marker_id >= 0 else "decode_error",
                candidate_id=marker_id,
                hamming_distance=0 if marker_id >= 0 else -1,
                detection_confidence=score,
                decoder_confidence=score,
                detect_ms=detect_ms,
                callback_ms=0.0,
                end_to_end_ms_value=end_ms,
            ))

        rois_info = [] if inference_failed else (getattr(self.engine, "rois_info", []) or [])
        for idx, roi_info in enumerate(rois_info):
            if idx in decoded_indices:
                continue
            corners = normalize_corners(roi_info.get("ordered_corners"))
            if corners is None:
                continue
            score = float(roi_info.get("score", 0.0))
            detections_msg.detections.append(make_detection(
                msg=msg,
                corners=corners,
                marker_id=-1,
                decoded=False,
                decode_status="deeptag_decode_failed",
                candidate_id=-1,
                hamming_distance=-1,
                detection_confidence=score,
                decoder_confidence=0.0,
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

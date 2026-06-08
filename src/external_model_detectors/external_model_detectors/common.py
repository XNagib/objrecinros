from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import Image

from perception_msgs.msg import ArucoDetection


COLORS = {
    "deeptag": (0, 140, 255),
    "deeparuco": (220, 0, 220),
}


def image_qos(depth: int) -> QoSProfile:
    return QoSProfile(
        history=HistoryPolicy.KEEP_LAST,
        depth=max(1, int(depth)),
        reliability=ReliabilityPolicy.BEST_EFFORT,
    )


def end_to_end_ms(now, msg: Image) -> float:  # noqa: ANN001
    if msg.header.stamp.sec == 0 and msg.header.stamp.nanosec == 0:
        return 0.0
    return (now - Time.from_msg(msg.header.stamp)).nanoseconds / 1e6


def param_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


def param_float(value: Any) -> float:
    return float(value)


def param_int(value: Any) -> int:
    return int(float(value))


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def normalize_corners(corners: Any) -> np.ndarray | None:
    arr = np.asarray(corners, dtype=np.float32)
    if arr.size != 8:
        return None
    arr = arr.reshape(4, 2)
    if not np.isfinite(arr).all():
        return None
    return arr


def make_detection(
    *,
    msg: Image,
    corners: np.ndarray,
    marker_id: int,
    decoded: bool,
    decode_status: str,
    candidate_id: int,
    hamming_distance: int,
    detection_confidence: float,
    decoder_confidence: float,
    detect_ms: float,
    callback_ms: float,
    end_to_end_ms_value: float,
) -> ArucoDetection:
    center = np.mean(corners, axis=0)
    det = ArucoDetection()
    det.header = msg.header
    det.id = int(marker_id)
    det.decoded = bool(decoded)
    det.decode_status = str(decode_status)
    det.candidate_id = int(candidate_id)
    det.hamming_distance = int(hamming_distance)
    det.detection_confidence = float(detection_confidence)
    det.decoder_confidence = float(decoder_confidence)
    det.detect_ms = float(detect_ms)
    det.callback_ms = float(callback_ms)
    det.end_to_end_ms = float(end_to_end_ms_value)
    det.center_x = float(center[0])
    det.center_y = float(center[1])
    det.corners = corners.astype(np.float32).flatten().tolist()
    return det


def draw_detection(image: np.ndarray, det: ArucoDetection, label: str, color: tuple[int, int, int]) -> None:
    pts = np.asarray(det.corners, dtype=np.float32).reshape(4, 2).astype(np.int32)
    center = tuple(np.mean(pts, axis=0).astype(int))
    cv2.polylines(image, [pts], True, color, 2, cv2.LINE_AA)
    cv2.circle(image, center, 3, color if det.decoded else (0, 0, 255), -1, cv2.LINE_AA)
    if det.decoded and det.id >= 0:
        text = f"{label} id={det.id}"
    else:
        text = f"{label} detection_only"
        if det.candidate_id >= 0:
            text += f" cand={det.candidate_id}"
    text += f" det={det.detection_confidence:.2f} dec={det.decoder_confidence:.2f}"
    cv2.putText(
        image,
        text,
        (max(0, center[0] - 140), max(18, center[1] - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        color,
        2,
        cv2.LINE_AA,
    )


def draw_hud(
    image: np.ndarray,
    label: str,
    detections_count: int,
    decoded_count: int,
    detect_ms: float,
    callback_ms: float,
    end_to_end_ms_value: float,
) -> None:
    lines = [
        label,
        f"detections={detections_count} decoded={decoded_count} decode_error={detections_count - decoded_count}",
        f"detect={detect_ms:.1f}ms callback={callback_ms:.1f}ms e2e={end_to_end_ms_value:.1f}ms",
    ]
    y = 24
    for line in lines:
        cv2.putText(image, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(image, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (245, 245, 245), 1, cv2.LINE_AA)
        y += 22

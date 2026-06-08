from __future__ import annotations

from collections import OrderedDict, deque
from contextlib import suppress
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
import math
from pathlib import Path
import time
from typing import Any

import rclpy
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image

from perception_msgs.msg import ArucoDetections


CSV_FIELDS = [
    "wall_time_utc",
    "detector_name",
    "frame_id",
    "stamp_sec",
    "stamp_nanosec",
    "image_width",
    "image_height",
    "detections_count",
    "decoded_count",
    "decode_failed_count",
    "ids",
    "candidate_ids",
    "avg_detection_confidence",
    "avg_decoder_confidence",
    "avg_detect_ms",
    "avg_callback_ms",
    "avg_end_to_end_ms",
    "camera_age_at_logger_ms",
    "detection_age_at_logger_ms",
    "logger_arrival_delta_ms",
    "matched_image",
    "camera_fps_logger",
    "detection_fps_logger",
    "image_seen_count",
    "detection_msg_count",
]


@dataclass
class ImageArrival:
    perf_ns: int
    logger_ros_ns: int
    width: int
    height: int
    camera_age_ms: float


@dataclass
class PendingDetection:
    row: dict[str, Any]
    perf_ns: int
    logger_ros_ns: int


class PerformanceLoggerNode(Node):
    def __init__(self) -> None:
        super().__init__("performance_logger_node")

        self.declare_parameter("image_topic", "/camera/color/image_raw")
        self.declare_parameter("detections_topic", "/sut_aruconet/detections")
        self.declare_parameter("detector_name", "sut_aruconet")
        self.declare_parameter("csv_path", "")
        self.declare_parameter("output_dir", "")
        self.declare_parameter("image_cache_size", 300)
        self.declare_parameter("wait_for_image_match_sec", 2.0)
        self.declare_parameter("log_every_n_messages", 10)
        self.declare_parameter("fps_window_size", 60)

        self.image_topic = str(self.get_parameter("image_topic").value)
        self.detections_topic = str(self.get_parameter("detections_topic").value)
        self.detector_name = str(self.get_parameter("detector_name").value)
        self.image_cache_size = _param_int(self.get_parameter("image_cache_size").value)
        self.wait_for_image_match_sec = _param_float(self.get_parameter("wait_for_image_match_sec").value)
        self.log_every_n_messages = _param_int(self.get_parameter("log_every_n_messages").value)
        self.fps_window_size = _param_int(self.get_parameter("fps_window_size").value)

        self.csv_path = self._resolve_csv_path()
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        self.csv_file = self.csv_path.open("a", newline="", encoding="utf-8")
        self.csv_writer = csv.DictWriter(self.csv_file, fieldnames=CSV_FIELDS)
        if self.csv_file.tell() == 0:
            self.csv_writer.writeheader()
            self.csv_file.flush()

        self.image_arrivals: OrderedDict[tuple[int, int, str], ImageArrival] = OrderedDict()
        self.pending_detections: dict[tuple[int, int, str], list[PendingDetection]] = {}
        self.image_times_ns: deque[int] = deque(maxlen=max(2, self.fps_window_size))
        self.detection_times_ns: deque[int] = deque(maxlen=max(2, self.fps_window_size))
        self.image_seen_count = 0
        self.detection_msg_count = 0
        self.matched_count = 0
        self.unmatched_count = 0

        self.image_sub = self.create_subscription(
            Image,
            self.image_topic,
            self.image_callback,
            _image_qos(),
        )
        self.detection_sub = self.create_subscription(
            ArucoDetections,
            self.detections_topic,
            self.detections_callback,
            10,
        )
        self.flush_timer = self.create_timer(0.5, self.flush_stale_pending)

        self.get_logger().info(
            "Performance logger started: "
            f"image_topic={self.image_topic}, detections_topic={self.detections_topic}, "
            f"detector_name={self.detector_name}, csv_path={self.csv_path}"
        )

    def image_callback(self, msg: Image) -> None:
        perf_ns = time.perf_counter_ns()
        ros_ns = self.get_clock().now().nanoseconds
        stamp_ns = _stamp_ns(msg.header.stamp)
        camera_age_ms = _delta_ms(ros_ns, stamp_ns)
        key = _header_key(msg.header)

        self.image_seen_count += 1
        self.image_times_ns.append(perf_ns)
        self.image_arrivals[key] = ImageArrival(
            perf_ns=perf_ns,
            logger_ros_ns=ros_ns,
            width=int(msg.width),
            height=int(msg.height),
            camera_age_ms=camera_age_ms,
        )
        self.image_arrivals.move_to_end(key)
        self._trim_image_cache()

        pending = self.pending_detections.pop(key, [])
        for item in pending:
            self._write_detection_row(item.row, self.image_arrivals[key], item.perf_ns, item.logger_ros_ns)

    def detections_callback(self, msg: ArucoDetections) -> None:
        perf_ns = time.perf_counter_ns()
        ros_ns = self.get_clock().now().nanoseconds
        key = _header_key(msg.header)

        self.detection_msg_count += 1
        self.detection_times_ns.append(perf_ns)
        row = self._build_detection_row(msg, ros_ns)

        image_arrival = self.image_arrivals.get(key)
        if image_arrival is not None:
            self._write_detection_row(row, image_arrival, perf_ns, ros_ns)
            return

        if self.wait_for_image_match_sec > 0.0:
            self.pending_detections.setdefault(key, []).append(
                PendingDetection(row=row, perf_ns=perf_ns, logger_ros_ns=ros_ns)
            )
            return

        self._write_detection_row(row, None, perf_ns, ros_ns)

    def flush_stale_pending(self) -> None:
        if not self.pending_detections:
            return

        now_perf_ns = time.perf_counter_ns()
        max_wait_ns = int(max(0.0, self.wait_for_image_match_sec) * 1_000_000_000)
        stale_keys = []
        for key, pending_items in self.pending_detections.items():
            fresh_items = []
            for item in pending_items:
                if now_perf_ns - item.perf_ns >= max_wait_ns:
                    self._write_detection_row(item.row, None, item.perf_ns, item.logger_ros_ns)
                else:
                    fresh_items.append(item)
            if fresh_items:
                self.pending_detections[key] = fresh_items
            else:
                stale_keys.append(key)

        for key in stale_keys:
            self.pending_detections.pop(key, None)

    def destroy_node(self) -> bool:
        with suppress(Exception):
            self.flush_stale_pending()
        with suppress(Exception):
            self.csv_file.flush()
            self.csv_file.close()
        return super().destroy_node()

    def _build_detection_row(self, msg: ArucoDetections, logger_ros_ns: int) -> dict[str, Any]:
        detections = list(msg.detections)
        decoded = [det for det in detections if bool(det.decoded)]
        decode_failed = len(detections) - len(decoded)
        stamp_ns = _stamp_ns(msg.header.stamp)

        return {
            "wall_time_utc": datetime.now(timezone.utc).isoformat(),
            "detector_name": self.detector_name,
            "frame_id": msg.header.frame_id,
            "stamp_sec": int(msg.header.stamp.sec),
            "stamp_nanosec": int(msg.header.stamp.nanosec),
            "image_width": int(msg.image_width),
            "image_height": int(msg.image_height),
            "detections_count": len(detections),
            "decoded_count": len(decoded),
            "decode_failed_count": decode_failed,
            "ids": _join_ints(det.id for det in detections),
            "candidate_ids": _join_ints(det.candidate_id for det in detections),
            "avg_detection_confidence": _fmt(_average(det.detection_confidence for det in detections)),
            "avg_decoder_confidence": _fmt(_average(det.decoder_confidence for det in detections)),
            "avg_detect_ms": _fmt(_average(det.detect_ms for det in detections)),
            "avg_callback_ms": _fmt(_average(det.callback_ms for det in detections)),
            "avg_end_to_end_ms": _fmt(_average(det.end_to_end_ms for det in detections)),
            "camera_age_at_logger_ms": "",
            "detection_age_at_logger_ms": _fmt(_delta_ms(logger_ros_ns, stamp_ns)),
            "logger_arrival_delta_ms": "",
            "matched_image": "false",
            "camera_fps_logger": _fmt(_fps(self.image_times_ns)),
            "detection_fps_logger": _fmt(_fps(self.detection_times_ns)),
            "image_seen_count": self.image_seen_count,
            "detection_msg_count": self.detection_msg_count,
        }

    def _write_detection_row(
        self,
        row: dict[str, Any],
        image_arrival: ImageArrival | None,
        detection_perf_ns: int,
        detection_ros_ns: int,
    ) -> None:
        if image_arrival is not None:
            row["camera_age_at_logger_ms"] = _fmt(image_arrival.camera_age_ms)
            row["logger_arrival_delta_ms"] = _fmt(_delta_ms(detection_perf_ns, image_arrival.perf_ns))
            row["matched_image"] = "true"
            row["image_width"] = row["image_width"] or image_arrival.width
            row["image_height"] = row["image_height"] or image_arrival.height
            self.matched_count += 1
        else:
            self.unmatched_count += 1

        row["detection_age_at_logger_ms"] = _fmt(
            _delta_ms(detection_ros_ns, _stamp_ns_from_row(row))
        )
        row["camera_fps_logger"] = _fmt(_fps(self.image_times_ns))
        row["detection_fps_logger"] = _fmt(_fps(self.detection_times_ns))
        row["image_seen_count"] = self.image_seen_count
        row["detection_msg_count"] = self.detection_msg_count

        self.csv_writer.writerow(row)
        self.csv_file.flush()

        if self.log_every_n_messages > 0 and self.detection_msg_count % self.log_every_n_messages == 0:
            self.get_logger().info(
                "Performance "
                f"{self.detector_name}: detection_msgs={self.detection_msg_count}, "
                f"detections={row['detections_count']}, decoded={row['decoded_count']}, "
                f"logger_delta_ms={row['logger_arrival_delta_ms']}, "
                f"end_to_end_ms={row['avg_end_to_end_ms']}, "
                f"camera_age_ms={row['camera_age_at_logger_ms']}, "
                f"matched={self.matched_count}, unmatched={self.unmatched_count}, csv={self.csv_path}"
            )

    def _resolve_csv_path(self) -> Path:
        csv_path = str(self.get_parameter("csv_path").value).strip()
        if csv_path:
            return Path(csv_path).expanduser()

        output_dir = str(self.get_parameter("output_dir").value).strip()
        base_dir = Path(output_dir).expanduser() if output_dir else Path.home() / ".ros" / "objrec_performance"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        safe_detector = "".join(c if c.isalnum() or c in {"-", "_"} else "_" for c in self.detector_name)
        return base_dir / f"{safe_detector}_performance_{stamp}.csv"

    def _trim_image_cache(self) -> None:
        while len(self.image_arrivals) > max(1, self.image_cache_size):
            self.image_arrivals.popitem(last=False)


def _image_qos() -> QoSProfile:
    return QoSProfile(
        history=HistoryPolicy.KEEP_LAST,
        depth=10,
        reliability=ReliabilityPolicy.BEST_EFFORT,
    )


def _header_key(header) -> tuple[int, int, str]:
    return (int(header.stamp.sec), int(header.stamp.nanosec), str(header.frame_id))


def _stamp_ns(stamp) -> int:
    return int(stamp.sec) * 1_000_000_000 + int(stamp.nanosec)


def _stamp_ns_from_row(row: dict[str, Any]) -> int:
    return int(row["stamp_sec"]) * 1_000_000_000 + int(row["stamp_nanosec"])


def _delta_ms(later_ns: int, earlier_ns: int) -> float:
    return (later_ns - earlier_ns) / 1_000_000.0


def _average(values) -> float:
    vals = [float(value) for value in values]
    if not vals:
        return math.nan
    return sum(vals) / len(vals)


def _fps(samples: deque[int]) -> float:
    if len(samples) < 2:
        return math.nan
    span_s = (samples[-1] - samples[0]) / 1_000_000_000.0
    if span_s <= 0.0:
        return math.nan
    return (len(samples) - 1) / span_s


def _fmt(value: float | int | str) -> str:
    if isinstance(value, str):
        return value
    if math.isnan(float(value)) or math.isinf(float(value)):
        return ""
    return f"{float(value):.3f}"


def _join_ints(values) -> str:
    return ";".join(str(int(value)) for value in values)


def _param_int(value: Any) -> int:
    return int(float(value))


def _param_float(value: Any) -> float:
    return float(value)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = PerformanceLoggerNode()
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

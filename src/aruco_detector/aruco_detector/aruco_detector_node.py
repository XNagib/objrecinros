import rclpy
from rclpy.node import Node
from rclpy.time import Time

from sensor_msgs.msg import Image
from cv_bridge import CvBridge

from perception_msgs.msg import ArucoDetection, ArucoDetections

import cv2
import numpy as np


class ArucoDetectorNode(Node):
    def __init__(self) -> None:
        super().__init__("aruco_detector_node")

        self.declare_parameter("image_topic", "/camera/color/image_raw")
        self.declare_parameter("debug_topic", "/aruco/debug_image")
        self.declare_parameter("detections_topic", "/aruco/detections")
        self.declare_parameter("dictionary", "DICT_4X4_100")
        self.declare_parameter("log_every_n", 30)

        self.image_topic = str(self.get_parameter("image_topic").value)
        self.debug_topic = str(self.get_parameter("debug_topic").value)
        self.detections_topic = str(self.get_parameter("detections_topic").value)
        self.dictionary_name = str(self.get_parameter("dictionary").value)
        self.log_every_n = int(self.get_parameter("log_every_n").value)

        self.bridge = CvBridge()
        self.debug_pub = self.create_publisher(Image, self.debug_topic, 10)
        self.detections_pub = self.create_publisher(ArucoDetections, self.detections_topic, 10)
        self.sub = self.create_subscription(Image, self.image_topic, self.image_callback, 10)

        self.frame_count = 0
        self.last_ids_text = ""

        self.dictionary = self._make_dictionary(self.dictionary_name)

        self.get_logger().info(
            f"Aruco detector started. Subscribing to {self.image_topic}, "
            f"publishing debug image to {self.debug_topic}, "
            f"detections to {self.detections_topic}, dictionary={self.dictionary_name}"
        )

    def _make_dictionary(self, name: str):
        if not hasattr(cv2, "aruco"):
            raise RuntimeError("OpenCV ArUco module is not available in this environment")
        if not hasattr(cv2.aruco, name):
            raise ValueError(f"Unknown ArUco dictionary: {name}")
        return cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, name))

    def image_callback(self, msg: Image) -> None:
        try:
            t_start = self.get_clock().now()

            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
            debug = frame.copy()
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            corners, ids, _ = cv2.aruco.detectMarkers(gray, self.dictionary)

            t_after_detect = self.get_clock().now()

            proc_ms = (t_after_detect - t_start).nanoseconds / 1e6
            msg_time = Time.from_msg(msg.header.stamp)
            end_to_end_ms = (t_after_detect - msg_time).nanoseconds / 1e6

            detections_msg = ArucoDetections()
            detections_msg.header = msg.header
            detections_msg.image_width = int(frame.shape[1])
            detections_msg.image_height = int(frame.shape[0])

            ids_list = []

            if ids is not None and len(ids) > 0:
                cv2.aruco.drawDetectedMarkers(debug, corners, ids)

                for marker_corners, marker_id in zip(corners, ids):
                    marker_id_int = int(marker_id[0])
                    ids_list.append(marker_id_int)

                    pts = marker_corners[0]  # shape (4,2)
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
                    det.detect_ms = float(proc_ms)
                    det.end_to_end_ms = float(end_to_end_ms)
                    det.callback_ms = 0.0  # filled later

                    det.center_x = float(center[0])
                    det.center_y = float(center[1])

                    flat = pts.astype(np.float32).flatten().tolist()
                    det.corners = flat

                    detections_msg.detections.append(det)

                ids_text = ",".join(map(str, ids_list))
                cv2.putText(
                    debug,
                    f"IDs: {ids_text} detect_ms={proc_ms:.2f}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.0,
                    (0, 255, 0),
                    2,
                    cv2.LINE_AA,
                )

                if ids_text != self.last_ids_text or self.frame_count % max(self.log_every_n, 1) == 0:
                    self.get_logger().info(
                        f"Detected IDs={ids_list} detect_ms={proc_ms:.2f} end_to_end_ms={end_to_end_ms:.2f}"
                    )
                    self.last_ids_text = ids_text
            else:
                cv2.putText(
                    debug,
                    f"IDs: none detect_ms={proc_ms:.2f}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.0,
                    (0, 0, 255),
                    2,
                    cv2.LINE_AA,
                )

            debug_msg = self.bridge.cv2_to_imgmsg(debug, encoding="bgr8")
            debug_msg.header = msg.header
            self.debug_pub.publish(debug_msg)

            t_end = self.get_clock().now()
            callback_ms = (t_end - t_start).nanoseconds / 1e6

            for det in detections_msg.detections:
                det.callback_ms = float(callback_ms)

            self.detections_pub.publish(detections_msg)

            self.frame_count += 1

        except Exception as e:
            self.get_logger().error(f"Detector callback error: {e}")


def main(args=None) -> None:
    rclpy.init(args=args)
    node = ArucoDetectorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

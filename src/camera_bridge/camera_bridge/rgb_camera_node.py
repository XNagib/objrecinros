import rclpy
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy

from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge

import cv2


class RgbCameraNode(Node):
    def __init__(self) -> None:
        super().__init__("rgb_camera_node")

        self.declare_parameter("device_index", 2)
        self.declare_parameter("frame_id", "camera_color_optical_frame")
        self.declare_parameter("image_topic", "/camera/color/image_raw")
        self.declare_parameter("camera_info_topic", "/camera/color/camera_info")
        self.declare_parameter("width", 640)
        self.declare_parameter("height", 480)
        self.declare_parameter("fps", 15.0)
        self.declare_parameter("image_reliability", "best_effort")
        self.declare_parameter("image_queue_depth", 1)

        self.device_index = int(self.get_parameter("device_index").value)
        self.frame_id = str(self.get_parameter("frame_id").value)
        self.image_topic = str(self.get_parameter("image_topic").value)
        self.camera_info_topic = str(self.get_parameter("camera_info_topic").value)
        self.width = int(self.get_parameter("width").value)
        self.height = int(self.get_parameter("height").value)
        self.fps = float(self.get_parameter("fps").value)
        self.image_reliability = str(self.get_parameter("image_reliability").value)
        self.image_queue_depth = int(self.get_parameter("image_queue_depth").value)

        self.bridge = CvBridge()
        self.image_pub = self.create_publisher(Image, self.image_topic, _image_qos(self.image_queue_depth, self.image_reliability))
        self.info_pub = self.create_publisher(CameraInfo, self.camera_info_topic, 10)

        self.get_logger().info(f"Trying to open camera device index {self.device_index}")
        self.cap = cv2.VideoCapture(self.device_index, cv2.CAP_V4L2)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_FPS, self.fps)

        if not self.cap.isOpened():
            raise RuntimeError(f"Could not open camera device index {self.device_index}")

        timer_period = 1.0 / max(self.fps, 1.0)
        self.timer = self.create_timer(timer_period, self.timer_callback)

        self.get_logger().info(
            f"RGB camera node started on device {self.device_index}, "
            f"publishing {self.image_topic}, "
            f"image_reliability={self.image_reliability}, image_queue_depth={self.image_queue_depth}"
        )

    def build_camera_info(self, stamp, width: int, height: int) -> CameraInfo:
        msg = CameraInfo()
        msg.header.stamp = stamp
        msg.header.frame_id = self.frame_id
        msg.width = width
        msg.height = height
        msg.distortion_model = "plumb_bob"

        # Placeholder intrinsics for now; replace after calibration.
        msg.k = [
            1.0, 0.0, width / 2.0,
            0.0, 1.0, height / 2.0,
            0.0, 0.0, 1.0,
        ]
        msg.r = [
            1.0, 0.0, 0.0,
            0.0, 1.0, 0.0,
            0.0, 0.0, 1.0,
        ]
        msg.p = [
            1.0, 0.0, width / 2.0, 0.0,
            0.0, 1.0, height / 2.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
        ]
        msg.d = [0.0, 0.0, 0.0, 0.0, 0.0]
        return msg

    def timer_callback(self) -> None:
        ok, frame = self.cap.read()
        if not ok or frame is None:
            self.get_logger().warning("Failed to read frame from camera")
            return

        stamp = self.get_clock().now().to_msg()

        image_msg = self.bridge.cv2_to_imgmsg(frame, encoding="bgr8")
        image_msg.header.stamp = stamp
        image_msg.header.frame_id = self.frame_id
        self.image_pub.publish(image_msg)

        info_msg = self.build_camera_info(stamp, frame.shape[1], frame.shape[0])
        self.info_pub.publish(info_msg)

    def destroy_node(self):
        if hasattr(self, "cap") and self.cap is not None:
            self.cap.release()
        super().destroy_node()


def _image_qos(depth: int, reliability: str) -> QoSProfile:
    reliability_value = ReliabilityPolicy.RELIABLE
    if str(reliability).strip().lower() in {"best_effort", "besteffort", "best-effort"}:
        reliability_value = ReliabilityPolicy.BEST_EFFORT
    return QoSProfile(
        history=HistoryPolicy.KEEP_LAST,
        depth=max(1, int(depth)),
        reliability=reliability_value,
    )


def main(args=None) -> None:
    rclpy.init(args=args)
    node = RgbCameraNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
from cv_bridge import CvBridge
import rclpy
from sensor_msgs.msg import Image


def main() -> int:
    parser = argparse.ArgumentParser(description="Save one ROS sensor_msgs/Image frame as a PNG.")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--timeout-sec", type=float, default=10.0)
    args = parser.parse_args()

    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)

    rclpy.init()
    node = rclpy.create_node("save_ros_image_once")
    bridge = CvBridge()
    saved = {"ok": False}

    def callback(msg: Image) -> None:
        frame = bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        cv2.imwrite(str(output), frame)
        saved["ok"] = True
        node.get_logger().info(f"saved {output}")

    node.create_subscription(Image, args.topic, callback, 10)
    deadline = node.get_clock().now().nanoseconds + int(args.timeout_sec * 1_000_000_000)
    while rclpy.ok() and not saved["ok"]:
        rclpy.spin_once(node, timeout_sec=0.2)
        if node.get_clock().now().nanoseconds >= deadline:
            break

    node.destroy_node()
    rclpy.shutdown()
    if not saved["ok"]:
        print(f"timeout waiting for {args.topic}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

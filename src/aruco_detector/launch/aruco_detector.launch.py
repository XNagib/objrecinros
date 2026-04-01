from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package="aruco_detector",
            executable="aruco_detector_node",
            name="aruco_detector_node",
            output="screen",
            parameters=[{
                "image_topic": "/camera/color/image_raw",
                "debug_topic": "/aruco/debug_image",
                "detections_topic": "/aruco/detections",
                "dictionary": "DICT_4X4_100",
                "log_every_n": 30,
            }],
        )
    ])
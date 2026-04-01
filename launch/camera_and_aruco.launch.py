from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package="camera_bridge",
            executable="rgb_camera_node",
            name="rgb_camera_node",
            output="screen",
            parameters=[{
                "device_index": 0,
                "frame_id": "camera_color_optical_frame",
                "image_topic": "/camera/color/image_raw",
                "camera_info_topic": "/camera/color/camera_info",
                "width": 640,
                "height": 480,
                "fps": 15.0,
            }],
        ),
        Node(
            package="aruco_detector",
            executable="aruco_detector_node",
            name="aruco_detector_node",
            output="screen",
            parameters=[{
                "image_topic": "/camera/color/image_raw",
                "debug_topic": "/aruco/debug_image",
                "dictionary": "DICT_4X4_100",
                "log_every_n": 30,
            }],
        ),
    ])
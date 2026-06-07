from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("device", default_value="0"),
        DeclareLaunchArgument("show_window", default_value="true"),
        DeclareLaunchArgument("conf", default_value="0.25"),
        DeclareLaunchArgument("imgsz", default_value="416"),
        Node(
            package="sut_aruconet_detector",
            executable="sut_detector_node",
            name="sut_aruconet_detector_node",
            output="screen",
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": "/sut_aruconet/detections",
                "debug_topic": "/sut_aruconet/debug_image",
                "dictionary": "4x4_1000",
                "device": LaunchConfiguration("device"),
                "imgsz": LaunchConfiguration("imgsz"),
                "conf": LaunchConfiguration("conf"),
                "iou": 0.5,
                "max_hamming": 0,
            }],
        ),
        Node(
            package="sut_aruconet_detector",
            executable="sut_live_viewer_node",
            name="sut_aruconet_live_viewer_node",
            output="screen",
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": "/sut_aruconet/detections",
                "overlay_topic": "/detection/live_overlay",
                "show_window": LaunchConfiguration("show_window"),
            }],
        ),
    ])

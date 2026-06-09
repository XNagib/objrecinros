from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("detections_topic", default_value="/sut_aruconet/detections"),
        DeclareLaunchArgument("debug_topic", default_value="/sut_aruconet/debug_image"),
        DeclareLaunchArgument("model_dir", default_value=""),
        DeclareLaunchArgument("dictionary", default_value="4x4_1000"),
        DeclareLaunchArgument("device", default_value="0"),
        DeclareLaunchArgument("imgsz", default_value="416"),
        DeclareLaunchArgument("conf", default_value="0.25"),
        DeclareLaunchArgument("iou", default_value="0.5"),
        DeclareLaunchArgument("max_hamming", default_value="0"),
        DeclareLaunchArgument("image_reliability", default_value="best_effort"),
        DeclareLaunchArgument("image_queue_depth", default_value="1"),
        DeclareLaunchArgument("python_prefix", default_value=""),
        Node(
            package="sut_aruconet_detector",
            executable="sut_detector_node",
            name="sut_aruconet_detector_node",
            output="screen",
            prefix=LaunchConfiguration("python_prefix"),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": LaunchConfiguration("detections_topic"),
                "debug_topic": LaunchConfiguration("debug_topic"),
                "model_dir": LaunchConfiguration("model_dir"),
                "dictionary": LaunchConfiguration("dictionary"),
                "device": LaunchConfiguration("device"),
                "imgsz": LaunchConfiguration("imgsz"),
                "conf": LaunchConfiguration("conf"),
                "iou": LaunchConfiguration("iou"),
                "max_hamming": LaunchConfiguration("max_hamming"),
                "image_reliability": LaunchConfiguration("image_reliability"),
                "image_queue_depth": LaunchConfiguration("image_queue_depth"),
            }],
        ),
    ])

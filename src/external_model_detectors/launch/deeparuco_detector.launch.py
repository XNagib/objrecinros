from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("debug_topic", default_value="/deeparuco/debug_image"),
        DeclareLaunchArgument("detections_topic", default_value="/deeparuco/detections"),
        DeclareLaunchArgument("device", default_value="auto"),
        DeclareLaunchArgument("model_root", default_value=""),
        DeclareLaunchArgument("dictionary", default_value="DICT_4X4_1000"),
        DeclareLaunchArgument("imgsz", default_value="640"),
        DeclareLaunchArgument("conf", default_value="0.03"),
        DeclareLaunchArgument("iou", default_value="0.5"),
        DeclareLaunchArgument("log_every_n_frames", default_value="10"),
        DeclareLaunchArgument("python_prefix", default_value=""),
        Node(
            package="external_model_detectors",
            executable="deeparuco_detector_node",
            name="deeparuco_detector_node",
            output="screen",
            prefix=LaunchConfiguration("python_prefix"),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "debug_topic": LaunchConfiguration("debug_topic"),
                "detections_topic": LaunchConfiguration("detections_topic"),
                "device": LaunchConfiguration("device"),
                "model_root": LaunchConfiguration("model_root"),
                "dictionary": LaunchConfiguration("dictionary"),
                "imgsz": LaunchConfiguration("imgsz"),
                "conf": LaunchConfiguration("conf"),
                "iou": LaunchConfiguration("iou"),
                "log_every_n_frames": LaunchConfiguration("log_every_n_frames"),
            }],
        ),
    ])

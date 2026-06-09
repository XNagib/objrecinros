from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("device", default_value="0"),
        DeclareLaunchArgument("show_window", default_value="true"),
        DeclareLaunchArgument("conf", default_value="0.25"),
        DeclareLaunchArgument("imgsz", default_value="416"),
        DeclareLaunchArgument("iou", default_value="0.5"),
        DeclareLaunchArgument("max_hamming", default_value="0"),
        DeclareLaunchArgument("image_reliability", default_value="best_effort"),
        DeclareLaunchArgument("image_queue_depth", default_value="1"),
        DeclareLaunchArgument("max_detection_age_sec", default_value="0.5"),
        DeclareLaunchArgument("require_matching_stamp", default_value="true"),
        DeclareLaunchArgument("log_every_n_frames", default_value="5"),
        DeclareLaunchArgument("enable_performance_logger", default_value="true"),
        DeclareLaunchArgument("performance_csv_path", default_value=""),
        DeclareLaunchArgument("performance_output_dir", default_value=""),
        DeclareLaunchArgument("performance_log_every_n_messages", default_value="10"),
        DeclareLaunchArgument("python_prefix", default_value=""),
        Node(
            package="sut_aruconet_detector",
            executable="sut_detector_node",
            name="sut_aruconet_detector_node",
            output="screen",
            prefix=LaunchConfiguration("python_prefix"),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": "/sut_aruconet/detections",
                "debug_topic": "/sut_aruconet/debug_image",
                "dictionary": "4x4_1000",
                "device": LaunchConfiguration("device"),
                "imgsz": LaunchConfiguration("imgsz"),
                "conf": LaunchConfiguration("conf"),
                "iou": LaunchConfiguration("iou"),
                "max_hamming": LaunchConfiguration("max_hamming"),
                "publish_decode_failures": True,
                "image_reliability": LaunchConfiguration("image_reliability"),
                "image_queue_depth": LaunchConfiguration("image_queue_depth"),
                "log_every_n_frames": LaunchConfiguration("log_every_n_frames"),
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
                "max_detection_age_sec": LaunchConfiguration("max_detection_age_sec"),
                "require_matching_stamp": LaunchConfiguration("require_matching_stamp"),
            }],
        ),
        Node(
            package="performance_logger",
            executable="performance_logger_node",
            name="sut_performance_logger_node",
            output="screen",
            condition=IfCondition(LaunchConfiguration("enable_performance_logger")),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": "/sut_aruconet/detections",
                "detector_name": "sut_aruconet",
                "csv_path": LaunchConfiguration("performance_csv_path"),
                "output_dir": LaunchConfiguration("performance_output_dir"),
                "log_every_n_messages": LaunchConfiguration("performance_log_every_n_messages"),
            }],
        ),
    ])

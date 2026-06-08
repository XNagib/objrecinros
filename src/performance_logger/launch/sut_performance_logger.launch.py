from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("detections_topic", default_value="/sut_aruconet/detections"),
        DeclareLaunchArgument("detector_name", default_value="sut_aruconet"),
        DeclareLaunchArgument("csv_path", default_value=""),
        DeclareLaunchArgument("output_dir", default_value=""),
        DeclareLaunchArgument("log_every_n_messages", default_value="10"),
        DeclareLaunchArgument("image_cache_size", default_value="300"),
        DeclareLaunchArgument("wait_for_image_match_sec", default_value="2.0"),
        Node(
            package="performance_logger",
            executable="performance_logger_node",
            name="sut_performance_logger_node",
            output="screen",
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": LaunchConfiguration("detections_topic"),
                "detector_name": LaunchConfiguration("detector_name"),
                "csv_path": LaunchConfiguration("csv_path"),
                "output_dir": LaunchConfiguration("output_dir"),
                "log_every_n_messages": LaunchConfiguration("log_every_n_messages"),
                "image_cache_size": LaunchConfiguration("image_cache_size"),
                "wait_for_image_match_sec": LaunchConfiguration("wait_for_image_match_sec"),
            }],
        ),
    ])

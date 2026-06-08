from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("detections_topic", default_value="/sut_aruconet/detections"),
        DeclareLaunchArgument("overlay_topic", default_value="/detection/live_overlay"),
        DeclareLaunchArgument("show_window", default_value="true"),
        DeclareLaunchArgument("max_detection_age_sec", default_value="0.5"),
        DeclareLaunchArgument("require_matching_stamp", default_value="true"),
        Node(
            package="sut_aruconet_detector",
            executable="sut_live_viewer_node",
            name="sut_aruconet_live_viewer_node",
            output="screen",
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": LaunchConfiguration("detections_topic"),
                "overlay_topic": LaunchConfiguration("overlay_topic"),
                "show_window": LaunchConfiguration("show_window"),
                "max_detection_age_sec": LaunchConfiguration("max_detection_age_sec"),
                "require_matching_stamp": LaunchConfiguration("require_matching_stamp"),
            }],
        ),
    ])

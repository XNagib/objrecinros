from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    default_config = PathJoinSubstitution([
        FindPackageShare("room_navigation"),
        "config",
        "rooms.json",
    ])

    return LaunchDescription([
        DeclareLaunchArgument("detections_topic", default_value="/sut_aruconet/detections"),
        DeclareLaunchArgument("status_topic", default_value="/room_navigation/status"),
        DeclareLaunchArgument("config_file", default_value=default_config),
        DeclareLaunchArgument("target_tag_id", default_value="-1"),
        DeclareLaunchArgument("stable_frames", default_value="3"),
        DeclareLaunchArgument("max_detection_age_sec", default_value="1.5"),
        DeclareLaunchArgument("max_inter_detection_gap_sec", default_value="2.5"),
        DeclareLaunchArgument("publish_period_sec", default_value="1.0"),
        DeclareLaunchArgument("dry_run", default_value="true"),
        DeclareLaunchArgument("log_every_n_status", default_value="1"),
        DeclareLaunchArgument("route_policy_enabled", default_value="false"),
        DeclareLaunchArgument("non_target_action", default_value="continue_search"),
        Node(
            package="room_navigation",
            executable="room_tag_navigator",
            name="room_tag_navigator",
            output="screen",
            parameters=[{
                "detections_topic": LaunchConfiguration("detections_topic"),
                "status_topic": LaunchConfiguration("status_topic"),
                "config_file": LaunchConfiguration("config_file"),
                "target_tag_id": LaunchConfiguration("target_tag_id"),
                "stable_frames": LaunchConfiguration("stable_frames"),
                "max_detection_age_sec": LaunchConfiguration("max_detection_age_sec"),
                "max_inter_detection_gap_sec": LaunchConfiguration("max_inter_detection_gap_sec"),
                "publish_period_sec": LaunchConfiguration("publish_period_sec"),
                "dry_run": LaunchConfiguration("dry_run"),
                "log_every_n_status": LaunchConfiguration("log_every_n_status"),
                "route_policy_enabled": LaunchConfiguration("route_policy_enabled"),
                "non_target_action": LaunchConfiguration("non_target_action"),
            }],
        ),
    ])

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("status_topic", default_value="/room_navigation/status"),
        DeclareLaunchArgument("cmd_audio_topic", default_value="/cmd_audio"),
        DeclareLaunchArgument("cmd_lightring_topic", default_value="/cmd_lightring"),
        DeclareLaunchArgument("enable_audio", default_value="false"),
        DeclareLaunchArgument("enable_lightring", default_value="false"),
        DeclareLaunchArgument("event_cooldown_sec", default_value="2.0"),
        DeclareLaunchArgument("dry_run", default_value="true"),
        DeclareLaunchArgument("log_every_n_events", default_value="1"),
        DeclareLaunchArgument("release_lightring_on_shutdown", default_value="true"),
        DeclareLaunchArgument("auto_release_lightring_sec", default_value="1.0"),
        Node(
            package="create3_support",
            executable="create3_feedback_node",
            name="create3_feedback_node",
            output="screen",
            parameters=[{
                "status_topic": LaunchConfiguration("status_topic"),
                "cmd_audio_topic": LaunchConfiguration("cmd_audio_topic"),
                "cmd_lightring_topic": LaunchConfiguration("cmd_lightring_topic"),
                "enable_audio": LaunchConfiguration("enable_audio"),
                "enable_lightring": LaunchConfiguration("enable_lightring"),
                "event_cooldown_sec": LaunchConfiguration("event_cooldown_sec"),
                "dry_run": LaunchConfiguration("dry_run"),
                "log_every_n_events": LaunchConfiguration("log_every_n_events"),
                "release_lightring_on_shutdown": LaunchConfiguration("release_lightring_on_shutdown"),
                "auto_release_lightring_sec": LaunchConfiguration("auto_release_lightring_sec"),
            }],
        ),
    ])

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("status_topic", default_value="/room_navigation/status"),
        DeclareLaunchArgument("cmd_vel_topic", default_value="/cmd_vel"),
        DeclareLaunchArgument("motion_enabled", default_value="false"),
        DeclareLaunchArgument("dry_run", default_value="true"),
        DeclareLaunchArgument("controller_dry_run", default_value=LaunchConfiguration("dry_run")),
        DeclareLaunchArgument("max_linear_speed", default_value="0.04"),
        DeclareLaunchArgument("max_angular_speed", default_value="0.15"),
        DeclareLaunchArgument("status_timeout_sec", default_value="2.0"),
        DeclareLaunchArgument("publish_period_sec", default_value="0.2"),
        DeclareLaunchArgument("log_every_n_commands", default_value="5"),
        DeclareLaunchArgument("center_unknown_gain", default_value="0.001"),
        DeclareLaunchArgument("center_unknown_deadband_px", default_value="20.0"),
        Node(
            package="room_navigation",
            executable="room_motion_controller",
            name="room_motion_controller",
            output="screen",
            parameters=[{
                "status_topic": LaunchConfiguration("status_topic"),
                "cmd_vel_topic": LaunchConfiguration("cmd_vel_topic"),
                "motion_enabled": LaunchConfiguration("motion_enabled"),
                "dry_run": LaunchConfiguration("controller_dry_run"),
                "max_linear_speed": LaunchConfiguration("max_linear_speed"),
                "max_angular_speed": LaunchConfiguration("max_angular_speed"),
                "status_timeout_sec": LaunchConfiguration("status_timeout_sec"),
                "publish_period_sec": LaunchConfiguration("publish_period_sec"),
                "log_every_n_commands": LaunchConfiguration("log_every_n_commands"),
                "center_unknown_gain": LaunchConfiguration("center_unknown_gain"),
                "center_unknown_deadband_px": LaunchConfiguration("center_unknown_deadband_px"),
            }],
        ),
    ])

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("status_topic", default_value="/room_navigation/status"),
        DeclareLaunchArgument("safety_status_topic", default_value="/robot_safety/status"),
        DeclareLaunchArgument("proposed_cmd_vel_topic", default_value="/gate13a/cmd_vel_proposed_test"),
        DeclareLaunchArgument("safe_cmd_vel_topic", default_value="/gate13a/cmd_vel_safe_test"),
        DeclareLaunchArgument("gate_status_topic", default_value="/gate13a/cmd_gate_status"),
        DeclareLaunchArgument("approach_status_topic", default_value="/gate13a/tag_approach_status"),
        DeclareLaunchArgument("center_deadband_px", default_value="35.0"),
        DeclareLaunchArgument("angular_gain", default_value="0.001"),
        DeclareLaunchArgument("max_angular_speed", default_value="0.15"),
        DeclareLaunchArgument("max_linear_speed", default_value="0.05"),
        DeclareLaunchArgument("stop_area_ratio", default_value="0.0065"),
        DeclareLaunchArgument("stop_distance_m", default_value="0.35"),
        DeclareLaunchArgument("allow_undecoded_approach", default_value="false"),
        DeclareLaunchArgument("status_timeout_sec", default_value="1.5"),
        DeclareLaunchArgument("publish_period_sec", default_value="0.1"),
        DeclareLaunchArgument("safety_timeout_sec", default_value="1.0"),
        DeclareLaunchArgument("safety_stale_timeout_sec", default_value="5.0"),
        DeclareLaunchArgument("required_topics", default_value="stop_status,kidnap_status,slip_status,wheel_status,battery_state,odom"),
        DeclareLaunchArgument("block_on_stop_status", default_value="false"),
        DeclareLaunchArgument("allow_rotation_in_warning", default_value="true"),
        DeclareLaunchArgument("log_every_n_commands", default_value="10"),
        Node(
            package="robot_safety",
            executable="robot_safety_monitor_node",
            name="robot_safety_monitor_node",
            output="screen",
            parameters=[{
                "status_topic": LaunchConfiguration("safety_status_topic"),
                "stale_timeout_sec": LaunchConfiguration("safety_stale_timeout_sec"),
                "required_topics": LaunchConfiguration("required_topics"),
                "block_on_stop_status": LaunchConfiguration("block_on_stop_status"),
            }],
        ),
        Node(
            package="room_navigation",
            executable="tag_approach_controller",
            name="tag_approach_controller",
            output="screen",
            parameters=[{
                "status_topic": LaunchConfiguration("status_topic"),
                "cmd_vel_topic": LaunchConfiguration("proposed_cmd_vel_topic"),
                "command_status_topic": LaunchConfiguration("approach_status_topic"),
                "center_deadband_px": LaunchConfiguration("center_deadband_px"),
                "angular_gain": LaunchConfiguration("angular_gain"),
                "max_angular_speed": LaunchConfiguration("max_angular_speed"),
                "max_linear_speed": LaunchConfiguration("max_linear_speed"),
                "stop_area_ratio": LaunchConfiguration("stop_area_ratio"),
                "stop_distance_m": LaunchConfiguration("stop_distance_m"),
                "allow_undecoded_approach": LaunchConfiguration("allow_undecoded_approach"),
                "status_timeout_sec": LaunchConfiguration("status_timeout_sec"),
                "publish_period_sec": LaunchConfiguration("publish_period_sec"),
                "log_every_n_commands": LaunchConfiguration("log_every_n_commands"),
                "allow_real_cmd_vel_topic": False,
            }],
        ),
        Node(
            package="robot_safety",
            executable="cmd_vel_safety_gate_node",
            name="cmd_vel_safety_gate_node",
            output="screen",
            parameters=[{
                "safety_status_topic": LaunchConfiguration("safety_status_topic"),
                "proposed_cmd_vel_topic": LaunchConfiguration("proposed_cmd_vel_topic"),
                "safe_cmd_vel_topic": LaunchConfiguration("safe_cmd_vel_topic"),
                "gate_status_topic": LaunchConfiguration("gate_status_topic"),
                "safety_timeout_sec": LaunchConfiguration("safety_timeout_sec"),
                "allow_rotation_in_warning": LaunchConfiguration("allow_rotation_in_warning"),
                "log_every_n_commands": LaunchConfiguration("log_every_n_commands"),
            }],
        ),
    ])

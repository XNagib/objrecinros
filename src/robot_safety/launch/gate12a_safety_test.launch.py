from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("safety_status_topic", default_value="/robot_safety/status"),
        DeclareLaunchArgument("proposed_cmd_vel_topic", default_value="/gate12a/cmd_vel_proposed"),
        DeclareLaunchArgument("safe_cmd_vel_topic", default_value="/gate12a/cmd_vel_safe_test"),
        DeclareLaunchArgument("gate_status_topic", default_value="/robot_safety/cmd_gate_status"),
        DeclareLaunchArgument("stale_timeout_sec", default_value="5.0"),
        DeclareLaunchArgument("required_topics", default_value="stop_status,kidnap_status,slip_status,wheel_status,battery_state,odom"),
        DeclareLaunchArgument("allow_rotation_in_warning", default_value="true"),
        Node(
            package="robot_safety",
            executable="robot_safety_monitor_node",
            name="robot_safety_monitor_node",
            output="screen",
            parameters=[{
                "status_topic": LaunchConfiguration("safety_status_topic"),
                "stale_timeout_sec": LaunchConfiguration("stale_timeout_sec"),
                "required_topics": LaunchConfiguration("required_topics"),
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
                "allow_rotation_in_warning": LaunchConfiguration("allow_rotation_in_warning"),
            }],
        ),
    ])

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
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("dictionary", default_value="DICT_4X4_1000"),
        DeclareLaunchArgument("python_prefix", default_value=""),
        DeclareLaunchArgument("config_file", default_value=default_config),
        DeclareLaunchArgument("target_tag_id", default_value="-1"),
        DeclareLaunchArgument("stable_frames", default_value="3"),
        DeclareLaunchArgument("max_detection_age_sec", default_value="1.5"),
        DeclareLaunchArgument("max_inter_detection_gap_sec", default_value="2.5"),
        DeclareLaunchArgument("motion_enabled", default_value="false"),
        DeclareLaunchArgument("dry_run", default_value="true"),
        DeclareLaunchArgument("navigator_dry_run", default_value="true"),
        DeclareLaunchArgument("controller_dry_run", default_value=LaunchConfiguration("dry_run")),
        DeclareLaunchArgument("max_linear_speed", default_value="0.04"),
        DeclareLaunchArgument("max_angular_speed", default_value="0.15"),
        DeclareLaunchArgument("status_timeout_sec", default_value="2.0"),
        DeclareLaunchArgument("log_every_n_frames", default_value="1"),
        DeclareLaunchArgument("log_every_n_status", default_value="1"),
        DeclareLaunchArgument("log_every_n_commands", default_value="5"),
        Node(
            package="opencv_aruco_detector",
            executable="opencv_aruco_detector_node",
            name="opencv_aruco_detector_node",
            output="screen",
            prefix=LaunchConfiguration("python_prefix"),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "debug_topic": "/opencv_aruco/debug_image",
                "detections_topic": "/opencv_aruco/detections",
                "dictionary": LaunchConfiguration("dictionary"),
                "image_queue_depth": 1,
                "log_every_n_frames": LaunchConfiguration("log_every_n_frames"),
            }],
        ),
        Node(
            package="room_navigation",
            executable="room_tag_navigator",
            name="room_tag_navigator",
            output="screen",
            parameters=[{
                "detections_topic": "/opencv_aruco/detections",
                "status_topic": "/room_navigation/status",
                "config_file": LaunchConfiguration("config_file"),
                "target_tag_id": LaunchConfiguration("target_tag_id"),
                "stable_frames": LaunchConfiguration("stable_frames"),
                "max_detection_age_sec": LaunchConfiguration("max_detection_age_sec"),
                "max_inter_detection_gap_sec": LaunchConfiguration("max_inter_detection_gap_sec"),
                "dry_run": LaunchConfiguration("navigator_dry_run"),
                "log_every_n_status": LaunchConfiguration("log_every_n_status"),
            }],
        ),
        Node(
            package="room_navigation",
            executable="room_motion_controller",
            name="room_motion_controller",
            output="screen",
            parameters=[{
                "status_topic": "/room_navigation/status",
                "cmd_vel_topic": "/cmd_vel",
                "motion_enabled": LaunchConfiguration("motion_enabled"),
                "dry_run": LaunchConfiguration("controller_dry_run"),
                "max_linear_speed": LaunchConfiguration("max_linear_speed"),
                "max_angular_speed": LaunchConfiguration("max_angular_speed"),
                "status_timeout_sec": LaunchConfiguration("status_timeout_sec"),
                "log_every_n_commands": LaunchConfiguration("log_every_n_commands"),
            }],
        ),
    ])

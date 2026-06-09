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
        DeclareLaunchArgument("python_prefix", default_value="/opt/objrec-ml/bin/python"),
        DeclareLaunchArgument("config_file", default_value=default_config),
        DeclareLaunchArgument("target_tag_id", default_value="-1"),
        DeclareLaunchArgument("stable_frames", default_value="3"),
        DeclareLaunchArgument("max_detection_age_sec", default_value="1.5"),
        DeclareLaunchArgument("max_inter_detection_gap_sec", default_value="2.5"),
        DeclareLaunchArgument("dry_run", default_value="true"),
        DeclareLaunchArgument("image_reliability", default_value="best_effort"),
        DeclareLaunchArgument("image_queue_depth", default_value="1"),
        DeclareLaunchArgument("log_every_n_frames", default_value="1"),
        DeclareLaunchArgument("log_every_n_status", default_value="1"),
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
                "device": "cpu",
                "imgsz": 416,
                "conf": 0.25,
                "iou": 0.5,
                "max_hamming": 0,
                "publish_decode_failures": True,
                "image_reliability": LaunchConfiguration("image_reliability"),
                "image_queue_depth": LaunchConfiguration("image_queue_depth"),
                "log_every_n_frames": LaunchConfiguration("log_every_n_frames"),
            }],
        ),
        Node(
            package="room_navigation",
            executable="room_tag_navigator",
            name="room_tag_navigator",
            output="screen",
            parameters=[{
                "detections_topic": "/sut_aruconet/detections",
                "status_topic": "/room_navigation/status",
                "config_file": LaunchConfiguration("config_file"),
                "target_tag_id": LaunchConfiguration("target_tag_id"),
                "stable_frames": LaunchConfiguration("stable_frames"),
                "max_detection_age_sec": LaunchConfiguration("max_detection_age_sec"),
                "max_inter_detection_gap_sec": LaunchConfiguration("max_inter_detection_gap_sec"),
                "dry_run": LaunchConfiguration("dry_run"),
                "log_every_n_status": LaunchConfiguration("log_every_n_status"),
            }],
        ),
    ])

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("device", default_value="auto"),
        DeclareLaunchArgument("model_root", default_value=""),
        DeclareLaunchArgument("dictionary", default_value="DICT_4X4_1000"),
        DeclareLaunchArgument("hamming_dist", default_value="0"),
        DeclareLaunchArgument("show_window", default_value="true"),
        DeclareLaunchArgument("max_detection_age_sec", default_value="0.5"),
        DeclareLaunchArgument("require_matching_stamp", default_value="true"),
        DeclareLaunchArgument("log_every_n_frames", default_value="1"),
        DeclareLaunchArgument("enable_performance_logger", default_value="true"),
        DeclareLaunchArgument("performance_csv_path", default_value=""),
        DeclareLaunchArgument("performance_output_dir", default_value=""),
        DeclareLaunchArgument("performance_log_every_n_messages", default_value="10"),
        DeclareLaunchArgument("python_prefix", default_value=""),
        Node(
            package="external_model_detectors",
            executable="deeptag_detector_node",
            name="deeptag_detector_node",
            output="screen",
            prefix=LaunchConfiguration("python_prefix"),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "debug_topic": "/deeptag/debug_image",
                "detections_topic": "/deeptag/detections",
                "device": LaunchConfiguration("device"),
                "model_root": LaunchConfiguration("model_root"),
                "dictionary": LaunchConfiguration("dictionary"),
                "hamming_dist": LaunchConfiguration("hamming_dist"),
                "image_queue_depth": 1,
                "log_every_n_frames": LaunchConfiguration("log_every_n_frames"),
            }],
        ),
        Node(
            package="detection_viewer",
            executable="detection_live_viewer_node",
            name="deeptag_live_viewer_node",
            output="screen",
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": "/deeptag/detections",
                "overlay_topic": "/deeptag/live_overlay",
                "detector_label": "DeepTag",
                "overlay_color": "orange",
                "show_window": LaunchConfiguration("show_window"),
                "window_name": "ObjRecInROS DeepTag",
                "max_detection_age_sec": LaunchConfiguration("max_detection_age_sec"),
                "require_matching_stamp": LaunchConfiguration("require_matching_stamp"),
            }],
        ),
        Node(
            package="performance_logger",
            executable="performance_logger_node",
            name="deeptag_performance_logger_node",
            output="screen",
            condition=IfCondition(LaunchConfiguration("enable_performance_logger")),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": "/deeptag/detections",
                "detector_name": "deeptag",
                "csv_path": LaunchConfiguration("performance_csv_path"),
                "output_dir": LaunchConfiguration("performance_output_dir"),
                "log_every_n_messages": LaunchConfiguration("performance_log_every_n_messages"),
            }],
        ),
    ])

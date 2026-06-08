from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("dictionary", default_value="DICT_4X4_1000"),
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
            package="opencv_aruco_detector",
            executable="opencv_aruco_detector_node",
            name="opencv_aruco3_detector_node",
            output="screen",
            prefix=LaunchConfiguration("python_prefix"),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "debug_topic": "/opencv_aruco3/debug_image",
                "detections_topic": "/opencv_aruco3/detections",
                "dictionary": LaunchConfiguration("dictionary"),
                "use_aruco3": True,
                "image_queue_depth": 1,
                "log_every_n_frames": LaunchConfiguration("log_every_n_frames"),
            }],
        ),
        Node(
            package="detection_viewer",
            executable="detection_live_viewer_node",
            name="opencv_aruco3_live_viewer_node",
            output="screen",
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": "/opencv_aruco3/detections",
                "overlay_topic": "/opencv_aruco3/live_overlay",
                "detector_label": "OpenCV ArUco3",
                "overlay_color": "yellow",
                "show_window": LaunchConfiguration("show_window"),
                "window_name": "ObjRecInROS OpenCV ArUco3",
                "max_detection_age_sec": LaunchConfiguration("max_detection_age_sec"),
                "require_matching_stamp": LaunchConfiguration("require_matching_stamp"),
            }],
        ),
        Node(
            package="performance_logger",
            executable="performance_logger_node",
            name="opencv_aruco3_performance_logger_node",
            output="screen",
            condition=IfCondition(LaunchConfiguration("enable_performance_logger")),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "detections_topic": "/opencv_aruco3/detections",
                "detector_name": "opencv_aruco3",
                "csv_path": LaunchConfiguration("performance_csv_path"),
                "output_dir": LaunchConfiguration("performance_output_dir"),
                "log_every_n_messages": LaunchConfiguration("performance_log_every_n_messages"),
            }],
        ),
    ])

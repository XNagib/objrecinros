from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/color/image_raw"),
        DeclareLaunchArgument("debug_topic", default_value="/opencv_aruco3/debug_image"),
        DeclareLaunchArgument("detections_topic", default_value="/opencv_aruco3/detections"),
        DeclareLaunchArgument("dictionary", default_value="DICT_4X4_1000"),
        DeclareLaunchArgument("image_queue_depth", default_value="1"),
        DeclareLaunchArgument("log_every_n_frames", default_value="10"),
        DeclareLaunchArgument("python_prefix", default_value=""),
        Node(
            package="opencv_aruco_detector",
            executable="opencv_aruco_detector_node",
            name="opencv_aruco3_detector_node",
            output="screen",
            prefix=LaunchConfiguration("python_prefix"),
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "debug_topic": LaunchConfiguration("debug_topic"),
                "detections_topic": LaunchConfiguration("detections_topic"),
                "dictionary": LaunchConfiguration("dictionary"),
                "use_aruco3": True,
                "image_queue_depth": LaunchConfiguration("image_queue_depth"),
                "log_every_n_frames": LaunchConfiguration("log_every_n_frames"),
            }],
        ),
    ])

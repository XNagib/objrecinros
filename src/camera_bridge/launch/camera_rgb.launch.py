from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("device_index", default_value="0"),
        DeclareLaunchArgument("width", default_value="640"),
        DeclareLaunchArgument("height", default_value="480"),
        DeclareLaunchArgument("fps", default_value="1.0"),
        DeclareLaunchArgument("image_reliability", default_value="best_effort"),
        DeclareLaunchArgument("image_queue_depth", default_value="1"),
        Node(
            package="camera_bridge",
            executable="rgb_camera_node",
            name="rgb_camera_node",
            output="screen",
            parameters=[{
                "device_index": LaunchConfiguration("device_index"),
                "frame_id": "camera_color_optical_frame",
                "image_topic": "/camera/color/image_raw",
                "camera_info_topic": "/camera/color/camera_info",
                "width": LaunchConfiguration("width"),
                "height": LaunchConfiguration("height"),
                "fps": LaunchConfiguration("fps"),
                "image_reliability": LaunchConfiguration("image_reliability"),
                "image_queue_depth": LaunchConfiguration("image_queue_depth"),
            }],
        )
    ])

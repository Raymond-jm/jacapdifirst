from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Real-drive perception test: camera frames -> YOLOv8 segmentation -> overlay/debug topics.
    model = LaunchConfiguration("model")
    device = LaunchConfiguration("device")
    threshold = LaunchConfiguration("threshold")
    cam_num = LaunchConfiguration("cam_num")
    show_camera = LaunchConfiguration("show_camera")
    timer = LaunchConfiguration("timer")

    return LaunchDescription([
        DeclareLaunchArgument(
            "model",
            default_value="/home/raymond/ros2_ws/best.pt",
            description="Path to the trained YOLOv8 segmentation model.",
        ),
        DeclareLaunchArgument(
            "device",
            default_value="cuda:0",
            description="Ultralytics inference device, for example cuda:0 or cpu.",
        ),
        DeclareLaunchArgument(
            "threshold",
            default_value="0.5",
            description="Detection confidence threshold.",
        ),
        DeclareLaunchArgument(
            "cam_num",
            default_value="0",
            description="OpenCV camera index, usually /dev/video0 -> 0.",
        ),
        DeclareLaunchArgument(
            "show_camera",
            default_value="false",
            description="Show raw camera preview from image_publisher_node.",
        ),
        DeclareLaunchArgument(
            "timer",
            default_value="0.03",
            description="Camera publish period in seconds.",
        ),
        Node(
            package="camera_perception_pkg",
            executable="image_publisher_node",
            name="image_publisher_node",
            output="screen",
            parameters=[{
                "data_source": "camera",
                "cam_num": cam_num,
                "pub_topic": "image_raw",
                "logger": show_camera,
                "timer": timer,
            }],
        ),
        Node(
            package="camera_perception_pkg",
            executable="yolov8_node",
            name="yolov8_node",
            output="screen",
            parameters=[{
                "model": model,
                "device": device,
                "threshold": threshold,
            }],
        ),
        Node(
            package="debug_pkg",
            executable="yolov8_visualizer_node",
            name="yolov8_visualizer_node",
            output="screen",
        ),
    ])

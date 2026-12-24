"""Launch the course robot: sim_robot + go_to_goal, optionally with the noise node.

    ros2 launch course_robot go_to_goal.launch.py
    ros2 launch course_robot go_to_goal.launch.py noise:=true pos_std:=0.5 k_turn:=1.0
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    noise = LaunchConfiguration('noise')
    pos_std = LaunchConfiguration('pos_std')
    k_turn = LaunchConfiguration('k_turn')
    # The controller reads the true pose by default, the noisy pose when noise:=true.
    pose_topic = PythonExpression(["'odom_noisy' if '", noise, "' == 'true' else 'odom'"])
    return LaunchDescription([
        DeclareLaunchArgument('noise', default_value='false'),
        DeclareLaunchArgument('pos_std', default_value='0.05'),
        DeclareLaunchArgument('k_turn', default_value='2.0'),
        Node(package='course_robot', executable='sim_robot', name='sim_robot'),
        Node(package='course_robot', executable='noise', name='noise', condition=IfCondition(noise),
             parameters=[{'pos_std': ParameterValue(pos_std, value_type=float)}]),
        Node(package='course_robot', executable='go_to_goal', name='go_to_goal',
             parameters=[{'pose_topic': pose_topic, 'k_turn': ParameterValue(k_turn, value_type=float)}]),
    ])

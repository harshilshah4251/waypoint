"""go_to_goal: the proportional controller of notebook 00 as a ROS 2 node.

Subscribes a pose topic (default /odom, nav_msgs/Odometry). For every pose it receives it
publishes one Twist on /cmd_vel:
    err = wrap(bearing_to_goal - yaw) ; w = k_turn * err ; v = speed
and a zero Twist once the robot is closer than stop_radius to the goal.
"""
import math

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from course_robot.sim_robot import wrap


class GoToGoal(Node):
    def __init__(self):
        super().__init__('go_to_goal')
        self.gx = self.declare_parameter('goal_x', 8.0).value
        self.gy = self.declare_parameter('goal_y', 6.0).value
        self.k_turn = self.declare_parameter('k_turn', 2.0).value
        self.speed = self.declare_parameter('speed', 1.0).value
        self.stop_radius = self.declare_parameter('stop_radius', 0.2).value
        pose_topic = self.declare_parameter('pose_topic', 'odom').value
        self.reached = False
        self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_subscription(Odometry, pose_topic, self.on_pose, 10)

    def on_pose(self, msg):
        p = msg.pose.pose
        x, y = p.position.x, p.position.y
        yaw = 2 * math.atan2(p.orientation.z, p.orientation.w)   # quaternion -> yaw (flat world)
        dx, dy = self.gx - x, self.gy - y
        cmd = Twist()
        if math.hypot(dx, dy) < self.stop_radius:
            if not self.reached:
                self.reached = True
                self.get_logger().info(f'goal reached at ({x:.2f}, {y:.2f})')
        else:
            err = wrap(math.atan2(dy, dx) - yaw)                  # heading error, wrapped
            cmd.linear.x = self.speed
            cmd.angular.z = self.k_turn * err
        self.pub.publish(cmd)


def main():
    rclpy.init()
    node = GoToGoal()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        rclpy.try_shutdown()

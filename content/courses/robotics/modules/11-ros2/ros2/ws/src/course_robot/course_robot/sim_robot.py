"""sim_robot: the unicycle robot of notebook 00 as a ROS 2 node.

Subscribes /cmd_vel (geometry_msgs/Twist): linear.x = speed v (m/s), angular.z = turn rate w (rad/s).
Publishes /odom (nav_msgs/Odometry): true position x, y and heading as a quaternion.
Every dt seconds it applies the latest command with the same equations as notebook 00:
    x += v cos(yaw) dt ; y += v sin(yaw) dt ; yaw = wrap(yaw + w dt)
"""
import math

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


def wrap(a):
    """Wrap an angle into [-pi, pi), as in notebook 00."""
    return (a + math.pi) % (2 * math.pi) - math.pi


class SimRobot(Node):
    def __init__(self):
        super().__init__('sim_robot')
        self.dt = self.declare_parameter('dt', 0.1).value        # step length (s), notebook 00 uses 0.1
        self.x = self.declare_parameter('x0', 0.0).value
        self.y = self.declare_parameter('y0', 0.0).value
        self.yaw = self.declare_parameter('yaw0', 0.0).value
        self.v = 0.0                                              # latest commanded speed
        self.w = 0.0                                              # latest commanded turn rate
        self.pub = self.create_publisher(Odometry, 'odom', 10)
        self.create_subscription(Twist, 'cmd_vel', self.on_cmd, 10)
        self.create_timer(self.dt, self.step)

    def on_cmd(self, msg):
        self.v = msg.linear.x
        self.w = msg.angular.z

    def step(self):
        self.x += self.v * math.cos(self.yaw) * self.dt
        self.y += self.v * math.sin(self.yaw) * self.dt
        self.yaw = wrap(self.yaw + self.w * self.dt)
        odom = Odometry()
        odom.header.stamp = self.get_clock().now().to_msg()
        odom.header.frame_id = 'world'
        odom.child_frame_id = 'base_link'
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.orientation.z = math.sin(self.yaw / 2)    # yaw -> quaternion (z, w only)
        odom.pose.pose.orientation.w = math.cos(self.yaw / 2)
        odom.twist.twist.linear.x = self.v
        odom.twist.twist.angular.z = self.w
        self.pub.publish(odom)


def main():
    rclpy.init()
    node = SimRobot()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        rclpy.try_shutdown()

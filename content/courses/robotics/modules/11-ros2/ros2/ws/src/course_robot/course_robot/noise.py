"""noise: a noisy position sensor.

Subscribes /odom (true pose) and publishes /odom_noisy: x and y plus Gaussian noise
(std pos_std metres), yaw plus Gaussian noise (std yaw_std radians). Default pos_std 0.05 m is
the SENSOR_STD of notebook 00. A fixed seed makes runs repeatable.
"""
import math
import random

import rclpy
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


class Noise(Node):
    def __init__(self):
        super().__init__('noise')
        self.pos_std = self.declare_parameter('pos_std', 0.05).value
        self.yaw_std = self.declare_parameter('yaw_std', 0.0).value
        self.rng = random.Random(self.declare_parameter('seed', 1).value)
        self.pub = self.create_publisher(Odometry, 'odom_noisy', 10)
        self.create_subscription(Odometry, 'odom', self.on_odom, 10)

    def on_odom(self, msg):
        out = Odometry()
        out.header = msg.header
        out.child_frame_id = msg.child_frame_id
        p = msg.pose.pose
        yaw = 2 * math.atan2(p.orientation.z, p.orientation.w)
        yaw += self.rng.gauss(0.0, self.yaw_std)
        out.pose.pose.position.x = p.position.x + self.rng.gauss(0.0, self.pos_std)
        out.pose.pose.position.y = p.position.y + self.rng.gauss(0.0, self.pos_std)
        out.pose.pose.orientation.z = math.sin(yaw / 2)
        out.pose.pose.orientation.w = math.cos(yaw / 2)
        self.pub.publish(out)


def main():
    rclpy.init()
    node = Noise()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        rclpy.try_shutdown()

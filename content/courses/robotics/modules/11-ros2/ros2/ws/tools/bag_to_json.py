"""Read a rosbag2 with rosbag2_py and print the Odometry topics as JSON.

Usage (inside the container, ROS sourced):  python3 bag_to_json.py <bag_dir>
Output: {"topic": [[t_seconds, x, y, yaw], ...], ...} for every nav_msgs/msg/Odometry topic,
        plus "/cmd_vel": [[t, v, w], ...] for geometry_msgs/msg/Twist.
"""
import json
import math
import sys

import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message


def main(path):
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=path), rosbag2_py.ConverterOptions('', ''))
    types = {t.name: t.type for t in reader.get_all_topics_and_types()}
    out = {name: [] for name in types}
    while reader.has_next():
        topic, data, t_ns = reader.read_next()
        msg = deserialize_message(data, get_message(types[topic]))
        t = t_ns * 1e-9
        if types[topic] == 'nav_msgs/msg/Odometry':
            p = msg.pose.pose
            out[topic].append([t, p.position.x, p.position.y,
                               2 * math.atan2(p.orientation.z, p.orientation.w)])
        elif types[topic] == 'geometry_msgs/msg/Twist':
            out[topic].append([t, msg.linear.x, msg.angular.z])
    print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1])

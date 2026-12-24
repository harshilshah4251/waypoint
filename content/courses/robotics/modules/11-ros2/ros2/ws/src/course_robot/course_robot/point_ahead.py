"""point_ahead: ask tf2 for the world position of a point given in the robot frame.

Looks up world <- base_link and converts (ahead_x, ahead_y) in base_link to world coordinates.
Prints the result once and exits. Notebook 00 example: robot at (4, 2), yaw 90 deg, point (2, 0) -> (4, 4).
"""
import rclpy
from geometry_msgs.msg import PointStamped
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener
import tf2_geometry_msgs  # noqa: F401  (registers PointStamped with the tf2 buffer)


def main():
    rclpy.init()
    node = Node('point_ahead')
    ax = node.declare_parameter('ahead_x', 2.0).value
    ay = node.declare_parameter('ahead_y', 0.0).value
    buf = Buffer()
    TransformListener(buf, node)
    pt = PointStamped()
    pt.header.frame_id = 'base_link'
    pt.point.x, pt.point.y = float(ax), float(ay)
    deadline = node.get_clock().now() + Duration(seconds=8)
    code = 1
    while rclpy.ok() and node.get_clock().now() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
        if buf.can_transform('world', 'base_link', Time()):
            out = buf.transform(pt, 'world')
            print(f'point ({ax}, {ay}) in base_link = ({out.point.x:.3f}, {out.point.y:.3f}) in world')
            code = 0
            break
    if code:
        print('no transform world -> base_link received')
    node.destroy_node()
    rclpy.shutdown()
    raise SystemExit(code)

# ROS 2 Lyrical Luth with demo nodes, action demo and tf2 tools for the course.
FROM public.ecr.aws/docker/library/ros:lyrical-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-lyrical-demo-nodes-py \
      ros-lyrical-example-interfaces \
      ros-lyrical-action-tutorials-py \
      ros-lyrical-examples-rclpy-minimal-action-server \
      ros-lyrical-examples-rclpy-minimal-action-client \
      ros-lyrical-tf2-tools \
      ros-lyrical-tf2-geometry-msgs \
      && apt-get clean

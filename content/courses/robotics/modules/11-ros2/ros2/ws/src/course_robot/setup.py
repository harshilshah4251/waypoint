from glob import glob

from setuptools import find_packages, setup

package_name = 'course_robot'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='course',
    maintainer_email='course@example.com',
    description='Notebook 00 go-to-goal robot as ROS 2 nodes',
    license='MIT',
    entry_points={
        'console_scripts': [
            'sim_robot = course_robot.sim_robot:main',
            'go_to_goal = course_robot.go_to_goal:main',
            'noise = course_robot.noise:main',
            'pose_tf = course_robot.pose_tf:main',
            'point_ahead = course_robot.point_ahead:main',
        ],
    },
)

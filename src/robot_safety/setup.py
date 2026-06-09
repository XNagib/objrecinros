from glob import glob
import os

from setuptools import find_packages, setup


package_name = "robot_safety"

setup(
    name=package_name,
    version="0.0.1",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Nagib",
    maintainer_email="khnagib93@gmail.com",
    description="Create 3 safety monitor and dry-run command gate for ObjRecInROS",
    license="AGPL-3.0",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "robot_safety_monitor_node = robot_safety.safety_monitor_node:main",
            "cmd_vel_safety_gate_node = robot_safety.cmd_vel_gate_node:main",
        ],
    },
)

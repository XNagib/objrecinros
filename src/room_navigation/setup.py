from glob import glob
import os

from setuptools import find_packages, setup


package_name = "room_navigation"

setup(
    name=package_name,
    version="0.0.1",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (os.path.join("share", package_name, "config"), glob("config/*.json")),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Nagib",
    maintainer_email="khnagib93@gmail.com",
    description="Dry-run room/tag navigation decision layer for ObjRecInROS",
    license="AGPL-3.0",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "room_tag_navigator = room_navigation.room_tag_navigator_node:main",
            "room_motion_controller = room_navigation.room_motion_controller_node:main",
            "tag_approach_controller = room_navigation.tag_approach_controller_node:main",
        ],
    },
)

from glob import glob
import os

from setuptools import find_packages, setup


package_name = "sut_aruconet_detector"

setup(
    name=package_name,
    version="0.0.1",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
        (
            os.path.join("share", package_name, "models", "SUT-ArUcoNet-v1"),
            glob("models/SUT-ArUcoNet-v1/*"),
        ),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Nagib",
    maintainer_email="khnagib93@gmail.com",
    description="SUT-ArUcoNet v1 ROS 2 detector and live viewer for ObjRecInROS",
    license="AGPL-3.0",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "sut_detector_node = sut_aruconet_detector.detector_node:main",
            "sut_live_viewer_node = sut_aruconet_detector.live_viewer_node:main",
        ],
    },
)

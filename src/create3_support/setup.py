from glob import glob
import os

from setuptools import find_packages, setup


package_name = "create3_support"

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
    description="Optional Create 3 feedback and mission helper integration for ObjRecInROS",
    license="AGPL-3.0",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "create3_feedback_node = create3_support.feedback_node:main",
        ],
    },
)

from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'camera_bridge'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Nagib',
    maintainer_email='khnagib93@gmail.com',
    description='Simple RGB camera publisher for ObjRecInROS',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        "console_scripts": [
            "rgb_camera_node = camera_bridge.rgb_camera_node:main",
        ],
    },
)

import os
from pathlib import Path

from setuptools import find_packages, setup


package_name = "external_model_detectors"


def data_tree(target_root: str, source_root: str):
    rows = []
    source = Path(source_root)
    if not source.exists():
        return rows

    for root, dirs, files in os.walk(source):
        dirs[:] = [name for name in dirs if name != "__pycache__"]
        usable_files = [
            os.path.join(root, name)
            for name in files
            if not name.endswith((".pyc", ".pyo"))
        ]
        if not usable_files:
            continue
        rel = Path(root).relative_to(source).as_posix()
        target = os.path.join("share", package_name, target_root) if rel == "." else os.path.join(
            "share",
            package_name,
            target_root,
            rel,
        )
        rows.append((target, usable_files))
    return rows


setup(
    name=package_name,
    version="0.0.1",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (os.path.join("share", package_name, "launch"), [str(path) for path in Path("launch").glob("*.launch.py")]),
        *data_tree("adapters", "adapters"),
        *data_tree("src/aruco_nn", "src/aruco_nn"),
        *data_tree("vendor/deeptag", "vendor/deeptag"),
        *data_tree("vendor/deeparuco", "vendor/deeparuco"),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Nagib",
    maintainer_email="khnagib93@gmail.com",
    description="DeepTag and DeepArUco++ ROS 2 detector wrappers for ObjRecInROS",
    license="Mixed: see vendor provenance manifests",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "deeptag_detector_node = external_model_detectors.deeptag_node:main",
            "deeparuco_detector_node = external_model_detectors.deeparuco_node:main",
        ],
    },
)

# Raspberry Pi Bring-Up Notes

These notes preserve the recovered Pi setup workflow without credentials.

## SSH Access

The Pi was reachable from the laptop over the local network:

```bash
ssh nagib@objrec-pi.local
```

If mDNS is unavailable, use the Pi IP address instead of `objrec-pi.local`.

## Runtime Container

The Pi runtime uses the `pi-runtime` compose profile:

```bash
docker build -f docker/base.Dockerfile -t objrecinros-base:latest .
docker compose --profile pi build
docker compose --profile pi up -d
docker compose --profile pi exec pi-runtime bash
```

The Pi service runs with host networking, privileged device access, `/dev` mounted into the container, and `/dev/video0` explicitly mapped for camera access.

## Camera Node

Inside the built ROS workspace, the RGB camera node was run with:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
ros2 launch camera_bridge camera_rgb.launch.py
```

The expected RGB topics are:

```text
/camera/color/image_raw
/camera/color/camera_info
```

## Laptop Visualization

For X11 visualization from the development machine, the recovered notes used:

```bash
xhost +si:localuser:root
docker compose up -d workspace-dev
docker compose exec workspace-dev bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
ros2 run rqt_image_view rqt_image_view
```

This was used for debugging image topics. The Pi itself remains a headless runtime machine.

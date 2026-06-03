# ObjRecInROS

Object Recognition in ROS for a mobile robot platform.

## Hardware
- Raspberry Pi 5
- Orbbec Astra Pro NL
- Unitree 4D LiDAR L1 PM
- iRobot Create 3

## Machine roles

### Raspberry Pi 5
- Camera connection
- Later LiDAR connection
- Later robot interface
- Headless runtime only

### Linux PC / laptop
- Main development machine
- Camera debugging
- RViz / visualization
- Gazebo simulation

### Windows PC
- Optional dev machine
- Code editing
- Git
- Remote SSH / remote VS Code
- Not the preferred first hardware host

## Target stack
- Ubuntu 24.04
- ROS 2 Jazzy
- Gazebo Harmonic

## Current temporary host
- Ubuntu 22.04 laptop
- Docker-based development

## Docker profiles
- dev
- sim
- viz
- pi

## Recovered notes
- Pi bring-up notes: `docs/pi_bringup.md`
- Orbbec/OpenNI depth notes: `docs/depth_orbbec_openni.md`
- Recovered OpenNI depth experiments: `experiments/depth_openni/`

## Initial topics
- /camera/color/image_raw
- /camera/depth/image_raw
- /camera/color/camera_info
- /aruco/detections
- /aruco/debug_image
- /lidar/points
- /lidar/imu
- /cmd_vel
- /mission/goal_room

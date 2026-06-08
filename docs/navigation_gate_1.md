# Navigation Gate 1: Room Tag Decision Dry Run

Use this gate after the detector gate and before any autonomous motion.

Navigation Gate 1 status: detector navigation dry run passed. Autonomous motion is not started.

Allowed detector topics:

```text
Primary:  /sut_aruconet/detections
Baseline: /opencv_aruco/detections
```

Do not use these diagnostic detector topics for navigation:

```text
/deeptag/detections
/deeparuco/detections
```

## Interface

Node:

```text
package: room_navigation
node: room_tag_navigator
```

Input:

```text
perception_msgs/msg/ArucoDetections
default topic: /sut_aruconet/detections
```

Output:

```text
std_msgs/msg/String JSON
default topic: /room_navigation/status
```

The status JSON includes:

```text
state
proposed_action
dry_run
nearest_tag_id
nearest_room_name
current_tag_id
current_room_name
target_tag_id
target_room_name
stable
stable_count
stable_frames_required
selection_mode
area_px
area_ratio
pose_distance_m
message_age_ms
detections_topic
```

States:

```text
searching
tag_visible
target_found
stale
no_detection
```

Proposed actions:

```text
stop
rotate_search
approach
continue_search
```

## Decision Logic

The navigator:

```text
1. rejects stale detection messages using the detection header stamp,
2. uses only decoded detections,
3. chooses nearest tag by pose distance if a future detector message provides pose fields,
4. otherwise chooses the decoded marker with the largest image area,
5. requires stable detection for stable_frames consecutive messages before declaring current room,
6. publishes dry-run status only.
```

The current detector message has no pose fields, so Navigation Gate 1 uses `selection_mode=marker_area`.

The default room config is:

```text
src/room_navigation/config/rooms.json
```

It currently contains placeholder entries for observed live gate tags `825` and `826`. Replace the room names and target metadata with the final robot room map before autonomous navigation.

## Common WSL Setup

Run in every WSL terminal:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose the active network:
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml

cd /mnt/d/ObjRecinROS/objrecinros_robot
```

Verify the camera and detector graph before the dry run:

```bash
ros2 topic list --no-daemon | grep -E 'camera|sut|opencv|room'
ros2 topic hz /camera/color/image_raw
```

Expected:

```text
/camera/color/image_raw appears
camera rate is stable
```

## Build

In WSL:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate

cd /mnt/d/ObjRecinROS/objrecinros_robot
colcon build --symlink-install
source install/setup.bash
```

Expected:

```text
Summary: all packages finished
```

## Mode A: Existing Detector Topic Only

Use this when SUT or OpenCV is already running.

SUT topic:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  dry_run:=true
```

OpenCV baseline topic:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/opencv_aruco/detections \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  dry_run:=true
```

In another WSL terminal:

```bash
ros2 topic echo --full-length /room_navigation/status std_msgs/msg/String
```

Expected:

```text
state becomes tag_visible after decoded detections arrive
state becomes target_found only after stable_frames consecutive messages for target_tag_id
proposed_action is stop when target_found
dry_run is true
```

## Mode B: Laptop SUT Detector + Navigator

Use laptop GPU SUT as the primary navigation perception source.

```bash
ros2 launch room_navigation laptop_sut_room_navigation_dry_run.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=416 \
  conf:=0.25 \
  iou:=0.5 \
  max_hamming:=0 \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  dry_run:=true \
  log_every_n_frames:=1 \
  log_every_n_status:=1
```

Expected detector log:

```text
actual_torch_device=cuda:0
torch.cuda.is_available()=True
SUT frame N: raw_boxes=..., published=..., decoded=...
```

Expected navigator log:

```text
Room decision: state=tag_visible or target_found, action=..., nearest=..., current=..., dry_run=True
```

## Mode C: Pi SUT Detector + Navigator

Use this only when you intentionally want detector inference on the Pi CPU. Run it in a second Pi container terminal while the Pi camera node is running.

Inside the Pi container:

```bash
source /opt/ros/jazzy/setup.bash
source /opt/objrec-ml/bin/activate
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose the active network:
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///tmp/cyclonedds_wifi.xml

ros2 launch room_navigation pi_sut_room_navigation_dry_run.launch.py \
  python_prefix:=/opt/objrec-ml/bin/python \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  dry_run:=true \
  log_every_n_frames:=1 \
  log_every_n_status:=1
```

In WSL, echo status:

```bash
ros2 topic echo --full-length /room_navigation/status std_msgs/msg/String
```

Expected:

```text
status messages are visible in WSL
dry_run is true
no /cmd_vel is published
```

## Mode D: OpenCV Baseline Detector + Navigator

Use OpenCV ArUco as the fast Pi/laptop CPU baseline.

In WSL:

```bash
ros2 launch room_navigation opencv_room_navigation_dry_run.launch.py \
  dictionary:=DICT_4X4_1000 \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  dry_run:=true \
  log_every_n_frames:=1 \
  log_every_n_status:=1
```

Expected:

```text
OpenCV ArUco frame N: published=..., decoded=..., ids=...
Room decision: state=tag_visible or target_found, action=..., nearest=..., current=...
```

## Save A Short Status Log

Optional, WSL:

```bash
mkdir -p experiments/navigation_gate_1
timeout 20s ros2 topic echo --full-length /room_navigation/status std_msgs/msg/String \
  > experiments/navigation_gate_1/status_echo.txt
```

## Safety Checks

Before moving to any motion gate, confirm:

```bash
ros2 topic list --no-daemon | grep cmd_vel
```

Expected for Navigation Gate 1:

```text
No navigation node publishes /cmd_vel
```

Also confirm every status message says:

```text
"dry_run":true
```

## Gate Pass Criteria

Navigation Gate 1 passes when:

```text
SUT topic dry run identifies the nearest visible decoded tag.
SUT topic dry run declares current_room only after stable_frames messages.
SUT topic dry run reports target_found for target_tag_id after stability.
OpenCV topic dry run repeats the same room/tag decision behavior.
Stale or missing detections produce stale/no_detection/searching states.
No real /cmd_vel is published.
```

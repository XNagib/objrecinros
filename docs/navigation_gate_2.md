# Navigation Gate 2: Motion Safety Dry Run And Depth Preparation

Use this gate after Navigation Gate 1. This is still not autonomous navigation.

Status:

```text
Detector navigation dry run passed.
Autonomous motion is not started.
This gate creates /cmd_vel but defaults to zero velocity only.
```

## Safety Defaults

The motion controller defaults are intentionally conservative:

```text
package: room_navigation
node: room_motion_controller

status_topic: /room_navigation/status
cmd_vel_topic: /cmd_vel
motion_enabled: false
controller dry_run: true
max_linear_speed: 0.04 m/s
max_angular_speed: 0.15 rad/s
status_timeout_sec: 2.0
```

Actual nonzero velocity requires all of these:

```text
controller motion_enabled=true
controller dry_run=false
latest /room_navigation/status JSON has dry_run=false
status is fresh, not timed out
proposed action allows motion
```

Do not use those settings in this gate.

## Motion Controller Behavior

The controller subscribes to:

```text
/room_navigation/status
```

The controller publishes:

```text
/cmd_vel
```

Behavior:

```text
motion_enabled=false -> always publish zero Twist
controller dry_run=true -> always publish zero Twist
status dry_run=true -> always publish zero Twist
status dry_run missing/invalid -> always publish zero Twist
state=target_found -> stop
state=stale -> stop
status timeout/no status -> stop
state=searching/no_detection -> proposed slow rotate, but actual zero with safe defaults
action=approach -> proposed slow forward, but actual zero with safe defaults
```

Controller logs include:

```text
motion_enabled
controller_dry_run
status_dry_run
proposal_reason
zero_reason
published_linear
published_angular
```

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

## Build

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

## Test A: Controller Only, No Status

This tests the watchdog. It should publish zero Twist because no status arrives.

Terminal 1:

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  motion_enabled:=false \
  controller_dry_run:=true \
  log_every_n_commands:=1
```

Terminal 2:

```bash
ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist
```

Expected:

```text
linear:
  x: 0.0
angular:
  z: 0.0
```

Log expectation:

```text
reason=watchdog_no_status
zero_reason=watchdog_no_status
controller_dry_run=True
published_linear=0.000
published_angular=0.000
```

## Test B: Inject no_detection Status

This tests that a no-detection/search action remains zero with safe defaults.

Terminal 1:

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  motion_enabled:=false \
  controller_dry_run:=true \
  log_every_n_commands:=1
```

Terminal 2:

```bash
ros2 topic pub --once /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"no_detection\",\"proposed_action\":\"rotate_search\",\"dry_run\":true}'}"

ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist
```

Expected:

```text
The controller may log proposed_angular=0.150.
The actual published angular.z remains 0.0 because motion_enabled=false and controller_dry_run=true.
```

## Gate 2.5: Real-Motion Interlock Hardening

Gate 2.5 adds a second dry-run interlock from the navigation status itself. This prevents real motion if the navigator is still publishing dry-run decisions.

Nonzero `/cmd_vel` is refused unless every condition is true:

```text
controller motion_enabled=true
controller dry_run=false
latest /room_navigation/status JSON dry_run=false
latest status is fresh
state/proposed_action allows motion
```

If the status JSON has `dry_run=true`, or if `dry_run` is missing or not a boolean, the controller publishes zero even when `motion_enabled=true` and controller `dry_run=false`.

Useful isolated test setup:

```bash
export ROS_DOMAIN_ID=87
unset CYCLONEDDS_URI
```

Example hardening test:

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  motion_enabled:=true \
  controller_dry_run:=false \
  log_every_n_commands:=1
```

Then publish a fake dry-run navigation status:

```bash
ros2 topic pub --once /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"tag_visible\",\"proposed_action\":\"approach\",\"dry_run\":true}'}"
```

Expected log:

```text
proposal_reason=approach_proposal
zero_reason=status_dry_run_true
motion_enabled=True
controller_dry_run=False
status_dry_run=True
published_linear=0.000
published_angular=0.000
```

Also test missing `dry_run`:

```bash
ros2 topic pub --once /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"tag_visible\",\"proposed_action\":\"approach\"}'}"
```

Expected log:

```text
zero_reason=status_dry_run_missing_or_invalid
status_dry_run=missing_or_invalid
published_linear=0.000
published_angular=0.000
```

## Test C: SUT Detector + Navigator + Motion Controller

Use laptop GPU SUT as the primary detector and keep motion disabled.

```bash
ros2 launch room_navigation sut_navigation_motion_safety_dry_run.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=416 \
  conf:=0.25 \
  iou:=0.5 \
  max_hamming:=0 \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  motion_enabled:=false \
  navigator_dry_run:=true \
  controller_dry_run:=true \
  log_every_n_frames:=1 \
  log_every_n_status:=1 \
  log_every_n_commands:=1
```

In another terminal:

```bash
ros2 topic echo --full-length --once /room_navigation/status std_msgs/msg/String
ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist
```

Expected:

```text
status eventually shows state=target_found for target_tag_id=826 if the tag is visible
/cmd_vel linear.x=0.0 and angular.z=0.0
motion safety logs published_linear=0.000 and published_angular=0.000
```

## Test D: OpenCV Baseline + Navigator + Motion Controller

Use OpenCV ArUco as the CPU baseline and keep motion disabled.

```bash
ros2 launch room_navigation opencv_navigation_motion_safety_dry_run.launch.py \
  dictionary:=DICT_4X4_1000 \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  motion_enabled:=false \
  navigator_dry_run:=true \
  controller_dry_run:=true \
  log_every_n_frames:=1 \
  log_every_n_status:=1 \
  log_every_n_commands:=1
```

In another terminal:

```bash
ros2 topic echo --full-length --once /room_navigation/status std_msgs/msg/String
ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist
```

Expected:

```text
status eventually shows state=target_found for target_tag_id=826 if the tag is visible
/cmd_vel linear.x=0.0 and angular.z=0.0
```

## Save Short Logs

Optional:

```bash
mkdir -p experiments/navigation_gate_2

timeout 20s ros2 topic echo --full-length /room_navigation/status std_msgs/msg/String \
  > experiments/navigation_gate_2/status_echo.txt

timeout 20s ros2 topic echo /cmd_vel geometry_msgs/msg/Twist \
  > experiments/navigation_gate_2/cmd_vel_echo.txt
```

Generated experiment logs are ignored by Git.

## Depth Obstacle Stop Preparation

Depth is not connected to `/cmd_vel` in this gate.

Possible depth topics to look for:

```text
/camera/depth/image_raw
/camera/depth/camera_info
/camera/depth_registered/image_raw
/depth/image_raw
/depth/camera_info
Any Orbbec/OpenNI depth topics present in ros2 topic list
```

Discovery result on 2026-06-08:

```text
Visible topics:
/camera/color/camera_info
/camera/color/image_raw
/parameter_events
/rosout

No depth image or depth camera_info topics were present.
```

This does not block Navigation Gate 2. It only means obstacle-stop integration cannot be wired yet.

Recheck depth topics:

```bash
ros2 topic list --no-daemon | grep -Ei 'depth|camera'
```

Inspect a candidate depth topic:

```bash
ros2 topic info -v /camera/depth/image_raw
ros2 topic hz /camera/depth/image_raw
ros2 topic echo --once /camera/depth/image_raw --field header
ros2 topic info -v /camera/depth/camera_info
```

Save one depth frame if a depth topic exists:

```bash
python - <<'PY'
import rclpy
from sensor_msgs.msg import Image

topic = "/camera/depth/image_raw"
out = "experiments/navigation_gate_2/depth_header_sample.txt"

rclpy.init()
node = rclpy.create_node("depth_header_once")
done = False

def cb(msg):
    global done
    with open(out, "w", encoding="utf-8") as handle:
        handle.write(f"stamp={msg.header.stamp.sec}.{msg.header.stamp.nanosec:09d}\n")
        handle.write(f"frame_id={msg.header.frame_id}\n")
        handle.write(f"width={msg.width}\n")
        handle.write(f"height={msg.height}\n")
        handle.write(f"encoding={msg.encoding}\n")
        handle.write(f"step={msg.step}\n")
    done = True

node.create_subscription(Image, topic, cb, 10)
while rclpy.ok() and not done:
    rclpy.spin_once(node, timeout_sec=2.0)

node.destroy_node()
rclpy.shutdown()
PY
```

When a valid depth topic exists, the next preparation step is a separate depth monitor node or script that:

```text
subscribes to the depth image,
computes median valid depth in a central ROI,
publishes/logs nearest obstacle distance,
does not publish /cmd_vel and is not wired into motion control yet.
```

## Observed Gate Result

Observed on 2026-06-08 with the robot stationary and Pi RGB camera publishing `/camera/color/image_raw`:

```text
Full workspace build: passed
Controller-only watchdog: /cmd_vel existed and published zero Twist
Injected no_detection: proposed_angular=0.150, published_angular=0.000
SUT + navigator + controller: state=target_found, action=stop, /cmd_vel zero
OpenCV + navigator + controller: state=target_found, action=stop, /cmd_vel zero
Depth topics: not present
Gate 2.5 status dry_run=true interlock: /cmd_vel zero with motion_enabled=true and controller_dry_run=false
Gate 2.5 missing status dry_run interlock: /cmd_vel zero with motion_enabled=true and controller_dry_run=false
Gate 2.5 timeout after safe status: /cmd_vel zero
Gate 2.5 target_found with status dry_run=false: /cmd_vel zero
Autonomous motion: not started
```

Saved local logs:

```text
experiments/navigation_gate_2/controller_only.log
experiments/navigation_gate_2/cmd_vel_controller_only.txt
experiments/navigation_gate_2/injected_no_detection_controller.log
experiments/navigation_gate_2/cmd_vel_injected_no_detection.txt
experiments/navigation_gate_2/sut_motion_safety.log
experiments/navigation_gate_2/cmd_vel_sut_motion_safety.txt
experiments/navigation_gate_2/status_sut_motion_safety.txt
experiments/navigation_gate_2/opencv_motion_safety.log
experiments/navigation_gate_2/cmd_vel_opencv_motion_safety.txt
experiments/navigation_gate_2/status_opencv_motion_safety.txt
experiments/navigation_gate_2_5/*_controller.log
experiments/navigation_gate_2_5/*_cmd_vel_summary.json
experiments/navigation_gate_2_5/*_log_tail.txt
```

## Gate Pass Criteria

Navigation Gate 2 passes when:

```text
/cmd_vel exists while the motion controller is running.
/cmd_vel is always zero with motion_enabled=false and controller dry_run=true.
/cmd_vel is zero if the latest status has dry_run=true.
/cmd_vel is zero if the latest status has missing or invalid dry_run.
target_found status produces stop.
no status or stale status produces stop.
searching/no_detection may propose slow rotation but publishes zero with safe defaults.
SUT stack and OpenCV stack both run with the controller in dry-run mode.
Depth topic availability is documented.
Autonomous motion is still not started.
```

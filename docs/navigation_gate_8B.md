# Navigation Gate 8B: Live SUT Target-Aware Route Policy Dry Run

Gate 8B validates the Gate 8A route policy with the real SUT-ArUcoNet v1 laptop detector stream and real camera/tag observations.

This gate is dry-run only.
No detector/model code is changed.
SUT-ArUcoNet v1 is the only navigation detector.
No physical motion is allowed.
No real `/cmd_vel` publisher should be started.

## Status

```text
Status: passed on 2026-06-09.
Pass/fail: PASS.
Topology: Gate 5B Wi-Fi laptop detector transport plus Pi USB-C Create 3 control.
Controller output: /gate8b/cmd_vel_test only.
Real /cmd_vel: Publisher count stayed 0 during the gate.
```

Gate 8B initially exposed a mixed-marker policy gap: if tag 825 stayed visible while tag 826 appeared, the old navigator selected the nearest/largest marker first and only then checked whether it was the target. The navigator policy was corrected to select a visible requested target tag before falling back to nearest/largest non-target selection. No detector/model code was changed.

## Required Policy

```text
target_tag_id=826
route_policy_enabled=false
non_target_action=continue_search

No marker:
  expected state=no_detection or searching
  expected proposed_action=rotate_search

Only tag 825 visible:
  expected state=tag_visible after stable frames
  expected route_role=non_target
  expected proposed_action=continue_search
  must not target_found
  must not approach

Tag 826 visible:
  expected state=target_found after stable frames
  expected route_role=target
  expected proposed_action=stop

825 visible first, then 826:
  825 stays non_target/continue_search
  826 transitions to target_found/stop
```

## Preflight

Use the Gate 5B DDS topology. Update the IP addresses in the XML files if the current Wi-Fi addresses changed.

On WSL:

```bash
hostname -I
ip route get 10.141.134.5
```

On the Pi host:

```bash
date -Ins
timedatectl | sed -n '1,10p'
ip -br -4 addr
ping -c 4 192.168.186.2
vcgencmd get_throttled
vcgencmd measure_temp
```

Inside the Pi container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml
ros2 daemon stop

mkdir -p experiments/navigation_gate_8/live_sut_dry_run/preflight

ros2 node list --no-daemon \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/node_list_before.txt

ros2 topic info -v /room_navigation/status \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/status_info_before.txt || true

ros2 topic info -v /cmd_vel \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/cmd_vel_info_before.txt

ros2 topic info -v /sut_aruconet/detections \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/sut_detections_info_before.txt || true

ros2 topic echo --once /battery_state sensor_msgs/msg/BatteryState \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/battery_state_before.txt
```

Expected before starting navigator/controller:

```text
/room_navigation/status Publisher count: 0
/cmd_vel Publisher count: 0
/cmd_vel Subscription count: 1 from /motion_control
vcgencmd get_throttled: throttled=0x0
```

## Start Live Graph

Start the Pi camera at 1 FPS in one Pi container terminal:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml
ros2 daemon stop

ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 fps:=1.0 \
  2>&1 | tee experiments/navigation_gate_8/live_sut_dry_run/camera_node.log
```

Start the laptop SUT detector in WSL:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate5b_laptop_wifi.xml
ros2 daemon stop

ros2 run --prefix /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  sut_aruconet_detector sut_detector_node --ros-args \
  -r __node:=sut_aruconet_detector_node \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p debug_topic:=/sut_aruconet/debug_image \
  -p device:=0 \
  -p dictionary:=4x4_1000 \
  -p imgsz:=416 \
  -p conf:=0.25 \
  -p iou:=0.5 \
  -p max_hamming:=0 \
  -p log_every_n_frames:=1 \
  2>&1 | tee experiments/navigation_gate_8/live_sut_dry_run/sut_detector_laptop.log
```

Verify detection transport from the Pi:

```bash
ros2 topic info -v /sut_aruconet/detections \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/sut_detections_info_after_start.txt

ros2 topic echo --once /sut_aruconet/detections perception_msgs/msg/ArucoDetections \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/sut_detections_once.txt
```

Start the Pi navigator:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  status_topic:=/room_navigation/status \
  target_tag_id:=826 \
  dry_run:=true \
  route_policy_enabled:=false \
  non_target_action:=continue_search \
  stable_frames:=2 \
  max_detection_age_sec:=2.0 \
  max_inter_detection_gap_sec:=2.5 \
  publish_period_sec:=0.5 \
  log_every_n_status:=1 \
  2>&1 | tee experiments/navigation_gate_8/live_sut_dry_run/room_tag_navigator.log
```

Start the dry-run/test-topic controller in another Pi container terminal:

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  cmd_vel_topic:=/gate8b/cmd_vel_test \
  motion_enabled:=true \
  controller_dry_run:=true \
  max_linear_speed:=0.0 \
  max_angular_speed:=0.08 \
  status_timeout_sec:=1.0 \
  publish_period_sec:=0.1 \
  log_every_n_commands:=1 \
  2>&1 | tee experiments/navigation_gate_8/live_sut_dry_run/room_motion_controller_dry_run.log
```

Expected:

```text
/cmd_vel still has Publisher count 0.
/gate8b/cmd_vel_test has Publisher count 1 from room_motion_controller.
All /gate8b/cmd_vel_test Twist messages are zero because controller_dry_run=true.
```

## Scenario Capture

Run one monitor command per physical scenario. The monitor only subscribes to topics and writes evidence.

Scenario 1, no visible marker:

```bash
python3 scripts/navigation_gate8b_live_monitor.py \
  --scenario no_marker \
  --duration-sec 20 \
  --output-dir experiments/navigation_gate_8/live_sut_dry_run
```

Scenario 2, only non-target tag 825 visible while target is 826:

```bash
python3 scripts/navigation_gate8b_live_monitor.py \
  --scenario non_target_825 \
  --duration-sec 25 \
  --output-dir experiments/navigation_gate_8/live_sut_dry_run
```

Scenario 3, target tag 826 visible:

```bash
python3 scripts/navigation_gate8b_live_monitor.py \
  --scenario target_826 \
  --duration-sec 25 \
  --output-dir experiments/navigation_gate_8/live_sut_dry_run
```

Scenario 4, 825 visible first, then 826 visible:

```bash
python3 scripts/navigation_gate8b_live_monitor.py \
  --scenario sequence_825_then_826 \
  --duration-sec 120 \
  --output-dir experiments/navigation_gate_8/live_sut_dry_run
```

For scenario 4, start with only tag 825 visible. After stable 825 statuses appear, reveal tag 826 and keep it visible until `target_found`.

Each scenario writes:

```text
experiments/navigation_gate_8/live_sut_dry_run/<scenario>/status_monitor.jsonl
experiments/navigation_gate_8/live_sut_dry_run/<scenario>/cmd_vel_test_monitor.jsonl
experiments/navigation_gate_8/live_sut_dry_run/<scenario>/real_cmd_vel_monitor.jsonl
experiments/navigation_gate_8/live_sut_dry_run/<scenario>/summary.json
```

## Pass Criteria

```text
PASS: Non-target live detections cannot cause accidental target_found.
PASS: Non-target live detections cannot cause approach.
PASS: Target 826 still produces target_found and stop.
PASS: /gate8b/cmd_vel_test remains zero.
PASS: real /cmd_vel has no nonzero messages and Publisher count remains 0.
```

## Live Results

Evidence directory:

```text
experiments/navigation_gate_8/live_sut_dry_run/
```

Scenario summaries:

```text
no_marker: PASS
  observation: no visible marker produced rotate_search
  nonzero_test_cmd_vel_count=0
  nonzero_real_cmd_vel_count=0

non_target_825: PASS
  observation: stable 825 stayed non-target with continue_search
  nonzero_test_cmd_vel_count=0
  nonzero_real_cmd_vel_count=0

target_826: PASS
  observation: target 826 reached target_found/stop
  nonzero_test_cmd_vel_count=0
  nonzero_real_cmd_vel_count=0

sequence_825_then_826: PASS
  duration_sec=120.0
  observation: 825 stayed non-target before 826 reached target_found
  status_count=175
  test_cmd_vel_count=1201
  real_cmd_vel_count=0
  nonzero_test_cmd_vel_count=0
  nonzero_real_cmd_vel_count=0
```

Representative live navigator sequence:

```text
825 only:
  state=tag_visible
  route_role=non_target
  proposed_action=continue_search

826 visible:
  state=target_found
  route_role=target
  proposed_action=stop
```

Safety notes:

```text
No real /cmd_vel publisher was started by the Gate 8B controller.
The dry-run controller published only zero Twist messages on /gate8b/cmd_vel_test.
The laptop detector stream over Wi-Fi remained low-rate/intermittent; stale detections produced stop states, not motion.
Extra image viewers/rqt image subscriptions should stay closed during these low-rate live gates because they can increase load and make the Wi-Fi image/detection stream less reliable.
```

## Decision

Gate 8B passes as live target-aware route-policy validation with the real SUT-ArUcoNet v1 detector stream.

After Gate 8B passes, the next physical gate should be rotate-only again: live multi-marker rotate search with `max_linear_speed:=0.0`.

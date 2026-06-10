# Navigation Gate 13A: Tag Approach Visual-Servo Dry Run

Status: PASS.

Gate 13A implements the first tag-approach visual-servo controller, but keeps it on test topics only. It does not publish real `/cmd_vel`, does not run physical robot motion, does not use depth/IR/pointcloud, and does not change detector/model files.

Evidence:

```text
experiments/navigation_gate_13/tag_approach_visual_servo_dry_run/
```

## Topology

```text
Create 3 <-> Pi over USB-C for base state and future /cmd_vel
Pi RGB camera -> /camera/color/image_raw
Laptop SUT-ArUcoNet v1 CUDA detector -> /sut_aruconet/detections
Pi room_tag_navigator -> /room_navigation/status
Pi tag_approach_controller -> /gate13a/cmd_vel_proposed_test
Pi cmd_vel_safety_gate_node -> /gate13a/cmd_vel_safe_test
```

Real `/cmd_vel` is not used in this gate.

## Model Identity

Gate 13A used the robot-local copy of the public release SUT-ArUcoNet v1 model.

```text
Robot model directory:
src/sut_aruconet_detector/models/SUT-ArUcoNet-v1

Canonical release directory:
D:/ObjRecinROS/public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1
```

Recorded file identity:

```text
detector.pt        5388541 bytes  sha256=4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f
corner_refiner.pt   946109 bytes  sha256=8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933
model_manifest.json   2248 bytes  sha256=e5f444d6617298b8c09dd2f91b0c9d3dbf6b1786f7510699438fc91ac85cefe5
```

SUT runtime settings:

```text
dictionary=4x4_1000
imgsz=416
conf=0.25
iou=0.5
max_hamming=0
device=CUDA laptop GPU
```

## Tag Approach Controller

Node:

```text
room_navigation tag_approach_controller
```

Input:

```text
/room_navigation/status
```

Output:

```text
/gate13a/cmd_vel_proposed_test
/gate13a/tag_approach_status
```

Default Gate 13A parameters:

```text
center_deadband_px=35.0
angular_gain=0.001
max_linear_speed=0.05
max_angular_speed=0.15
stop_area_ratio=0.0065
stop_distance_m=0.35
allow_undecoded_approach=false
status_timeout_sec=0.4
```

The controller refuses to publish to `/cmd_vel` unless `allow_real_cmd_vel_topic=true`; this remains false in Gate 13A.

## Visual-Servo Policy

The controller uses:

```text
center_error_px
area_ratio
pose_distance_m, if available
state
route_role
```

Steering convention:

```text
center_error_px = center_x - image_center_x
negative center_error_px -> tag left -> positive angular.z
positive center_error_px -> tag right -> negative angular.z
```

Linear behavior:

```text
target_candidate off-center -> angular only, linear.x=0.0
target_candidate centered and far -> slow forward
target_candidate centered and close -> stop
target_found -> stop
no_detection/searching -> search rotation when enable_search_rotation=true
stale -> stop
non_target/unknown/waypoint -> stop
undecoded_candidate -> center only by default
```

Forward approach to undecoded markers remains disabled by default.

## Stop Calibration

Initial testing used `stop_area_ratio=0.18`, which was too high for the current camera/tag scale. Live SUT data showed:

```text
centered far target area_ratio:  0.001715 to 0.001752
centered near target area_ratio: 0.007752 to 0.007814
```

Gate 13A therefore uses:

```text
stop_area_ratio=0.0065
```

This threshold is between the observed far and near cases.

## Ordered Wall Route Policy

Gate 13A also keeps the route-policy correction from Gate 8/10 compatible with arbitrary ordered wall routes:

```json
{
  "ordered_wall_tags": [823, 824, 825, 826, 827],
  "target_tag_id": 826
}
```

Rules:

```text
list length must be >= 4
robot may start near any listed tag
current index < target index -> move_right
current index > target index -> move_left
current == target -> stop/success
unknown tag -> do not count as route progress
target not in list -> preflight failure
```

This is dry-run route metadata only; physical route following is not started in Gate 13A.

## Synthetic Tests

Command:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/navigation_gate13a_visual_servo_smoke.py \
  --output-dir experiments/navigation_gate_13/tag_approach_visual_servo_dry_run
```

Result:

```text
PASS
```

Covered cases:

```text
tag left -> angular correction only
tag right -> opposite angular correction
centered far -> slow forward proposal
centered close -> stop
off-center far -> rotate only
stale -> stop
no_detection/searching -> search rotation when enable_search_rotation=true
decoded non-target -> stop
undecoded left -> center only
undecoded centered -> hold, no forward
safety clear -> passes proposed test command
safety blocked -> zero
safety stale/timeout -> zero
safety warning -> rotation-only
```

Ordered wall route smoke:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/navigation_gate13a_ordered_wall_route_smoke.py \
  --output-dir experiments/navigation_gate_13/tag_approach_visual_servo_dry_run
```

Result:

```text
PASS
```

## Live Dry-Run Results

Live recordings:

```text
live/
live_826_left_candidate/
live_826_right_candidate/
live_826_center_far_candidate/
live_826_center_near_calibrated/
```

Observed results:

```text
no marker:
  proposed zero, safe zero, real /cmd_vel messages=0

826 left:
  center_error_px about -184
  proposed angular.z up to +0.15
  proposed linear.x=0.0

826 right:
  center_error_px about +195
  proposed angular.z down to -0.15
  proposed linear.x=0.0

826 centered far:
  area_ratio about 0.0017
  proposed linear.x=0.05
  proposed angular.z=0.0

826 centered near:
  area_ratio about 0.0078
  proposed linear.x=0.0
  proposed angular.z=0.0
```

Every live recording reported:

```text
real_cmd_vel_messages=0
nonzero_real_cmd_vel_count=0
```

## Power And Safety

Pi health after the live dry-run:

```text
vcgencmd get_throttled: throttled=0x0
vcgencmd measure_temp: temp=66.4'C
```

The live safety-gate output stayed zero because the current Create 3 safety state was not clear for motion. The synthetic safety-gate test separately verified clear-state command pass-through.

## Decision

Gate 13A passes.

The next physical gate can test a supervised visual-servo micro-approach only after:

```text
real /cmd_vel remains single-publisher and controlled by the Pi
safety monitor is clear or the blocked reason is understood
controller is remapped from test output to real /cmd_vel intentionally
operator confirms clear area and power cutoff
max speeds remain low
```

Undecoded marker physical approach must remain disabled. Undecoded center-only physical rotation should be tested separately before any forward motion toward unknown markers.

# Navigation Gate 13B: Supervised Physical Tag Visual-Servo Micro-Approach

Status: CENTERED-FORWARD PHYSICAL SUBTEST PASSED. Full Gate 13B remains partial until off-center steering, near-target stop, hidden/stale stop, and induced safety-block cases are physically validated.

Gate 13B is the first physical tag visual-servo micro-approach. It is limited to one visible decoded target tag and remains supervised, time-boxed, and low speed.

Gate 13B does not implement ordered-wall route movement. It does not use depth, does not change detector/model files, and does not run OpenCV, DeepTag, or DeepArUco++ for navigation.

## Gate 13B Result

The centered decoded-target physical micro-approach was executed with target tag `826` visible.

Validated:

```text
target 826 decoded by SUT-ArUcoNet v1
cmd_vel_safety_gate_node was the only real /cmd_vel publisher
tag_approach_controller published only proposed commands
room_motion_controller was not running
real /cmd_vel reached linear.x=0.05 m/s
real /cmd_vel angular.z remained 0.0 rad/s
robot moved forward smoothly
robot stopped immediately after the time-boxed run
Pi remained throttled=0x0
```

Observed transport/safety settings required for the successful run:

```text
camera: 320x240, 1 FPS, best_effort, queue depth 1
status_timeout_sec=1.5
safety_stale_timeout_sec=12.0
```

Physical observation from operator:

```text
moved forward smoothly and stopped immediately; stable; no pulsing
```

Remaining Gate 13B physical checks before ordered-wall travel:

```text
off-center target left/right steering
near-target stop using stop_area_ratio or stop_distance_m
hidden/stale target stop during active run
induced safety blocked/stale zero command
```

## Demo Safety Profile Adjustment

A pre-change audit was collected before deploying the supervised demo profile:

```text
evidence: experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit_before_change
robot_safety_monitor_node: not running
cmd_vel_safety_gate_node: not running
/cmd_vel Publisher count: 0
/cmd_vel subscriber: /motion_control
stop_status.is_stopped: true
dock_status.is_docked: false
wheel_status.wheels_enabled: true
kidnap_status.is_kidnapped: false
battery_state sample: timed out during 5 second audit
hazard_detection sample: timed out during 5 second audit
```

Interpretation: there was no active safety-gate block in the idle graph. The prior blocking behavior was associated with the Gate 13B launch-time safety configuration, especially stale auxiliary topic handling.

## Required Topology

```text
Pi RGB camera -> /camera/color/image_raw
Laptop SUT-ArUcoNet v1 CUDA detector -> /sut_aruconet/detections
Pi room_tag_navigator -> /room_navigation/status
Pi tag_approach_controller -> /gate13b/cmd_vel_proposed
Pi cmd_vel_safety_gate_node -> /cmd_vel
Create 3 motion_control subscribes /cmd_vel
```

Only `cmd_vel_safety_gate_node` may publish real `/cmd_vel`.

The `tag_approach_controller` must publish only to `/gate13b/cmd_vel_proposed`.

`room_motion_controller` must not run.

## Safety Interlocks

Gate 13B adds two explicit real-motion interlocks:

```text
cmd_vel_safety_gate_node refuses /cmd_vel unless allow_real_cmd_vel_topic=true
tag_approach_controller requires /room_navigation/status dry_run=false in the Gate 13B launch
robot_safety_monitor keeps block_on_stop_status=false for Gate 13B
robot_safety_monitor uses safety_profile=demo_supervised for supervised physical demos
cmd_vel_safety_gate_node enforces final speed limits before real /cmd_vel
cmd_vel_safety_gate_node blocks stale proposed commands and explicit aborts
```

The physical launch sets:

```text
room_tag_navigator dry_run=false
tag_approach_controller require_status_dry_run_false=true
tag_approach_controller allow_real_cmd_vel_topic=false
cmd_vel_safety_gate_node safe_cmd_vel_topic=/cmd_vel
cmd_vel_safety_gate_node allow_real_cmd_vel_topic=true
cmd_vel_safety_gate_node warning_policy=pass
cmd_vel_safety_gate_node max_linear_speed=0.05
cmd_vel_safety_gate_node max_angular_speed=0.15
```

This means real `/cmd_vel` can only come from the safety gate, and only after the navigator has intentionally left dry-run mode.

Create 3 `/stop_status` reports whether the robot is currently stopped. A stationary robot normally reports `is_stopped=true`, so Gate 13B does not treat that field as a safety block unless `block_on_stop_status=true` is explicitly set for diagnostics.

The `demo_supervised` safety profile is intended only for supervised, open-space, low-speed physical demos. It keeps real danger states as hard blocks and moves auxiliary stale data into warnings:

```text
hard blocks:
  bumper/hazard hit from /hazard_detection
  cliff or wheel-drop hazard from /hazard_detection
  kidnap/lifted robot
  slipping
  wheels disabled
  critical battery if a fresh battery sample is available
  stale required core safety topics: stop_status, kidnap_status, slip_status, wheel_status
  stale proposed command at cmd_vel_safety_gate_node
  explicit /robot_safety/abort=true

warnings, not motion blockers in demo_supervised:
  stale /battery_state
  stale /dock_status
  stale /odom
  stale or missing IR intensity/opcode topics
  stale or missing optional obstacle topics
```

Create 3 `/hazard_detection` behaved as a sparse/event-like topic during testing. To avoid treating one old event as a live hard block forever, Gate 13B uses `hazard_block_latch_sec=2.0`. A fresh blocking hazard still stops the robot immediately; after the latch window expires without fresh hazard messages, the old event is reported as `stale_hazard:*` warning.

The safety monitor publishes both compatibility fields and explicit reason fields:

```text
reasons / block_reasons
warnings / warn_reasons
stale_topics
stale_warning_topics
```

## Physical Parameters

User-selected Gate 13B limits:

```text
max_linear_speed=0.05 m/s
max_angular_speed=0.15 rad/s
center_deadband_px=35
stop_area_ratio=0.0065
stop_distance_m=0.35
status_timeout_sec=1.5
safety_stale_timeout_sec=12.0
hazard_block_latch_sec=2.0
proposed_cmd_timeout_sec=0.5
safety_profile=demo_supervised
warning_policy=pass
allow_undecoded_approach=false
```

Undecoded candidates remain center-only and cannot cause forward motion.

## Important Target-Candidate Mode

For this micro-approach gate, the navigator is launched with:

```text
navigator_stable_frames=999
```

That keeps a visible target tag as `route_role=target_candidate` while the visual-servo controller performs centering/approach and stops using `stop_area_ratio` or `stop_distance_m`.

Full ordered-wall route movement and final target-arrival semantics are deferred.

## Preflight

Do not start Gate 13B motion until the operator confirms:

```text
Robot on floor
Robot undocked
Clear area
Power cutoff immediately accessible
One operator watching continuously
Target tag visible
```

Pi host:

```bash
vcgencmd get_throttled
vcgencmd measure_temp
```

Pi container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate13a_pi_usb_wifi.xml
ros2 daemon stop

ros2 node list --no-daemon | grep -E 'room_motion_controller|room_tag_navigator|tag_approach_controller|cmd_vel_safety_gate|opencv|deeptag|deeparuco' || true
ros2 topic info -v /cmd_vel
ros2 topic echo --once /robot_safety/status std_msgs/msg/String
ros2 topic hz /camera/color/image_raw
ros2 topic list --no-daemon | grep -E '/camera/(depth|ir)|points' || true
```

Before changing safety behavior or starting motion, record the exact current blocker state:

```bash
mkdir -p experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit

ros2 topic echo --once /robot_safety/status std_msgs/msg/String --field data \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/robot_safety_status_before.txt

timeout 3s ros2 topic echo --once /gate13b/cmd_gate_status std_msgs/msg/String --field data \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/cmd_gate_status_before.txt || true

ros2 topic echo --once /stop_status \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/stop_status_before.txt

ros2 topic echo --once /battery_state \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/battery_state_before.txt

ros2 topic echo --once /dock_status \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/dock_status_before.txt

timeout 3s ros2 topic echo --once /hazard_detection \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/hazard_detection_before.txt || true

ros2 topic echo --once /wheel_status \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/wheel_status_before.txt

ros2 topic echo --once /kidnap_status \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/kidnap_status_before.txt

ros2 topic info -v /cmd_vel \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/cmd_vel_info_before.txt
```

Expected before starting Gate 13B:

```text
/cmd_vel Publisher count: 0
/cmd_vel Subscription count: 1 from /motion_control
no room_motion_controller
no OpenCV/DeepTag/DeepArUco++ detector nodes
no depth/IR/pointcloud topics
throttled=0x0
/robot_safety/status safety_state=clear
```

For laptop GPU inference, the Pi RGB camera must publish raw images with sensor-style QoS and enough frame rate for closed-loop motion. `1.0 FPS` caused late stops and tag overshoot. The supervised Gate 13B physical run worked better after increasing the RGB topic rate; use `fps:=8.0` as the current conservative setting and monitor Pi power/temperature.

```bash
ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 width:=320 height:=240 fps:=8.0 image_reliability:=best_effort image_queue_depth:=1
```

Stop if `/robot_safety/status` is not clear, unless the blocked reason is fully understood and the gate is kept in observation-only mode.

## Start Physical Gate

Pi container single-launch command:

```bash
ros2 launch room_navigation gate13b_pi_camera_nav_feedback.launch.py \
  target_tag_id:=826 \
  device_index:=0 \
  width:=320 \
  height:=240 \
  fps:=8.0 \
  max_linear_speed:=0.05 \
  max_angular_speed:=0.01 \
  center_deadband_px:=50.0 \
  angular_gain:=0.00035 \
  enable_search_rotation:=true \
  search_angular_speed:=0.01 \
  stop_area_ratio:=0.0065 \
  stop_distance_m:=0.35 \
  status_timeout_sec:=1.5 \
  safety_timeout_sec:=0.5 \
  safety_stale_timeout_sec:=12.0 \
  hazard_block_latch_sec:=2.0 \
  proposed_cmd_timeout_sec:=0.5 \
  safety_profile:=demo_supervised \
  block_on_stop_status:=false \
  allow_undecoded_approach:=false \
  warning_policy:=pass \
  allow_rotation_in_warning:=true \
  enable_feedback:=true \
  enable_audio:=true \
  enable_lightring:=true \
  log_every_n_commands:=1
```

This starts the Pi-side camera, navigation, safety gate, and feedback nodes:

```text
camera_bridge RGB node
room_tag_navigator
robot_safety_monitor_node
tag_approach_controller
cmd_vel_safety_gate_node
create3_feedback_node
```

Pi-only OpenCV baseline command:

```bash
ros2 launch room_navigation gate13b_pi_opencv_camera_nav_feedback.launch.py \
  target_tag_id:=826 \
  device_index:=0 \
  width:=320 \
  height:=240 \
  fps:=8.0 \
  max_linear_speed:=0.05 \
  max_angular_speed:=0.01 \
  center_deadband_px:=50.0 \
  angular_gain:=0.00035 \
  enable_search_rotation:=true \
  search_angular_speed:=0.01 \
  stop_area_ratio:=0.0065 \
  safety_profile:=demo_supervised \
  warning_policy:=pass \
  enable_feedback:=true \
  enable_audio:=true \
  enable_lightring:=true \
  log_every_n_commands:=1
```

Use either the SUT/laptop stack or the Pi-only OpenCV baseline, not both at the same time.

Immediately verify:

```bash
ros2 topic info -v /cmd_vel
ros2 node list --no-daemon
```

Expected during Gate 13B:

```text
/cmd_vel Publisher count: 1
/cmd_vel publisher node: cmd_vel_safety_gate_node
/cmd_vel subscriber node: motion_control
room_motion_controller absent
no target visible -> search rotation
target detected off-center -> centering rotation
target centered and far -> slow forward approach
area_ratio >= stop_area_ratio -> stop
feedback cues -> searching, detected/centering, navigating closer, arrived
```

## Evidence Recorder

Run in WSL during each short scenario:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate13a_laptop_wifi.xml

PYTHONDONTWRITEBYTECODE=1 python3 scripts/navigation_gate13b_physical_recorder.py \
  --duration-sec 8 \
  --output-dir experiments/navigation_gate_13/physical_tag_approach_micro/<scenario_name>
```

Suggested scenario names:

```text
target_left
target_right
target_center_far
target_center_near
target_hidden_stale_stop
safety_blocked_or_stale
```

## Stop Procedure

After every scenario:

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

Then stop the Gate 13B launch if needed and confirm:

```bash
ros2 topic info -v /cmd_vel
vcgencmd get_throttled
```

Expected after cleanup:

```text
/cmd_vel Publisher count: 0
throttled=0x0
```

## Acceptance

Gate 13B passes only if:

```text
exactly one real /cmd_vel publisher exists during the gate, cmd_vel_safety_gate_node
off-center target produces physical rotation toward center
centered far target produces slow forward motion
centered near target stops
hidden/stale detections stop
safety blocked/stale produces zero real /cmd_vel
Pi power remains throttled=0x0
detector/model files are unchanged
evidence is saved and committed
```

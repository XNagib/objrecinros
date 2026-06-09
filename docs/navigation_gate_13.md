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
no_detection/stale/searching -> stop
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
stale/no_detection -> stop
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

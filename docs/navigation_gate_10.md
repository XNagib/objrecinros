# Navigation Gate 10A: Undecoded Marker Centering Dry Run

Status:

```text
Gate 10A undecoded-marker centering policy dry-run: PASS on 2026-06-09.
No detector/model code was changed.
No real /cmd_vel motion was used.
No autonomous navigation was started.
```

## Goal

SUT-ArUcoNet can detect a marker candidate while decoding fails because the tag is partially occluded, small, blurred, or off-center. Gate 10A adds a safe policy for that case:

```text
decoded target visible -> existing target policy wins
decoded non-target visible -> existing non-target policy wins
undecoded marker candidate visible and no decoded IDs -> center it angular-only
no detections at all -> existing rotate_search behavior
```

The robot must not treat an undecoded marker as a target candidate and must not drive forward toward it by default.

## Policy Terms

`target_candidate` means:

```text
A decoded target tag is visible but not yet stable for the configured stable_frames count.
```

`undecoded_candidate` means:

```text
A marker-like candidate was detected, but no decoded marker ID is available.
decoded=false or id<0
```

An undecoded candidate is unknown. It is not the target, not a non-target room ID, and not a waypoint.

## Navigator Behavior

The `room_tag_navigator` now publishes:

```text
state=undecoded_marker_visible
route_role=undecoded_candidate
proposed_action=center_unknown
```

Only when all of these are true:

```text
the detection message is fresh
there are zero decoded detections
there is at least one marker/candidate detection
```

The status includes centering fields:

```text
center_x
center_y
image_center_x
center_error_px
area_px
area_ratio
detection_confidence
decoder_confidence
decode_status
candidate_id
```

`center_error_px` is:

```text
center_x - image_width / 2
```

Therefore:

```text
negative center_error_px -> candidate is left of image center
positive center_error_px -> candidate is right of image center
near zero -> candidate is centered
```

## Controller Behavior

The `room_motion_controller` now supports:

```text
proposed_action=center_unknown
```

It produces angular-only correction:

```text
linear.x = 0.0
angular.z = clamp(-center_unknown_gain * center_error_px, -max_angular_speed, max_angular_speed)
```

The sign is inverted because image x increases to the right, while positive `angular.z` rotates left.

Default centering parameters:

```text
center_unknown_gain:=0.001
center_unknown_deadband_px:=20.0
```

If `abs(center_error_px) <= center_unknown_deadband_px`, the controller publishes zero angular correction.

Forward approach to unknown markers remains disabled by default.

## Dry-Run Evidence

Command run in WSL:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select room_navigation
source install/setup.bash

python3 scripts/navigation_gate10a_undecoded_centering_smoke.py \
  --output-dir experiments/navigation_gate_10/undecoded_centering_smoke
```

The smoke test used only synthetic topics:

```text
/gate10/.../detections
/gate10/.../status
/gate10/cmd_vel_test
```

It did not publish real `/cmd_vel`.

Observed summary:

```text
status: PASS
real_cmd_vel_used: false
cmd_vel_topic: /gate10/cmd_vel_test
```

Scenario results:

```text
decoded_target_candidate_then_target_found: PASS
decoded_non_target_continue_search: PASS
undecoded_detection_center_unknown: PASS
no_detection_rotate_search: PASS
stale_detection_stop: PASS
controller_center_unknown_cmd_vel_test: PASS
```

Controller centering result:

```text
centered marker:
  linear.x=0.0
  angular.z=0.0

left marker, center_error_px=-100:
  linear.x=0.0
  angular.z=+0.1

right marker, center_error_px=+100:
  linear.x=0.0
  angular.z=-0.1

stop:
  linear.x=0.0
  angular.z=0.0
```

## Decision

Gate 10A passes:

```text
Decode failures are not mislabeled as target_candidate.
Undecoded marker candidates produce undecoded_marker_visible / center_unknown.
center_unknown produces angular-only test-topic commands.
No forward motion toward unknown markers is enabled.
No real /cmd_vel was used.
```

Next gate should be a live dry-run with real SUT detections and `cmd_vel_topic` remapped to a test topic. Physical centering motion should remain blocked until live dry-run shows stable current-frame behavior.

## Gate 10B: Live SUT Camera Dry Run

Status:

```text
Gate 10B live SUT-ArUcoNet v1 camera dry-run: PASS on 2026-06-09.
No detector/model files may be changed.
No real /cmd_vel may be published.
Controller output must be remapped to /gate10b/cmd_vel_test.
```

Gate 10B validates the Gate 10A policy using real camera frames and the live SUT-ArUcoNet v1 detector stream.

Topology:

```text
Pi camera -> /camera/color/image_raw
Laptop GPU SUT-ArUcoNet v1 -> /sut_aruconet/detections
Pi room_tag_navigator -> /room_navigation/status
Pi room_motion_controller -> /gate10b/cmd_vel_test
Create 3 /cmd_vel -> no publisher from this gate
```

Model identity preflight command:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
python3 scripts/navigation_gate10b_model_identity.py \
  --output-dir experiments/navigation_gate_10/live_sut_dry_run
```

The model identity gate must pass before live testing. Expected SUT-ArUcoNet v1 identity:

```text
robot-local model directory:
  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1

canonical public release model:
  D:/ObjRecinROS/public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1

detector-project stable model reference:
  D:/ObjRecinROS/aruco_detection/model_versions/SUT-ArUcoNet-v1.0.0-live-stable

public detector.pt SHA256:
  4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f

detector-project stable detector.pt SHA256:
  6b0a65546f5d761a46679379f11ed19c34d1895bdd530bc7646df6f5bb7f95df

detector tensor SHA256:
  72516d9e108fb1b773174b5db5e27ba0323492294f7bc23912831e4d224f850f

corner_refiner.pt SHA256:
  8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933
```

The public detector file and detector-project stable detector file are not byte-identical, but the recorded model identity gate says their loaded detector tensor digest is identical. The robot deployment uses the public release file.

Live recorder command template:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source install/setup.bash

python3 scripts/navigation_gate10b_live_recorder.py \
  --scenario no_marker \
  --duration-sec 20 \
  --output-dir experiments/navigation_gate_10/live_sut_dry_run \
  --save-images \
  --max-saved-images 30
```

Supported scenario names:

```text
no_marker
non_target_825
target_826
undecoded_candidate
sequence_825_then_826
mixed_observation
```

Evidence folder:

```text
experiments/navigation_gate_10/live_sut_dry_run/
```

Required files:

```text
model_identity.json
summary.json
<scenario>/status.jsonl
<scenario>/detections.jsonl
<scenario>/cmd_vel_test.jsonl
<scenario>/real_cmd_vel.jsonl
<scenario>/image_manifest.jsonl
<scenario>/frames/*.png when image saving is enabled
<scenario>/topic_list.txt
<scenario>/node_list.txt
<scenario>/cmd_vel_info.txt
```

Observed Gate 10B result:

```text
model identity: PASS
no_marker: PASS
non_target_825: PASS
target_826: PASS
sequence_825_then_826: PASS
real /cmd_vel messages: 0
max test-topic linear.x: 0.0
image evidence: saved PNG frame sequences
rosbag: not used; image sequence plus JSONL timestamp manifests were saved
```

Observed scenario counts:

```text
no_marker:
  image messages: 19
  detection messages: 19
  no_detection/rotate_search statuses: 19

non_target_825:
  decoded IDs: [825]
  non_target/continue_search statuses: 20
  target_found statuses: 0
  approach statuses: 0

target_826:
  decoded IDs: [826]
  target_candidate statuses: 2
  target_found statuses: 4

sequence_825_then_826:
  decoded IDs: [825, 826]
  non_target/continue_search statuses: 30
  target_candidate statuses: 2
  target_found statuses: 13
```

Undecoded candidate observation:

```text
One sequence frame included decoded 826 plus two decode_failed candidates.
The decoded target policy correctly won.
No live frame with only undecoded candidates and zero decoded IDs was observed.
Live undecoded_marker_visible / center_unknown remains pending for a dedicated occlusion/off-center dry-run.
```

Network and QoS notes:

```text
Pi Wi-Fi IP: 192.168.1.103
WSL IP: 192.168.1.196
Windows firewall initially blocked Pi-to-WSL traffic.
A scoped inbound Windows firewall rule for remote address 192.168.1.103 restored DDS discovery.
Gate 10B used Wi-Fi-only CycloneDDS explicit peers for the dry-run detection transport.
The SUT image subscription used image_reliability:=reliable to match the Pi camera publisher over the new router.
```

Gate 10B pass criteria:

```text
SUT model identity passes.
Live camera frames are received.
Live SUT detections are received.
No marker produces no_detection/searching + rotate_search.
Decoded non-target marker produces non_target + continue_search, never approach.
Decoded target marker first produces target_candidate while unstable, then target_found + stop.
Undecoded marker candidates, if observed, produce undecoded_marker_visible + center_unknown.
Controller publishes only to /gate10b/cmd_vel_test.
/gate10b/cmd_vel_test has no forward linear.x command.
Real /cmd_vel receives no messages from this gate.
```

Physical centering motion remains blocked until a dedicated live dry-run observes the pure undecoded-only case and confirms stable current-frame `undecoded_marker_visible / center_unknown` behavior.

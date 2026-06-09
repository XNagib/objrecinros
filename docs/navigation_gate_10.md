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

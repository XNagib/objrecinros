# Navigation Gate 7: SUT-Only Target Reacquisition Rotation

Gate 7 validates a supervised, rotate-only reacquisition behavior using the SUT-ArUcoNet v1 detection stream.

Do not run OpenCV, DeepTag, or DeepArUco++ for navigation in this gate.
Do not start autonomous room-to-room navigation.
Do not use forward linear motion in this gate.

## Status

```text
Gate 7 passed as a supervised SUT-only target reacquisition rotation test on 2026-06-09.

Final topology:
  Create 3 <-> Raspberry Pi over USB-C for /cmd_vel, /odom, /battery_state
  Pi camera publishes /camera/color/image_raw
  Laptop GPU runs SUT-ArUcoNet v1 over Wi-Fi
  Laptop publishes /sut_aruconet/detections only
  Pi runs room_tag_navigator and room_motion_controller
  Laptop does not publish /cmd_vel

Motion mode:
  rotate-only
  max_linear_speed=0.0 m/s
  max_angular_speed=0.08 rad/s
  target_tag_id=826
```

Autonomous or unsupervised floor driving is still not started.

## Safety Confirmation

The operator confirmed before the successful rerun:

```text
CLEAN GATE 7 RERUN READY: only tag 826 will be revealed, clear area, power cutoff accessible, robot supervised
```

## Preflight

Preflight checks passed before the successful rerun:

```text
No stale room_tag_navigator or room_motion_controller nodes were running.
/room_navigation/status had no publisher before starting the navigator.
/cmd_vel Publisher count: 0.
/cmd_vel Subscription count: 1 from Create 3 /motion_control.
/sut_aruconet/detections Publisher count: 1 from laptop sut_aruconet_detector_node.
Initial /sut_aruconet/detections decoded_count=0 with target hidden.
Pi power before motion: throttled=0x0.
Pi temperature before motion: 60.4 C.
```

## Test Parameters

The successful rerun used:

```text
Navigator:
  detections_topic=/sut_aruconet/detections
  status_topic=/room_navigation/status
  target_tag_id=826
  stable_frames=2
  max_detection_age_sec=2.0
  max_inter_detection_gap_sec=3.0
  publish_period_sec=0.25
  dry_run=false

Controller:
  status_topic=/room_navigation/status
  cmd_vel_topic=/cmd_vel
  motion_enabled=true
  dry_run=false
  max_linear_speed=0.0
  max_angular_speed=0.08
  status_timeout_sec=1.2
  publish_period_sec=0.1
```

The 2-frame stability threshold was used because the live camera stream is 1 FPS and the test is a short supervised micro-run. This remains a stable target decision, but it is not a final multi-room navigation policy.

## Result

```text
Initial state:
  target hidden
  decoded_count=0
  navigator state=searching/no_detection
  proposed_action=rotate_search

Motion:
  controller published linear.x=0.0
  controller published angular.z=0.08 during search

Reacquisition:
  tag 826 was decoded by SUT-ArUcoNet v1
  nearest_tag_id=826
  current_tag_id=826 after 2 stable frames
  state=target_found
  proposed_action=stop

Stop:
  room_motion_controller published linear.x=0.0 and angular.z=0.0 for target_found
  /cmd_vel echo after target_found was zero
  final /cmd_vel Publisher count returned to 0 after cleanup

Power:
  Pi power after motion: throttled=0x0
  Pi temperature after motion: 61.5 C
```

Physical operator observation:

```text
The robot rotated in uneven pulses rather than a smooth continuous rotation.
It stopped after tag 826 was visible; the tag appeared to remain in the camera frame at stop.
No uncontrolled motion was reported.
```

The pulse behavior is consistent with the ROS evidence: the live camera/detector path runs at about 1 FPS over Wi-Fi, and the controller publishes zero whenever the navigation status becomes stale or times out. That is correct for safety, but it is not smooth enough for longer autonomous search behavior without improving transport/rate or changing the search policy.

## First Attempt

The first Gate 7 attempt was safe but did not pass:

```text
Target 826 was initially hidden.
The robot entered rotate_search.
Non-target tag 825 became visible and stable.
The navigator selected nearest/current tag 825 and did not reach target_found for 826.
The run timed out and the script sent zero /cmd_vel.
Pi power stayed throttled=0x0.
Final cleanup left /cmd_vel Publisher count: 0.
```

This showed that the current navigator is not yet a full route planner. If non-target tags are visible, it can select the nearest/largest visible tag. Final multi-room navigation needs an explicit target/route policy before longer autonomous motion.

## Evidence

Successful rerun artifacts:

```text
experiments/navigation_gate_7/reacquisition_rotation_826_only/preflight_state.txt
experiments/navigation_gate_7/reacquisition_rotation_826_only/no_decoded_markers_wait.txt
experiments/navigation_gate_7/reacquisition_rotation_826_only/search_status_wait.txt
experiments/navigation_gate_7/reacquisition_rotation_826_only/status_monitor.jsonl
experiments/navigation_gate_7/reacquisition_rotation_826_only/room_tag_navigator.log
experiments/navigation_gate_7/reacquisition_rotation_826_only/room_motion_controller.log
experiments/navigation_gate_7/reacquisition_rotation_826_only/cmd_vel_echo.txt
experiments/navigation_gate_7/reacquisition_rotation_826_only/cmd_vel_after_target_found.txt
experiments/navigation_gate_7/reacquisition_rotation_826_only/pi_host_before.txt
experiments/navigation_gate_7/reacquisition_rotation_826_only/pi_host_after.txt
experiments/navigation_gate_7/reacquisition_rotation_826_only/result.txt
```

Failed first attempt artifacts:

```text
experiments/navigation_gate_7/reacquisition_rotation/result.txt
experiments/navigation_gate_7/reacquisition_rotation/status_monitor.jsonl
experiments/navigation_gate_7/reacquisition_rotation/room_tag_navigator.log
experiments/navigation_gate_7/reacquisition_rotation/room_motion_controller.log
experiments/navigation_gate_7/reacquisition_rotation/cmd_vel_echo.txt
```

## Decision

```text
Gate 7 passes for supervised rotate-only reacquisition of target tag 826 when only target 826 is revealed.
SUT-ArUcoNet v1 remains the only navigation detector.
The Pi remains the safety/control authority.
Laptop GPU inference remains acceptable for this gate over Wi-Fi.
Observed motion was pulsed because stale/timeout safety stops occurred between low-rate detections.
Autonomous multi-room navigation is not approved yet.
```

Before the next navigation gate, decide whether to add a target-specific search/latch policy for non-target markers, or to keep tests constrained to a known single-target scene.

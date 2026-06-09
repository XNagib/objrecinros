# Navigation Gate 11A: Create 3 Support Validation

Status:

```text
Gate 11A Create 3 support validation: PASS on 2026-06-09.
Real feedback passed.
Standalone undock/dock passed near the base.
Detector/model files are unchanged.
SUT-ArUcoNet v1 runtime defaults are unchanged.
No route planning, obstacle avoidance, wall following, or physical room navigation is part of this gate.
No room-navigation /cmd_vel motion was run.
```

Gate 11A validates Create 3 support features only:

```text
real audio/light feedback
standalone undock/dock near the base
no autonomous /cmd_vel navigation
```

## Evidence Folder

```text
experiments/navigation_gate_11/create3_support_live/
```

Expected evidence files:

```text
summary.json
topic_list.txt
action_info.txt
dock_status_before.jsonl
dock_status_after_undock.jsonl
dock_status_after_dock.jsonl
feedback_events.jsonl
feedback_summary.json
dock_undock_summary.json
notes.md
```

## Required Safety State

Before real feedback:

```text
robot stationary
no room-navigation physical motion
no real /cmd_vel publisher from the navigation stack
Create 3 battery OK
Pi vcgencmd get_throttled == throttled=0x0
```

Before standalone dock/undock:

```text
robot on floor near dock
clear area around robot and dock
power cutoff immediately accessible
operator continuously supervising
do not combine dock/undock with room navigation
```

## Feedback Policy

The feedback node subscribes to:

```text
/room_navigation/status
```

It may publish, when explicitly enabled:

```text
/cmd_audio
/cmd_lightring
```

It never publishes `/cmd_vel`.

Feedback events:

```text
searching/no_detection -> searching cue
non_target -> amber non-target cue
target_candidate -> cyan target-candidate cue
target_found -> green success cue
stale/stop -> warning/neutral cue
waypoint -> blue waypoint cue
```

`target_candidate` is intentionally distinct from `non_target`.

Lightring messages use `override_system=True` for cue colors. Gate 11A therefore requires a release/reset message after the test:

```text
override_system=False
```

The node supports:

```text
release_lightring_on_shutdown:=true
auto_release_lightring_sec:=1.0
```

## Preflight Result

The first Pi container preflight failed:

```text
irobot_create_msgs FAIL No module named 'irobot_create_msgs'
```

The Pi runtime Dockerfile already includes `ros-jazzy-irobot-create-msgs` in the current robot repo, but the active Pi image was old. The Pi worktree was dirty and older, so the Gate 11 files were copied with backups instead of forcing a pull.

Pi backup path:

```text
~/objrecinros/backups/gate11_preflight_20260609_134540
```

The Pi runtime image was rebuilt and restarted. After rebuild:

```text
irobot_create_msgs OK
create3_support create3_feedback_node
```

Observed Create 3 interfaces:

```text
/cmd_audio      [irobot_create_msgs/msg/AudioNoteVector]
/cmd_lightring  [irobot_create_msgs/msg/LightringLeds]
/dock_status    [irobot_create_msgs/msg/DockStatus]
/dock           [irobot_create_msgs/action/Dock]
/undock         [irobot_create_msgs/action/Undock]
/led_animation  [irobot_create_msgs/action/LedAnimation]
```

Observed `/cmd_vel` before support tests:

```text
Publisher count: 0
Subscription count: 1
Node name: motion_control
```

Battery before support tests:

```text
percentage: 0.79
voltage: 15.561 V
temperature: 40.45 C
```

Pi power/temperature before feedback:

```text
vcgencmd get_throttled: throttled=0x0
vcgencmd measure_temp: temp=63.1'C
```

The Pi login banner reported that the power supply is not capable of supplying 5A, but `vcgencmd get_throttled` stayed `0x0`; no active undervoltage/throttling was reported.

## Test A: Stationary Real Feedback

Command:

```bash
python3 scripts/navigation_gate11_feedback_live.py \
  --output-dir experiments/navigation_gate_11/create3_support_live \
  --enable-audio \
  --enable-lightring \
  --event-cooldown-sec 0.0 \
  --auto-release-lightring-sec 0.8
```

Observed script result:

```text
status: PASS
create_msgs_available: true
cmd_vel_publishers: 0
event_count: 5
audio_publish_count: 4
lightring_publish_count: 5
lightring_release_count: 6
```

Scenario classification:

```text
searching -> searching
non_target -> non_target
target_candidate -> target_candidate
target_found -> target_found
stale -> stale_or_stop
```

`target_candidate` was not classified as `non_target`.

Pi power after feedback:

```text
vcgencmd get_throttled: throttled=0x0
vcgencmd measure_temp: temp=63.1'C
```

Operator confirmed feedback was OK in the conversation.

## Test B: Standalone Dock/Undock

Status:

```text
PASS.
```

Physical preconditions confirmed before execution:

```text
robot is on the floor near the dock
dock area is clear
power cutoff is immediately accessible
operator is continuously supervising
```

The first dock/undock attempt docked successfully but rejected undock. The runner was tightened before the final rerun:

```text
use BEST_EFFORT /dock_status subscription QoS
require GoalStatus.STATUS_SUCCEEDED
verify /dock_status after each action
wait after dock before sending undock
do not claim undock success from an initially undocked state
```

Final observed sequence:

```text
start: is_docked=true
/undock: accepted=true, STATUS_SUCCEEDED, result is_docked=false
after undock /dock_status: is_docked=false
/dock: accepted=true, STATUS_SUCCEEDED, result is_docked=true
after dock /dock_status: is_docked=true
```

Timing:

```text
undock duration: 5.58 s
dock duration: 21.20 s
```

Battery during dock/undock:

```text
before: 73%, 15.728 V
after:  73%, 15.660 V
```

Pi power during dock/undock:

```text
before: throttled=0x0, temp=62.6'C
after:  throttled=0x0, temp=62.6'C
```

`/cmd_vel` safety:

```text
before dock/undock: Publisher count: 0
after dock/undock:  Publisher count: 0
Create 3 /motion_control remained the only /cmd_vel subscriber.
```

## Commands

Pi/Create 3 USB-C DDS setup inside the Pi container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml
ros2 daemon stop
sleep 5
```

Preflight audit:

```bash
mkdir -p experiments/navigation_gate_11/create3_support_live

vcgencmd get_throttled | tee experiments/navigation_gate_11/create3_support_live/vcgencmd_before.txt
ros2 topic list -t | tee experiments/navigation_gate_11/create3_support_live/topic_list.txt
ros2 action list -t | tee experiments/navigation_gate_11/create3_support_live/action_list.txt
ros2 topic info -v /cmd_audio | tee experiments/navigation_gate_11/create3_support_live/cmd_audio_info.txt
ros2 topic info -v /cmd_lightring | tee experiments/navigation_gate_11/create3_support_live/cmd_lightring_info.txt
ros2 action info /led_animation | tee experiments/navigation_gate_11/create3_support_live/led_animation_info.txt
ros2 action info /undock | tee experiments/navigation_gate_11/create3_support_live/undock_info.txt
ros2 action info /dock | tee experiments/navigation_gate_11/create3_support_live/dock_info.txt
ros2 topic echo --once /dock_status | tee experiments/navigation_gate_11/create3_support_live/dock_status_before.txt
ros2 topic echo --once /battery_state | tee experiments/navigation_gate_11/create3_support_live/battery_state_before.txt
ros2 topic info -v /cmd_vel | tee experiments/navigation_gate_11/create3_support_live/cmd_vel_info_before.txt
```

Stationary real feedback test:

```bash
python3 scripts/navigation_gate11_feedback_live.py \
  --output-dir experiments/navigation_gate_11/create3_support_live \
  --enable-audio \
  --enable-lightring \
  --event-cooldown-sec 0.0 \
  --auto-release-lightring-sec 0.8
```

Standalone dock/undock test near the dock:

```bash
python3 scripts/navigation_gate11_dock_undock.py \
  --output-dir experiments/navigation_gate_11/create3_support_live \
  --execute \
  --action-timeout-sec 180 \
  --status-timeout-sec 30 \
  --post-dock-settle-sec 10 \
  --post-undock-settle-sec 3
```

The dock/undock command must be run only after the physical preconditions are confirmed.

## Acceptance Criteria

Gate 11A passes only if:

```text
real audio/light feedback works
lightring release/reset is handled after the test
target_candidate feedback is distinct from non_target
standalone undock and dock work near the base
no room-navigation physical motion is run
no detector model files are changed
evidence is saved and committed
```

## Decision

Gate 11A fully passes:

```text
real audio/light feedback works
lightring release/reset works
target_candidate feedback is distinct from non_target
standalone undock and dock physically worked near the base
no room-navigation physical motion was run
no detector/model files were changed
evidence is saved under experiments/navigation_gate_11/create3_support_live/
```

Obstacle safety and physical route demo work can proceed only as later gates. Gate 11A does not validate obstacle detection, route planning, wall following, or room-to-room navigation.

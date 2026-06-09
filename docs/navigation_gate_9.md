# Navigation Gate 9: Create 3 Support Helpers

Status:

```text
Gate 9A support audit and feedback dry-run: PASS on 2026-06-09.
Gate 9A did not publish /cmd_vel.
Gate 9A did not run dock or undock actions.
Gate 9A did not start autonomous navigation.
Detector/model code was not changed.
```

Gate 9A prepares optional user feedback and mission lifecycle helpers only:

```text
room_navigation/status -> create3_feedback_node
create3_feedback_node -> optional /cmd_audio and /cmd_lightring
create3_support mission helpers -> optional /dock and /undock action clients
```

All helper behavior is disabled by default. The feedback node defaults to `dry_run:=true`, `enable_audio:=false`, and `enable_lightring:=false`.

## Firewall And Router Note

Changing the Wi-Fi router can affect Pi-to-laptop/WSL DDS discovery and data transport because explicit CycloneDDS peer IPs and router client isolation/firewall behavior can change.

Create 3 USB-C control is different:

```text
Pi usb0: 192.168.186.3
Create 3 usb0: 192.168.186.2
```

Windows firewall is not in the Pi-to-Create 3 USB-C path. During Gate 9A, the new router changed the Pi Wi-Fi address to `192.168.1.103` and the WSL/laptop address to `192.168.1.196`, but Create 3 USB-C stayed on `192.168.186.2/192.168.186.3`.

## Create 3 Audit

Audit evidence:

```text
experiments/navigation_gate_9/create3_support_audit/
```

Observed network:

```text
Pi wlan0: 192.168.1.103/24
Pi usb0: 192.168.186.3/24
Create 3 USB peer: 192.168.186.2
ROS_DOMAIN_ID: 23
RMW_IMPLEMENTATION: rmw_cyclonedds_cpp
CYCLONEDDS_URI: file:///tmp/cyclonedds_create3_usb.xml
Create 3 USB ping: PASS, 0% packet loss
```

Create 3 webserver config after the router change:

```text
ROS 2 Domain ID: 23
RMW_IMPLEMENTATION: rmw_cyclonedds_cpp
Fast DDS discovery server: disabled
RMW profile override: blank
```

After the Pi power loss and router change, the Create 3 webserver was reachable but ROS discovery initially showed only `/parameter_events` and `/rosout`. Restarting only the Create 3 ROS application through the webserver restored discovery:

```bash
curl -X POST --max-time 10 http://192.168.186.2/api/restart-app
sleep 45
```

This is a ROS application restart, not a robot reboot, and it does not command motion.

Observed support interfaces after the application restart:

```text
/cmd_audio      [irobot_create_msgs/msg/AudioNoteVector]
/cmd_lightring  [irobot_create_msgs/msg/LightringLeds]
/led_animation  [irobot_create_msgs/action/LedAnimation]
/undock         [irobot_create_msgs/action/Undock]
/dock           [irobot_create_msgs/action/Dock]
/dock_status    [irobot_create_msgs/msg/DockStatus]
```

Relevant endpoint owners:

```text
/cmd_audio subscription: /ui_mgr, RELIABLE, KEEP_LAST(1)
/cmd_lightring subscription: /ui_mgr, BEST_EFFORT, KEEP_LAST(5)
/cmd_lightring publisher: /mobility_monitor
/led_animation action server: /ui_mgr
/undock action server: /motion_control
/dock action server: /motion_control
/cmd_vel subscription: /motion_control
```

Battery echo during audit:

```text
percentage: 0.92
voltage: 16.046 V
temperature: 40.65 C
```

Limitation found:

```text
The active Pi container could discover irobot_create_msgs topic/action types from DDS,
but ros2 interface show reported: Unknown package 'irobot_create_msgs'.
```

Therefore real audio/light feedback remains disabled until `ros-jazzy-irobot-create-msgs` is installed in the Pi runtime image/container. The Dockerfile has been updated to include this package for the next image rebuild.

## Feedback Node

Package:

```text
src/create3_support
```

Node:

```text
create3_feedback_node
```

Parameters:

```text
status_topic:=/room_navigation/status
cmd_audio_topic:=/cmd_audio
cmd_lightring_topic:=/cmd_lightring
enable_audio:=false
enable_lightring:=false
event_cooldown_sec:=2.0
dry_run:=true
log_every_n_events:=1
```

Dry-run behavior:

```text
Subscribes to /room_navigation/status.
Classifies navigation state changes.
Logs intended audio/light cues.
Creates no /cmd_audio publisher.
Creates no /cmd_lightring publisher.
Creates no /cmd_vel publisher.
```

Cue policy:

```text
no_detection/searching -> searching cue, neutral light intent
tag_visible non_target -> non_target cue, amber intent
target_found -> target_found cue, green success and short tone intent
stale/stop -> stale_or_stop cue, warning/neutral intent
waypoint -> waypoint cue, blue intent
```

Real feedback behavior, only for a later stationary test:

```text
dry_run:=false
enable_audio:=true and/or enable_lightring:=true
requires irobot_create_msgs installed locally
still publishes no /cmd_vel
still does not dock or undock
```

## Mission Helpers

`create3_support.mission_clients.Create3MissionClients` contains optional `/dock` and `/undock` action clients for later gates.

Gate 9A does not create these clients by default and does not send goals. Dock/undock is deferred to Gate 9B as a standalone near-dock validation.

Full return-to-base from an arbitrary room is not validated. A future route planner would first need a validated route policy, localization/pose strategy, obstacle safety gate, and a near-dock handoff. Docking should be tested only as a separate near-dock action before any mission-end behavior uses it.

## Commands

Create 3 USB-C DDS setup inside the Pi container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

cat > /tmp/cyclonedds_create3_usb.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="192.168.186.3"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="192.168.186.2"/>
        <Peer Address="192.168.186.3"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml
ros2 daemon stop
sleep 5
```

Audit commands:

```bash
mkdir -p experiments/navigation_gate_9/create3_support_audit

ros2 action list -t | tee experiments/navigation_gate_9/create3_support_audit/action_list_t.txt
ros2 topic list -t | tee experiments/navigation_gate_9/create3_support_audit/topic_list_t.txt
ros2 topic info -v /cmd_audio | tee experiments/navigation_gate_9/create3_support_audit/cmd_audio_info.txt
ros2 topic info -v /cmd_lightring | tee experiments/navigation_gate_9/create3_support_audit/cmd_lightring_info.txt
ros2 action info /led_animation | tee experiments/navigation_gate_9/create3_support_audit/led_animation_info.txt
ros2 action info /undock | tee experiments/navigation_gate_9/create3_support_audit/undock_info.txt
ros2 action info /dock | tee experiments/navigation_gate_9/create3_support_audit/dock_info.txt
timeout 10s ros2 topic echo --once /dock_status | tee experiments/navigation_gate_9/create3_support_audit/dock_status_once.txt || true
```

Run the dry-run feedback node:

```bash
ros2 launch create3_support create3_feedback_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  enable_audio:=false \
  enable_lightring:=false \
  dry_run:=true \
  event_cooldown_sec:=2.0 \
  log_every_n_events:=1
```

Synthetic smoke test:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source install/setup.bash

python3 scripts/navigation_gate9_feedback_smoke.py \
  --output-dir experiments/navigation_gate_9/feedback_smoke
```

Observed smoke result:

```text
status: PASS
dry_run_event_count: 4
audio_publish_count: 0
lightring_publish_count: 0
audio_topic_publishers: 0
lightring_topic_publishers: 0
cmd_vel_publishers: 0
```

## Decision

Gate 9A passes as a support feedback dry-run gate:

```text
Create 3 support interfaces are documented from the live ROS graph.
Feedback node reacts correctly to synthetic navigation status transitions.
Dry-run publishes no real robot feedback or motion commands.
No /cmd_vel is published.
Dock/undock is documented but not executed.
Autonomous navigation is not started.
```

Next gates:

```text
Gate 9B: standalone Create 3 dock/undock validation near the base.
Gate 9C: rotate-only physical navigation with feedback enabled, max_linear_speed=0.0.
```

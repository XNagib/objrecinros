# Navigation Gate 12A: Create 3 Obstacle Safety Monitor

Status: PASS.

Gate 12A adds safety-monitor scaffolding before any physical tag-approach demo. It does not change detector/model files, does not run autonomous room navigation, and does not publish real `/cmd_vel`.

Evidence:

```text
experiments/navigation_gate_12/obstacle_safety_monitor/
```

## Scope

Gate 12A validates:

- Create 3 base safety topic availability.
- A `/robot_safety/status` JSON monitor.
- A test-topic command gate that blocks unsafe commands.
- Conservative handling of blocked and stale safety data.

Gate 12A does not validate:

- tag approach motion,
- wall following,
- obstacle avoidance route planning,
- physical bump/cliff triggering,
- detector/model behavior.

## Create 3 Safety Topics

Audited topics:

```text
/hazard_detection
/stop_status
/cliff_intensity
/ir_intensity
/ir_opcode
/dock_status
/kidnap_status
/slip_status
/wheel_status
/battery_state
/odom
```

Audited actions:

```text
/wall_follow
/dock
/undock
```

Real samples were captured for:

```text
/stop_status
/cliff_intensity
/ir_intensity
/dock_status
/kidnap_status
/slip_status
/wheel_status
/battery_state
/odom
```

`/hazard_detection` and `/ir_opcode` had publishers but no `echo --once` sample arrived during the stationary 8 s audit window. The monitor still subscribes to both. `/hazard_detection` is not a required liveness topic by default because it behaved as sparse/event-like in this audit.

## Safety Monitor

Package:

```text
src/robot_safety
```

Node:

```text
robot_safety_monitor_node
```

Publishes:

```text
/robot_safety/status std_msgs/msg/String
```

The JSON status includes:

```text
safety_state: clear | warning | blocked | stale
stop_required: true | false
reasons: [...]
warnings: [...]
message_ages_sec: {...}
stale_topics: [...]
summaries: {...}
```

Default required liveness topics:

```text
stop_status,kidnap_status,slip_status,wheel_status,battery_state,odom
```

Default stale timeout:

```text
5.0 seconds
```

Blocking conditions:

```text
hazard BACKUP_LIMIT/BUMP/CLIFF/STALL/WHEEL_DROP
stop_status.is_stopped only when block_on_stop_status=true
kidnap_status.is_kidnapped
slip_status.is_slipping
wheel_status.wheels_enabled == false
critical battery
required topic stale/missing
```

`/stop_status` on Create 3 reports whether the robot is currently stopped. A stationary robot normally reports `is_stopped=true`, so this is not a hard safety block by default. Use `block_on_stop_status=true` only for diagnostic stop-state tests, not for Gate 13 tag-approach motion.

Warning conditions:

```text
hazard OBJECT_PROXIMITY
low battery
IR force-field or virtual-wall opcode
optional IR/cliff intensity threshold
```

Dock/base signals are summarized but not treated as general obstacle detection.

## Command Gate

Node:

```text
cmd_vel_safety_gate_node
```

Gate 12A test topics:

```text
input:  /gate12a/cmd_vel_proposed
output: /gate12a/cmd_vel_safe_test
status: /robot_safety/cmd_gate_status
```

The command gate does not publish real `/cmd_vel` in Gate 12A.

Behavior:

```text
clear + stop_required=false -> pass proposed command
blocked -> zero command
stale -> zero command
safety status timeout -> zero command
warning -> angular-only command if allow_rotation_in_warning=true
```

## Commands Used

Pi host:

```bash
vcgencmd get_throttled
vcgencmd measure_temp
```

Pi runtime container:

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

Build:

```bash
colcon build --symlink-install --packages-select robot_safety
source install/setup.bash
ros2 pkg executables robot_safety
```

Audit:

```bash
mkdir -p experiments/navigation_gate_12/obstacle_safety_monitor/sensor_samples

ros2 topic list -t --no-daemon | tee experiments/navigation_gate_12/obstacle_safety_monitor/topic_list.txt
ros2 action list -t | tee experiments/navigation_gate_12/obstacle_safety_monitor/action_list.txt
ros2 topic info -v /cmd_vel | tee experiments/navigation_gate_12/obstacle_safety_monitor/cmd_vel_info_before.txt
ros2 action info /wall_follow | tee experiments/navigation_gate_12/obstacle_safety_monitor/wall_follow_action_info.txt
ros2 action info /dock | tee experiments/navigation_gate_12/obstacle_safety_monitor/dock_action_info.txt
ros2 action info /undock | tee experiments/navigation_gate_12/obstacle_safety_monitor/undock_action_info.txt
```

Sample topics:

```bash
ros2 topic echo --once /hazard_detection irobot_create_msgs/msg/HazardDetectionVector
ros2 topic echo --once /stop_status irobot_create_msgs/msg/StopStatus
ros2 topic echo --once /cliff_intensity irobot_create_msgs/msg/IrIntensityVector
ros2 topic echo --once /ir_intensity irobot_create_msgs/msg/IrIntensityVector
ros2 topic echo --once /ir_opcode irobot_create_msgs/msg/IrOpcode
ros2 topic echo --once /dock_status irobot_create_msgs/msg/DockStatus
ros2 topic echo --once /kidnap_status irobot_create_msgs/msg/KidnapStatus
ros2 topic echo --once /slip_status irobot_create_msgs/msg/SlipStatus
ros2 topic echo --once /wheel_status irobot_create_msgs/msg/WheelStatus
ros2 topic echo --once /battery_state sensor_msgs/msg/BatteryState
ros2 topic echo --once /odom nav_msgs/msg/Odometry
```

Run live monitor:

```bash
ros2 run robot_safety robot_safety_monitor_node --ros-args \
  -p status_topic:=/robot_safety/status \
  -p log_every_n_status:=2
```

In another terminal:

```bash
ros2 topic echo /robot_safety/status std_msgs/msg/String --field data
```

Run smoke test:

```bash
python3 scripts/navigation_gate12a_safety_smoke.py \
  --output-dir experiments/navigation_gate_12/obstacle_safety_monitor
```

## Observed Result

Live monitor:

```text
safety_state=blocked
reason=stop_status:is_stopped
```

This was the Gate 12 diagnostic observation with stop-status blocking enabled/treated as blocking. The Gate 13 approach launch keeps `block_on_stop_status=false`, because a stopped stationary robot must still be allowed to receive a supervised first motion command after all real safety blockers are clear.

Command gate smoke:

```text
status: PASS
real_cmd_vel_used: false
cmd_vel_topic: /gate12a/cmd_vel_safe_test
```

Monitor state smoke:

```text
clear: PASS
blocked hazard: PASS
stale: PASS
```

Power:

```text
before: throttled=0x0, temp=67.5'C
after:  throttled=0x0, temp=67.0'C
```

Create 3 battery sample:

```text
percentage: 0.99
voltage: 16.785 V
```

Real `/cmd_vel`:

```text
Publisher count before: 0
Publisher count after: 0
Subscription count: 1 from /motion_control
```

## Interpretation

`/dock_status` and `/ir_opcode` are base/dock support signals. They should not be used as general obstacle detection. `/dock_status` showed `is_docked=true`, `dock_visible=false` in this audit.

`/ir_intensity` produced seven readings and may be useful later for wall-parallel behavior, but Gate 12A did not calibrate thresholds or validate wall-following control.

`/wall_follow` is available from `/motion_control`, but it was not executed in Gate 12A.

## Decision

Gate 12A passes. Before Gate 13 tag-approach visual servo:

1. Undock or otherwise place the robot in the intended test state.
2. Confirm `/robot_safety/status` becomes `clear`.
3. Insert the command gate before any real `/cmd_vel` output.
4. Keep the first approach test supervised, short, and low speed.

# Navigation Gate 12B: RGB-Only Camera Power/Load Audit

Status: PASS with minor FPS caveat.

Gate 12B verifies that the robot can power the Raspberry Pi plus Orbbec camera while only the RGB camera path is active. It does not run depth processing, OpenNI, NiViewer, autonomous navigation, or real `/cmd_vel`.

Evidence:

```text
experiments/navigation_gate_12/rgb_camera_power_audit/
```

## Runtime

The only camera node started was:

```bash
ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 width:=640 height:=480 fps:=1.0 image_reliability:=best_effort image_queue_depth:=1
```

The camera graph during the run contained only:

```text
/rgb_camera_node
```

RGB topics present:

```text
/camera/color/image_raw
/camera/color/camera_info
```

Depth/IR/pointcloud topics absent:

```text
/camera/depth/image_raw
/camera/depth/camera_info
/camera/depth/points
/camera/ir/image_raw
/camera/depth_registered/points
```

No OpenNI, NiViewer, SimpleRead, `test_astra_depth`, or `orbbec_openni` process was present on the host or in the container.

## Camera Rate And Detector Load

`ros2 topic hz /camera/color/image_raw` final result:

```text
average rate: 0.977 Hz
min interval: 0.874 s
max interval: 3.000 s
window: 90
```

There was one early 3 s interval in the `ros2 topic hz` window. The laptop SUT detector still received and processed frames under load, logging frame 30, 60, 90, 120, and 150 at about 30 s intervals.

Laptop detector load used:

```text
SUT-ArUcoNet v1
actual_torch_device=cuda:0
gpu=NVIDIA GeForce RTX 5060 Laptop GPU
imgsz=416
conf=0.25
iou=0.5
max_hamming=0
image_reliability=reliable
image_queue_depth=3
```

No marker was in view during this audit, so detections were empty. This was acceptable because Gate 12B is a camera/power/load audit, not a recognition gate.

## Power And USB

Pi power stayed healthy:

```text
before: throttled=0x0, temp=64.2'C
during: throttled=0x0, temp=66.4'C
after:  throttled=0x0, temp=63.1'C
```

USB devices during the run:

```text
2bc5:0403 Orbbec Astra Pro
2bc5:0501 Orbbec Astra Pro HD Camera
```

`lsusb -t` showed the RGB camera using `uvcvideo`. The Orbbec depth device was physically present but had no active driver, no depth process, and no depth ROS topic.

Filtered `dmesg` before/after comparison was empty, so no new USB reset, camera disconnect, or undervoltage line appeared during Gate 12B. Boot-time USB enumeration lines remain in the raw dmesg evidence and are not new during the audit.

## Motion Safety

Create 3 `/cmd_vel` was checked on the USB-C DDS graph:

```text
Publisher count: 0
Subscription count: 1
Node name: motion_control
```

No real `/cmd_vel` was published.

## Decision

Gate 12B passes with a minor FPS caveat. RGB-only operation is confirmed, depth/IR/pointcloud outputs are absent, power remained healthy, and no new USB reset/disconnect appeared.

Gate 13 tag approach can proceed only after a fresh preflight confirms:

```text
throttled=0x0
/camera/color/image_raw near 1 Hz
no depth/IR/pointcloud topics
/cmd_vel publisher count is exactly the intended gated controller only
operator supervision and power cutoff available
```

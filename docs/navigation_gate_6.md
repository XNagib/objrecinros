# Navigation Gate 6: Supervised SUT-Only Closed-Loop Motion Micro-Run

Gate 6 validates the first short, supervised, SUT-only closed-loop motion path.

Do not benchmark other models in this gate.
Do not run OpenCV, DeepTag, or DeepArUco++ for navigation.
Only SUT-ArUcoNet v1 may drive navigation decisions.

No autonomous long run is allowed.
Every real motion attempt must be short and supervised.

## Status

```text
Gate 6B passed as a supervised SUT-only closed-loop micro-run on 2026-06-09.

Gate 5B passed laptop-to-Pi SUT detection transport over Wi-Fi.
Gate 6A dry-run passed immediately before motion.
Gate 6B target-found stop passed with the real controller enabled.
Gate 6B no-marker search micro-motion passed in a clean single-navigator rerun.

The robot performed a short slow left rotation during no-marker search.
The run did not attempt full target reacquisition or autonomous navigation.
Longer search-until-target behavior is deferred to the next navigation gate.
```

## Topology

```text
Create 3 <-> Raspberry Pi over USB-C:
  /cmd_vel
  /odom
  /battery_state

Raspberry Pi camera:
  publishes /camera/color/image_raw

Laptop:
  runs SUT-ArUcoNet v1 on GPU
  subscribes /camera/color/image_raw
  publishes /sut_aruconet/detections only
  must not publish /cmd_vel

Raspberry Pi:
  room_tag_navigator subscribes /sut_aruconet/detections
  room_motion_controller subscribes /room_navigation/status
  room_motion_controller publishes /cmd_vel
```

## Safety Rules

```text
Supervised floor test only.
Clear area.
Power cutoff immediately accessible.
One operator watches the robot continuously.
No autonomous long run.
Max linear speed <= 0.04 m/s.
Max angular speed <= 0.15 rad/s.
Each motion attempt is limited to a few seconds.
Stop immediately if Wi-Fi drops, detections become stale, robot moves unexpectedly, or /cmd_vel is nonzero when it should stop.
```

Before Gate 6B, the operator must explicitly confirm:

```text
READY FOR GATE 6B: clear area, power cutoff accessible, robot supervised.
```

## DDS Configs

Use the Gate 5B Wi-Fi plus USB-C configs.

Pi:

```bash
cat > /tmp/cyclonedds_gate5b_pi_usb_wifi.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="10.141.134.5" priority="20"/>
        <NetworkInterface address="192.168.186.3" priority="10"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="192.168.186.2"/>
        <Peer Address="192.168.186.3"/>
        <Peer Address="10.141.134.5"/>
        <Peer Address="10.141.134.179"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF
```

Laptop:

```bash
cat > ~/cyclonedds_gate5b_laptop_wifi.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="10.141.134.179"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="10.141.134.5"/>
        <Peer Address="10.141.134.179"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF
```

Do not enable CycloneDDS `RedundantNetworking`; it crashed this container build during Gate 5B.

Restart ROS daemon in each terminal after changing DDS config:

```bash
ros2 daemon stop
sleep 3
```

## Preflight

Run before any motion:

```bash
vcgencmd get_throttled
vcgencmd measure_temp
ip -br -4 addr
ping -c 4 192.168.186.2
```

Inside the Pi container:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml
ros2 daemon stop
sleep 3

ros2 topic info -v /cmd_vel
ros2 topic echo --once /battery_state sensor_msgs/msg/BatteryState
ros2 topic echo --once /odom nav_msgs/msg/Odometry
```

Expected:

```text
vcgencmd get_throttled: throttled=0x0
Pi usb0: 192.168.186.3/24
Pi wlan0: 10.141.134.5/24
/cmd_vel has one Create 3 subscriber: /motion_control
/battery_state echoes
/odom echoes
```

## Start Camera And SUT

Pi camera:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml

ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 fps:=1.0
```

Laptop SUT:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate5b_laptop_wifi.xml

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
  -p log_every_n_frames:=1
```

Verify from the Pi:

```bash
ros2 topic info -v /sut_aruconet/detections
ros2 topic echo --once /sut_aruconet/detections perception_msgs/msg/ArucoDetections
```

## Gate 6A: Final Dry-Run Immediately Before Motion

Navigator:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  status_topic:=/room_navigation/status \
  dry_run:=true \
  log_every_n_status:=1
```

Controller:

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  cmd_vel_topic:=/cmd_vel \
  motion_enabled:=false \
  controller_dry_run:=true \
  status_timeout_sec:=1.0 \
  publish_period_sec:=0.1 \
  log_every_n_commands:=1
```

Expected:

```text
/room_navigation/status uses real SUT detections.
/cmd_vel remains zero.
target_found produces stop.
stale/timeout produces stop.
```

## Gate 6B: Supervised Real Motion Micro-Run

Do not start this phase until the operator confirms the physical safety phrase above.

Navigator:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  status_topic:=/room_navigation/status \
  dry_run:=false \
  log_every_n_status:=1
```

Controller:

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  cmd_vel_topic:=/cmd_vel \
  motion_enabled:=true \
  controller_dry_run:=false \
  max_linear_speed:=0.03 \
  max_angular_speed:=0.10 \
  status_timeout_sec:=1.0 \
  publish_period_sec:=0.1 \
  log_every_n_commands:=1
```

Time-box the run to a few seconds. Stop immediately if behavior is unexpected.

After motion:

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist
vcgencmd get_throttled
vcgencmd measure_temp
```

## Result Record

```text
Preflight:
  PASS.
  Create 3 USB-C /cmd_vel subscriber was /motion_control.
  /battery_state and /odom echoed.
  Pi usb0 was 192.168.186.3 and wlan0 was 10.141.134.5.
  Pi power checks reported throttled=0x0.

Gate 6A dry-run:
  PASS.
  With tag 826 nearest/largest, navigator reached target_found.
  /cmd_vel remained zero.

Gate 6B target-found stop:
  PASS.
  Controller was enabled with motion_enabled=true and controller_dry_run=false.
  Navigator reported target_found for tag 826.
  Controller published linear.x=0.0 and angular.z=0.0.
  Robot remained stopped.

Gate 6B no-marker search:
  PASS as a supervised micro-motion.
  Initial run showed rotate-stop pulses because an old dry-run navigator also published /room_navigation/status.
  Clean rerun verified no old room nodes and no /cmd_vel publisher before motion.
  Clean rerun used SUT detections with decoded_count=0.
  Exactly one real navigator published /room_navigation/status.
  Controller published linear.x=0.0 and angular.z=0.1.
  Physical behavior: short left rotation.

Motion direction:
  Left rotation for no-marker search.

Stop behavior:
  Immediate stop observed by operator.
  Final /cmd_vel publisher count returned to 0.

Stale/timeout behavior:
  PASS.
  Controller published zero on watchdog timeout and stale navigation status.

/cmd_vel final zero:
  PASS.
  Final /cmd_vel publisher count was 0 and Create 3 /motion_control remained the only subscriber.

Power after motion:
  PASS.
  vcgencmd get_throttled reported throttled=0x0.
  Pi temperature was about 62 C after the clean no-marker run.

Decision:
  Gate 6 validates supervised SUT-only closed-loop micro-motion safety.
  Target reacquisition was not attempted; it needs a separate gate with a longer supervised time box and search policy.
  Do not start autonomous multi-room navigation yet.
```

## Observations

The no-marker micro-run moved for only a short time because the test intentionally used a short time box and the controller stopped on stale/timeout/explicit zero. At 1 FPS over Wi-Fi, the navigator can alternate between `no_detection` and `stale` when detection messages are delayed. This is correct safe behavior, but it is not sufficient for continuous search-until-target navigation.

The first no-marker run pulsed because two status publishers were present: a stale dry-run navigator and the real navigator. The controller interlock correctly zeroed `/cmd_vel` whenever it received `dry_run=true`. The clean rerun removed that interference and showed a continuous short angular command window.

Artifacts are under:

```text
experiments/navigation_gate_6/gate6b_motion/
```

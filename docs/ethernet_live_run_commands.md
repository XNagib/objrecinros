# Live Run Commands

Use this file after restarting the laptop, WSL, Pi, Docker container, or ROS nodes.

This is the current operational runbook. Gate history, evidence, and pass/fail notes belong in the gate documents, for example `docs/navigation_gate_13.md`. One-time installation and persistent network setup belong in `docs/ethernet_one_time_setup.md`.

Robot repo rule: integration-only. Do not edit detector/model algorithms here.

## 0. Current Topology

Current preferred topology for navigation tests:

```text
Create 3 <-> Raspberry Pi: USB-C, Create 3 USB/BLE switch set to USB
Pi camera -> laptop detector: Ethernet preferred
Laptop SUT detector -> Pi navigator: Ethernet preferred
Pi safety/controller -> Create 3: USB-C
ROS_DOMAIN_ID: 23
RMW_IMPLEMENTATION: rmw_cyclonedds_cpp
Navigation detector: SUT-ArUcoNet v1 only
```

Current example addresses:

```text
Ethernet WSL/laptop: 169.254.214.49
Ethernet Pi:         169.254.214.5

Router Wi-Fi WSL/laptop example: 192.168.1.196
Router Wi-Fi Pi example:         192.168.1.103

Mobile hotspot WSL/laptop example: 10.141.134.179
Mobile hotspot Pi example:         10.141.134.5

Create 3 USB: 192.168.186.2
Pi USB:       192.168.186.3
```

Always re-check addresses after changing networks or rebooting.

## 1. Find Current IPs

Windows PowerShell:

```powershell
Get-NetIPConfiguration | Where-Object {$_.NetAdapter.Status -eq "Up"} |
  Format-List InterfaceAlias,IPv4Address,IPv4DefaultGateway
```

WSL:

```bash
ip -br -4 addr

# Ethernet Pi example
ip route get 169.254.214.5

# Wi-Fi Pi example
ip route get 192.168.1.103
```

Use the `src ...` value from `ip route get` as the WSL CycloneDDS interface address.

Pi host:

```bash
ip -br -4 addr
hostname -I
```

Pi container:

```bash
cd ~/objrecinros
docker compose --profile pi exec pi-runtime bash
ip -br -4 addr
```

## 2. Start Pi Runtime

Pi host:

```bash
ssh nagib@169.254.214.5
cd ~/objrecinros
docker compose --profile pi up -d pi-runtime
docker compose --profile pi exec pi-runtime bash
```

Inside the Pi container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
```

After pulling new code:

```bash
cd /workspaces/ObjRecInROS
colcon build --symlink-install --packages-select camera_bridge room_navigation robot_safety sut_aruconet_detector performance_logger
source /workspaces/ObjRecInROS/install/setup.bash
```

## 3. Connection Profiles

Create the profile files after a container restart or when IPs change.

### 3.1 Ethernet Profile

Use this for the current preferred path.

Pi container:

```bash
export PI_ETH=169.254.214.5
export WSL_ETH=169.254.214.49
export PI_USB=192.168.186.3
export CREATE3_USB=192.168.186.2

cat > /tmp/cyclonedds_pi_laptop_eth_only.xml <<EOF
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="$PI_ETH"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="$PI_ETH"/>
        <Peer Address="$WSL_ETH"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

cat > /tmp/cyclonedds_create3_eth_usb.xml <<EOF
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="$PI_ETH"/>
        <NetworkInterface address="$PI_USB"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="$PI_ETH"/>
        <Peer Address="$WSL_ETH"/>
        <Peer Address="$PI_USB"/>
        <Peer Address="$CREATE3_USB"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF
```

WSL:

```bash
export WSL_ETH=169.254.214.49
export PI_ETH=169.254.214.5

cat > ~/cyclonedds_laptop_eth.xml <<EOF
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="$WSL_ETH"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="$WSL_ETH"/>
        <Peer Address="$PI_ETH"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF
```

Use:

```bash
# Pi camera only
export CYCLONEDDS_URI=file:///tmp/cyclonedds_pi_laptop_eth_only.xml

# Pi Create 3 + laptop detections
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml

# WSL laptop
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_laptop_eth.xml
```

### 3.2 Wi-Fi Over Router Profile

Use this if the Pi and laptop are on the same router Wi-Fi. Replace the examples with current IPs.

Pi container:

```bash
export PI_WIFI=192.168.1.103
export WSL_WIFI=192.168.1.196
export PI_USB=192.168.186.3
export CREATE3_USB=192.168.186.2

cat > /tmp/cyclonedds_pi_laptop_wifi_only.xml <<EOF
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="$PI_WIFI"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="$PI_WIFI"/>
        <Peer Address="$WSL_WIFI"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

cat > /tmp/cyclonedds_create3_wifi_usb.xml <<EOF
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="$PI_WIFI"/>
        <NetworkInterface address="$PI_USB"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="$PI_WIFI"/>
        <Peer Address="$WSL_WIFI"/>
        <Peer Address="$PI_USB"/>
        <Peer Address="$CREATE3_USB"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF
```

WSL:

```bash
export WSL_WIFI=192.168.1.196
export PI_WIFI=192.168.1.103

cat > ~/cyclonedds_laptop_wifi_router.xml <<EOF
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="$WSL_WIFI"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="$WSL_WIFI"/>
        <Peer Address="$PI_WIFI"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF
```

### 3.3 Wi-Fi Over Mobile Hotspot Profile

Use the same commands as the router profile, but with the mobile-hotspot IPs.

Example only:

```text
PI_WIFI=10.141.134.5
WSL_WIFI=10.141.134.179
```

If Windows Mobile Hotspot gives `192.168.137.x` addresses, use those values instead. Confirm WSL can reach the Pi:

```bash
ip route get <PI_WIFI>
ping -c 4 <PI_WIFI>
```

If PowerShell can ping the Pi but WSL cannot, fix the Windows/WSL network path before running ROS.

## 4. Common ROS Environment

Pi container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
```

WSL:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
```

After changing `CYCLONEDDS_URI`:

```bash
ros2 daemon stop
```

Use `--no-daemon` for discovery checks:

```bash
ros2 topic list --no-daemon
```

## 5. Start Camera

Pi container. Choose the matching laptop-only DDS config:

```bash
# Ethernet
export CYCLONEDDS_URI=file:///tmp/cyclonedds_pi_laptop_eth_only.xml

# Router/mobile Wi-Fi
# export CYCLONEDDS_URI=file:///tmp/cyclonedds_pi_laptop_wifi_only.xml

ros2 daemon stop
ros2 launch camera_bridge camera_rgb.launch.py \
  device_index:=0 \
  width:=640 \
  height:=480 \
  fps:=1.0 \
  image_reliability:=best_effort \
  image_queue_depth:=1
```

If the camera fails to open, try `device_index:=1`, then check:

```bash
ls -l /dev/video*
```

Verify:

```bash
ros2 topic info -v /camera/color/image_raw
ros2 topic echo --once /camera/color/image_raw --field width
ros2 topic echo --once /camera/color/image_raw --field height
timeout 8 ros2 topic hz /camera/color/image_raw
```

Expected: `640`, `480`, about `1.0 Hz`.

## 6. Start Laptop SUT Detector

WSL. Choose the matching laptop DDS config:

```bash
# Ethernet
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_laptop_eth.xml

# Router Wi-Fi
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_laptop_wifi_router.xml

ros2 daemon stop
```

Detector only:

```bash
ros2 run --prefix /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  sut_aruconet_detector sut_detector_node --ros-args \
  -r __node:=sut_aruconet_detector_node \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p debug_topic:=/sut_aruconet/debug_image \
  -p device:=0 \
  -p imgsz:=416 \
  -p conf:=0.25 \
  -p iou:=0.5 \
  -p max_hamming:=0 \
  -p dictionary:=4x4_1000 \
  -p log_every_n_frames:=1
```

Detector plus viewer plus performance logger:

```bash
mkdir -p experiments/live/current

ros2 launch sut_aruconet_detector laptop_sut_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=416 \
  conf:=0.25 \
  iou:=0.5 \
  max_hamming:=0 \
  show_window:=true \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  log_every_n_frames:=1 \
  enable_performance_logger:=true \
  performance_output_dir:=experiments/live/current
```

Verify detector output:

```bash
ros2 topic info -v /sut_aruconet/detections
ros2 topic echo --once /sut_aruconet/detections
```

For target `826`, confirm:

```text
id: 826
decoded: true
hamming_distance: 0
```

## 7. Start Viewer Only

WSL:

```bash
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_laptop_eth.xml

ros2 launch sut_aruconet_detector sut_aruconet_viewer.launch.py \
  image_topic:=/camera/color/image_raw \
  detections_topic:=/sut_aruconet/detections \
  show_window:=true \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true
```

## 8. Pi Control And Navigation Checks

Pi container. Use the combined Create 3 + laptop DDS config.

```bash
# Ethernet
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml

# Router/mobile Wi-Fi
# export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_wifi_usb.xml

ros2 daemon stop
```

Verify Create 3 and laptop detection are both visible:

```bash
ros2 topic list --no-daemon
ros2 topic info -v /cmd_vel
ros2 topic info -v /sut_aruconet/detections
ros2 topic echo --once /battery_state
ros2 topic echo --once /sut_aruconet/detections
```

Expected before any physical run:

```text
/cmd_vel Publisher count: 0
/cmd_vel Subscription count: 1, node /motion_control
/sut_aruconet/detections Publisher count: 1, node /sut_aruconet_detector_node
```

Check Pi health:

```bash
exit
vcgencmd get_throttled
vcgencmd measure_temp
docker compose --profile pi exec pi-runtime bash
```

Stop and charge if battery is low/critical or the safety gate reports `battery:critical`.

## 9. Navigation Dry-Run

Pi container:

```bash
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml

ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  target_tag_id:=826 \
  dry_run:=true \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  max_inter_detection_gap_sec:=2.5 \
  publish_period_sec:=0.2 \
  route_policy_enabled:=false \
  non_target_action:=continue_search \
  log_every_n_status:=1
```

Verify:

```bash
ros2 topic echo /room_navigation/status std_msgs/msg/String
ros2 topic info -v /cmd_vel
```

Expected: status changes are published, but `/cmd_vel` publisher count remains `0`.

## 10. Visual Servo Dry-Run

Pi container. This publishes only test command topics, not real `/cmd_vel`.

```bash
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml

ros2 launch room_navigation gate13a_tag_approach_dry_run.launch.py \
  target_tag_id:=826 \
  max_linear_speed:=0.05 \
  max_angular_speed:=0.10 \
  center_deadband_px:=50.0 \
  angular_gain:=0.00035 \
  stop_area_ratio:=0.0065 \
  stop_distance_m:=0.35 \
  allow_undecoded_approach:=false
```

Verify:

```bash
ros2 topic echo /gate13a/tag_approach_status std_msgs/msg/String
ros2 topic echo /gate13a/cmd_vel_safe_test geometry_msgs/msg/Twist
ros2 topic info -v /cmd_vel
```

Expected: `/cmd_vel` publisher count remains `0`.

## 11. Physical Tag Approach Stack

Use only after explicit supervised readiness:

```text
Robot on floor, undocked
Clear area
Power cutoff accessible
Operator watching continuously
Battery not low/critical
Detector publishing decoded target 826
/cmd_vel publisher count is 0 before launch
```

Pi container, SUT detector on laptop:

```bash
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml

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
  warning_policy:=pass \
  allow_rotation_in_warning:=true \
  allow_undecoded_approach:=false \
  enable_feedback:=true \
  enable_audio:=true \
  enable_lightring:=true \
  log_every_n_commands:=1
```

Pi-only OpenCV baseline. Do not run this at the same time as the SUT navigation stack:

```bash
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml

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
  stop_distance_m:=0.35 \
  status_timeout_sec:=1.5 \
  safety_timeout_sec:=0.5 \
  safety_stale_timeout_sec:=12.0 \
  hazard_block_latch_sec:=2.0 \
  proposed_cmd_timeout_sec:=0.5 \
  safety_profile:=demo_supervised \
  block_on_stop_status:=false \
  warning_policy:=pass \
  allow_rotation_in_warning:=true \
  allow_undecoded_approach:=false \
  enable_feedback:=true \
  enable_audio:=true \
  enable_lightring:=true \
  log_every_n_commands:=1
```

During the run:

```bash
ros2 topic info -v /cmd_vel
ros2 topic echo /gate13b/tag_approach_status std_msgs/msg/String
ros2 topic echo /gate13b/cmd_gate_status std_msgs/msg/String
```

Expected:

```text
Only /cmd_vel publisher: cmd_vel_safety_gate_node
tag_approach_controller publishes only /gate13b/cmd_vel_proposed
Robot rotates to center target.
Robot moves forward only when target is centered and far.
Robot stops on close_enough, stale/lost detection, safety block, or explicit zero.
Feedback cues: searching, detected/centering, navigating closer, arrived.
```

If `block_reasons` contains `battery:critical`, stop and charge. Do not bypass it.

If `/hazard_detection` is sparse and does not answer `ros2 topic echo --once`, an old hazard event is only treated as active for `hazard_block_latch_sec`. After that, Gate 13B reports it as a `stale_hazard:*` warning rather than a live hard block. Fresh `BACKUP_LIMIT`, bumper, cliff, stall, or wheel-drop events still hard-block immediately.

## 12. Evidence Recording Without Many Windows

Prefer one recorder or one rosbag instead of many `ros2 topic echo > file` terminals.

### 12.1 Gate 13B JSONL Recorder

Pi container, separate terminal. Start this before the physical stack. Set duration long enough; do not treat recorder timeout as a navigation success.

```bash
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml

PYTHONDONTWRITEBYTECODE=1 python3 scripts/navigation_gate13b_physical_recorder.py \
  --duration-sec 600 \
  --output-dir experiments/navigation_gate_13/physical_tag_approach_micro/<scenario_name>
```

This records:

```text
/camera/color/image_raw metadata
/sut_aruconet/detections
/room_navigation/status
/gate13b/tag_approach_status
/robot_safety/status
/gate13b/cmd_gate_status
/gate13b/cmd_vel_proposed
/cmd_vel
/odom
/battery_state
summary.json
```

### 12.2 Rosbag Recorder

Pi container or WSL:

```bash
mkdir -p experiments/live/rosbags

ros2 bag record -o experiments/live/rosbags/current_run \
  /camera/color/image_raw \
  /sut_aruconet/detections \
  /room_navigation/status \
  /gate13b/tag_approach_status \
  /robot_safety/status \
  /gate13b/cmd_gate_status \
  /gate13b/cmd_vel_proposed \
  /cmd_vel \
  /odom \
  /battery_state \
  /tf \
  /tf_static
```

Use `ros2 topic echo --once` only for preflight snapshots.

## 13. Detector Comparison Nodes

These are for comparison/diagnostics, not navigation. Do not use DeepTag or DeepArUco++ to drive navigation.

WSL or Pi, with the matching ROS environment and `CYCLONEDDS_URI`.

OpenCV ArUco:

```bash
ros2 launch opencv_aruco_detector opencv_aruco_live.launch.py \
  image_topic:=/camera/color/image_raw \
  show_window:=true \
  enable_performance_logger:=true \
  performance_output_dir:=experiments/live/opencv_aruco
```

OpenCV ArUco3:

```bash
ros2 launch opencv_aruco_detector opencv_aruco3_live.launch.py \
  image_topic:=/camera/color/image_raw \
  show_window:=true \
  enable_performance_logger:=true \
  performance_output_dir:=experiments/live/opencv_aruco3
```

DeepTag diagnostic:

```bash
ros2 launch external_model_detectors deeptag_live.launch.py \
  image_topic:=/camera/color/image_raw \
  device:=auto \
  dictionary:=DICT_4X4_1000 \
  hamming_dist:=0 \
  show_window:=true \
  enable_performance_logger:=true \
  performance_output_dir:=experiments/live/deeptag
```

DeepArUco++ diagnostic:

```bash
ros2 launch external_model_detectors deeparuco_live.launch.py \
  image_topic:=/camera/color/image_raw \
  device:=auto \
  dictionary:=DICT_4X4_1000 \
  show_window:=true \
  enable_performance_logger:=true \
  performance_output_dir:=experiments/live/deeparuco
```

## 14. Stop Commands

### 14.1 Emergency Zero

Pi container:

```bash
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml

ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

### 14.2 Stop Pi Navigation/Safety Stack

Pi container:

```bash
pkill -f '[g]ate13b_tag_approach_physical.launch.py' || true
pkill -f '[t]ag_approach_controller' || true
pkill -f '[c]md_vel_safety_gate_node' || true
pkill -f '[r]oom_tag_navigator' || true
pkill -f '[r]obot_safety_monitor_node' || true
pkill -f '[n]avigation_gate13b_physical_recorder' || true

ros2 topic info -v /cmd_vel
```

Expected after stopping:

```text
/cmd_vel Publisher count: 0
/cmd_vel Subscription count: 1
```

### 14.3 Stop Pi Camera

Pi container:

```bash
pkill -f '[r]gb_camera_node' || true
pkill -f '[c]amera_rgb.launch.py' || true
```

### 14.4 Stop Laptop Detector/Viewer

WSL:

```bash
pkill -f '[s]ut_detector_node' || true
pkill -f '[s]ut_live_viewer_node' || true
pkill -f '[d]etection_live_viewer_node' || true
pkill -f '[p]erformance_logger_node' || true
ros2 daemon stop || true
```

## 15. Quick Troubleshooting

If WSL sees only `/parameter_events` and `/rosout`:

```bash
env | grep -E 'ROS_DOMAIN_ID|RMW_IMPLEMENTATION|CYCLONEDDS_URI'
cat "${CYCLONEDDS_URI#file://}"
ip route get <PI_IP>
ping -c 4 <PI_IP>
ros2 daemon stop
ros2 topic list --no-daemon
```

If the Pi sees Create 3 but not laptop detections, use the Ethernet-first combined config:

```bash
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_eth_usb.xml
ros2 daemon stop
ros2 topic list --no-daemon
ros2 topic info -v /sut_aruconet/detections
```

If the detector appears delayed:

```bash
ros2 topic hz /camera/color/image_raw
ros2 topic echo --once /sut_aruconet/detections
```

Check `end_to_end_ms` and `message_age_ms`. On the current Ethernet path, decoded 826 was observed at about `30-50 ms` end-to-end with `640x480`, `1 FPS`.

If motion is blocked, inspect exact reasons:

```bash
ros2 topic echo --once /robot_safety/status std_msgs/msg/String --field data
ros2 topic echo --once /gate13b/cmd_gate_status std_msgs/msg/String --field data
```

Do not bypass hard blocks such as:

```text
battery:critical
fresh hazard:BACKUP_LIMIT
cliff/wheel drop
kidnap/lifted robot
wheel fault
explicit abort
stale proposed command
```

## 16. Gate References

Use these files for evidence and detailed gate results:

```text
docs/navigation_gate_5.md   laptop/Pi transport
docs/navigation_gate_8.md   target-aware route policy
docs/navigation_gate_10.md  undecoded marker centering
docs/navigation_gate_12.md  safety monitor and RGB-only power audit
docs/navigation_gate_13.md  tag visual-servo dry-run and physical micro-test
```

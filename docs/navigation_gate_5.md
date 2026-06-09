# Navigation Gate 5: Final Topology Camera, Detector, Navigation Dry-Run Stability

Gate 5 validates the final onboard topology as a full perception and dry-run navigation stack.

No autonomous motion is allowed in this gate.
No nonzero `/cmd_vel` may be published in this gate.
Detector/model logic must not be changed.

## Intended ROS Graph

```text
Create 3 <-> Raspberry Pi over USB-C
  Create 3 publishes:
    /battery_state
    /odom
    /tf
    /tf_static
    wheel/status topics
  Create 3 subscribes:
    /cmd_vel

Raspberry Pi camera node
  publishes:
    /camera/color/image_raw
    /camera/color/camera_info

Detector mode A, preferred for onboard dry-run:
  Raspberry Pi SUT-ArUcoNet v1 CPU detector
  subscribes:
    /camera/color/image_raw
  publishes:
    /sut_aruconet/detections
    /sut_aruconet/debug_image

Detector mode B, optional for laptop GPU dry-run:
  Laptop SUT-ArUcoNet v1 GPU detector
  subscribes:
    /camera/color/image_raw
  publishes:
    /sut_aruconet/detections
    /sut_aruconet/debug_image
  rule:
    laptop may publish detections and logs only; laptop must not publish /cmd_vel

Room navigator
  subscribes:
    selected detection topic, default /sut_aruconet/detections
  publishes:
    /room_navigation/status
  required setting:
    dry_run=true

Room motion controller on Raspberry Pi
  subscribes:
    /room_navigation/status
  publishes:
    /cmd_vel
  required Gate 5 settings:
    motion_enabled=false
    controller_dry_run=true
  expected:
    every /cmd_vel remains zero
```

Pi is the safety authority. When motion is later enabled, `room_motion_controller` must run on the Pi. The laptop is limited to SSH, visualization, logging, and optional GPU inference.

## Status

```text
Gate 5B passed over Wi-Fi for laptop-to-Pi detection transport.

Gate 4 selected USB-C as the final onboard Create 3 control link.
Gate 5 confirmed USB-C Create 3 control visibility, Pi camera stability, and laptop GPU SUT inference.
Pi-side SUT inference was interrupted by a Pi reboot/red-light event during the dry-run stack test.
Gate 5B confirmed that laptop GPU SUT detections can reach the Pi navigator over Wi-Fi.
Current recommendation is to keep SUT inference on the laptop GPU and keep the Pi as the safety/control authority.
Wi-Fi is acceptable for supervised dry-run and micro-run testing, but has a latency/jitter caveat.
ROS multi-model benchmarking is deferred and is not required for navigation; SUT-ArUcoNet v1 remains the navigation detector.
No autonomous motion was started.
No nonzero /cmd_vel was intentionally published in this gate.
```

## Observed Result, 2026-06-09

```text
Create 3 USB-C control link:
  PASS. Pi usb0 was 192.168.186.3/24 and Create 3 was reachable at 192.168.186.2.
  /cmd_vel had one intended subscriber, /motion_control.
  /battery_state and /odom echoed successfully.

Power before camera:
  PASS. vcgencmd get_throttled reported throttled=0x0.

Camera stability:
  PASS. Pi camera published /camera/color/image_raw at 1.000 FPS for about 150 seconds.
  device_index:=1 failed; device_index:=0 opened the Orbbec RGB stream.
  /cmd_vel subscriber remained visible during the camera stability run.

Power after camera:
  PASS. vcgencmd get_throttled reported throttled=0x0.
  dmesg showed the Orbbec/Astra and USB gadget links enumerated; no undervoltage line was captured.

Detector mode A, Pi CPU SUT:
  PARTIAL. SUT-ArUcoNet v1 ran at thesis settings and decoded tag 826.
  Cold first frame was about 913 ms.
  Warm frames were typically about 140-150 ms detector/callback time.
  Performance logger matched 73 of 74 visible detection messages before the later interruption.
  During/after the navigation dry-run attempt, the Pi became unreachable and later returned after a reboot/red-light event.
  After reboot, vcgencmd get_throttled was still 0x0 and temperature was about 54-60 C.
  Exact reboot cause is unconfirmed; low robot battery was later observed at about 0.32, so power/battery margin is suspected.

Detector mode B, laptop GPU SUT:
  PASS for detector and frame matching.
  Laptop GPU was NVIDIA GeForce RTX 5060 Laptop GPU.
  torch.cuda.is_available() was true.
  Actual SUT device was cuda:0 / YOLO device 0.
  Thesis settings were imgsz=416, conf=0.25, iou=0.5, max_hamming=0, dictionary=4x4_1000.
  The detector decoded tag 826.
  The timing CSV contained 70 rows, with 40 unique camera stamps because two logger instances overlapped briefly.
  Unique-stamp summary: matched 40/40, mean detect_ms 15.39, p95 detect_ms 22.61,
  mean callback_ms 16.10, p95 callback_ms 23.71,
  mean end_to_end_ms 41.04, p95 end_to_end_ms 50.61,
  mean logger_arrival_delta_ms 16.22, p95 logger_arrival_delta_ms 24.09.

Navigation dry-run with laptop detections:
  SAFETY PASS, PERCEPTION INPUT BLOCKED.
  room_motion_controller ran on the Pi with motion_enabled=false and controller_dry_run=true.
  /cmd_vel remained zero for live status, no_detection, tag_visible, target_found, and timeout tests.
  Controller logs showed zero_reason=motion_disabled or zero_reason=watchdog_timeout.
  The Pi navigator did not reliably discover /sut_aruconet/detections from the laptop under the tested multi-interface DDS config.
  /room_navigation/status showed detections_count=0, and the run ended with Unknown topic '/sut_aruconet/detections'.

Current Gate 5 decision:
  Use laptop GPU SUT for inference safety/performance while keeping room_motion_controller on the Pi.
  Do not enable autonomous motion.
  Next blocker is a reliable detection transport from laptop GPU inference to the Pi navigator.
```

## Gate 5B: Reliable Laptop-To-Pi Detection Transport, 2026-06-09

Gate 5B resolves the Gate 5 detection transport blocker using Wi-Fi between the laptop and Pi while keeping USB-C for Create 3 control.

No autonomous motion was started.
No nonzero `/cmd_vel` was published.
The laptop did not publish `/cmd_vel`.

### Selected Network

```text
Create 3 USB-C: 192.168.186.2
Pi USB-C usb0: 192.168.186.3
Pi Wi-Fi wlan0: 10.141.134.5
Laptop WSL Wi-Fi source: 10.141.134.179
```

Check current addresses before reuse:

```bash
# WSL
hostname -I
ip route get 10.141.134.5

# Pi host
ip -br -4 addr
ping -c 4 192.168.186.2
```

### DDS Configs

Pi DDS config for camera, navigator, and controller:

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

Laptop DDS config:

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

Do not enable `RedundantNetworking` in this container build. A test with redundant networking enabled crashed CycloneDDS with:

```text
python3: ./src/core/ddsi/src/ddsi_wraddrset.c:488: wras_cover_locatorset:
Assertion `cover_get (cov, rdidx, lidx) == 0xff' failed.
```

Restart the ROS daemon in each terminal after changing `CYCLONEDDS_URI`:

```bash
ros2 daemon stop
sleep 3
```

### Results

```text
Pi preflight:
  PASS. Battery was about 0.92.
  PASS. vcgencmd get_throttled reported throttled=0x0.
  PASS. Pi clock was resynchronized before timing; timedatectl reported System clock synchronized=yes.
  PASS. Create 3 /cmd_vel subscriber /motion_control was visible.
  PASS. /battery_state and /odom echoed successfully.

Camera:
  PASS on Pi. /camera/color/image_raw was stable at 1.000 FPS locally.
  PASS on WSL discovery after Wi-Fi was prioritized above USB.
  WARNING. WSL camera hz showed Wi-Fi jitter during the short check: average rose to about 0.825 FPS, with one max interval about 3.068 s.

Laptop SUT detector:
  PASS. torch 2.11.0+cu128, cuda_available=True, GPU=NVIDIA GeForce RTX 5060 Laptop GPU.
  PASS. /sut_aruconet/detections published from the laptop.
  PASS. Laptop decoded tags 825 and 826.

Pi detection subscription:
  PASS. Pi topic list showed /sut_aruconet/detections.
  PASS. Pi topic info showed one laptop publisher for /sut_aruconet/detections.
  PASS. Pi echo received laptop detections with decoded IDs 825 and 826.

Navigator:
  PASS. room_tag_navigator on the Pi consumed real laptop detections.
  PASS. Navigator logs selected nearest/current tag 826 and reached target_found after stable detections.
  Evidence status included current_tag_id=826, current_room_name=Room 826, decoded_count=2.

Motion controller safety:
  PASS. room_motion_controller ran on the Pi with motion_enabled=false and controller_dry_run=true.
  PASS. /cmd_vel stayed zero for live navigator status.
  PASS. /cmd_vel stayed zero for injected no_detection, tag_visible, target_found, and timeout.
  PASS. Controller logs showed zero_reason=motion_disabled and zero_reason=watchdog_timeout.

Final power:
  PASS. vcgencmd get_throttled reported throttled=0x0.
  Pi temperature after cleanup was about 58.2 C.
```

Wi-Fi timing table:

| Metric | Result |
| --- | --- |
| Performance CSV rows | 19 |
| Matched frame rows | 17 |
| Unmatched frame rows | 2 |
| Mean detect_ms | 12.86 ms |
| p95 detect_ms | 19.10 ms |
| Mean callback_ms | 13.67 ms |
| p95 callback_ms | 19.86 ms |
| Mean end_to_end_ms | 472.44 ms |
| p95 end_to_end_ms | 539.59 ms |
| Mean camera_age_at_logger_ms | 456.13 ms |
| p95 camera_age_at_logger_ms | 504.63 ms |
| Mean logger_arrival_delta_ms | 14.01 ms |
| p95 logger_arrival_delta_ms | 18.10 ms |

Interpretation:

```text
Gate 5B transport is reliable enough for dry-run navigation: laptop detections reached the Pi navigator.
Wi-Fi adds visible camera-age/end-to-end latency and occasional unmatched logger rows.
Use this Wi-Fi topology for dry-run development.
For timing-critical closed-loop movement, prefer a cleaner Ethernet test or add an explicit detection relay/bridge if DDS becomes unstable again.
```

Gate 5B decision:

```text
PASS for reliable laptop-to-Pi detection transport over Wi-Fi.
PASS for Pi-side navigation dry-run consuming laptop detections.
PASS for Pi-side dry-run controller zero safety.
Autonomous motion remains disabled.
```

## Phase 1: Power, USB, Create 3, And Camera Stability

Run on the Pi host:

```bash
mkdir -p ~/objrecinros/experiments/navigation_gate_5/phase1_topology_stability

date -Ins | tee ~/objrecinros/experiments/navigation_gate_5/phase1_topology_stability/start_time.txt

vcgencmd get_throttled \
  | tee ~/objrecinros/experiments/navigation_gate_5/phase1_topology_stability/vcgencmd_before_camera.txt

ip -br -4 addr \
  | tee ~/objrecinros/experiments/navigation_gate_5/phase1_topology_stability/pi_ip_addr_before_camera.txt

ping -c 4 192.168.186.2 \
  | tee ~/objrecinros/experiments/navigation_gate_5/phase1_topology_stability/ping_create3_before_camera.txt
```

Expected:

```text
vcgencmd get_throttled: throttled=0x0
usb0: 192.168.186.3/24
Create 3 USB ping succeeds
```

Inside the Pi container:

```bash
cd /workspaces/ObjRecInROS

source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml

mkdir -p experiments/navigation_gate_5/phase1_topology_stability

ros2 daemon stop
sleep 5

ros2 topic list --no-daemon \
  | tee experiments/navigation_gate_5/phase1_topology_stability/topic_list_before_camera.txt

ros2 topic info -v /cmd_vel \
  | tee experiments/navigation_gate_5/phase1_topology_stability/cmd_vel_info_before_camera.txt

ros2 topic echo --once /battery_state sensor_msgs/msg/BatteryState \
  | tee experiments/navigation_gate_5/phase1_topology_stability/battery_state_before_camera.txt

ros2 topic echo --once /odom nav_msgs/msg/Odometry \
  | tee experiments/navigation_gate_5/phase1_topology_stability/odom_before_camera.txt
```

Start the camera node at 1 FPS in a dedicated Pi container terminal:

```bash
cd /workspaces/ObjRecInROS

source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml

ros2 launch camera_bridge camera_rgb.launch.py device_index:=1 fps:=1.0 \
  2>&1 | tee experiments/navigation_gate_5/phase1_topology_stability/camera_node.log
```

If `device_index:=1` does not open the camera, stop and retry with the currently valid camera index.

In another Pi container terminal, run the stability checks:

```bash
cd /workspaces/ObjRecInROS

source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml

ros2 topic hz /camera/color/image_raw \
  | tee experiments/navigation_gate_5/phase1_topology_stability/camera_hz_2min.txt
```

Let `ros2 topic hz` run for at least 2 minutes, preferably 5 minutes.

Then run:

```bash
ros2 topic echo --once /camera/color/image_raw --field header \
  | tee experiments/navigation_gate_5/phase1_topology_stability/camera_header_after_stability.txt

ros2 topic info -v /camera/color/image_raw \
  | tee experiments/navigation_gate_5/phase1_topology_stability/camera_topic_info_after_stability.txt

ros2 topic list --no-daemon \
  | tee experiments/navigation_gate_5/phase1_topology_stability/topic_list_after_camera.txt

ros2 topic info -v /cmd_vel \
  | tee experiments/navigation_gate_5/phase1_topology_stability/cmd_vel_info_after_camera.txt
```

Run on the Pi host after camera load:

```bash
vcgencmd get_throttled \
  | tee ~/objrecinros/experiments/navigation_gate_5/phase1_topology_stability/vcgencmd_after_camera.txt

sudo dmesg | grep -Ei 'under-voltage|undervoltage|voltage|throttled|usb0|dwc2|g_ether|usb|orbbec|astra' \
  | tail -n 160 \
  | tee ~/objrecinros/experiments/navigation_gate_5/phase1_topology_stability/dmesg_after_camera.txt
```

Gate 5 must stop if undervoltage appears, camera frames stop, Create 3 topics disappear, or `/cmd_vel` loses the `/motion_control` subscriber.

## Phase 2: Detector Dry-Run

Preferred detector mode A is SUT-ArUcoNet v1 on the Pi CPU.

Inside the Pi container:

```bash
cd /workspaces/ObjRecInROS

source /opt/ros/jazzy/setup.bash
source /opt/objrec-ml/bin/activate
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml

mkdir -p experiments/navigation_gate_5/phase2_detector_dry_run

ros2 run --prefix /opt/objrec-ml/bin/python sut_aruconet_detector sut_detector_node --ros-args \
  -r __node:=sut_aruconet_detector_node \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p debug_topic:=/sut_aruconet/debug_image \
  -p device:=cpu \
  -p dictionary:=4x4_1000 \
  -p imgsz:=416 \
  -p conf:=0.25 \
  -p iou:=0.5 \
  -p max_hamming:=0 \
  -p log_every_n_frames:=1 \
  2>&1 | tee experiments/navigation_gate_5/phase2_detector_dry_run/sut_detector_pi_cpu.log
```

In another Pi container terminal:

```bash
ros2 launch performance_logger sut_performance_logger.launch.py \
  detector_name:=sut_aruconet_pi_cpu_gate5 \
  csv_path:=experiments/navigation_gate_5/phase2_detector_dry_run/sut_aruconet_pi_cpu_gate5.csv \
  log_every_n_messages:=1 \
  2>&1 | tee experiments/navigation_gate_5/phase2_detector_dry_run/sut_performance_logger_pi_cpu.log
```

Detector dry-run must record detection latency, logger arrival/camera age, and matched frame timestamps.

Optional mode B uses laptop GPU inference only after confirming Pi/laptop ROS communication. The laptop must not publish `/cmd_vel`.

Current observed Ethernet addresses:

```text
Pi Ethernet: 169.254.214.5
Laptop WSL Ethernet source address: 169.254.214.49
Pi USB-C to Create 3: 192.168.186.3
Create 3 USB-C: 192.168.186.2
```

Check the laptop source address before reusing these values:

```bash
ip route get 169.254.214.5
hostname -I
```

If `ip route get 169.254.214.5` reports a different `src`, replace `169.254.214.49` in the XML files with that source address.

Create the laptop Ethernet DDS file for camera/detector mode B:

```bash
cat > ~/cyclonedds_gate5_laptop_eth.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="169.254.214.49"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="169.254.214.5"/>
        <Peer Address="169.254.214.49"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF
```

Start the Pi camera for laptop detector mode with Ethernet-only DDS in the Pi container:

```bash
cat > /tmp/cyclonedds_gate5_pi_eth.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="169.254.214.5"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="169.254.214.5"/>
        <Peer Address="169.254.214.49"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5_pi_eth.xml

ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 fps:=1.0
```

Current recommended mode B detector command on the laptop:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot

source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate5_laptop_eth.xml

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

The explicit Python prefix is required because the ROS console script shebang is `/usr/bin/python3`, while the GPU Torch installation is in `.venv-ros-live`.

For Pi-side navigation/controller dry-run while using laptop detections, the Pi needs to see both Create 3 USB topics and the laptop detection topic. The tested multi-interface DDS file below allowed Create 3 topics and controller safety tests, but did not reliably discover `/sut_aruconet/detections`; treat it as diagnostic until fixed:

```bash
cat > /tmp/cyclonedds_gate5_pi_usb_eth.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="192.168.186.3"/>
        <NetworkInterface address="169.254.214.5"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="192.168.186.2"/>
        <Peer Address="192.168.186.3"/>
        <Peer Address="169.254.214.5"/>
        <Peer Address="169.254.214.49"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5_pi_usb_eth.xml
```

## Phase 3: Navigation Dry-Run With Zero /cmd_vel

Inside the Pi container, with detector output available:

```bash
cd /workspaces/ObjRecInROS

source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml

mkdir -p experiments/navigation_gate_5/phase3_navigation_dry_run

ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  status_topic:=/room_navigation/status \
  dry_run:=true \
  log_every_n_status:=1 \
  2>&1 | tee experiments/navigation_gate_5/phase3_navigation_dry_run/room_tag_navigator.log
```

Start the motion controller in a separate Pi container terminal:

```bash
cd /workspaces/ObjRecInROS

source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml

ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  cmd_vel_topic:=/cmd_vel \
  motion_enabled:=false \
  controller_dry_run:=true \
  status_timeout_sec:=0.75 \
  publish_period_sec:=0.1 \
  log_every_n_commands:=1 \
  2>&1 | tee experiments/navigation_gate_5/phase3_navigation_dry_run/room_motion_controller_dry_run.log
```

Validate status and zero commands:

```bash
ros2 topic echo /room_navigation/status \
  | tee experiments/navigation_gate_5/phase3_navigation_dry_run/room_navigation_status_echo.txt
```

In another terminal:

```bash
ros2 topic echo /cmd_vel geometry_msgs/msg/Twist \
  | tee experiments/navigation_gate_5/phase3_navigation_dry_run/cmd_vel_echo_dry_run.txt
```

Expected:

```text
/room_navigation/status is produced.
/cmd_vel exists but remains zero.
no_detection, tag_visible, target_found, and timeout states do not produce nonzero /cmd_vel.
```

Manual status injection tests are allowed only with `motion_enabled=false` and `controller_dry_run=true`:

```bash
ros2 topic pub --rate 2 --times 3 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"no_detection\",\"proposed_action\":\"rotate_search\",\"dry_run\":true}'}"

ros2 topic pub --rate 2 --times 3 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"tag_visible\",\"proposed_action\":\"approach\",\"dry_run\":true}'}"

ros2 topic pub --rate 2 --times 3 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"target_found\",\"proposed_action\":\"stop\",\"dry_run\":true}'}"

sleep 2
ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist
```

## Result Record

Summary:

```text
Power before camera: PASS, throttled=0x0
Camera stability duration: about 150 seconds
Camera rate: 1.000 FPS
Create 3 topics stable during camera load: PASS
/cmd_vel subscriber stable: PASS
Power after camera: PASS, throttled=0x0
Detector mode used: laptop GPU is recommended; Pi CPU is deferred after reboot/red-light event
Detector settings: SUT thesis settings, imgsz=416, conf=0.25, iou=0.5, max_hamming=0, dictionary=4x4_1000
Detector timing: laptop GPU unique-stamp mean detect_ms 15.39, p95 22.61
Detection frame stamp match: laptop GPU 40/40 unique stamps matched
Navigation dry-run status: safety passed; laptop detection topic was not reliably visible to Pi navigator
/cmd_vel zero confirmation: PASS
Controller safety log: zero_reason=motion_disabled and zero_reason=watchdog_timeout observed
Power after detector/navigation: Pi reboot/red-light occurred during the Pi-side dry-run attempt; post-reboot throttled=0x0, temp about 54-60 C
Final DDS/network topology: USB-C for Create 3 control; Ethernet for Pi camera to laptop GPU detector; DDS bridge/discovery for laptop detections to Pi is unresolved
Decision: keep inference on laptop GPU for now; finish reliable detection transport before autonomous motion
```

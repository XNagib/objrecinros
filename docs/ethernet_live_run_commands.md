# Ethernet / Wi-Fi Live Detection Restart Commands

Use this file after restarting the laptop, WSL, Pi, Docker container, or ROS nodes.

One-time setup commands are in `docs/ethernet_one_time_setup.md`.

Robot repo rule: integration-only. Do not edit detector/model algorithms here. Copied asset hashes and the DeepTag final adapter smoke result are recorded in `docs/detector_asset_audit.md`.

Current example addresses:

```text
Ethernet laptop / WSL: 169.254.214.49
Ethernet Raspberry Pi: 169.254.214.5

Wi-Fi laptop / WSL: 10.141.134.179
Wi-Fi Raspberry Pi: 10.141.134.5

ROS_DOMAIN_ID: 23
```

Do not assume the example IPs are still valid. Check the current IPs after changing network, rebooting, or reconnecting cables.

## 0. Find Current IP Addresses

On Windows PowerShell, list active laptop addresses:

```powershell
Get-NetIPConfiguration | Where-Object {$_.NetAdapter.Status -eq "Up"} |
  Format-List InterfaceAlias,IPv4Address,IPv4DefaultGateway
```

Use the `Ethernet` IPv4 address as the laptop Ethernet IP. Use the Wi-Fi adapter IPv4 address as the laptop Wi-Fi IP.

In WSL, confirm which source IP WSL uses to reach the Pi:

```bash
# Ethernet example
ip route get 169.254.214.5

# Wi-Fi example
ip route get 10.141.134.5
```

Use the `src ...` value as the WSL-side IP in CycloneDDS.

On the Pi host, list Pi addresses:

```bash
ip -4 addr show eth0
ip -4 addr show wlan0
hostname -I
```

Use the `eth0` address as the Pi Ethernet IP. Use the `wlan0` address as the Pi Wi-Fi IP.

If any discovered IP differs from the examples, replace the example IPs in the commands below before running ROS. This matters most for Wi-Fi DHCP, but the laptop Ethernet link-local address can also change after reconnecting.

## 1. Windows Restart Checks

Choose the active connection.

Ethernet example:

```powershell
ping 169.254.214.5
ssh nagib@169.254.214.5
w32tm /query /status
```

Wi-Fi example:

```powershell
ping 10.141.134.5
ssh nagib@10.141.134.5
w32tm /query /status
```

If WSL time looks stale after laptop sleep or restart:

```powershell
wsl --shutdown
```

Then reopen WSL.

## 2. Pi Host Restart Checks

Connect over the active link.

Ethernet:

```bash
ssh nagib@169.254.214.5
ip -4 addr show eth0
```

Wi-Fi:

```bash
ssh nagib@10.141.134.5
ip -4 addr show wlan0
```

Check time sync before latency measurements:

```bash
chronyc sources -v
chronyc tracking
date -Ins
```

Expected:

```text
chronyc sources shows the laptop or another valid NTP source with ^*
Leap status: Normal
```

If chrony is not synchronized:

```bash
sudo systemctl restart chrony
sleep 20
chronyc sources -v
chronyc tracking
```

## 3. Start Pi Runtime Container

On the Pi host:

```bash
cd ~/objrecinros
docker compose --profile pi up -d pi-runtime
docker compose --profile pi exec pi-runtime bash
```

## 4. Pi Container Common ROS Setup

Run this inside every Pi container terminal before launching camera or detector.

Create both DDS XML files:

Replace the example IPs in these XML files if section 0 showed different current addresses.

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

cat > /tmp/cyclonedds_ethernet.xml <<'EOF'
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
        <Peer Address="169.254.214.49"/>
        <Peer Address="169.254.214.5"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

cat > /tmp/cyclonedds_wifi.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="10.141.134.5"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="10.141.134.179"/>
        <Peer Address="10.141.134.5"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
```

Choose one active connection:

```bash
# Ethernet
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml

# Wi-Fi
# export CYCLONEDDS_URI=file:///tmp/cyclonedds_wifi.xml
```

Then reset the daemon:

```bash
ros2 daemon stop
```

## 5. Start Pi Camera Node

In one Pi container terminal:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///tmp/cyclonedds_wifi.xml

ros2 launch camera_bridge camera_rgb.launch.py device_index:=1 fps:=1.0 image_reliability:=best_effort image_queue_depth:=1
```

If the camera index changed:

```bash
python3 - <<'PY'
import cv2
for i in range(6):
    cap = cv2.VideoCapture(i, cv2.CAP_V4L2)
    ok_open = cap.isOpened()
    ok_read, frame = cap.read() if ok_open else (False, None)
    shape = None if frame is None else frame.shape
    print(i, "open=", ok_open, "read=", ok_read, "shape=", shape)
    cap.release()
PY
```

Use the index where `open=True` and `read=True`.

## 6. WSL Common ROS Setup

In WSL, create both DDS XML files:

Replace the example IPs in these XML files if section 0 showed different current addresses.

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash

cat > ~/cyclonedds_ethernet.xml <<'EOF'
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

cat > ~/cyclonedds_wifi.xml <<'EOF'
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

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
```

Choose one active connection:

```bash
# Ethernet
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml

# Wi-Fi
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml
```

Then reset the daemon:

```bash
ros2 daemon stop
```

Verify routing for the active link.

Ethernet:

```bash
ip route get 169.254.214.5
ping -c 4 169.254.214.5
```

Wi-Fi:

```bash
ip route get 10.141.134.5
ping -c 4 10.141.134.5
```

Verify ROS camera data reaches WSL:

```bash
ros2 topic list --no-daemon | grep -E 'camera|sut|detection'
ros2 topic echo --once /camera/color/image_raw --field header
```

## 6.1 Verify Time Sync And Camera Delay

Run these checks before recording `end_to_end_ms` for thesis measurements.

On Windows PowerShell:

```powershell
w32tm /query /status
Get-Date -Format o
```

Expected:

```text
w32tm returns a valid status without service errors
Windows time is close to the real current time
```

On the Pi host, not inside Docker:

```bash
chronyc sources -v
chronyc tracking
date -u -Ins
```

Expected:

```text
chronyc sources shows the laptop, 169.254.214.49, 10.141.134.179, or another valid source with ^*
chronyc tracking shows Leap status: Normal
System time is ideally within 0.010 seconds of NTP time
Last offset and RMS offset are ideally below 0.010 seconds
```

If the Pi is not synchronized:

```bash
sudo systemctl restart chrony
sleep 20
chronyc sources -v
chronyc tracking
```

If WSL was open before Windows time sync, restart WSL from PowerShell:

```powershell
wsl --shutdown
```

Then reopen WSL, source the ROS environment again, and reselect the correct `CYCLONEDDS_URI`.

In WSL, check the camera timestamp age received from ROS:

```bash
python3 - <<'PY'
import rclpy
from sensor_msgs.msg import Image

rclpy.init()
node = rclpy.create_node("camera_age_check")
ages = []

def cb(msg):
    now_ns = node.get_clock().now().nanoseconds
    stamp_ns = msg.header.stamp.sec * 1_000_000_000 + msg.header.stamp.nanosec
    age_ms = (now_ns - stamp_ns) / 1_000_000.0
    ages.append(age_ms)
    print(f"camera_age_ms={age_ms:.1f}")

node.create_subscription(Image, "/camera/color/image_raw", cb, 10)
while rclpy.ok() and len(ages) < 10:
    rclpy.spin_once(node, timeout_sec=2.0)

if ages:
    print(f"camera_age_min_avg_max_ms={min(ages):.1f}/{sum(ages)/len(ages):.1f}/{max(ages):.1f}")

node.destroy_node()
rclpy.shutdown()
PY
```

Expected:

```text
camera_age_ms is positive and stable
camera_age_ms does not grow every frame
On direct Ethernet, values below 100 to 200 ms are normal for this setup
Negative, huge, or multi-second values mean clock sync or ROS routing is wrong
```

After starting the detector, check detection latency fields:

```bash
ros2 topic echo --once /sut_aruconet/detections perception_msgs/msg/ArucoDetections
```

Expected for a healthy laptop GPU run:

```text
detections[].callback_ms is close to the detector log callback_ms
detections[].end_to_end_ms is positive and close to the detector log end_to_end_ms
Your current good Ethernet result is about total_ms=18.9 and end_to_end_ms=39.3
```

Do not use `end_to_end_ms` for comparison if:

```text
chronyc tracking is Not synchronised
camera_age_ms is negative
camera_age_ms is above 1000 ms
end_to_end_ms is millions of ms or grows continuously
```

## 6.2 Detector Topic Policy

All detector nodes publish the same message type:

```text
perception_msgs/msg/ArucoDetections
```

Each detector uses its own topic:

```text
SUT-ArUcoNet v1: /sut_aruconet/detections
OpenCV ArUco:    /opencv_aruco/detections
OpenCV ArUco3:   /opencv_aruco3/detections
DeepTag:         /deeptag/detections
DeepArUco++:     /deeparuco/detections
```

For thesis comparison, multiple detectors can run at the same time because their topics are separate, but run one detector at a time for fair timing. For robot control, use only one selected detector topic at a time, and require matching camera frame stamps before acting.

All detector gate commands, including OpenCV ArUco3, DeepTag, DeepArUco++, rosbag replay, overlay screenshots, and summary export, are in `docs/live_detector_gate.md`.

DeepTag uses the copied detector-project final validation adapter and generated OpenCV `DICT_4X4_1000` codebook:

```text
adapter SHA256: fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2
codebook SHA256: 7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb
hamming_dist: 0
```

Do not use DeepTag's default `aruco_codebook.txt` for 4x4_1000. If DeepTag live ROS decoding behaves differently from detector-project final validation, report it and do not change DeepTag logic in this repo.

SUT-ArUcoNet v1 identity for robot deployment:

```text
Detector project commit: 1730fd31
Public release commit: fb547c5
Canonical robot deployment model: D:/ObjRecinROS/public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1
Robot-local copied model: src/sut_aruconet_detector/models/SUT-ArUcoNet-v1
Public detector file SHA256: 4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f
Equivalent research detector file SHA256: 6b0a65546f5d761a46679379f11ed19c34d1895bdd530bc7646df6f5bb7f95df
Detector tensor SHA256: 72516d9e108fb1b773174b5db5e27ba0323492294f7bc23912831e4d224f850f
Max tensor difference: 0.0
Corner refiner SHA256: 8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933
```

Thesis-stable SUT settings are `imgsz:=416 conf:=0.25 iou:=0.5 max_hamming:=0 dictionary:=4x4_1000`. Any `imgsz:=640 conf:=0.10` run is an extra live-tuning run only.

Latest Pi detector gate summary, direct Ethernet, 2026-06-08:

```text
Pi commit tested: 52724dd
Camera rate: 1.001 FPS
Pi chrony: Leap status Normal, RMS offset 0.000095610 s
WSL camera age check: 12.7/13.9/14.6 ms min/avg/max

OpenCV ArUco Pi CPU: 5.170 ms mean detect, decoded IDs valid
SUT-ArUcoNet Pi CPU: 132.078 ms mean detect, decoded IDs valid
DeepArUco++ Pi CPU: 359.550 ms mean detect, detection-only
DeepTag Pi CPU: no detections on the live stream, diagnostic only
```

Use `docs/live_detector_gate_status.md` for the full Pi results table. Detector navigation dry run passed; autonomous motion is not started.

## 7. Mode A: Laptop Detector + Laptop Viewer

Use this mode to run SUT inference on the laptop GPU.

Do not run the Pi detector in this mode.

In WSL:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml

cd /mnt/d/ObjRecinROS/objrecinros_robot
mkdir -p /mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics
ros2 launch sut_aruconet_detector laptop_sut_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=416 \
  conf:=0.25 \
  iou:=0.5 \
  max_hamming:=0 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_output_dir:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics \
  log_every_n_frames:=1
```

Optional SUT live-tuning command. Do not use this as thesis-stable evidence:

```bash
ros2 launch sut_aruconet_detector laptop_sut_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=640 \
  conf:=0.10 \
  iou:=0.5 \
  max_hamming:=0 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_output_dir:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics \
  log_every_n_frames:=1
```

Expected detector log:

```text
SUT-ArUcoNet detector started: ... actual_torch_device=cuda:0, actual_yolo_device=0, torch.cuda.is_available()=True, gpu=NVIDIA GeForce RTX 5060 Laptop GPU, ...
SUT frame N: raw_boxes=..., published=..., decoded=..., avg_det_conf=..., avg_dec_conf=..., total_ms=...
Performance sut_aruconet: detection_msgs=..., logger_delta_ms=..., end_to_end_ms=..., csv=...
Viewer HUD shows frame_match=exact when boxes are drawn
```

For timing evidence, treat the first detector rows as startup/warmup. In the corrected detector gate, the warmed table skips the first two detection rows per detector before calculating mean and p95 timing.

For robot control, do not use stale overlays:

```text
Keep require_matching_stamp:=true
Keep max_detection_age_sec small, usually 0.5 seconds or less at fps:=1.0
Do not use max_detection_age_sec:=999 except for visual debugging
```

## 8. Mode B: Pi Detector + Laptop Viewer

Use this mode to run SUT inference on the Pi CPU and show the result on the laptop.

Do not run the laptop detector in this mode.

In a second Pi container terminal:

```bash
source /opt/ros/jazzy/setup.bash
source /opt/objrec-ml/bin/activate
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///tmp/cyclonedds_wifi.xml

ros2 run --prefix /opt/objrec-ml/bin/python sut_aruconet_detector sut_detector_node --ros-args \
  -r __node:=sut_aruconet_detector_node \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p debug_topic:=/sut_aruconet/debug_image \
  -p device:=cpu \
  -p imgsz:=416 \
  -p conf:=0.25 \
  -p iou:=0.5 \
  -p max_hamming:=0 \
  -p log_every_n_frames:=1
```

In WSL, run viewer only:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml

ros2 run sut_aruconet_detector sut_live_viewer_node --ros-args \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p overlay_topic:=/detection/live_overlay \
  -p max_detection_age_sec:=0.5 \
  -p require_matching_stamp:=true \
  -p show_window:=true
```

In another WSL terminal, run the performance logger:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml

mkdir -p /mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics
ros2 launch performance_logger sut_performance_logger.launch.py \
  detector_name:=sut_aruconet_pi_cpu \
  output_dir:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics \
  log_every_n_messages:=1
```

Expected:

```text
Viewer HUD shows frame_match=exact when boxes are drawn
Logger prints Performance sut_aruconet_pi_cpu and writes a CSV path
```

## 9. Mode C: Laptop OpenCV Detector + Laptop Viewer

Use this mode to run the OpenCV ArUco detector on the laptop.

Do not run the Pi OpenCV detector in this mode.

In WSL:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml

cd /mnt/d/ObjRecinROS/objrecinros_robot
mkdir -p /mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics
ros2 launch opencv_aruco_detector opencv_aruco_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  dictionary:=DICT_4X4_1000 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_output_dir:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics \
  log_every_n_frames:=1
```

Expected:

```text
OpenCV ArUco frame N: published=..., decoded=..., ids=..., detect_ms=...
Performance opencv_aruco: detection_msgs=..., logger_delta_ms=..., end_to_end_ms=..., csv=...
Viewer HUD shows OpenCV ArUco and frame_match=exact when boxes are drawn
OpenCV overlay color is blue
```

## 10. Mode D: Pi OpenCV Detector + Laptop Viewer

Use this mode to run OpenCV ArUco on the Pi CPU and show/log the result on the laptop.

Do not run the laptop OpenCV detector in this mode.

In a second Pi container terminal:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///tmp/cyclonedds_wifi.xml

ros2 launch opencv_aruco_detector opencv_aruco_detector.launch.py \
  dictionary:=DICT_4X4_1000 \
  image_topic:=/camera/color/image_raw \
  detections_topic:=/opencv_aruco/detections \
  debug_topic:=/opencv_aruco/debug_image \
  log_every_n_frames:=1
```

In WSL, run the generic viewer:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml

ros2 launch detection_viewer detection_viewer.launch.py \
  detections_topic:=/opencv_aruco/detections \
  overlay_topic:=/opencv_aruco/live_overlay \
  detector_label:="OpenCV ArUco" \
  overlay_color:=blue \
  window_name:="ObjRecInROS OpenCV ArUco" \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true
```

In another WSL terminal, run the performance logger:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one:
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml

mkdir -p /mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics
ros2 launch performance_logger performance_logger.launch.py \
  detections_topic:=/opencv_aruco/detections \
  detector_name:=opencv_aruco_pi_cpu \
  output_dir:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics \
  log_every_n_messages:=1
```

Expected:

```text
Viewer HUD shows OpenCV ArUco and frame_match=exact when boxes are drawn
Logger prints Performance opencv_aruco_pi_cpu and writes a CSV path
```

## 11. Useful Debug Commands

Pi container:

```bash
ros2 topic hz /camera/color/image_raw
ros2 topic echo --once /camera/color/image_raw --field header
ros2 topic info -v /camera/color/image_raw
ros2 topic info -v /sut_aruconet/detections
ros2 topic info -v /opencv_aruco/detections
ros2 topic info -v /opencv_aruco3/detections
ros2 topic info -v /deeptag/detections
ros2 topic info -v /deeparuco/detections
```

WSL:

```bash
ros2 topic list --no-daemon | grep -E 'camera|sut|opencv|detection'
ros2 topic echo --once /camera/color/image_raw --field header
ros2 topic echo --once /sut_aruconet/detections perception_msgs/msg/ArucoDetections
ros2 topic echo --once /opencv_aruco/detections perception_msgs/msg/ArucoDetections
ros2 topic echo --once /opencv_aruco3/detections perception_msgs/msg/ArucoDetections
ros2 topic echo --once /deeptag/detections perception_msgs/msg/ArucoDetections
ros2 topic echo --once /deeparuco/detections perception_msgs/msg/ArucoDetections
ros2 topic info -v /camera/color/image_raw
ros2 topic info -v /sut_aruconet/detections
ros2 topic info -v /opencv_aruco/detections
ros2 topic info -v /opencv_aruco3/detections
ros2 topic info -v /deeptag/detections
ros2 topic info -v /deeparuco/detections
ls -lt /mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics | head
```

## 12. Timing Note

`end_to_end_ms` is computed as:

```text
detector machine current ROS time - camera message header timestamp
```

The performance logger also records:

```text
logger_arrival_delta_ms = detection message arrival time at logger - matching image arrival time at logger
```

`logger_arrival_delta_ms` is measured inside one node with one local clock, so it is useful for comparing detector pipeline timing even when cross-machine clock sync is imperfect. For robot control safety, use only detections whose `header.stamp` matches the camera frame being acted on.

After restart, check `chronyc tracking` on the Pi before recording latency. If clocks are not synchronized, use these values instead:

```text
total_ms
callback_ms
logger_arrival_delta_ms
avg_det_conf
avg_dec_conf
```

## 13. Navigation Gate 1 Dry Run

Navigation Gate 1 is perception and decision only. It does not publish real `/cmd_vel`.

Use the full command set in `docs/navigation_gate_1.md`.

Primary SUT dry-run command in WSL:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml

cd /mnt/d/ObjRecinROS/objrecinros_robot
ros2 launch room_navigation laptop_sut_room_navigation_dry_run.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=416 \
  conf:=0.25 \
  iou:=0.5 \
  max_hamming:=0 \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  dry_run:=true
```

OpenCV baseline dry-run command in WSL:

```bash
ros2 launch room_navigation opencv_room_navigation_dry_run.launch.py \
  dictionary:=DICT_4X4_1000 \
  target_tag_id:=826 \
  stable_frames:=3 \
  max_detection_age_sec:=1.5 \
  dry_run:=true
```

Echo the navigation status:

```bash
ros2 topic echo --full-length /room_navigation/status std_msgs/msg/String
```

Expected:

```text
status JSON shows dry_run=true
state is searching, no_detection, tag_visible, target_found, or stale
current_room_name is set only after stable_frames consecutive detections
DeepTag and DeepArUco++ are not used for navigation
```

## 14. Navigation Gate 2 Motion Safety Dry Run

Navigation Gate 2 adds `/cmd_vel` safety scaffolding. Defaults are safe:

```text
motion_enabled=false
controller_dry_run=true
max_linear_speed=0.04 m/s
max_angular_speed=0.15 rad/s
```

With defaults, `/cmd_vel` exists but every published Twist is zero.

Use the full command set in `docs/navigation_gate_2.md`.

Controller-only watchdog test:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml

ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  motion_enabled:=false \
  controller_dry_run:=true
```

Echo `/cmd_vel`:

```bash
ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist
```

Expected:

```text
linear.x: 0.0
angular.z: 0.0
```

SUT detector + navigator + motion safety dry run:

```bash
ros2 launch room_navigation sut_navigation_motion_safety_dry_run.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=416 \
  conf:=0.25 \
  iou:=0.5 \
  max_hamming:=0 \
  target_tag_id:=826 \
  motion_enabled:=false \
  navigator_dry_run:=true \
  controller_dry_run:=true
```

OpenCV baseline + navigator + motion safety dry run:

```bash
ros2 launch room_navigation opencv_navigation_motion_safety_dry_run.launch.py \
  dictionary:=DICT_4X4_1000 \
  target_tag_id:=826 \
  motion_enabled:=false \
  navigator_dry_run:=true \
  controller_dry_run:=true
```

Gate 2.5 real-motion interlock:

```text
Nonzero /cmd_vel requires:
motion_enabled=true
controller_dry_run=false
latest /room_navigation/status dry_run=false
fresh status, not timed out
state/proposed_action allows motion
```

If the navigator status has `dry_run=true`, or if `dry_run` is missing/invalid, `/cmd_vel` stays zero even when the controller was launched with `motion_enabled:=true controller_dry_run:=false`.

Do not set both `motion_enabled:=true` and `controller_dry_run:=false` until the physical robot motion gate is explicitly started and the navigator status is intentionally switched to `dry_run=false`.

## 15. Navigation Gate 3 First Motion Validation

Gate 3 starts with an isolated positive command test. It does not use real `/cmd_vel`.

Use the full command set in `docs/navigation_gate_3.md`.

Part A isolated test:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
cd /mnt/d/ObjRecinROS/objrecinros_robot

export ROS_DOMAIN_ID=88
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
unset CYCLONEDDS_URI

ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  cmd_vel_topic:=/cmd_vel_test \
  motion_enabled:=true \
  controller_dry_run:=false \
  max_linear_speed:=0.04 \
  max_angular_speed:=0.15 \
  status_timeout_sec:=0.75 \
  publish_period_sec:=0.1 \
  log_every_n_commands:=1
```

In another isolated-domain terminal, publish test statuses:

```bash
export ROS_DOMAIN_ID=88
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
unset CYCLONEDDS_URI

ros2 topic pub --rate 10 --times 15 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"tag_visible\",\"proposed_action\":\"approach\",\"dry_run\":false}'}"
ros2 topic echo --once /cmd_vel_test geometry_msgs/msg/Twist

ros2 topic pub --rate 10 --times 15 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"searching\",\"proposed_action\":\"rotate_search\",\"dry_run\":false}'}"
ros2 topic echo --once /cmd_vel_test geometry_msgs/msg/Twist

ros2 topic pub --rate 10 --times 15 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"target_found\",\"proposed_action\":\"stop\",\"dry_run\":false}'}"
ros2 topic echo --once /cmd_vel_test geometry_msgs/msg/Twist

sleep 2
ros2 topic echo --once /cmd_vel_test geometry_msgs/msg/Twist
```

Expected:

```text
approach: linear.x=0.04, angular.z=0.0
rotate_search: linear.x=0.0, angular.z=0.15
target_found: zero
timeout: zero
```

Part B real `/cmd_vel` starts wheels-lifted or physically blocked. If that state prevents visible wheel motion, repeat only as a supervised floor micro-motion check at very low speed with power cutoff immediately accessible. This is not autonomous navigation.

Observed Gate 3 Part B status on 2026-06-09:

```text
Create 3 topics became discoverable from the Pi container with ROS_DOMAIN_ID=23 and Cyclone DDS.
/battery_state was visible; battery percentage was about 0.91.
/cmd_vel had the Create 3 motion_control subscriber.
The robot did not visibly move during the lifted/blocked attempt.
Supervised floor micro-motion was then performed at very low speed.
Direct /cmd_vel forward command linear.x=0.04 worked at slow safe speed.
Direct /cmd_vel rotate command angular.z=0.15 worked at slow safe speed.
The room_motion_controller published expected /cmd_vel values, but physical wheel response during that controller attempt was inconclusive.
Autonomous navigation was not started.
```

Direct base check from the Pi container:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_wifi_create3.xml

ros2 topic pub --rate 10 --times 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.04, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

ros2 topic pub --rate 10 --times 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.15}}"

ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

Before autonomous navigation, retest `room_motion_controller` physical wheel response and confirm stop behavior again.

## 16. Navigation Gate 4 Create 3 USB-C Onboard Pi Topology

Gate 4 validates the final onboard topology:

```text
Create 3 USB-C -> Raspberry Pi USB-C
Create 3 powers the Pi and provides USB networking.
Pi controls Create 3 through ROS 2 over the USB link.
```

Use the full command set in `docs/navigation_gate_4.md`.

Observed Phase 1 result on 2026-06-09:

```text
Pi model: Raspberry Pi 5 Model B Rev 1.0
OS/kernel: Ubuntu 24.04.4 LTS, 6.8.0-1057-raspi
Cable: Samsung USB-C, data-capable
Pi powered only from Create 3 USB-C: yes
Orbbec camera connected during power check: yes
Create 3 USB/BLE switch: USB
Power: PASS, vcgencmd get_throttled reported throttled=0x0
USB gadget: PASS, usb0 appeared at 192.168.186.3/24
Create 3 USB peer: PASS, 192.168.186.2 ping and webserver worked
ROS over USB: PASS, /battery_state, /cmd_vel, /odom, /tf, wheel topics discovered
/cmd_vel subscriber: PASS, /motion_control subscribes to /cmd_vel
/battery_state echo: PASS, battery about 0.75
/odom echo: PASS
/wheel_status echo: interface unavailable in the Pi container, but topic/type advertisement was visible
Motion over USB: not run yet
Final topology decision: pending USB motion phase and final camera+robot stability test
```

Observed Phase 2 USB-C motion result on 2026-06-09:

```text
Pre-motion power: PASS, vcgencmd get_throttled reported throttled=0x0
Pre-motion USB ping: PASS, 0% packet loss, average about 0.418 ms
Pre-motion /cmd_vel subscriber: PASS, /motion_control subscribes to /cmd_vel
Pre-motion battery: about 0.69
Supervision: robot was not lifted/blocked; clear supervised floor micro-motion area and power cutoff were available
Direct forward /cmd_vel: PASS, linear.x=0.04 moved forward; actual duration was about 5 seconds
Direct rotate /cmd_vel: PASS, angular.z=0.15 rotated left for about 0.5 seconds
Direct stop behavior: immediate
Controller approach: PASS, moved forward with no delay
Controller rotate_search: PASS, rotated left with no delay
Controller target_found stop: PASS, immediate
Controller timeout: PASS, /cmd_vel became zero and wheels remained stopped
Post-motion power: PASS, vcgencmd get_throttled reported throttled=0x0
Post-motion USB ping: PASS, 0% packet loss, average about 0.447 ms
Post-motion battery: about 0.60
Post-motion odom echo: PASS
Instability: none observed
Autonomous navigation: not started
Final topology decision: use USB-C as the onboard Create 3 control link; keep Wi-Fi/Ethernet for SSH, development, laptop visualization, and optional laptop inference
```

Critical stop condition:

```text
If the Pi or camera reports undervoltage, stop. Do not continue navigation until power is stable.
```

Pi host quick checks:

```bash
cat /proc/device-tree/model 2>/dev/null || true
vcgencmd get_throttled
ip -br -4 addr
ping -c 4 192.168.186.2
curl -fsS --max-time 5 http://192.168.186.2/about >/tmp/create3_about_usb.html
```

Pi container USB DDS setup:

```bash
# The Pi container must use host networking so Cyclone DDS can bind to usb0.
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
ros2 topic list --no-daemon | grep -Ei 'battery|cmd_vel|odom|tf|wheel|dock|hazard|diagnostic|state'
ros2 topic info -v /cmd_vel
ros2 topic echo --once /battery_state sensor_msgs/msg/BatteryState
```

Direct micro-motion starts with the robot lifted or physically blocked if possible. If lifted/blocked testing gives no visible motion, supervised low-speed floor micro-motion is allowed only with a clear area and power cutoff immediately accessible. This is not autonomous navigation.

```bash
ros2 topic pub --rate 10 --times 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.04, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

ros2 topic pub --rate 10 --times 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.15}}"

ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

Record whether this USB-C topology replaces Wi-Fi/Ethernet DDS for final robot deployment:

```text
If USB power, camera stability, ROS discovery, and micro-motion all pass, use USB-C as the final onboard Create 3 <-> Pi robot-control link.
Keep Wi-Fi/Ethernet for laptop development, visualization, and optional laptop inference.
```

## 17. Navigation Gate 5 Final Topology Camera, Detector, Navigation Dry-Run Stability

Use the full command set in `docs/navigation_gate_5.md`.

Gate 5 uses the final onboard control topology:

```text
Create 3 <-> Raspberry Pi over USB-C for /cmd_vel, /odom, /battery_state, /tf, and robot state.
Pi camera node publishes /camera/color/image_raw.
SUT detector mode A runs on Pi CPU at thesis settings.
Optional SUT detector mode B runs on laptop GPU for inference/visualization only.
Navigator consumes the selected detection topic and publishes /room_navigation/status.
room_motion_controller runs on the Pi with motion_enabled=false and controller_dry_run=true.
Laptop must not publish /cmd_vel.
No nonzero /cmd_vel may be published in Gate 5.
```

Required first checks:

```bash
vcgencmd get_throttled
ip -br -4 addr
ping -c 4 192.168.186.2
ros2 daemon stop
ros2 topic info -v /cmd_vel
ros2 topic echo --once /battery_state sensor_msgs/msg/BatteryState
ros2 topic echo --once /odom nav_msgs/msg/Odometry
```

Camera stability target:

```text
Start Pi camera at 1 FPS.
Confirm /camera/color/image_raw is stable for at least 2-5 minutes.
Confirm Create 3 topics and /cmd_vel subscriber remain visible over USB-C.
Confirm vcgencmd get_throttled remains throttled=0x0 after camera load.
```

Detector dry-run target:

```text
SUT-ArUcoNet v1 thesis settings:
imgsz=416
conf=0.25
iou=0.5
max_hamming=0
dictionary=4x4_1000
Record detection latency, camera age, and frame timestamp matching.
Current recommendation after 2026-06-09 Gate 5 run: use laptop GPU inference for SUT.
Pi CPU SUT is deferred until Pi power/thermal margin is proven after the reboot/red-light event.
```

Laptop GPU SUT command for the current safer Gate 5 path:

```bash
ip route get 169.254.214.5
hostname -I
```

If `ip route get 169.254.214.5` reports a different `src`, replace `169.254.214.49` in the XML files below with that source address.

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

Important: the laptop detector command uses `--prefix .../.venv-ros-live/bin/python` because the installed ROS console script points to `/usr/bin/python3`, which does not have the CUDA Torch environment.

For the Pi camera topic that the laptop detector consumes, use Ethernet-only DDS in the Pi container:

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

ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 fps:=1.0 image_reliability:=best_effort image_queue_depth:=1
```

The tested Pi USB+Ethernet DDS config for running the navigator/controller on the Pi while consuming laptop detections still needs work. It preserved controller safety, but the Pi did not reliably discover `/sut_aruconet/detections`.

Navigation dry-run target:

```text
room_tag_navigator dry_run=true.
room_motion_controller motion_enabled=false and controller_dry_run=true.
/room_navigation/status is produced.
/cmd_vel remains zero for no_detection, tag_visible, target_found, and timeout.
```

Observed Gate 5 result on 2026-06-09:

```text
Create 3 USB-C control visibility: PASS.
Pi camera at 1 FPS: PASS for about 150 seconds.
/cmd_vel subscriber: PASS, /motion_control remained the only subscriber.
Power before/after camera: PASS, vcgencmd get_throttled reported throttled=0x0.
Pi CPU SUT: PARTIAL, decoded tag 826 but the Pi later rebooted/red-lighted during/after the dry-run stack attempt.
Laptop GPU SUT: PASS, RTX 5060 Laptop GPU, matched 40/40 unique camera stamps.
Laptop GPU SUT timing: mean detect_ms 15.39, p95 detect_ms 22.61; mean end_to_end_ms 41.04, p95 50.61.
Controller safety: PASS, /cmd_vel stayed zero for live dry-run status, injected no_detection, tag_visible, target_found, and timeout.
Navigation input from laptop detections to Pi: BLOCKED, Pi navigator did not reliably discover /sut_aruconet/detections with the tested multi-interface DDS config.
Autonomous motion: not started.
Current decision: keep SUT inference on laptop GPU; keep room_motion_controller on Pi; resolve reliable detection transport before enabling motion.
```

## 18. Navigation Gate 5B Laptop GPU To Pi Detection Transport Over Wi-Fi

Gate 5B uses Wi-Fi for laptop-Pi perception transport and USB-C for Create 3 control.

Observed working addresses on 2026-06-09:

```text
Create 3 USB-C: 192.168.186.2
Pi USB-C usb0: 192.168.186.3
Pi Wi-Fi wlan0: 10.141.134.5
Laptop WSL Wi-Fi source: 10.141.134.179
```

Check current addresses first:

```bash
# WSL
hostname -I
ip route get 10.141.134.5

# Pi
date -Ins
timedatectl | sed -n '1,10p'
ip -br -4 addr
ping -c 4 192.168.186.2
vcgencmd get_throttled
```

Do not trust latency numbers unless the Pi clock is synchronized.
During Gate 5B, the Pi clock was out of sync after reboot and was corrected with chrony before timing.

Pi DDS config for USB-C Create 3 plus Wi-Fi laptop:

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

Important:

```text
Do not enable CycloneDDS RedundantNetworking in this container build.
It caused a CycloneDDS assertion during Gate 5B testing.
Restart ros2 daemon in every terminal after changing CYCLONEDDS_URI.
```

Start Pi camera:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml
ros2 daemon stop
ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 fps:=1.0 image_reliability:=best_effort image_queue_depth:=1
```

Start laptop GPU SUT:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate5b_laptop_wifi.xml
ros2 daemon stop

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

Verify detection transport from the Pi:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml
ros2 daemon stop
sleep 3

ros2 topic info -v /sut_aruconet/detections
ros2 topic echo --once /sut_aruconet/detections perception_msgs/msg/ArucoDetections
```

Start Pi navigator and dry-run controller:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  status_topic:=/room_navigation/status \
  dry_run:=true \
  log_every_n_status:=1
```

In a second Pi terminal:

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  cmd_vel_topic:=/cmd_vel \
  motion_enabled:=false \
  controller_dry_run:=true \
  status_timeout_sec:=0.75 \
  publish_period_sec:=0.1 \
  log_every_n_commands:=1
```

Gate 5B observed result:

```text
DDS transport: PASS. Pi discovered and echoed laptop /sut_aruconet/detections.
Navigator: PASS. Pi navigator consumed real detections and selected Room 826.
Controller safety: PASS. /cmd_vel remained zero for live status, no_detection, tag_visible, target_found, and timeout.
Laptop GPU timing over Wi-Fi: mean detect_ms 12.86, p95 detect_ms 19.10.
Wi-Fi age/latency warning: mean end_to_end_ms 472.44, p95 539.59; mean camera_age_at_logger_ms 456.13.
Final power: PASS. Pi final throttled=0x0, temp about 58.2 C.
Autonomous motion: not started.
```

## 19. Navigation Gate 6 SUT-Only Supervised Micro-Motion

Gate 6 uses the Gate 5B topology:

```text
Create 3 <-> Pi over USB-C for /cmd_vel, /odom, /battery_state
Pi camera publishes /camera/color/image_raw
Laptop GPU runs SUT-ArUcoNet v1 only
Laptop publishes /sut_aruconet/detections only
Pi runs room_tag_navigator and room_motion_controller
Laptop must not publish /cmd_vel
```

Safety confirmation before real motion:

```text
READY FOR GATE 6B: clear area, power cutoff accessible, robot supervised.
```

Use conservative speeds:

```text
max_linear_speed <= 0.03 m/s
max_angular_speed <= 0.10 rad/s
status_timeout_sec around 1.0 s
publish_period_sec 0.1 s
```

Before every real-motion subtest, verify no old room nodes and no `/cmd_vel` publisher:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml

ros2 node list --no-daemon | grep -E 'room_tag_navigator|room_motion_controller' || true
ros2 topic info -v /cmd_vel
```

Expected:

```text
No room_tag_navigator or room_motion_controller nodes before the test.
/cmd_vel Publisher count: 0.
/cmd_vel Subscription count: 1 from /motion_control.
```

Explicit zero command:

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

Target-found stop test:

```bash
# Keep target tag 826 visible and nearest/largest.
ros2 run room_navigation room_tag_navigator --ros-args \
  -r __node:=room_tag_navigator \
  -p detections_topic:=/sut_aruconet/detections \
  -p status_topic:=/room_navigation/status \
  -p target_tag_id:=826 \
  -p stable_frames:=3 \
  -p max_detection_age_sec:=1.5 \
  -p max_inter_detection_gap_sec:=2.5 \
  -p publish_period_sec:=0.5 \
  -p dry_run:=false \
  -p log_every_n_status:=1
```

In another Pi terminal:

```bash
ros2 run room_navigation room_motion_controller --ros-args \
  -r __node:=room_motion_controller \
  -p status_topic:=/room_navigation/status \
  -p cmd_vel_topic:=/cmd_vel \
  -p motion_enabled:=true \
  -p dry_run:=false \
  -p max_linear_speed:=0.03 \
  -p max_angular_speed:=0.10 \
  -p status_timeout_sec:=1.0 \
  -p publish_period_sec:=0.1 \
  -p log_every_n_commands:=1
```

Expected target-found result:

```text
room_tag_navigator: state=target_found, proposed_action=stop, dry_run=false.
room_motion_controller: published_linear=0.000, published_angular=0.000.
Robot remains stopped.
```

No-marker search micro-motion:

```text
Move camera/tag view so no marker is visible.
Confirm SUT detections decoded_count=0.
Start exactly one real room_tag_navigator and one real room_motion_controller.
Time-box the run to a few seconds.
```

Expected no-marker result:

```text
room_tag_navigator: state=no_detection or searching, proposed_action=rotate_search, dry_run=false.
room_motion_controller: published_linear=0.000, published_angular=0.100.
Physical motion: short slow left rotation on this robot.
Timeout/stale/explicit zero stops the robot.
```

Gate 6 observed result on 2026-06-09:

```text
Gate 6A dry-run: PASS.
Target-found real controller stop: PASS.
No-marker clean search micro-motion: PASS.
Physical motion: short left rotation.
Stop behavior: immediate, no instability reported.
Final /cmd_vel publisher count: 0.
Final power: throttled=0x0, Pi temperature about 62 C.
Limitation: run was intentionally short and did not attempt full target reacquisition.
Decision: supervised SUT-only closed-loop micro-motion is validated; autonomous search/multi-room navigation is still deferred.
```

## 20. Navigation Gate 7 SUT-Only Target Reacquisition Rotation

Gate 7 validates a supervised rotate-only reacquisition of target tag `826`.

Do not benchmark other detectors in this gate.
Do not run OpenCV, DeepTag, or DeepArUco++ for navigation.
Do not publish forward linear motion.
Do not start autonomous or unsupervised floor driving.

Required physical confirmation:

```text
CLEAN GATE 7 RERUN READY: only tag 826 will be revealed, clear area, power cutoff accessible, robot supervised
```

Use the Gate 5B/Gate 6 topology:

```text
Create 3 <-> Pi over USB-C for /cmd_vel, /odom, /battery_state
Pi camera publishes /camera/color/image_raw
Laptop GPU runs SUT-ArUcoNet v1 only
Laptop publishes /sut_aruconet/detections only
Pi runs room_tag_navigator and room_motion_controller
Laptop must not publish /cmd_vel
```

Before every Gate 7 run, verify:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml

ros2 node list --no-daemon | grep -E 'room_tag_navigator|room_motion_controller' || true
ros2 topic info -v /room_navigation/status || true
ros2 topic info -v /cmd_vel
ros2 topic info -v /sut_aruconet/detections
vcgencmd get_throttled
vcgencmd measure_temp
```

Expected:

```text
No room_tag_navigator or room_motion_controller nodes before the test.
/room_navigation/status has no publisher before starting the navigator.
/cmd_vel Publisher count: 0.
/cmd_vel Subscription count: 1 from /motion_control.
/sut_aruconet/detections Publisher count: 1 from laptop SUT detector.
vcgencmd get_throttled reports throttled=0x0.
```

Confirm target-hidden initial condition:

```bash
ros2 topic echo --once /sut_aruconet/detections perception_msgs/msg/ArucoDetections
```

Expected:

```text
decoded_count=0, or detections list has no decoded tag 826.
```

Navigator for the 1 FPS rotate-only reacquisition micro-run:

```bash
ros2 run room_navigation room_tag_navigator --ros-args \
  -r __node:=room_tag_navigator \
  -p detections_topic:=/sut_aruconet/detections \
  -p status_topic:=/room_navigation/status \
  -p target_tag_id:=826 \
  -p stable_frames:=2 \
  -p max_detection_age_sec:=2.0 \
  -p max_inter_detection_gap_sec:=3.0 \
  -p publish_period_sec:=0.25 \
  -p dry_run:=false \
  -p log_every_n_status:=1
```

Controller for rotate-only motion:

```bash
ros2 run room_navigation room_motion_controller --ros-args \
  -r __node:=room_motion_controller \
  -p status_topic:=/room_navigation/status \
  -p cmd_vel_topic:=/cmd_vel \
  -p motion_enabled:=true \
  -p dry_run:=false \
  -p max_linear_speed:=0.0 \
  -p max_angular_speed:=0.08 \
  -p status_timeout_sec:=1.2 \
  -p publish_period_sec:=0.1 \
  -p log_every_n_commands:=1
```

During the run:

```text
Start with tag 826 hidden.
Robot should rotate slowly with linear.x=0.0 and angular.z=0.08.
Reveal only tag 826.
Navigator should transition to state=target_found and proposed_action=stop.
Controller should publish linear.x=0.0 and angular.z=0.0.
Stop all nodes after the short test.
```

Emergency/final zero:

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

Post-run verification:

```bash
ros2 node list --no-daemon | grep -E 'room_tag_navigator|room_motion_controller' || true
ros2 topic info -v /cmd_vel
vcgencmd get_throttled
vcgencmd measure_temp
```

Expected:

```text
No room navigation/controller nodes remain.
/cmd_vel Publisher count: 0.
/cmd_vel Subscription count: 1 from /motion_control.
throttled=0x0.
```

Gate 7 observed result on 2026-06-09:

```text
First attempt: safe but did not pass because non-target tag 825 became visible/stable before target 826.
First attempt cleanup: /cmd_vel Publisher count returned to 0.

826-only rerun: PASS.
Initial condition: decoded_count=0 with target hidden.
Search command: linear.x=0.0, angular.z=0.08.
Reacquisition: tag 826 decoded and stable for 2 frames.
Navigator: state=target_found, proposed_action=stop.
Controller: published_linear=0.000, published_angular=0.000 on target_found.
/cmd_vel after target_found: zero Twist.
Physical observation: robot rotated in uneven pulses and stopped after tag 826 was visible.
Final cleanup: /cmd_vel Publisher count 0.
Pi power: throttled=0x0 before and after.

Limitation: Gate 7 passes for a single-target 826-only scene. Motion was pulsed because stale/timeout safety stops occurred between low-rate Wi-Fi detections. Multi-marker/non-target route behavior still needs an explicit target/route policy before autonomous multi-room navigation.
```

## 21. Navigation Gate 8A Target-Aware Route Policy Dry Run

Gate 8A is dry-run only. Do not start physical motion.

Purpose:

```text
Prove that a stable non-target marker does not cause target_found or approach unless route policy explicitly allows it.
```

After pulling the Gate 8A commit, rebuild `room_navigation`:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select room_navigation
source install/setup.bash
```

Run the synthetic dry-run policy smoke test:

```bash
python3 scripts/navigation_gate8_policy_smoke.py \
  --output-dir experiments/navigation_gate_8/policy_smoke
```

Expected summary:

```text
status: PASS
real_cmd_vel_used: false
cmd_vel_topic: /gate8/cmd_vel_test
```

Expected scenario results:

```text
no_detection -> 826:
  826 reaches target_found and proposed_action=stop

no_detection -> 825 only, target=826, route disabled:
  825 remains route_role=non_target
  proposed_action=continue_search
  no target_found
  no approach

no_detection -> 825 -> 826, route disabled:
  825 does not approach
  826 reaches target_found and stop

no_detection -> 825 -> 825+826, route disabled:
  target tag 826 is selected before nearest/largest non-target fallback
  825 does not approach
  826 reaches target_found and stop

no_detection -> 825 -> 826, route enabled with explicit waypoint config:
  825 becomes route_role=waypoint
  proposed_action=approach only because the test config explicitly allows it
  825 is not target_found
  826 reaches target_found and stop

controller dry-run:
  /gate8/cmd_vel_test contains only zero Twist
```

Route policy launch parameters:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  status_topic:=/room_navigation/status \
  target_tag_id:=826 \
  dry_run:=true \
  route_policy_enabled:=false \
  non_target_action:=continue_search
```

Route-enabled dry-run example:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  status_topic:=/room_navigation/status \
  target_tag_id:=826 \
  dry_run:=true \
  route_policy_enabled:=true \
  config_file:=/mnt/d/ObjRecinROS/objrecinros_robot/src/room_navigation/config/rooms_gate8_waypoint_approach.json \
  non_target_action:=continue_search
```

Status fields to inspect:

```text
route_policy_enabled
route_role
is_target
is_waypoint
waypoint_action
reason
```

Gate 8A decision:

```text
PASS. Non-target tags cannot cause accidental target arrival.
PASS. Non-target tags cannot cause forward approach unless explicitly allowed by route policy.
PASS. Target tag 826 still produces target_found and stop.
PASS. No physical motion was used.

Next physical gate should be rotate-only again. Do not start waypoint approach yet.
```

The untracked `Run commands.txt` file was reviewed during Gate 8A. It contains older run commands already superseded by this document and the gate docs. It is deliberately left untracked and unchanged.

## 22. Navigation Gate 8B Live SUT Route Policy Dry Run

Gate 8B uses the real laptop SUT-ArUcoNet v1 detector stream and real camera/tag observations, but still forbids physical motion.

Final Gate 8B note: the navigator now prioritizes a visible requested target tag before falling back to nearest/largest non-target marker selection. This prevents a visible non-target marker from masking target 826 when both are in the frame.

Use only:

```text
detections_topic=/sut_aruconet/detections
target_tag_id=826
route_policy_enabled=false
non_target_action=continue_search
controller cmd_vel_topic=/gate8b/cmd_vel_test
real /cmd_vel Publisher count must stay 0
```

Use the Gate 5B Wi-Fi DDS topology. Check current IP addresses first and update both XML files if they changed:

```bash
# WSL
hostname -I
ip route get 10.141.134.5

# Pi host
ip -br -4 addr
ping -c 4 192.168.186.2
vcgencmd get_throttled
vcgencmd measure_temp
```

Preflight inside the Pi container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate5b_pi_usb_wifi.xml
ros2 daemon stop

mkdir -p experiments/navigation_gate_8/live_sut_dry_run/preflight

ros2 node list --no-daemon \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/node_list_before.txt

ros2 topic info -v /room_navigation/status \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/status_info_before.txt || true

ros2 topic info -v /cmd_vel \
  | tee experiments/navigation_gate_8/live_sut_dry_run/preflight/cmd_vel_info_before.txt
```

Expected:

```text
/room_navigation/status Publisher count: 0 before navigator starts
/cmd_vel Publisher count: 0
/cmd_vel Subscription count: 1 from /motion_control
```

Start or verify the Pi camera and laptop SUT detector using the Gate 5B commands above, then start the Pi navigator:

```bash
ros2 launch room_navigation room_tag_navigator.launch.py \
  detections_topic:=/sut_aruconet/detections \
  status_topic:=/room_navigation/status \
  target_tag_id:=826 \
  dry_run:=true \
  route_policy_enabled:=false \
  non_target_action:=continue_search \
  stable_frames:=2 \
  max_detection_age_sec:=2.0 \
  max_inter_detection_gap_sec:=2.5 \
  publish_period_sec:=0.5 \
  log_every_n_status:=1 \
  2>&1 | tee experiments/navigation_gate_8/live_sut_dry_run/room_tag_navigator.log
```

Start the controller on the test topic only:

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  cmd_vel_topic:=/gate8b/cmd_vel_test \
  motion_enabled:=true \
  controller_dry_run:=true \
  max_linear_speed:=0.0 \
  max_angular_speed:=0.08 \
  status_timeout_sec:=1.0 \
  publish_period_sec:=0.1 \
  log_every_n_commands:=1 \
  2>&1 | tee experiments/navigation_gate_8/live_sut_dry_run/room_motion_controller_dry_run.log
```

Run one live monitor command per camera/tag scenario:

```bash
python3 scripts/navigation_gate8b_live_monitor.py \
  --scenario no_marker \
  --duration-sec 20 \
  --output-dir experiments/navigation_gate_8/live_sut_dry_run

python3 scripts/navigation_gate8b_live_monitor.py \
  --scenario non_target_825 \
  --duration-sec 25 \
  --output-dir experiments/navigation_gate_8/live_sut_dry_run

python3 scripts/navigation_gate8b_live_monitor.py \
  --scenario target_826 \
  --duration-sec 25 \
  --output-dir experiments/navigation_gate_8/live_sut_dry_run

python3 scripts/navigation_gate8b_live_monitor.py \
  --scenario sequence_825_then_826 \
  --duration-sec 120 \
  --output-dir experiments/navigation_gate_8/live_sut_dry_run
```

Expected summaries:

```text
no_marker: PASS with no_detection/searching and rotate_search
non_target_825: PASS with route_role=non_target and proposed_action=continue_search
target_826: PASS with route_role=target, state=target_found, proposed_action=stop
sequence_825_then_826: PASS with 825 non_target first, then 826 target_found
sequence_825_then_826 duration_sec=120.0, status_count=175, test_cmd_vel_count=1201, real_cmd_vel_count=0
nonzero_test_cmd_vel_count=0
nonzero_real_cmd_vel_count=0
```

After Gate 8B passes, the next physical gate should be rotate-only again with `max_linear_speed:=0.0`.

## 23. Navigation Gate 9A Create 3 Support Feedback Dry Run

Gate 9A is support feedback only. It does not run detector/model changes, autonomous navigation, dock/undock, or `/cmd_vel` motion.

Current Gate 9A observed network after the router change:

```text
Pi wlan0: 192.168.1.103
WSL/laptop: 192.168.1.196
Pi usb0: 192.168.186.3
Create 3 USB: 192.168.186.2
```

If the router changes again, re-check the Wi-Fi IPs before using any laptop-Pi DDS commands. Windows/router firewall or client isolation can affect Pi-to-WSL DDS. It does not affect the Pi-to-Create 3 USB-C link.

Start or enter the Pi runtime container:

```bash
ssh nagib@192.168.1.103
cd ~/objrecinros
docker compose --profile pi up -d pi-runtime
docker compose --profile pi exec pi-runtime bash
```

Create 3 USB-C ROS setup inside the Pi container:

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

If only `/parameter_events` and `/rosout` appear even though `ping 192.168.186.2` works, restart only the Create 3 ROS application:

```bash
curl -X POST --max-time 10 http://192.168.186.2/api/restart-app || true
sleep 45
ros2 daemon stop
sleep 5
```

Then verify support interfaces:

```bash
ros2 action list -t
ros2 topic list -t | grep -E 'cmd_audio|cmd_lightring|dock|battery|cmd_vel|odom'
ros2 topic info -v /cmd_audio
ros2 topic info -v /cmd_lightring
ros2 action info /led_animation
ros2 action info /undock
ros2 action info /dock
ros2 topic info -v /cmd_vel
```

Expected:

```text
/cmd_audio has /ui_mgr subscription
/cmd_lightring has /ui_mgr subscription
/led_animation has /ui_mgr action server
/undock has /motion_control action server
/dock has /motion_control action server
/cmd_vel Publisher count: 0
/cmd_vel Subscription count: 1 from /motion_control
```

Run the feedback node in dry-run mode:

```bash
ros2 launch create3_support create3_feedback_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  enable_audio:=false \
  enable_lightring:=false \
  dry_run:=true \
  event_cooldown_sec:=2.0 \
  log_every_n_events:=1
```

Synthetic dry-run smoke test from WSL:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source install/setup.bash
python3 scripts/navigation_gate9_feedback_smoke.py \
  --output-dir experiments/navigation_gate_9/feedback_smoke
```

Expected smoke summary:

```text
status: PASS
audio_publish_count: 0
lightring_publish_count: 0
cmd_vel_publishers: 0
```

Do not run real feedback until `ros-jazzy-irobot-create-msgs` is installed in the active Pi container. Do not run `/dock` or `/undock` in Gate 9A.

## 24. Navigation Gate 10A Undecoded Marker Centering Dry Run

Gate 10A is synthetic dry-run/test-topic only. It does not run detector/model changes and does not publish real `/cmd_vel`.

Policy added:

```text
decoded target visible -> existing target policy wins
decoded non-target visible -> existing non-target policy wins
no decoded IDs but marker candidate visible -> undecoded_marker_visible, route_role=undecoded_candidate, proposed_action=center_unknown
no detections at all -> no_detection / rotate_search
```

Terms:

```text
target_candidate = decoded target tag visible but not stable yet
undecoded_candidate = marker candidate detected but decoded=false or id<0
```

Run the smoke test in WSL:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select room_navigation
source install/setup.bash

python3 scripts/navigation_gate10a_undecoded_centering_smoke.py \
  --output-dir experiments/navigation_gate_10/undecoded_centering_smoke
```

Expected:

```text
status: PASS
real_cmd_vel_used: false
cmd_vel_topic: /gate10/cmd_vel_test
undecoded detections produce center_unknown
center_unknown publishes angular-only commands on /gate10/cmd_vel_test
real /cmd_vel publisher count remains zero
```

Controller centering sign:

```text
center_error_px < 0: candidate left of image center -> angular.z positive
center_error_px > 0: candidate right of image center -> angular.z negative
centered or within deadband -> angular.z zero
```

Do not enable physical centering motion until a live SUT dry-run confirms fresh, matching-frame undecoded candidate behavior.

## 25. Navigation Gate 10B Live SUT Camera Dry Run

Gate 10B validates Gate 10A with real camera frames and the live SUT-ArUcoNet v1 detector. It does not publish real `/cmd_vel`.

Required safety:

```text
No real /cmd_vel publisher from this gate.
No dock/undock.
No audio/light.
No autonomous navigation.
Controller cmd_vel_topic must be /gate10b/cmd_vel_test.
```

Observed Gate 10B router/DDS facts:

```text
Pi Wi-Fi IP: 192.168.1.103
WSL IP: 192.168.1.196
Gate 10B DDS config: Wi-Fi-only explicit peers
```

Windows firewall initially blocked Pi-to-WSL traffic. If `ping 192.168.1.196` from the Pi fails, run this in Windows PowerShell as Administrator, replacing the IP if the Pi address changed:

```powershell
New-NetFirewallRule `
  -DisplayName "ObjRec Pi inbound ROS2 DDS" `
  -Direction Inbound `
  -Action Allow `
  -RemoteAddress 192.168.1.103 `
  -Profile Any
```

First confirm the SUT model identity on the laptop/WSL checkout:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
python3 scripts/navigation_gate10b_model_identity.py \
  --output-dir experiments/navigation_gate_10/live_sut_dry_run
```

Expected result:

```text
status: PASS
public detector.pt SHA256: 4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f
stable detector.pt SHA256: 6b0a65546f5d761a46679379f11ed19c34d1895bdd530bc7646df6f5bb7f95df
detector tensor SHA256: 72516d9e108fb1b773174b5db5e27ba0323492294f7bc23912831e4d224f850f
corner_refiner.pt SHA256: 8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933
```

Pi terminal 1, start camera node:

```bash
ssh nagib@<PI_WIFI_OR_ETHERNET_IP>
cd ~/objrecinros
docker compose --profile pi up -d pi-runtime
docker compose --profile pi exec pi-runtime bash

cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///workspaces/ObjRecInROS/cyclonedds_gate10b_pi_wifi.xml
ros2 daemon stop

ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 image_reliability:=best_effort image_queue_depth:=1
```

Pi terminal 2, start navigator and test-topic controller. Use the active Pi DDS config for the selected laptop-Pi link.

```bash
cd ~/objrecinros
docker compose --profile pi exec pi-runtime bash

cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///workspaces/ObjRecInROS/cyclonedds_gate10b_pi_wifi.xml
ros2 daemon stop

ros2 run room_navigation room_tag_navigator --ros-args \
  -p detections_topic:=/sut_aruconet/detections \
  -p status_topic:=/room_navigation/status \
  -p target_tag_id:=826 \
  -p stable_frames:=3 \
  -p max_detection_age_sec:=1.5 \
  -p max_inter_detection_gap_sec:=2.5 \
  -p route_policy_enabled:=false \
  -p non_target_action:=continue_search \
  -p dry_run:=true \
  -p log_every_n_status:=1
```

Pi terminal 3, start the controller on the test topic only:

```bash
cd ~/objrecinros
docker compose --profile pi exec pi-runtime bash

cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///workspaces/ObjRecInROS/cyclonedds_gate10b_pi_wifi.xml
ros2 daemon stop

ros2 run room_navigation room_motion_controller --ros-args \
  -p status_topic:=/room_navigation/status \
  -p cmd_vel_topic:=/gate10b/cmd_vel_test \
  -p motion_enabled:=true \
  -p dry_run:=false \
  -p max_linear_speed:=0.0 \
  -p max_angular_speed:=0.10 \
  -p status_timeout_sec:=1.5 \
  -p publish_period_sec:=0.1 \
  -p log_every_n_commands:=1 \
  -p center_unknown_gain:=0.001 \
  -p center_unknown_deadband_px:=20.0
```

Expected controller startup warning:

```text
Non-dry-run controller output is enabled on test/nonstandard topic /gate10b/cmd_vel_test.
```

Laptop/WSL terminal 1, start SUT detector at thesis settings:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate10b_laptop.xml
ros2 daemon stop

ros2 run --prefix /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  sut_aruconet_detector sut_detector_node --ros-args \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p debug_topic:=/sut_aruconet/debug_image \
  -p dictionary:=4x4_1000 \
  -p device:=0 \
  -p imgsz:=416 \
  -p conf:=0.25 \
  -p iou:=0.5 \
  -p max_hamming:=0 \
  -p publish_decode_failures:=true \
  -p image_reliability:=reliable \
  -p image_queue_depth:=3 \
  -p log_every_n_frames:=1
```

The `--prefix` is required on this laptop because the ROS console script uses `/usr/bin/python3`, while torch/CUDA is installed in `.venv-ros-live`. `image_reliability:=reliable` matches the Pi camera publisher and avoided one-frame stalls on the current router.

Laptop/WSL terminal 2, record each live scenario:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate10b_laptop.xml
ros2 daemon stop

python3 scripts/navigation_gate10b_live_recorder.py \
  --scenario no_marker \
  --duration-sec 20 \
  --output-dir experiments/navigation_gate_10/live_sut_dry_run \
  --save-images \
  --max-saved-images 30 \
  --image-reliability reliable
```

Repeat with:

```text
--scenario non_target_825
--scenario target_826
--scenario sequence_825_then_826
--scenario undecoded_candidate   # only if a real decode failure can be produced safely
```

Expected:

```text
real_cmd_vel_messages: 0
max_abs_test_linear_x: 0.0
test_cmd_vel_topic: /gate10b/cmd_vel_test
```

Observed Gate 10B result:

```text
PASS
no_marker -> no_detection / rotate_search
825 only -> non_target / continue_search
826 only -> target_candidate, then target_found / stop
825 then 826 -> 825 stayed non-target, then 826 reached target_found
real /cmd_vel messages: 0
test cmd_vel topic: /gate10b/cmd_vel_test
max test linear.x: 0.0
```

One live sequence frame included decoded 826 plus decode_failed candidates. The decoded target policy won. A pure live undecoded-only candidate was not observed in Gate 10B and should be tested separately before any physical centering motion.

Check real `/cmd_vel` after every scenario:

```bash
ros2 topic info -v /cmd_vel
```

Expected:

```text
Publisher count: 0
Subscription count: 1
Node name: motion_control
```

## 16. Navigation Gate 11A Create 3 Support Validation

Gate 11A validates Create 3 support features only:

```text
real audio/light feedback
standalone dock/undock near the base
no detector/model changes
no room-navigation /cmd_vel motion
```

Pi/Create 3 USB-C DDS setup inside the Pi container:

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

Preflight:

```bash
mkdir -p experiments/navigation_gate_11/create3_support_live

python3 - <<'PY' | tee experiments/navigation_gate_11/create3_support_live/irobot_create_msgs_import.txt
from irobot_create_msgs.msg import AudioNoteVector, LightringLeds, DockStatus
from irobot_create_msgs.action import Dock, Undock
print("irobot_create_msgs OK")
PY

ros2 topic list -t | tee experiments/navigation_gate_11/create3_support_live/topic_list.txt
ros2 action list -t | tee experiments/navigation_gate_11/create3_support_live/action_list.txt
ros2 topic info -v /cmd_audio | tee experiments/navigation_gate_11/create3_support_live/cmd_audio_info.txt
ros2 topic info -v /cmd_lightring | tee experiments/navigation_gate_11/create3_support_live/cmd_lightring_info.txt
ros2 action info /led_animation | tee experiments/navigation_gate_11/create3_support_live/led_animation_info.txt
ros2 action info /undock | tee experiments/navigation_gate_11/create3_support_live/undock_info.txt
ros2 action info /dock | tee experiments/navigation_gate_11/create3_support_live/dock_info.txt
ros2 topic info -v /cmd_vel | tee experiments/navigation_gate_11/create3_support_live/cmd_vel_info_before.txt
ros2 topic echo --once /dock_status | tee experiments/navigation_gate_11/create3_support_live/dock_status_before.txt
ros2 topic echo --once /battery_state | tee experiments/navigation_gate_11/create3_support_live/battery_state_before.txt
```

Expected `/cmd_vel` preflight:

```text
Publisher count: 0
Subscription count: 1
Node name: motion_control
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

Expected feedback summary:

```text
status: PASS
cmd_vel_publishers: 0
create_msgs_available: true
target_candidate observed as target_candidate, not non_target
lightring_release_count > 0
```

Standalone dock/undock test near the base:

```bash
python3 scripts/navigation_gate11_dock_undock.py \
  --output-dir experiments/navigation_gate_11/create3_support_live \
  --execute \
  --action-timeout-sec 180 \
  --status-timeout-sec 30 \
  --post-dock-settle-sec 10 \
  --post-undock-settle-sec 3
```

Run dock/undock only when:

```text
robot is on the floor near the dock
dock area is clear
power cutoff is immediately accessible
operator is continuously supervising
no room navigation controller is publishing /cmd_vel
```

Gate 11A observed final result:

```text
Pi runtime was rebuilt because the active container lacked irobot_create_msgs.
irobot_create_msgs import: PASS after rebuild.
Create 3 support topics/actions: visible.
/cmd_vel publisher count before support tests: 0.
Stationary feedback script: PASS.
Lightring release/reset messages: published.
Dock/undock: PASS near the base.
Start dock status: is_docked=true.
/undock: STATUS_SUCCEEDED, after undock is_docked=false.
/dock: STATUS_SUCCEEDED, after dock is_docked=true.
/cmd_vel publisher count after dock/undock: 0.
Pi throttling before/after dock/undock: throttled=0x0.
```

## 17. Navigation Gate 12A Create 3 Safety Monitor

Gate 12A is safety scaffolding only. It does not run detector/model changes, autonomous navigation, or real `/cmd_vel` motion.

Use the Create 3 USB-C ROS setup from Gate 11A, then build the safety package if needed:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml
ros2 daemon stop
sleep 5

colcon build --symlink-install --packages-select robot_safety
source install/setup.bash
ros2 pkg executables robot_safety
```

Expected executables:

```text
robot_safety robot_safety_monitor_node
robot_safety cmd_vel_safety_gate_node
```

Run the safety monitor:

```bash
ros2 run robot_safety robot_safety_monitor_node --ros-args \
  -p status_topic:=/robot_safety/status \
  -p stale_timeout_sec:=5.0 \
  -p required_topics:=stop_status,kidnap_status,slip_status,wheel_status,battery_state,odom \
  -p block_on_stop_status:=false \
  -p log_every_n_status:=2
```

Watch status:

```bash
ros2 topic echo /robot_safety/status std_msgs/msg/String --field data
```

Run the command gate on test topics only:

```bash
ros2 run robot_safety cmd_vel_safety_gate_node --ros-args \
  -p safety_status_topic:=/robot_safety/status \
  -p proposed_cmd_vel_topic:=/gate12a/cmd_vel_proposed \
  -p safe_cmd_vel_topic:=/gate12a/cmd_vel_safe_test \
  -p gate_status_topic:=/robot_safety/cmd_gate_status \
  -p safety_timeout_sec:=1.0 \
  -p allow_rotation_in_warning:=true \
  -p log_every_n_commands:=1
```

Do not remap `safe_cmd_vel_topic` to `/cmd_vel` in Gate 12A.

Run the smoke test:

```bash
python3 scripts/navigation_gate12a_safety_smoke.py \
  --output-dir experiments/navigation_gate_12/obstacle_safety_monitor
```

Expected:

```text
status: PASS
real_cmd_vel_used: false
cmd_vel_topic: /gate12a/cmd_vel_safe_test
safety monitor states clear/blocked/stale: PASS
command gate blocks blocked/stale/timeout: PASS
```

Gate 12A observed live state while docked:

```text
/robot_safety/status safety_state=blocked
reason=stop_status:is_stopped
/cmd_vel Publisher count: 0
```

That was a diagnostic interpretation from Gate 12A. For Gate 13 approach motion, keep `block_on_stop_status=false`; Create 3 `/stop_status.is_stopped=true` is normal when the robot is stationary and should not block the first supervised command by itself.

Before Gate 13 tag-approach motion, undock or place the robot in the intended test state and confirm:

```bash
ros2 topic echo --once /robot_safety/status std_msgs/msg/String --field data
ros2 topic info -v /cmd_vel
vcgencmd get_throttled
```

Expected before allowing any approach motion:

```text
safety_state: clear
stop_required: false
/cmd_vel has only the intended publisher
throttled=0x0
```

## 18. Navigation Gate 12B RGB-Only Camera Power/Load Audit

Gate 12B verifies RGB-only camera load before tag approach. It does not run depth processing, OpenNI, autonomous navigation, or real `/cmd_vel`.

Before starting, stop stale safety/navigation nodes in the Pi container:

```bash
pkill -f robot_safety_monitor_node || true
pkill -f cmd_vel_safety_gate_node || true
pkill -f room_motion_controller || true
pkill -f room_tag_navigator || true
```

On the Pi host, record power and USB state:

```bash
mkdir -p ~/objrecinros/experiments/navigation_gate_12/rgb_camera_power_audit/host
vcgencmd get_throttled | tee ~/objrecinros/experiments/navigation_gate_12/rgb_camera_power_audit/host/vcgencmd_before.txt
vcgencmd measure_temp | tee ~/objrecinros/experiments/navigation_gate_12/rgb_camera_power_audit/host/pi_temp_before.txt
lsusb | tee ~/objrecinros/experiments/navigation_gate_12/rgb_camera_power_audit/host/lsusb_before.txt
lsusb -t | tee ~/objrecinros/experiments/navigation_gate_12/rgb_camera_power_audit/host/lsusb_tree_before.txt
ps -eo pid=,comm=,args= | awk 'tolower($2) !~ /awk|bash|grep|pgrep/ && tolower($0) ~ /niviewer|simpleread|openni|test_astra_depth|orbbec_openni/ {print}' \
  | tee ~/objrecinros/experiments/navigation_gate_12/rgb_camera_power_audit/host/depth_processes_before.txt
```

Inside the Pi container, use the laptop-Pi Wi-Fi DDS config and start only the RGB camera:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash

cat > /tmp/cyclonedds_gate12b_pi_wifi.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="192.168.1.103"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="192.168.1.103"/>
        <Peer Address="192.168.1.196"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate12b_pi_wifi.xml
ros2 daemon stop
sleep 5

ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 width:=640 height:=480 fps:=1.0 image_reliability:=best_effort image_queue_depth:=1
```

In another Pi container terminal, verify RGB-only graph:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate12b_pi_wifi.xml
ros2 daemon stop
sleep 5

ros2 node list --no-daemon
ros2 topic list -t --no-daemon
ros2 topic hz /camera/color/image_raw
```

Expected camera graph:

```text
/rgb_camera_node
/camera/color/image_raw
/camera/color/camera_info
```

Absent topics:

```text
/camera/depth/image_raw
/camera/depth/camera_info
/camera/depth/points
/camera/ir/image_raw
/camera/depth_registered/points
```

Check Create 3 `/cmd_vel` on the USB-C DDS graph:

```bash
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

CYCLONEDDS_URI=file:///tmp/cyclonedds_create3_usb.xml ros2 topic info -v /cmd_vel
```

Expected:

```text
Publisher count: 0
Subscription count: 1
Node name: motion_control
```

Optional laptop detector load for 3 minutes:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source install/setup.bash

cat > ~/cyclonedds_gate12b_laptop_wifi.xml <<'EOF'
<CycloneDDS>
  <Domain>
    <General>
      <Interfaces>
        <NetworkInterface address="192.168.1.196"/>
      </Interfaces>
      <AllowMulticast>false</AllowMulticast>
    </General>
    <Discovery>
      <Peers>
        <Peer Address="192.168.1.103"/>
        <Peer Address="192.168.1.196"/>
      </Peers>
    </Discovery>
  </Domain>
</CycloneDDS>
EOF

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate12b_laptop_wifi.xml
ros2 daemon stop
sleep 5

timeout 180s ros2 run --prefix /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  sut_aruconet_detector sut_detector_node --ros-args \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p debug_topic:=/sut_aruconet/debug_image \
  -p dictionary:=4x4_1000 \
  -p device:=0 \
  -p imgsz:=416 \
  -p conf:=0.25 \
  -p iou:=0.5 \
  -p max_hamming:=0 \
  -p publish_decode_failures:=true \
  -p image_reliability:=reliable \
  -p image_queue_depth:=3 \
  -p log_every_n_frames:=30
```

After the load window, record final Pi health:

```bash
vcgencmd get_throttled
vcgencmd measure_temp
lsusb
lsusb -t
```

Gate 12B observed result:

```text
Only /rgb_camera_node was active in the camera graph.
Only /camera/color/image_raw and /camera/color/camera_info were published by the camera graph.
No /camera/depth/*, /camera/ir/*, or pointcloud topics were present.
No OpenNI/NiViewer/depth process was present.
Camera hz ended at about 0.977 Hz with one early 3.0 s interval.
Laptop SUT detector processed frames under load and logged frame 150.
Pi throttling before/during/after: throttled=0x0.
Pi temp before/during/after: 64.2 C / 66.4 C / 63.1 C.
No new filtered dmesg USB reset/disconnect lines appeared during the audit.
/cmd_vel Publisher count: 0.
```

## 19. Navigation Gate 13A Tag Approach Visual-Servo Dry Run

Gate 13A validates tag centering and approach command proposals on test topics only.

Do not publish real `/cmd_vel` in this gate.

Topology:

```text
Create 3 <-> Pi over USB-C for base state
Pi RGB camera -> /camera/color/image_raw
Laptop SUT-ArUcoNet v1 CUDA detector -> /sut_aruconet/detections
Pi room_tag_navigator -> /room_navigation/status
Pi tag_approach_controller -> /gate13a/cmd_vel_proposed_test
Pi cmd_vel_safety_gate_node -> /gate13a/cmd_vel_safe_test
```

Use SUT-ArUcoNet v1 thesis settings:

```text
dictionary=4x4_1000
imgsz=416
conf=0.25
iou=0.5
max_hamming=0
```

Build after pulling changes:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
colcon build --symlink-install --packages-select robot_safety room_navigation
source /workspaces/ObjRecInROS/install/setup.bash
```

Start Gate 13A controller stack on the Pi container:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate13a_pi_usb_wifi.xml
ros2 daemon stop

ros2 launch room_navigation gate13a_tag_approach_dry_run.launch.py \
  max_linear_speed:=0.05 \
  max_angular_speed:=0.15 \
  center_deadband_px:=35.0 \
  stop_area_ratio:=0.0065 \
  stop_distance_m:=0.35 \
  allow_undecoded_approach:=false \
  log_every_n_commands:=1
```

The launch publishes only to:

```text
/gate13a/cmd_vel_proposed_test
/gate13a/cmd_vel_safe_test
/gate13a/tag_approach_status
/gate13a/cmd_gate_status
```

It must not publish real `/cmd_vel`.

Check real `/cmd_vel` before and during the gate:

```bash
ros2 topic info -v /cmd_vel
ros2 topic echo --once /gate13a/tag_approach_status std_msgs/msg/String
ros2 topic echo --once /gate13a/cmd_vel_proposed_test geometry_msgs/msg/Twist
ros2 topic echo --once /gate13a/cmd_vel_safe_test geometry_msgs/msg/Twist
```

Expected visual-servo behavior:

```text
target left:
  center_error_px < 0
  angular.z > 0
  linear.x = 0

target right:
  center_error_px > 0
  angular.z < 0
  linear.x = 0

target centered and far:
  abs(center_error_px) <= 35
  area_ratio < 0.0065
  linear.x <= 0.05
  angular.z = 0

target centered and near:
  area_ratio >= 0.0065
  linear.x = 0
  angular.z = 0

undecoded candidate:
  center-only by default
  no forward motion unless allow_undecoded_approach is explicitly enabled in a later gate
```

Run synthetic validation in WSL:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/navigation_gate13a_visual_servo_smoke.py \
  --output-dir experiments/navigation_gate_13/tag_approach_visual_servo_dry_run

source install/setup.bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/navigation_gate13a_ordered_wall_route_smoke.py \
  --output-dir experiments/navigation_gate_13/tag_approach_visual_servo_dry_run
```

Live evidence recorder:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate13a_laptop_wifi.xml

PYTHONDONTWRITEBYTECODE=1 python3 scripts/navigation_gate13a_live_recorder.py \
  --duration-sec 20 \
  --output-dir experiments/navigation_gate_13/tag_approach_visual_servo_dry_run/live_826_center_far_candidate
```

Gate 13A observed result:

```text
PASS
No real /cmd_vel messages were recorded.
stop_area_ratio was calibrated to 0.0065 from live far/near tag area ratios.
max_linear_speed=0.05
max_angular_speed=0.15
Undecoded marker approach remains disabled.
```

Ordered wall route policy supports arbitrary lists of length >= 4:

```json
{
  "ordered_wall_tags": [823, 824, 825, 826, 827],
  "target_tag_id": 826
}
```

Rules:

```text
current index < target index -> move_right
current index > target index -> move_left
current == target -> stop/success
unknown tag -> do not count as route progress
target not in list -> preflight failure
```

## 20. Navigation Gate 13B Physical Tag Approach Micro-Test

Gate 13B is supervised physical motion. Do not start until the operator confirms:

```text
Robot on floor
Robot undocked
Clear area
Power cutoff immediately accessible
Target tag visible
Operator watching continuously
```

Gate 13B uses:

```text
max_linear_speed=0.05
max_angular_speed=0.15
status_timeout_sec=1.5
safety_stale_timeout_sec=12.0
proposed_cmd_timeout_sec=0.5
safety_profile=demo_supervised
warning_policy=pass
stop_area_ratio=0.0065
allow_undecoded_approach=false
```

Build after pulling:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
colcon build --symlink-install --packages-select robot_safety room_navigation
source /workspaces/ObjRecInROS/install/setup.bash
```

If this run uses laptop GPU inference over Wi-Fi, also build the camera bridge QoS update:

```bash
colcon build --symlink-install --packages-select camera_bridge robot_safety room_navigation
source /workspaces/ObjRecInROS/install/setup.bash
```

Start or restart the Pi RGB camera with the tested Wi-Fi transport settings. `640x480` over Wi-Fi/WSL was observed to drop/stall raw image delivery; Gate 13B uses `320x240` at `1.0 FPS`.

```bash
ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 width:=320 height:=240 fps:=1.0 image_reliability:=best_effort image_queue_depth:=1
```

Preflight in the Pi container:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_gate13a_pi_usb_wifi.xml
ros2 daemon stop

ros2 node list --no-daemon | grep -E 'room_motion_controller|room_tag_navigator|tag_approach_controller|cmd_vel_safety_gate|opencv|deeptag|deeparuco' || true
ros2 topic info -v /cmd_vel
ros2 topic echo --once /robot_safety/status std_msgs/msg/String
ros2 topic hz /camera/color/image_raw
ros2 topic list --no-daemon | grep -E '/camera/(depth|ir)|points' || true
```

Expected:

```text
/cmd_vel Publisher count: 0 before launch
/cmd_vel Subscription count: 1 from /motion_control
/robot_safety/status safety_state=clear
no depth/IR/pointcloud topics
```

Record the exact current blocking reason before changing safety behavior or starting motion:

```bash
mkdir -p experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit

ros2 topic echo --once /robot_safety/status std_msgs/msg/String --field data \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/robot_safety_status_before.txt

timeout 3s ros2 topic echo --once /gate13b/cmd_gate_status std_msgs/msg/String --field data \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/cmd_gate_status_before.txt || true

ros2 topic echo --once /stop_status \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/stop_status_before.txt

ros2 topic echo --once /battery_state \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/battery_state_before.txt

ros2 topic echo --once /dock_status \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/dock_status_before.txt

timeout 3s ros2 topic echo --once /hazard_detection \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/hazard_detection_before.txt || true

ros2 topic echo --once /wheel_status \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/wheel_status_before.txt

ros2 topic echo --once /kidnap_status \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/kidnap_status_before.txt

ros2 topic info -v /cmd_vel \
  | tee experiments/navigation_gate_13/physical_tag_approach_micro/demo_safety_audit/cmd_vel_info_before.txt
```

Start the physical gate:

```bash
ros2 launch room_navigation gate13b_tag_approach_physical.launch.py \
  target_tag_id:=826 \
  max_linear_speed:=0.05 \
  max_angular_speed:=0.15 \
  center_deadband_px:=35.0 \
  stop_area_ratio:=0.0065 \
  stop_distance_m:=0.35 \
  status_timeout_sec:=1.5 \
  safety_timeout_sec:=0.5 \
  safety_stale_timeout_sec:=12.0 \
  proposed_cmd_timeout_sec:=0.5 \
  safety_profile:=demo_supervised \
  block_on_stop_status:=false \
  allow_undecoded_approach:=false \
  warning_policy:=pass \
  log_every_n_commands:=1
```

During the gate:

```bash
ros2 topic info -v /cmd_vel
```

Expected:

```text
/cmd_vel Publisher count: 1
publisher node: cmd_vel_safety_gate_node
subscriber node: motion_control
```

Record each short scenario from WSL:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_gate13a_laptop_wifi.xml

PYTHONDONTWRITEBYTECODE=1 python3 scripts/navigation_gate13b_physical_recorder.py \
  --duration-sec 8 \
  --output-dir experiments/navigation_gate_13/physical_tag_approach_micro/target_center_far
```

Stop between scenarios:

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

Stop the gate immediately if the robot moves unexpectedly, detections go stale, Wi-Fi drops, safety becomes blocked/stale, or `/cmd_vel` has any publisher other than `cmd_vel_safety_gate_node`.

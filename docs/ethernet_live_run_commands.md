# Ethernet Live Detection Run Commands

Use this runbook after restarting the laptop, WSL, Pi, Docker container, or ROS nodes.

Current direct Ethernet addresses:

```text
Laptop / WSL Ethernet: 169.254.214.49
Raspberry Pi Ethernet: 169.254.214.5
ROS_DOMAIN_ID: 23
```

Windows Firewall rules created with `New-NetFirewallRule` are persistent. They do not need to be rerun after every restart unless Windows recreates or renames the Ethernet adapter/profile.

## 1. Windows Checks

In Windows PowerShell:

```powershell
ping 169.254.214.5
ssh nagib@169.254.214.5
```

If ping or SSH fails, fix Ethernet/IP first before starting ROS.

## 2. Start Pi Runtime Container

On the Pi host:

```bash
ssh nagib@169.254.214.5
cd ~/objrecinros
docker compose --profile pi up -d pi-runtime
docker compose --profile pi exec pi-runtime bash
```

## 3. Pi Container Common ROS Setup

Run this inside every Pi container terminal before launching camera or detector:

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

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml

ros2 daemon stop
```

Verify the XML:

```bash
cat /tmp/cyclonedds_ethernet.xml
```

## 4. Start Pi Camera Node

In one Pi container terminal:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml

ros2 launch camera_bridge camera_rgb.launch.py device_index:=1 fps:=1.0
```

If the camera index changes, find the working device:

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

Then use the index where `open=True` and `read=True`.

## 5. WSL Common ROS Setup

In WSL:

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

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml

ros2 daemon stop
```

Verify WSL routes to the Pi over Ethernet:

```bash
ip route get 169.254.214.5
ping -c 4 169.254.214.5
```

Expected route source:

```text
src 169.254.214.49
```

Verify ROS camera data reaches WSL:

```bash
ros2 topic list --no-daemon | grep -E 'camera|sut|detection'
ros2 topic echo --once /camera/color/image_raw --field header
```

## 6. Mode A: Laptop Detector + Laptop Viewer

Use this mode to run SUT inference on the laptop GPU.

Do not run the Pi detector in this mode.

In WSL:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml

cd /mnt/d/ObjRecinROS/objrecinros_robot
ros2 launch sut_aruconet_detector laptop_sut_live.launch.py device:=0 conf:=0.10 imgsz:=640 max_detection_age_sec:=999 log_every_n_frames:=1
```

Expected detector log:

```text
SUT frame N: raw_boxes=..., published=..., decoded=..., avg_det_conf=..., avg_dec_conf=..., total_ms=...
```

## 7. Mode B: Pi Detector + Laptop Viewer

Use this mode to run SUT inference on the Pi CPU and show the result on the laptop.

Do not run the laptop detector in this mode.

In a second Pi container terminal:

```bash
source /opt/ros/jazzy/setup.bash
source /opt/objrec-ml/bin/activate
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml

ros2 run --prefix /opt/objrec-ml/bin/python sut_aruconet_detector sut_detector_node --ros-args \
  -r __node:=sut_aruconet_detector_node \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p debug_topic:=/sut_aruconet/debug_image \
  -p device:=cpu \
  -p conf:=0.10 \
  -p imgsz:=416 \
  -p log_every_n_frames:=1
```

In WSL, run viewer only:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml

ros2 run sut_aruconet_detector sut_live_viewer_node --ros-args \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p overlay_topic:=/detection/live_overlay \
  -p max_detection_age_sec:=999 \
  -p show_window:=true
```

## 8. Useful Debug Commands

Pi container:

```bash
ros2 topic hz /camera/color/image_raw
ros2 topic echo --once /camera/color/image_raw --field header
ros2 topic info -v /camera/color/image_raw
ros2 topic info -v /sut_aruconet/detections
```

WSL:

```bash
ros2 topic list --no-daemon | grep -E 'camera|sut|detection'
ros2 topic echo --once /camera/color/image_raw --field header
ros2 topic echo --once /sut_aruconet/detections perception_msgs/msg/ArucoDetections
ros2 topic info -v /camera/color/image_raw
ros2 topic info -v /sut_aruconet/detections
```

## 9. End-to-End Time Warning

`end_to_end_ms` is computed as:

```text
detector machine current ROS time - camera message header timestamp
```

When the camera runs on the Pi and the detector runs on the laptop, this value is only valid if the Pi and laptop clocks are synchronized. A very large value such as:

```text
end_to_end_ms=39004935.9
```

means the Pi and laptop clocks are offset. It does not mean Ethernet latency is 39,000 seconds.

For unsynchronized cross-machine tests, use these values instead:

```text
total_ms
callback_ms
avg_det_conf
avg_dec_conf
```

For valid cross-machine `end_to_end_ms`, synchronize Pi and laptop clocks with NTP/chrony/PTP before recording thesis measurements.

## 10. Clock Synchronization

The full clock-sync setup is persistent. It does not need to be repeated after every restart unless Windows Firewall rules, Windows time service settings, or Pi chrony configuration are removed.

Run the setup commands once.

### 10.1 Windows One-Time NTP Server Setup

Run PowerShell as Administrator:

```powershell
w32tm /config /manualpeerlist:"pool.ntp.org" /syncfromflags:manual /reliable:yes /update
w32tm /resync

reg add HKLM\SYSTEM\CurrentControlSet\Services\W32Time\TimeProviders\NtpServer /v Enabled /t REG_DWORD /d 1 /f
w32tm /config /update
Restart-Service w32time

New-NetFirewallRule `
  -DisplayName "Allow NTP from Pi Ethernet" `
  -Direction Inbound `
  -Action Allow `
  -Protocol UDP `
  -LocalPort 123 `
  -RemoteAddress 169.254.214.5 `
  -InterfaceAlias "Ethernet"
```

Check Windows time service:

```powershell
w32tm /query /status
```

### 10.2 Pi One-Time Chrony Setup

Run on the Pi host, not inside Docker:

```bash
ssh nagib@169.254.214.5

sudo apt update
sudo apt install -y chrony

sudo cp /etc/chrony/chrony.conf /etc/chrony/chrony.conf.bak.$(date +%Y%m%d-%H%M%S)

sudo tee /etc/chrony/conf.d/objrec-laptop-ntp.conf >/dev/null <<'EOF'
server 169.254.214.49 iburst prefer minpoll 4 maxpoll 4
makestep 0.1 5
EOF

sudo systemctl restart chrony
```

Verify on the Pi host:

```bash
chronyc sources -v
chronyc tracking
timedatectl
```

Expected: `169.254.214.49` should appear with `^*` or `^+` after a short time.

### 10.3 Restart-Time Clock Checks

After restarting the laptop or Pi, run these checks before recording latency measurements.

Windows PowerShell:

```powershell
w32tm /query /status
```

Pi host:

```bash
chronyc sources -v
chronyc tracking
date -Ins
```

WSL:

```bash
date -Ins
```

If WSL time looks stale after laptop sleep/restart, restart WSL from Windows PowerShell:

```powershell
wsl --shutdown
```

Then reopen WSL and run:

```bash
date -Ins
```

Restart ROS camera/detector/viewer nodes after clock sync is healthy.

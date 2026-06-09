# Ethernet / Wi-Fi Live Detection One-Time Setup

Use this file only when setting up the laptop/Pi environment from scratch or repairing a lost setup.

Daily restart commands are in `docs/ethernet_live_run_commands.md`.

Robot repo rule: integration-only. Detector/model algorithms are not implemented or modified in this repo. Copied asset hashes are recorded in `docs/detector_asset_audit.md`.

Example target addresses:

```text
Laptop / WSL Ethernet: 169.254.214.49
Raspberry Pi Ethernet: 169.254.214.5

Laptop / WSL Wi-Fi: 10.141.134.179
Raspberry Pi Wi-Fi: 10.141.134.5

ROS_DOMAIN_ID: 23
GitHub repo: https://github.com/XNagib/objrecinros.git
```

Authoritative SUT-ArUcoNet v1 robot model identity:

```text
Detector project commit: 1730fd31
Public release commit: fb547c5
Canonical robot deployment model: D:/ObjRecinROS/public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1
Public detector file SHA256: 4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f
Equivalent research detector file SHA256: 6b0a65546f5d761a46679379f11ed19c34d1895bdd530bc7646df6f5bb7f95df
Detector tensor SHA256: 72516d9e108fb1b773174b5db5e27ba0323492294f7bc23912831e4d224f850f
Max tensor difference: 0.0
Corner refiner SHA256: 8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933
```

Thesis-stable SUT runtime settings:

```text
imgsz=416
conf=0.25
iou=0.5
max_hamming=0
dictionary=4x4_1000
```

Use the commands below to discover current IPs. Substitute your discovered addresses anywhere the examples appear.

## 0. Discover Current IP Addresses

On Windows PowerShell, list active laptop addresses:

```powershell
Get-NetIPConfiguration | Where-Object {$_.NetAdapter.Status -eq "Up"} |
  Format-List InterfaceAlias,IPv4Address,IPv4DefaultGateway
```

Use:

```text
Ethernet IPv4Address -> laptop Ethernet IP
Wi-Fi IPv4Address    -> laptop Wi-Fi IP
```

In WSL, confirm which source IP WSL uses for each Pi route:

```bash
# Ethernet example
ip route get 169.254.214.5

# Wi-Fi example
ip route get 10.141.134.5
```

Use the `src ...` value as the WSL IP in the matching CycloneDDS XML.

On the Pi host, list current Pi addresses:

```bash
ip -4 addr show eth0
ip -4 addr show wlan0
hostname -I
```

Use:

```text
eth0 address  -> Pi Ethernet IP
wlan0 address -> Pi Wi-Fi IP
```

If Wi-Fi DHCP changes the `10.141.134.*` addresses, update the Wi-Fi XML snippets, firewall rules, and chrony Wi-Fi source.

## Gate 13A Setup Note

Navigation Gate 13A adds ROS Python integration nodes and scripts inside the existing robot workspace only. It does not add new system packages or detector/model dependencies.

After pulling Gate 13A changes on WSL or the Pi container, rebuild:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
colcon build --symlink-install --packages-select robot_safety room_navigation
source /workspaces/ObjRecInROS/install/setup.bash
```

The Gate 13A controller must remain on test topics until a later physical motion gate intentionally remaps it:

```text
/gate13a/cmd_vel_proposed_test
/gate13a/cmd_vel_safe_test
```

Do not remap Gate 13A output to real `/cmd_vel` during setup.

## 1. Windows One-Time Network And Firewall Setup

Run PowerShell as Administrator.

The commands below use the current example Pi IPs. Replace `169.254.214.5` and `10.141.134.5` if your Pi addresses are different.

Set Ethernet and Wi-Fi profiles to private:

```powershell
Set-NetConnectionProfile -InterfaceAlias "Ethernet" -NetworkCategory Private
Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
```

Allow Ethernet ICMP/ROS2/NTP traffic from the Pi:

```powershell

New-NetFirewallRule `
  -DisplayName "Allow ICMPv4 Echo from Pi Ethernet" `
  -Direction Inbound `
  -Action Allow `
  -Protocol ICMPv4 `
  -IcmpType 8 `
  -RemoteAddress 169.254.214.5 `
  -InterfaceAlias "Ethernet"

New-NetFirewallRule `
  -DisplayName "Allow all UDP from Pi direct Ethernet" `
  -Direction Inbound `
  -Action Allow `
  -Protocol UDP `
  -RemoteAddress 169.254.214.5

New-NetFirewallRule `
  -DisplayName "Allow all UDP to Pi direct Ethernet" `
  -Direction Outbound `
  -Action Allow `
  -Protocol UDP `
  -RemoteAddress 169.254.214.5

New-NetFirewallRule `
  -DisplayName "Allow NTP from Pi Ethernet" `
  -Direction Inbound `
  -Action Allow `
  -Protocol UDP `
  -LocalPort 123 `
  -RemoteAddress 169.254.214.5 `
  -InterfaceAlias "Ethernet"
```

Allow Wi-Fi ICMP/ROS2/NTP traffic from the Pi:

```powershell
New-NetFirewallRule `
  -DisplayName "Allow ICMPv4 Echo from Pi Wi-Fi" `
  -Direction Inbound `
  -Action Allow `
  -Protocol ICMPv4 `
  -IcmpType 8 `
  -RemoteAddress 10.141.134.5 `
  -InterfaceAlias "Wi-Fi"

New-NetFirewallRule `
  -DisplayName "Allow all UDP from Pi Wi-Fi" `
  -Direction Inbound `
  -Action Allow `
  -Protocol UDP `
  -RemoteAddress 10.141.134.5

New-NetFirewallRule `
  -DisplayName "Allow all UDP to Pi Wi-Fi" `
  -Direction Outbound `
  -Action Allow `
  -Protocol UDP `
  -RemoteAddress 10.141.134.5

New-NetFirewallRule `
  -DisplayName "Allow NTP from Pi Wi-Fi" `
  -Direction Inbound `
  -Action Allow `
  -Protocol UDP `
  -LocalPort 123 `
  -RemoteAddress 10.141.134.5 `
  -InterfaceAlias "Wi-Fi"
```

For the current router used in Gate 10B, the Pi Wi-Fi IP was `192.168.1.103` and WSL was `192.168.1.196`. Windows initially marked the router network as Public and blocked Pi-to-WSL traffic. If `ping <WSL_IP>` from the Pi fails, add a scoped inbound rule from the current Pi IP:

```powershell
New-NetFirewallRule `
  -DisplayName "ObjRec Pi inbound ROS2 DDS" `
  -Direction Inbound `
  -Action Allow `
  -RemoteAddress 192.168.1.103 `
  -Profile Any
```

If the router assigns a new Pi IP, replace `192.168.1.103` with the current Pi address from `ip -br -4 addr`.

If Windows does not keep `169.254.214.49` automatically, set it manually:

```powershell
New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 169.254.214.49 -PrefixLength 16
```

If the address already exists, that is fine.

## 2. Windows One-Time NTP Server Setup

Run PowerShell as Administrator:

```powershell
Set-Service w32time -StartupType Automatic
Start-Service w32time

w32tm /config /manualpeerlist:"pool.ntp.org" /syncfromflags:manual /reliable:yes /update
w32tm /resync

reg add HKLM\SYSTEM\CurrentControlSet\Services\W32Time\TimeProviders\NtpServer /v Enabled /t REG_DWORD /d 1 /f
w32tm /config /update
Restart-Service w32time

w32tm /query /status
```

If starting `w32time` fails:

```powershell
sc.exe config w32time start= auto
net start w32time
```

## 3. WSL One-Time Repository Setup

In WSL:

```bash
mkdir -p /mnt/d/ObjRecinROS
cd /mnt/d/ObjRecinROS

git clone https://github.com/XNagib/objrecinros.git objrecinros_robot
cd /mnt/d/ObjRecinROS/objrecinros_robot
```

If the repo already exists:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
git pull --ff-only origin main
```

Create the WSL CycloneDDS Ethernet XML:

Replace `169.254.214.49` with the WSL `src` address from `ip route get <PI_ETHERNET_IP>`, and replace `169.254.214.5` with the Pi Ethernet IP if different.

```bash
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
```

Create the WSL CycloneDDS Wi-Fi XML:

Replace `10.141.134.179` with the WSL `src` address from `ip route get <PI_WIFI_IP>`, and replace `10.141.134.5` with the Pi Wi-Fi IP if different.

```bash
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

Verify WSL routes to the Pi over Wi-Fi:

```bash
ip route get 10.141.134.5
ping -c 4 10.141.134.5
```

Expected route source:

```text
src 10.141.134.179
```

## 4. WSL One-Time Python/ROS Workspace Setup

This project assumes ROS 2 Jazzy is already installed in WSL at:

```text
/opt/ros/jazzy
```

Create or refresh the ML venv used by the laptop detector:

```bash
mkdir -p /mnt/d/ObjRecinROS/aruco_detection
python3 -m venv --system-site-packages /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live

source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate

python -m pip install --upgrade pip "setuptools<80" wheel
python -m pip install "numpy==1.26.4" opencv-python ultralytics
```

Install the CUDA-enabled PyTorch wheel appropriate for the laptop GPU/driver, then verify:

```bash
python - <<'PY'
import torch
print("cuda available:", torch.cuda.is_available())
print("gpu:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none")
PY
```

Build the ROS workspace:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate

cd /mnt/d/ObjRecinROS/objrecinros_robot
python -m colcon build --symlink-install
source install/setup.bash
```

Verify the custom message:

```bash
ros2 interface show perception_msgs/msg/ArucoDetection
```

Verify the robot-local copied SUT model identity:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
sha256sum \
  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/detector.pt \
  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/corner_refiner.pt
```

Expected:

```text
4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/detector.pt
8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/corner_refiner.pt
```

Verify the robot-local copied DeepTag final validation adapter and OpenCV `DICT_4X4_1000` codebook:

```bash
sha256sum \
  src/external_model_detectors/adapters/export_deeptag_predictions.py \
  src/external_model_detectors/vendor/deeptag/codebook/opencv_dict_4x4_1000.txt
```

Expected:

```text
fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2  src/external_model_detectors/adapters/export_deeptag_predictions.py
7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb  src/external_model_detectors/vendor/deeptag/codebook/opencv_dict_4x4_1000.txt
```

DeepTag's default `aruco_codebook.txt` is not the OpenCV 4x4_1000 codebook and must not be used for `DICT_4X4_1000`.

The DeepTag final validation codebook is protected by `.gitattributes` with `-text`. If this hash changes on WSL or the Pi, stop and fix the checkout/file transfer before running detector tests.

## 5. Pi One-Time Static Ethernet Setup

Run on the Pi host, not inside Docker.

The example below makes the Pi Ethernet IP persistent as `169.254.214.5/16`. If you choose another direct Ethernet subnet, update the matching laptop Ethernet IP, firewall rules, CycloneDDS XML files, and chrony source.

Create a netplan backup:

```bash
sudo cp -a /etc/netplan /etc/netplan.backup.$(date +%Y%m%d-%H%M%S)
```

Create persistent `eth0` direct Ethernet config:

```bash
sudo tee /etc/netplan/99-eth0-direct.yaml >/dev/null <<'EOF'
network:
  version: 2
  ethernets:
    eth0:
      dhcp4: false
      dhcp6: false
      addresses:
        - 169.254.214.5/16
      optional: true
EOF

sudo netplan generate
sudo netplan apply
```

Verify:

```bash
ip -4 addr show eth0
ping -c 4 169.254.214.49
```

Undo if needed:

```bash
sudo rm /etc/netplan/99-eth0-direct.yaml
sudo netplan apply
```

## 5.1 Pi One-Time Wi-Fi Verification

Wi-Fi is usually configured outside this project through Ubuntu/NetworkManager/netplan. Verify the current Wi-Fi address:

```bash
ip -4 addr show wlan0
ping -c 4 10.141.134.179
```

Expected:

```text
wlan0 has 10.141.134.5/24
```

If Wi-Fi DHCP assigns a different IP, update all Wi-Fi XML snippets and firewall rules that use `10.141.134.5` or `10.141.134.179`.

## 6. Pi One-Time Repository Setup

Run on the Pi host:

```bash
cd ~
git clone https://github.com/XNagib/objrecinros.git objrecinros
cd ~/objrecinros
```

If the repo already exists and generated build files block pulling:

```bash
cd ~/objrecinros
sudo chown -R "$USER:$USER" build install log 2>/dev/null || true
git stash push -u -m "pi generated artifacts before update $(date -Iseconds)"
git pull --ff-only origin main
```

Do not run `git stash pop` for generated `build/`, `install/`, or `log/` artifacts.

For the Pi detector deployment gate, verify the Pi has at least:

```bash
git rev-parse --short HEAD
```

Expected minimum:

```text
52724dd
```

This includes the required `0c5d331` DeepTag final adapter integration and the follow-up codebook byte-preservation fix.

## 7. Pi One-Time Chrony Setup

Run on the Pi host:

```bash
sudo apt update
sudo apt install -y chrony
```

If `apt` is locked by unattended upgrades, wait:

```bash
while pgrep -x unattended-upgrade >/dev/null || sudo fuser /var/lib/dpkg/lock-frontend >/dev/null 2>&1; do
  echo "Waiting for unattended upgrades..."
  sleep 20
done

sudo dpkg --configure -a
sudo apt -f install -y
sudo apt install -y chrony
```

Back up and configure chrony to use the laptop over Ethernet and Wi-Fi:

Replace `169.254.214.49` and `10.141.134.179` if the laptop/WSL source IPs are different.

```bash
sudo cp /etc/chrony/chrony.conf /etc/chrony/chrony.conf.bak.$(date +%Y%m%d-%H%M%S)
sudo sed -i.bak '/^pool /s/^/# /; /^server /s/^/# /' /etc/chrony/chrony.conf

sudo tee /etc/chrony/conf.d/objrec-laptop-ntp.conf >/dev/null <<'EOF'
server 169.254.214.49 iburst prefer minpoll 4 maxpoll 4
server 10.141.134.179 iburst prefer minpoll 4 maxpoll 4
makestep 0.1 5
maxdistance 10
EOF

sudo systemctl restart chrony
sleep 20

chronyc sources -v
chronyc tracking
timedatectl
```

Expected:

```text
chronyc sources shows PSZ-Laptop-2.local, 169.254.214.49, or 10.141.134.179 with ^*
Leap status: Normal
```

If the laptop NTP source remains `^?` after reboot but the Pi has internet over Wi-Fi, add a public NTP fallback:

```bash
sudo tee /etc/chrony/conf.d/objrec-gate5b-public-ntp.conf >/dev/null <<'EOF'
server time.cloudflare.com iburst
pool pool.ntp.org iburst maxsources 4
makestep 0.1 5
EOF

sudo systemctl restart chrony
sleep 25

chronyc sources -v
chronyc tracking
timedatectl
```

Expected:

```text
System clock synchronized: yes
Leap status: Normal
```

If kernel, firmware, Docker, or OpenSSH were upgraded during setup, reboot:

```bash
sudo reboot
```

## 8. Pi One-Time Docker And ROS Build

Run on the Pi host:

```bash
cd ~/objrecinros
docker build -f docker/base.Dockerfile -t objrecinros-base:latest .
docker compose --profile pi build
docker compose --profile pi up -d pi-runtime
docker compose --profile pi exec pi-runtime bash
```

Inside the Pi container:

```bash
source /opt/ros/jazzy/setup.bash
cd /workspaces/ObjRecInROS
colcon build --symlink-install
source install/setup.bash
```

Verify copied Pi-side assets before timing tests:

```bash
sha256sum \
  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/detector.pt \
  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/corner_refiner.pt \
  src/external_model_detectors/adapters/export_deeptag_predictions.py \
  src/external_model_detectors/vendor/deeptag/codebook/opencv_dict_4x4_1000.txt \
  src/external_model_detectors/vendor/deeptag/models/arucotag_roi_detector.pth \
  src/external_model_detectors/vendor/deeptag/models/arucotag_decoder.pth \
  src/external_model_detectors/vendor/deeparuco/models/det_luma_bc_n.pt \
  src/external_model_detectors/vendor/deeparuco/models/reg_hmap_8.h5 \
  src/external_model_detectors/vendor/deeparuco/models/dec_new.h5
```

Expected:

```text
4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/detector.pt
8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933  src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/corner_refiner.pt
fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2  src/external_model_detectors/adapters/export_deeptag_predictions.py
7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb  src/external_model_detectors/vendor/deeptag/codebook/opencv_dict_4x4_1000.txt
38ada58e93b87e193e695d21d1fe20d3cfc9e73e9fd0d03504bfe72462ddeb8e  src/external_model_detectors/vendor/deeptag/models/arucotag_roi_detector.pth
5552e2a1716884c33f8b7467f5413e6a34583592a0d3547673df68fe80e75605  src/external_model_detectors/vendor/deeptag/models/arucotag_decoder.pth
68072b451f3874ec8ca08215d997f0b6bf56a189740ad5103132cdaa8d4b0b98  src/external_model_detectors/vendor/deeparuco/models/det_luma_bc_n.pt
5dc2599009881d3066e331f888e2c881f239ebcc7a27421981d6163be3814d89  src/external_model_detectors/vendor/deeparuco/models/reg_hmap_8.h5
8b1614433c9135fd4a9aad8cabfdf3fbca5a74dea12cf1fff093c049cbd74a6e  src/external_model_detectors/vendor/deeparuco/models/dec_new.h5
```

Create the Pi CycloneDDS Ethernet XML:

Replace `169.254.214.5` with the Pi Ethernet IP and `169.254.214.49` with the laptop/WSL Ethernet source IP if different.

```bash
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
```

Create the Pi CycloneDDS Wi-Fi XML:

Replace `10.141.134.5` with the Pi Wi-Fi IP and `10.141.134.179` with the laptop/WSL Wi-Fi source IP if different.

```bash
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
```

## 9. Pi One-Time ML Venv Setup

Inside the Pi container:

```bash
apt-get update
apt-get install -y python3-venv python3-pip

python3 -m venv --system-site-packages /opt/objrec-ml
source /opt/objrec-ml/bin/activate

python -m pip install --upgrade pip "setuptools<80" wheel
python -m pip install --no-cache-dir --only-binary=:all: torch torchvision ultralytics
python -m pip install --force-reinstall "numpy==1.26.4"
```

Verify:

```bash
python - <<'PY'
for m in ["numpy", "cv2", "torch", "ultralytics"]:
    mod = __import__(m)
    print(m, "OK", getattr(mod, "__version__", ""))
from cv_bridge import CvBridge
print("cv_bridge OK")
PY
```

Offline SUT model load test:

```bash
source /opt/ros/jazzy/setup.bash
source /opt/objrec-ml/bin/activate
source /workspaces/ObjRecInROS/install/setup.bash

python - <<'PY'
from pathlib import Path
import numpy as np
from ament_index_python.packages import get_package_share_directory
from sut_aruconet import SUTArUcoNet

model_dir = Path(get_package_share_directory("sut_aruconet_detector")) / "models" / "SUT-ArUcoNet-v1"
model = SUTArUcoNet(model_dir, device="cpu")
result = model.detect_image(np.zeros((480, 640, 3), dtype=np.uint8), imgsz=416, conf=0.25, iou=0.5, max_hamming=0)
print(result["detections"], result["runtime_ms"])
PY
```

## 10. Final One-Time End-To-End Check

After setup, follow `docs/ethernet_live_run_commands.md`:

```text
1. Windows restart checks
2. Pi host restart checks
3. Start Pi runtime container
4. Start Pi camera node
5. WSL common ROS setup
6. Run Mode A or Mode B
```

## 11. Optional Create 3 USB-C Onboard Pi Setup

Use this one-time setup only for the final onboard topology where the Create 3 powers and communicates with the Raspberry Pi over USB-C.

If the Pi model or OS cannot expose USB gadget networking on the USB-C port, leave this topology blocked and continue using the previously validated Wi-Fi/Ethernet DDS setup until a supported onboard link is available.

Create 3 references:

```text
Create 3 USB-C adapter board provides USB 2.0 host data and about 5.13 V at 3.0 A.
Create 3 USB/BLE switch must be set to USB for USB data.
Create 3 usb0 fixed IP is 192.168.186.2.
The companion Pi USB-side IP should be 192.168.186.3.
```

Pi USB gadget setup:

```bash
sudo cp /boot/firmware/config.txt /boot/firmware/config.txt.bak.$(date +%Y%m%d_%H%M%S)
sudo cp /boot/firmware/cmdline.txt /boot/firmware/cmdline.txt.bak.$(date +%Y%m%d_%H%M%S)

grep -q '^dtoverlay=dwc2,dr_mode=peripheral' /boot/firmware/config.txt || \
  echo 'dtoverlay=dwc2,dr_mode=peripheral' | sudo tee -a /boot/firmware/config.txt

grep -q 'modules-load=dwc2,g_ether' /boot/firmware/cmdline.txt || \
  sudo sed -i 's/rootwait/rootwait modules-load=dwc2,g_ether/' /boot/firmware/cmdline.txt
```

Assign the Pi USB-side address:

```bash
sudo tee /etc/netplan/70-create3-usb0.yaml >/dev/null <<'EOF'
network:
  version: 2
  ethernets:
    usb0:
      dhcp4: false
      dhcp6: false
      addresses:
        - 192.168.186.3/24
      optional: true
EOF

sudo netplan generate
sudo netplan apply
sudo reboot
```

After reboot, validate power before using the camera or motion:

```bash
vcgencmd get_throttled
dmesg | grep -Ei 'under-voltage|undervoltage|voltage|throttled|usb0|dwc2|g_ether' | tail -n 100
```

Expected:

```text
throttled=0x0
```

If undervoltage appears, stop and document it. Do not continue navigation until power is stable.

Full validation is in `docs/navigation_gate_4.md`.

## 12. Navigation Gate 8A Route Policy Setup

Gate 8A adds target-aware navigation policy files and a dry-run smoke script. It does not add detector dependencies, model assets, or system packages.

After pulling the Gate 8A commit on any machine that runs `room_navigation`, rebuild that package:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select room_navigation
source install/setup.bash
```

For WSL/laptop testing:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select room_navigation
source install/setup.bash
python3 scripts/navigation_gate8_policy_smoke.py --output-dir experiments/navigation_gate_8/policy_smoke
```

Installed route-policy configs:

```text
src/room_navigation/config/rooms.json
src/room_navigation/config/rooms_gate8_waypoint_approach.json
```

Default behavior is safe: `route_policy_enabled:=false` and non-target tags use `non_target_action:=continue_search`, so a visible non-target marker cannot produce a forward approach command.

Gate 8B adds `scripts/navigation_gate8b_live_monitor.py` for live status/cmd_vel logging. It uses existing ROS 2 Python dependencies and does not require additional package installation.

## 13. Navigation Gate 9A Create 3 Feedback Setup

Gate 9A adds optional Create 3 feedback helpers. It does not add detector/model dependencies and does not enable motion.

New package:

```text
src/create3_support
```

The feedback node works in `dry_run:=true` without `irobot_create_msgs` installed because it only logs intended cues. Real audio/light publishing requires the Create 3 message package:

```bash
sudo apt update
sudo apt install -y ros-jazzy-irobot-create-msgs
```

The Pi runtime Dockerfile now includes `ros-jazzy-irobot-create-msgs`. After pulling this gate, rebuild the Pi runtime image when you want real audio/light feedback:

```bash
cd ~/objrecinros
docker compose --profile pi build pi-runtime
docker compose --profile pi up -d pi-runtime
```

Rebuild the ROS workspace after pulling:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select create3_support
source install/setup.bash
```

For WSL dry-run testing:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select create3_support
source install/setup.bash
python3 scripts/navigation_gate9_feedback_smoke.py --output-dir experiments/navigation_gate_9/feedback_smoke
```

Default behavior is safe:

```text
dry_run:=true
enable_audio:=false
enable_lightring:=false
No /cmd_vel publisher is created.
No dock/undock action goal is sent.
```

## 14. Navigation Gate 10B Live Evidence Tooling

Gate 10B adds reusable evidence scripts only. It does not add detector/model dependencies and does not enable real robot motion.

New scripts:

```text
scripts/navigation_gate10b_model_identity.py
scripts/navigation_gate10b_live_recorder.py
```

After pulling Gate 10B changes on WSL/laptop:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select perception_msgs sut_aruconet_detector room_navigation
source install/setup.bash
```

After pulling Gate 10B changes on the Pi container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select perception_msgs camera_bridge room_navigation
source install/setup.bash
```

No new apt or pip package is required for the policy logic. The live recorder can optionally save PNG frames if `cv2` and `numpy` are available in the ROS environment. If image saving is not available, it still records image timestamps and topic evidence in JSONL.

On the current router, the laptop SUT node should use reliable image QoS:

```bash
-p image_reliability:=reliable
-p image_queue_depth:=3
```

The Pi camera publisher is reliable. Matching that reliability avoided a one-frame detector stall seen with the default best-effort subscription after the router/firewall change.

Model identity must pass before live Gate 10B testing:

```bash
python3 scripts/navigation_gate10b_model_identity.py \
  --output-dir experiments/navigation_gate_10/live_sut_dry_run
```

Expected SUT identity:

```text
public detector.pt SHA256:
  4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f

detector-project stable detector.pt SHA256:
  6b0a65546f5d761a46679379f11ed19c34d1895bdd530bc7646df6f5bb7f95df

detector tensor SHA256:
  72516d9e108fb1b773174b5db5e27ba0323492294f7bc23912831e4d224f850f

corner_refiner.pt SHA256:
  8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933
```

## 15. Navigation Gate 11A Create 3 Support Setup

Gate 11A real feedback requires `irobot_create_msgs` inside the active Pi runtime container. If Python import fails in the container:

```bash
python3 - <<'PY'
from irobot_create_msgs.msg import AudioNoteVector, LightringLeds, DockStatus
from irobot_create_msgs.action import Dock, Undock
print("irobot_create_msgs OK")
PY
```

rebuild the Pi runtime image:

```bash
cd ~/objrecinros
docker compose --profile pi build pi-runtime
docker compose --profile pi up -d pi-runtime
```

Then rebuild the support package in the new container:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select create3_support
source install/setup.bash
ros2 pkg executables create3_support
```

Expected executable:

```text
create3_support create3_feedback_node
```

Gate 11A adds these reusable support scripts:

```text
scripts/navigation_gate11_feedback_live.py
scripts/navigation_gate11_dock_undock.py
```

The feedback node supports these safety parameters:

```text
dry_run:=true by default
enable_audio:=false by default
enable_lightring:=false by default
release_lightring_on_shutdown:=true
auto_release_lightring_sec:=1.0
```

The `target_candidate` cue is distinct from `non_target`. The lightring release/reset publishes `override_system=False` after a real feedback cue so the Create 3 system can resume normal lightring control.

## 16. Navigation Gate 12A Safety Monitor Setup

Gate 12A adds the `robot_safety` ROS package:

```text
src/robot_safety
```

No detector/model dependency is added. The package uses existing ROS 2 dependencies plus `irobot_create_msgs`, which was already required for Gate 11A Create 3 support.

After pulling Gate 12A changes on WSL/laptop:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select robot_safety
source install/setup.bash
python3 scripts/navigation_gate12a_safety_smoke.py \
  --output-dir experiments/navigation_gate_12/obstacle_safety_monitor
```

After pulling Gate 12A changes on the Pi runtime:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
colcon build --symlink-install --packages-select robot_safety
source install/setup.bash
ros2 pkg executables robot_safety
```

Expected:

```text
robot_safety robot_safety_monitor_node
robot_safety cmd_vel_safety_gate_node
```

Default safety monitor liveness topics:

```text
stop_status,kidnap_status,slip_status,wheel_status,battery_state,odom
```

`/hazard_detection` is subscribed and blocks on bump, cliff, stall, wheel-drop, backup-limit, or object-proximity warning, but it is not a required liveness topic by default because it behaved as sparse/event-like in Gate 12A.

Gate 12A command-gate tests use only:

```text
/gate12a/cmd_vel_proposed
/gate12a/cmd_vel_safe_test
```

Do not wire the Gate 12A safe command output to real `/cmd_vel`. Real `/cmd_vel` gating belongs to the next supervised physical gate.

## 17. Navigation Gate 13B Demo Safety Profile Setup

Gate 13B adds no detector/model dependencies. Rebuild these packages after pulling the demo safety profile changes:

```bash
cd /workspaces/ObjRecInROS
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
colcon build --symlink-install --packages-select robot_safety room_navigation
source install/setup.bash
```

The `demo_supervised` safety profile is runtime configuration for supervised, low-speed, open-space physical tests only. It keeps the safety gate as the only real `/cmd_vel` publisher and enforces:

```text
max_linear_speed=0.05
max_angular_speed=0.15
proposed_cmd_timeout_sec=0.5
```

Hard blocks remain active for bumper/hazard, cliff/wheel drop, kidnap/lifted robot, slipping, disabled wheels, stale core safety topics, stale proposed command, critical battery when a fresh sample exists, and explicit `/robot_safety/abort=true`.

Stale auxiliary topics are logged as warnings instead of motion blockers:

```text
battery_state
dock_status
odom
ir_intensity
ir_opcode
cliff_intensity
hazard_detection when missing/stale
```

The live run commands document contains the exact pre-change audit and Gate 13B launch commands.

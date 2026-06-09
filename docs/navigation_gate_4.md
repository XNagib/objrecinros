# Navigation Gate 4: Create 3 USB-C Onboard Pi Topology

Gate 4 validates the intended final onboard topology:

```text
Create 3 USB-C adapter board -> data-capable USB-C cable -> Raspberry Pi USB-C
Create 3 powers the Pi and provides USB networking.
Pi communicates with Create 3 ROS 2 over the USB link.
```

Status:

```text
Phase 1 power and communication validation passed on 2026-06-09.
Direct /cmd_vel micro-motion was not run in Phase 1.
room_motion_controller micro-motion was not run in Phase 1.
No detector/model logic changes are required.
Do not start floor driving in this gate.
Stop immediately if Pi undervoltage, USB link instability, camera brownout, or Create 3 battery/power issues appear.
```

## References

Create 3 adapter board:

```text
USB-C is USB 2.0 host.
USB-C power output is about 5.13 V at 3.0 A.
USB data works only when the USB/BLE toggle is set to USB.
```

Create 3 USB network:

```text
Create 3 usb0 fixed IP: 192.168.186.2
Companion computer expected USB peer IP: 192.168.186.3
```

Reference pages:

```text
https://iroboteducation.github.io/create3_docs/hw/adapter/
https://iroboteducation.github.io/create3_docs/webserver/overview/
https://iroboteducation.github.io/create3_docs/setup/pi4humble/
https://www.raspberrypi.com/news/usb-gadget-mode-in-raspberry-pi-os-ssh-over-usb/
```

## Phase 1 Observed Result

Observed on 2026-06-09:

```text
Pi model: Raspberry Pi 5 Model B Rev 1.0
Pi OS: Ubuntu 24.04.4 LTS noble
Kernel: Linux objrec-pi 6.8.0-1057-raspi #61-Ubuntu SMP PREEMPT_DYNAMIC Tue May 26 22:12:44 UTC 2026 aarch64
Cable type: Samsung USB-C cable
Cable supports data: yes
Pi powered only from Create 3 USB-C: yes
Orbbec camera connected during power test: yes
Create 3 USB/BLE switch: USB
Create 3 battery percentage: about 0.75
Pi also connected to laptop by Ethernet for SSH during validation: yes
Pi Ethernet address during validation: 169.254.214.5/16
Pi Wi-Fi address during validation: 10.141.134.5/24
Pi USB gadget address during validation: 192.168.186.3/24
Create 3 USB address: 192.168.186.2
Power result: PASS, vcgencmd get_throttled reported throttled=0x0
USB network result: PASS, usb0 appeared and g_ether was ready
Ping Create 3 over USB: PASS
Create 3 webserver over USB: PASS
Pi container host-network usb0 visibility: PASS
Create 3 ROS topic discovery over USB: PASS after restarting the ROS daemon and waiting for endpoint discovery
/cmd_vel subscriber over USB: PASS, /motion_control subscribes to /cmd_vel
/battery_state echo over USB: PASS
/odom echo over USB: PASS
Wheel topics over USB: PASS, /wheel_status, /wheel_ticks, and /wheel_vels were advertised
/wheel_status echo: blocked by local irobot_create_msgs interface availability in the Pi container, not by DDS discovery
Motion commands in Phase 1: not run
```

Key observed `/cmd_vel` endpoint:

```text
Type: geometry_msgs/msg/Twist
Publisher count: 0
Subscription count: 1
Node name: motion_control
Topic type: geometry_msgs/msg/Twist
Reliability: BEST_EFFORT
History (Depth): KEEP_LAST (5)
Durability: VOLATILE
```

Observed Create 3 topics included:

```text
/battery_state
/cmd_vel
/cmd_vel_stamped
/dock_status
/hazard_detection
/imu
/odom
/tf
/tf_static
/wheel_status
/wheel_ticks
/wheel_vels
```

## Hardware Record Procedure

Use:

```bash
cat /proc/device-tree/model 2>/dev/null || true
uname -a
lsb_release -a 2>/dev/null || cat /etc/os-release
```

## One-Time Pi USB Gadget Setup

Use this only if the Pi does not already expose a USB network interface when plugged into Create 3.

If the Pi model or OS cannot expose USB gadget networking on the USB-C port, stop and record the gate as blocked for this topology. Do not force navigation testing over an unstable or unsupported link.

Back up boot files:

```bash
sudo cp /boot/firmware/config.txt /boot/firmware/config.txt.bak.$(date +%Y%m%d_%H%M%S)
sudo cp /boot/firmware/cmdline.txt /boot/firmware/cmdline.txt.bak.$(date +%Y%m%d_%H%M%S)
```

Enable USB gadget peripheral mode:

```bash
grep -q '^dtoverlay=dwc2,dr_mode=peripheral' /boot/firmware/config.txt || \
  echo 'dtoverlay=dwc2,dr_mode=peripheral' | sudo tee -a /boot/firmware/config.txt
```

Load `dwc2` and `g_ether` at boot:

```bash
grep -q 'modules-load=dwc2,g_ether' /boot/firmware/cmdline.txt || \
  sudo sed -i 's/rootwait/rootwait modules-load=dwc2,g_ether/' /boot/firmware/cmdline.txt
```

Assign the Pi USB-side IP:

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
```

Reboot:

```bash
sudo reboot
```

## Connection Procedure

1. Shut down the Pi cleanly.
2. Put the Create 3 adapter board USB/BLE switch in the USB position.
3. Connect a data-capable USB-C cable from Create 3 USB-C to the Pi USB-C port.
4. Boot the Pi from Create 3 USB-C power only if possible.
5. Keep the robot stationary and physically safe. Do not floor-drive.

If the Pi will not boot reliably from Create 3 USB-C only, stop and document it.

## Power And Undervoltage Gate

Run on the Pi host, not inside Docker:

```bash
mkdir -p ~/objrecinros/experiments/navigation_gate_4

date -Ins | tee ~/objrecinros/experiments/navigation_gate_4/usb_gate_start_time.txt
cat /proc/device-tree/model 2>/dev/null | tee ~/objrecinros/experiments/navigation_gate_4/pi_model.txt
uname -a | tee ~/objrecinros/experiments/navigation_gate_4/kernel.txt

vcgencmd get_throttled | tee ~/objrecinros/experiments/navigation_gate_4/vcgencmd_get_throttled.txt
dmesg | grep -Ei 'under-voltage|undervoltage|voltage|throttled|usb0|dwc2|g_ether' \
  | tail -n 100 \
  | tee ~/objrecinros/experiments/navigation_gate_4/power_usb_dmesg_tail.txt
```

Expected:

```text
vcgencmd get_throttled: throttled=0x0
No new undervoltage or throttling messages in dmesg
```

If `vcgencmd get_throttled` is not `0x0`, stop and document the result. Do not continue navigation until power is stable.

If the Orbbec camera is part of the final onboard load, check again with the camera connected:

```bash
vcgencmd get_throttled
lsusb
```

Stop if the Pi, camera, or USB network becomes unstable.

## USB Network Gate

Run on the Pi host:

```bash
ip -br link | tee ~/objrecinros/experiments/navigation_gate_4/ip_link.txt
ip -br -4 addr | tee ~/objrecinros/experiments/navigation_gate_4/ip_addr.txt
ip route | tee ~/objrecinros/experiments/navigation_gate_4/ip_route.txt

ping -c 4 192.168.186.2 | tee ~/objrecinros/experiments/navigation_gate_4/ping_create3_usb.txt
curl -fsS --max-time 5 http://192.168.186.2/about \
  > ~/objrecinros/experiments/navigation_gate_4/create3_about_usb.html
```

Expected:

```text
usb0 exists on the Pi
Pi usb0 address is 192.168.186.3/24
Create 3 responds at 192.168.186.2
Create 3 webserver is reachable through USB
```

If the interface name is not `usb0`, record it and update the netplan/CycloneDDS commands accordingly.

## Pi Container DDS Setup For USB

The Pi container must be using host networking. Cyclone DDS needs to see the host `usb0` interface directly.

Inside the Pi container:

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
```

## Create 3 Topic Gate

Inside the Pi container:

```bash
mkdir -p experiments/navigation_gate_4

ros2 topic list --no-daemon \
  | tee experiments/navigation_gate_4/create3_topic_list_usb.txt

ros2 topic info -v /cmd_vel \
  | tee experiments/navigation_gate_4/cmd_vel_info_usb.txt

ros2 node list --no-daemon \
  | tee experiments/navigation_gate_4/node_list_usb.txt

ros2 topic echo --once /battery_state sensor_msgs/msg/BatteryState \
  | tee experiments/navigation_gate_4/battery_state_usb.txt
```

Expected:

```text
/battery_state is visible
/cmd_vel has the Create 3 motion_control subscriber
/odom, /tf, /wheel_status, /wheel_ticks, and related Create 3 topics are visible
```

Do not continue if `/cmd_vel` has no subscriber.

Phase 1 stopped here on 2026-06-09. Do not proceed to direct `/cmd_vel` or controller motion until power, USB network, ROS discovery, and supervision are confirmed for the next motion phase.

## Direct /cmd_vel Micro-Motion

Run only with the robot physically blocked or in a controlled wheels-safe state. Do not floor-drive.

Forward micro-motion:

```bash
ros2 topic pub --rate 10 --times 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.04, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}" \
  | tee experiments/navigation_gate_4/direct_forward_usb.txt

ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}" \
  | tee experiments/navigation_gate_4/direct_stop_after_forward_usb.txt
```

Rotate micro-motion:

```bash
ros2 topic pub --rate 10 --times 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.15}}" \
  | tee experiments/navigation_gate_4/direct_rotate_usb.txt

ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}" \
  | tee experiments/navigation_gate_4/direct_stop_after_rotate_usb.txt
```

Expected:

```text
Forward and rotate work at slow safe speed.
Stop command stops immediately.
```

If direction is wrong, stop and document it. Do not continue.

## room_motion_controller Micro-Motion

Run only after direct `/cmd_vel` micro-motion passed.

```bash
ros2 launch room_navigation room_motion_controller_dry_run.launch.py \
  status_topic:=/room_navigation/status \
  cmd_vel_topic:=/cmd_vel \
  motion_enabled:=true \
  controller_dry_run:=false \
  max_linear_speed:=0.04 \
  max_angular_speed:=0.15 \
  status_timeout_sec:=0.75 \
  publish_period_sec:=0.1 \
  log_every_n_commands:=1 \
  > experiments/navigation_gate_4/room_motion_controller_usb.log 2>&1 &

CONTROLLER_PID=$!
sleep 2
```

Approach:

```bash
ros2 topic pub --rate 10 --times 10 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"tag_visible\",\"proposed_action\":\"approach\",\"dry_run\":false}'}" \
  | tee experiments/navigation_gate_4/controller_approach_status_usb.txt

ros2 topic pub --rate 10 --times 5 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"target_found\",\"proposed_action\":\"stop\",\"dry_run\":false}'}" \
  | tee experiments/navigation_gate_4/controller_stop_after_approach_usb.txt
```

Rotate:

```bash
ros2 topic pub --rate 10 --times 10 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"searching\",\"proposed_action\":\"rotate_search\",\"dry_run\":false}'}" \
  | tee experiments/navigation_gate_4/controller_rotate_status_usb.txt

ros2 topic pub --rate 10 --times 5 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"target_found\",\"proposed_action\":\"stop\",\"dry_run\":false}'}" \
  | tee experiments/navigation_gate_4/controller_stop_after_rotate_usb.txt
```

Timeout stop:

```bash
sleep 2
ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist \
  | tee experiments/navigation_gate_4/controller_cmd_vel_timeout_usb.txt
```

Cleanup:

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}" \
  | tee experiments/navigation_gate_4/controller_final_zero_usb.txt

kill -INT "$CONTROLLER_PID"
sleep 1
kill -TERM "$CONTROLLER_PID" 2>/dev/null || true

grep -E "Room motion controller started|REAL MOTION|Motion safety" \
  experiments/navigation_gate_4/room_motion_controller_usb.log \
  | tee experiments/navigation_gate_4/room_motion_controller_usb_motion_safety_lines.txt
```

Expected:

```text
Controller approach publishes linear.x=0.04 and wheels respond as expected.
Controller rotate publishes angular.z=0.15 and wheels respond as expected.
target_found and timeout stop.
No floor driving.
```

## Final Topology Decision

Record the result:

```text
USB-C onboard topology result: Phase 1 power and communication passed; motion phase pending
Replaces Wi-Fi/Ethernet DDS setup for final robot deployment: pending until USB motion phase and camera live test pass
Reason: USB-C power, usb0 networking, Create 3 webserver, ROS topics, and /cmd_vel subscriber were validated over the USB link
Power stability: PASS, throttled=0x0 with Pi powered by Create 3 USB-C and Orbbec connected
ROS discovery stability: PASS for Create 3 public topics after ROS daemon restart and discovery wait
Camera stability: power-side camera enumeration observed; live camera ROS test over final topology still pending
Motion micro-test: not run in Phase 1
Remaining blockers: run supervised USB direct /cmd_vel micro-motion, room_motion_controller micro-motion, and final camera+robot combined stability test
```

Recommended interpretation:

```text
If Pi power is stable, usb0 is stable, Create 3 topics are visible, camera remains stable, and direct/controller micro-motion pass, use USB-C Create 3 <-> Pi as the final onboard robot-control topology.
Keep Wi-Fi/Ethernet DDS as development and laptop visualization/inference links.
```

## Gate Pass Criteria

Gate 4 passes only when:

```text
Pi model and cable type are recorded.
Pi boots from Create 3 USB-C power only, or power limitation is explicitly documented.
vcgencmd get_throttled is 0x0 after boot and after camera load.
usb0 or equivalent USB network interface exists.
Pi reaches Create 3 at 192.168.186.2.
Create 3 ROS topics are visible from the Pi container.
/cmd_vel has the Create 3 motion_control subscriber.
Direct slow /cmd_vel forward and rotate pass.
room_motion_controller slow forward, rotate, target_found stop, and timeout stop pass.
Final topology decision is recorded.
No floor driving is started.
```

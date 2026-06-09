# Navigation Gate 3: First Motion Validation, Staged Safely

Gate 3 validates that the motion controller can publish positive commands only after all dry-run interlocks are intentionally released.

Status:

```text
Gate 3 Part A isolated /cmd_vel_test validation passed.
Gate 3 Part B lifted/blocked test did not produce visible wheel motion.
Gate 3 Part B supervised floor micro-motion direct Create 3 /cmd_vel base check passed at slow speed.
Gate 3 Part B controller-generated /cmd_vel was logged but physical wheel response was inconclusive.
Autonomous navigation and unsupervised floor driving are not started.
```

## Safety Rule

Do not run this gate on the floor except for an explicitly supervised micro-motion check at very low speed with power cutoff immediately accessible.

Part A uses:

```text
ROS_DOMAIN_ID=88
cmd_vel_topic=/cmd_vel_test
CYCLONEDDS_URI unset
```

That keeps the test off the live robot graph and prevents publishing to real `/cmd_vel`.

Part B first uses real `/cmd_vel` with the robot lifted or physically blocked. If the robot does not move while lifted but the base accepts direct commands, a supervised floor micro-motion check may be used only at very low speed and only for 1-second manual validation. This is not autonomous navigation.

## Common WSL Setup

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
```

## Part A: Isolated Positive Command Test

Use an isolated ROS domain and remap the controller output to `/cmd_vel_test`.

Terminal 1:

```bash
export ROS_DOMAIN_ID=88
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
unset CYCLONEDDS_URI

mkdir -p experiments/navigation_gate_3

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

Expected startup warning:

```text
REAL MOTION ENABLED. Verify the robot is safe before continuing.
```

This is acceptable in Part A because the topic is `/cmd_vel_test` on isolated `ROS_DOMAIN_ID=88`, not real `/cmd_vel`.

Terminal 2, approach command:

```bash
export ROS_DOMAIN_ID=88
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
unset CYCLONEDDS_URI

ros2 topic pub --rate 10 --times 15 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"tag_visible\",\"proposed_action\":\"approach\",\"dry_run\":false}'}"

ros2 topic echo --once /cmd_vel_test geometry_msgs/msg/Twist
```

Expected:

```text
linear:
  x: 0.04
angular:
  z: 0.0
```

Rotate search command:

```bash
ros2 topic pub --rate 10 --times 15 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"searching\",\"proposed_action\":\"rotate_search\",\"dry_run\":false}'}"

ros2 topic echo --once /cmd_vel_test geometry_msgs/msg/Twist
```

Expected:

```text
linear:
  x: 0.0
angular:
  z: 0.15
```

Target found stop:

```bash
ros2 topic pub --rate 10 --times 15 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"target_found\",\"proposed_action\":\"stop\",\"dry_run\":false}'}"

ros2 topic echo --once /cmd_vel_test geometry_msgs/msg/Twist
```

Expected:

```text
linear:
  x: 0.0
angular:
  z: 0.0
```

Timeout stop:

```bash
sleep 2
ros2 topic echo --once /cmd_vel_test geometry_msgs/msg/Twist
```

Expected:

```text
linear:
  x: 0.0
angular:
  z: 0.0
```

Save logs:

```bash
grep -E "Room motion controller started|REAL MOTION|Motion safety" \
  experiments/navigation_gate_3/part_a_controller.log \
  > experiments/navigation_gate_3/part_a_controller_motion_safety_lines.txt
```

Generated experiment logs are ignored by Git.

## Observed Part A Result

Observed on 2026-06-08 using isolated `ROS_DOMAIN_ID=88` and `/cmd_vel_test`:

```text
approach:      expected linear.x=0.04 angular.z=0.0, observed max linear.x=0.04 angular.z=0.0
rotate_search: expected linear.x=0.0 angular.z=0.15, observed max linear.x=0.0 angular.z=0.15
target_found:  expected zero, observed zero
timeout:       expected zero, observed zero
```

Saved local logs:

```text
experiments/navigation_gate_3/part_a_controller.log
experiments/navigation_gate_3/part_a_controller_motion_safety_lines.txt
experiments/navigation_gate_3/part_a_cmd_vel_test_summary.json
```

## Part B: Wheels-Lifted Real /cmd_vel Test

This part is intentionally not automated. Run it only after Part A passes and the robot is physically safe.

Physical preconditions:

```text
Robot wheels lifted or robot physically blocked for the first attempt.
For supervised floor micro-motion only: clear floor area, power cutoff accessible, operator watching the robot continuously.
Clear access to power cut-off.
No autonomous navigation or unsupervised floor driving.
Only one motion controller is running.
Only one robot base driver is subscribed to /cmd_vel.
```

Use the active live ROS domain, usually:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash

export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml
```

Before publishing real `/cmd_vel`, inspect subscribers:

```bash
ros2 topic info -v /cmd_vel
ros2 node list --no-daemon
```

Expected:

```text
Exactly the intended robot base driver subscribes to /cmd_vel.
No old motion controller from another terminal is still running.
```

Start the controller on real `/cmd_vel` only after the robot is lifted, blocked, or explicitly prepared for supervised low-speed floor micro-motion:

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
  log_every_n_commands:=1
```

In another terminal, test short approach:

```bash
ros2 topic pub --rate 10 --times 10 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"tag_visible\",\"proposed_action\":\"approach\",\"dry_run\":false}'}"
```

Expected:

```text
Wheels turn forward slowly for about 1 second.
Controller log shows published_linear=0.040 and published_angular=0.000.
```

Test short rotate:

```bash
ros2 topic pub --rate 10 --times 10 /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"searching\",\"proposed_action\":\"rotate_search\",\"dry_run\":false}'}"
```

Expected:

```text
Wheels rotate the base slowly for about 1 second.
Controller log shows published_linear=0.000 and published_angular=0.150.
```

Test explicit stop:

```bash
ros2 topic pub --once /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"target_found\",\"proposed_action\":\"stop\",\"dry_run\":false}'}"
```

Expected:

```text
Wheels stop immediately.
Controller log shows published_linear=0.000 and published_angular=0.000.
```

Test timeout stop:

```bash
sleep 2
ros2 topic echo --once /cmd_vel geometry_msgs/msg/Twist
```

Expected:

```text
Wheels remain stopped.
/cmd_vel is zero.
Controller log shows zero_reason=watchdog_timeout.
```

Emergency stop commands:

```bash
ros2 topic pub --once /room_navigation/status std_msgs/msg/String \
  "{data: '{\"state\":\"target_found\",\"proposed_action\":\"stop\",\"dry_run\":false}'}"
```

Then stop the controller with `Ctrl+C`.

## Part B Direct Create 3 Base Check

If the motion-controller path is unclear, first verify that the Create 3 base itself accepts slow `/cmd_vel`.

Run first while the robot is lifted or physically blocked. If the lifted/blocked state prevents visible wheel motion, repeat only as a supervised floor micro-motion check at the same low speed:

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

Observed on 2026-06-09:

```text
Create 3 topics were discoverable from the Pi container.
/battery_state percentage was about 0.91.
/cmd_vel had the Create 3 motion_control subscriber.
The robot did not visibly move during the lifted/blocked attempt.
A supervised floor micro-motion check was then performed at very low speed.
Direct forward command linear.x=0.04 worked at slow safe speed.
Direct rotate command angular.z=0.15 worked at slow safe speed.
Autonomous navigation was not started.
```

## Part B Controller Attempt Result

Observed on 2026-06-09:

```text
The Pi initially did not have room_navigation installed; git pull and colcon build fixed that.
The controller then published linear.x=0.04 and angular.z=0.0 on real /cmd_vel.
The controller then published zero after target_found/stop and watchdog timeout.
The user did not observe wheel rotation during the controller attempt.
Direct /cmd_vel commands worked afterwards during supervised floor micro-motion, so base actuation and DDS were valid.
Controller physical actuation remains inconclusive and should be retested before autonomous navigation.
```

Saved Pi logs:

```text
experiments/navigation_gate_3/part_b/battery_state_before_motion.txt
experiments/navigation_gate_3/part_b/cmd_vel_info_before_controller.txt
experiments/navigation_gate_3/part_b/part_b_approach_controller.log
experiments/navigation_gate_3/part_b/part_b_approach_controller_motion_safety_lines.txt
experiments/navigation_gate_3/part_b/approach_cmd_vel_echo.txt
experiments/navigation_gate_3/part_b/cmd_vel_after_approach_stop.txt
```

## Gate Pass Criteria

Gate 3 passes only when:

```text
Part A /cmd_vel_test approach publishes linear.x=0.04 and angular.z=0.0.
Part A /cmd_vel_test rotate_search publishes linear.x=0.0 and angular.z=0.15.
Part A target_found publishes zero.
Part A timeout publishes zero.
Part B lifted/blocked or supervised floor micro-motion real /cmd_vel confirms actual direction and stop behavior.
Direct Create 3 /cmd_vel forward and rotate commands work at slow speed.
Controller-generated /cmd_vel physical wheel response is confirmed, or explicitly marked inconclusive.
Autonomous navigation and unsupervised floor driving are not started.
```

Current status:

```text
Part A: passed.
Part B lifted/blocked direct Create 3 /cmd_vel base check: no visible wheel motion.
Part B supervised floor micro-motion direct Create 3 /cmd_vel base check: passed.
Part B controller physical response: inconclusive; retest before autonomous navigation.
Autonomous navigation: not started.
```

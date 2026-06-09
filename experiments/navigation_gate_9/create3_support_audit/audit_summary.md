# Gate 9A Create 3 Support Audit Summary

Timestamp: 2026-06-09T11:43:50+02:00

Network:

```text
Pi wlan0: 192.168.1.103/24
Pi usb0: 192.168.186.3/24
Create 3 USB: 192.168.186.2
ROS_DOMAIN_ID: 23
RMW_IMPLEMENTATION: rmw_cyclonedds_cpp
CYCLONEDDS_URI: file:///tmp/cyclonedds_create3_usb.xml
```

Create 3 application recovery:

```text
Initial discovery after Pi power loss showed only /parameter_events and /rosout.
Create 3 web config was still ROS_DOMAIN_ID=23 and rmw_cyclonedds_cpp.
RMW profile override was blank.
POST /api/restart-app restored Create 3 ROS discovery.
```

Support interfaces discovered:

```text
/cmd_audio [irobot_create_msgs/msg/AudioNoteVector]
/cmd_lightring [irobot_create_msgs/msg/LightringLeds]
/led_animation [irobot_create_msgs/action/LedAnimation]
/undock [irobot_create_msgs/action/Undock]
/dock [irobot_create_msgs/action/Dock]
/dock_status [irobot_create_msgs/msg/DockStatus]
```

Endpoint summary:

```text
/cmd_audio subscription: /ui_mgr, RELIABLE, KEEP_LAST(1)
/cmd_lightring subscription: /ui_mgr, BEST_EFFORT, KEEP_LAST(5)
/cmd_lightring publisher: /mobility_monitor
/led_animation action server: /ui_mgr
/undock action server: /motion_control
/dock action server: /motion_control
/cmd_vel subscription: /motion_control
```

Battery:

```text
percentage: 0.92
voltage: 16.046 V
temperature: 40.65 C
```

Limitations:

```text
The active Pi container did not have the local irobot_create_msgs package installed.
ros2 interface show irobot_create_msgs/... returned Unknown package 'irobot_create_msgs'.
/dock_status echo could not deserialize locally for the same reason.
Real /cmd_audio or /cmd_lightring publishing is deferred until ros-jazzy-irobot-create-msgs is installed in the Pi runtime image/container.
```

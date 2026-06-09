# Gate 13B Demo Safety Audit Before Profile Change

Date: 2026-06-09

This audit was collected from the Pi before deploying the `demo_supervised` safety profile changes.

Observed live graph:

```text
robot_safety_monitor_node: not running
cmd_vel_safety_gate_node: not running
/cmd_vel Publisher count: 0
/cmd_vel Subscription count: 1, node=/motion_control
Pi throttling: throttled=0x0
Pi temperature: 58.7 C
Pi container repo commit: b4f165c
```

Interpretation:

```text
There was no active safety-gate block at audit time because the safety monitor and command gate were not running.
The previously observed blocking was therefore associated with the Gate 13B launch-time safety configuration, not the idle ROS graph.
```

Available topic samples in this audit:

```text
/stop_status: is_stopped=true
/dock_status: is_docked=false, dock_visible=false
/wheel_status: wheels_enabled=true
/kidnap_status: is_kidnapped=false
/battery_state: no sample within the 5 second audit timeout
/hazard_detection: no sample within the 5 second audit timeout
```

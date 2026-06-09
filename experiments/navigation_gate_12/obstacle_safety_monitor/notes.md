# Navigation Gate 12A Notes

Gate 12A validated a Create 3 safety-monitor layer and a dry-run/test-topic command gate. No detector/model files were changed. No autonomous navigation was run. No node published real `/cmd_vel`.

## Live Create 3 Audit

The Create 3 USB-C graph exposed all required safety topics and the `/wall_follow`, `/dock`, and `/undock` actions. Real samples were captured for `/stop_status`, `/cliff_intensity`, `/ir_intensity`, `/dock_status`, `/kidnap_status`, `/slip_status`, `/wheel_status`, `/battery_state`, and `/odom`.

`/hazard_detection` and `/ir_opcode` had publishers, but `ros2 topic echo --once` did not receive a sample during the stationary 8 s audit window. The safety monitor still subscribes to both. `/hazard_detection` is handled if a bump, cliff, stall, wheel-drop, backup-limit, or object-proximity message arrives, but it is not a required liveness topic by default because it behaved as sparse/event-like in this test.

The live monitor status was `blocked` because the robot was docked/stationary and `/stop_status.is_stopped` was `true`. This is conservative and correct for Gate 12A. Before Gate 13, the robot should be undocked and the monitor should be rechecked for `clear` before allowing any tag-approach motion.

## Command Gate

The command gate test used only:

```text
input:  /gate12a/cmd_vel_proposed
output: /gate12a/cmd_vel_safe_test
```

It did not publish real `/cmd_vel`. The smoke test passed:

- clear + forward command -> passed to test topic
- blocked + forward command -> zero
- stale safety status -> zero
- warning + rotation command -> angular-only pass
- warning + forward command -> linear zeroed, angular preserved
- safety status timeout -> zero

## Sensor Interpretation

`/dock_status` showed `is_docked=true`, `dock_visible=false`. This is useful for base/dock state and mission lifecycle, not for general obstacle detection.

`/ir_opcode` is relevant for dock/base and virtual-wall style signals, but no opcode was observed in this stationary sample.

`/ir_intensity` returned seven sensor readings with a high front-center-left value in this pose. It may be useful later for wall-parallel or near-obstacle heuristics, but Gate 12A did not calibrate or validate it for control.

`/wall_follow` is available from `/motion_control` and can be tested later as a separate behavior gate.

## Power

Pi power stayed healthy:

```text
before: throttled=0x0, temp=67.5'C
after:  throttled=0x0, temp=67.0'C
```

Create 3 battery sample was about 99%.

## Decision

Gate 12A passes for safety-monitor scaffolding and dry-run command gating. The next physical gate must not start tag approach until a preflight confirms undocked `safety_state=clear` and the command gate is inserted before any real `/cmd_vel` publisher.

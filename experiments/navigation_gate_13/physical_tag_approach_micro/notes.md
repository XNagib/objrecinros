# Navigation Gate 13B Physical Micro-Approach Notes

Date: 2026-06-09

## Topology

- Create 3 control over Pi USB-C.
- Pi RGB camera published `/camera/color/image_raw`.
- Laptop ran SUT-ArUcoNet v1 CUDA detector and published `/sut_aruconet/detections`.
- Pi ran `room_tag_navigator`, `tag_approach_controller`, and `cmd_vel_safety_gate_node`.
- Only `cmd_vel_safety_gate_node` published real `/cmd_vel`.

## Transport Fix

Raw `640x480` RGB over Wi-Fi/WSL delivered intermittently. Gate 13B used:

```text
320x240, 1 FPS, image_reliability=best_effort, image_queue_depth=1
```

This produced approximately 1 Hz camera delivery and 1 Hz SUT detections.

## Physical Runs

`current_visible_1`:

- Detected tag `825`, not target `826`.
- Navigator classified it as `non_target_candidate`.
- Controller and safety gate kept real `/cmd_vel` at zero.
- Result: safe refusal to approach non-target.

`target_826_decoded_1`:

- Detected decoded target `826`.
- Controller proposed forward motion at `0.05 m/s`.
- Safety gate blocked real motion because `/battery_state` was stale.
- Result: safe block; no real motion.

`target_826_stale12_1`:

- Detected decoded target `826`.
- Safety stale timeout increased to `12.0 s` to match slow Create 3 `/battery_state` cadence.
- Real `/cmd_vel` reached `linear.x=0.05`.
- Physical observation: robot moved forward in two pulses, stopped immediately, stable.

`target_826_status15_1`:

- Detected decoded target `826`.
- `status_timeout_sec` increased to `1.5 s` for the 1 Hz detector stream.
- Real `/cmd_vel` reached `linear.x=0.05`.
- Physical observation: robot moved forward smoothly and stopped immediately; stable, no pulsing.

## Decision

Gate 13B centered decoded-target forward micro-approach passed.

Remaining physical checks before ordered-wall travel:

- off-center target left/right steering,
- near-target stop using `stop_area_ratio` or `stop_distance_m`,
- hidden/stale target stop during an active run,
- induced safety blocked/stale zero command.

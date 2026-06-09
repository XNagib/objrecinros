# Navigation Gate 11A Notes

Status: PASS.

Gate 11A validated Create 3 support features only. No detector/model files were changed, no room-navigation physical motion was run, and no autonomous `/cmd_vel` publisher was created.

## Feedback

Real feedback passed:

- `searching` produced the searching cue.
- `non_target` produced the non-target cue.
- `target_candidate` produced the target-candidate cue and was not classified as `non_target`.
- `target_found` produced the success cue.
- `stale` produced the stale/stop cue.

The feedback node published 5 lightring cues, 4 audio cues, and 6 lightring release/reset messages. The lightring release path used `override_system=false`.

## Dock/Undock

Standalone dock/undock passed near the dock:

- Start dock status: `is_docked=true`.
- `/undock` action: `STATUS_SUCCEEDED`, result `is_docked=false`.
- Dock status after undock: `is_docked=false`.
- `/dock` action: `STATUS_SUCCEEDED`, result `is_docked=true`.
- Dock status after dock: `is_docked=true`.

The first attempt before the final run docked successfully but rejected undock. The runner was tightened before rerun to use compatible `/dock_status` QoS, require `GoalStatus.STATUS_SUCCEEDED`, verify dock-state transitions, and wait after dock before undock.

## Health

Pi throttling stayed healthy:

```text
before feedback: throttled=0x0
after feedback: throttled=0x0
before dock/undock: throttled=0x0
after dock/undock: throttled=0x0
```

Create 3 battery during dock/undock:

```text
before: 73%, 15.728 V
after:  73%, 15.660 V
```

`/cmd_vel` publisher count before and after dock/undock remained zero.

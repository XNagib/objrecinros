# Navigation Gate 8A: Target-Aware Route Policy Dry Run

Gate 8A fixes the navigation policy exposed by Gate 7. The navigator must not treat a stable non-target marker as a reason to approach when the requested target is another tag.

This gate is dry-run only.
No detector/model code was changed.
SUT-ArUcoNet v1 remains the only navigation detector for navigation gates.
No physical motion was run.
No real `/cmd_vel` publisher was used.

## Status

```text
Gate 8A passed on 2026-06-09.

Policy change:
  target marker visible and stable -> target_found, action stop
  target marker visible among non-target markers -> select target before nearest/largest fallback
  non-target marker visible and no route policy -> tag_visible, action continue_search
  non-target marker visible and explicitly configured route waypoint -> waypoint_visible, configured waypoint action

Default safety:
  route_policy_enabled=false
  non_target_action=continue_search
  non-target tags do not produce approach by default
```

## Reason

Gate 7 showed this sequence:

```text
target_tag_id=826
tag 825 became visible and stable first
old navigator policy selected action=approach for stable tag 825
```

That was too permissive. A stable marker means "a known tag is visible"; it does not mean "drive toward it" unless it is the target or an explicitly configured waypoint.

## Route Policy

The navigator now publishes these route fields in `/room_navigation/status`:

```text
route_policy_enabled: bool
route_role: none | target_candidate | non_target_candidate | undecoded_candidate | non_target | waypoint | target
is_target: bool
is_waypoint: bool
waypoint_action: string or null
waypoint_notes: string
reason: human-readable policy reason
```

Decision rules:

```text
No decoded detections:
  If there are no marker candidates:
    state=no_detection
    proposed_action=rotate_search

  If there is at least one undecoded marker candidate:
    state=undecoded_marker_visible
    route_role=undecoded_candidate
    proposed_action=center_unknown

Visible target but not stable yet:
  state=tag_visible
  route_role=target_candidate
  proposed_action=continue_search

Stable target:
  state=target_found
  route_role=target
  proposed_action=stop

Visible non-target but not stable yet:
  state=tag_visible
  route_role=non_target_candidate
  proposed_action=continue_search

Stable non-target with route_policy_enabled=false:
  state=tag_visible
  route_role=non_target
  proposed_action=continue_search by default

Stable non-target with route_policy_enabled=true and explicit route waypoint:
  state=waypoint_visible
  route_role=waypoint
  proposed_action=the waypoint action from config

Target and non-target visible together:
  select the requested target tag first
  use nearest/largest only as a fallback when the target is not visible
```

Forward approach is therefore impossible for a non-target unless route policy is enabled and the route config explicitly sets that waypoint action to `approach`.

Gate 10A adds one extra safety distinction:

```text
target_candidate means a decoded target tag is visible but not stable yet.
undecoded_candidate means a marker candidate exists but decoding failed.
undecoded_candidate is centered angular-only and is not approached by default.
```

## Config Representation

Room/tag metadata remains in `src/room_navigation/config/rooms.json`.

Route metadata is optional:

```json
{
  "routes": [
    {
      "target_tag_id": 826,
      "target_room_name": "Room 826",
      "waypoints": [
        {
          "id": 825,
          "action": "continue_search",
          "notes": "Intermediate marker example; default action does not allow forward approach."
        }
      ]
    }
  ]
}
```

The Gate 8A dry-run test also includes `src/room_navigation/config/rooms_gate8_waypoint_approach.json`, where tag `825` is explicitly configured as a waypoint with `action=approach`. That file is test evidence for policy behavior, not approval for physical waypoint driving.

## Dry-Run Evidence

Command run in WSL:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select room_navigation
source install/setup.bash
python3 scripts/navigation_gate8_policy_smoke.py \
  --output-dir experiments/navigation_gate_8/policy_smoke
```

The synthetic smoke test uses only test topics:

```text
/gate8/.../detections
/gate8/.../status
/gate8/cmd_vel_test
```

It does not publish real `/cmd_vel`.

Result:

```text
PASS: no_detection -> 826 -> target_found
PASS: no_detection -> 825 only while target=826 did not target_found and did not approach
PASS: no_detection -> 825 -> 826 with route policy disabled did not approach 825 and reached target_found on 826
PASS: no_detection -> 825 -> 825+826 with route policy disabled selected 826 as target_found
PASS: no_detection -> 825 -> 826 with route policy enabled marked 825 as waypoint and still reached target_found on 826
PASS: room_motion_controller dry-run published only zero Twist on /gate8/cmd_vel_test
```

Evidence files:

```text
experiments/navigation_gate_8/policy_smoke/summary.json
experiments/navigation_gate_8/policy_smoke/no_detection_then_826_target_found_statuses.jsonl
experiments/navigation_gate_8/policy_smoke/no_detection_then_825_only_route_disabled_statuses.jsonl
experiments/navigation_gate_8/policy_smoke/no_detection_825_then_826_route_disabled_statuses.jsonl
experiments/navigation_gate_8/policy_smoke/no_detection_825_then_825_and_826_route_disabled_statuses.jsonl
experiments/navigation_gate_8/policy_smoke/no_detection_825_then_826_route_enabled_statuses.jsonl
experiments/navigation_gate_8/policy_smoke/controller_dry_run_cmd_vel_test.jsonl
```

## Run Commands Note

The untracked `Run commands.txt` file was reviewed during Gate 8A. It contains older SSH, CycloneDDS, camera, laptop detector, viewer, and Pi detector commands. Those commands are already superseded by `docs/ethernet_live_run_commands.md` and the navigation gate documents. The file was deliberately left untracked and unchanged.

## Pass Criteria

```text
PASS: Non-target tags cannot cause accidental target arrival.
PASS: Non-target tags cannot cause forward approach unless explicitly allowed by route policy.
PASS: Target tag 826 still produces target_found and stop.
PASS: Dry-run controller output remains zero on the test cmd_vel topic.
PASS: No physical motion was used in Gate 8A.
```

## Decision

Gate 8A passes as navigation-policy validation suitable for thesis citation.

The next physical gate should be rotate-only again, not waypoint approach. Reason: Gate 7 still showed pulsed motion due to low-rate Wi-Fi detection/stale safety stops. Before testing waypoint behavior or forward motion, improve the live detection transport/rate or explicitly accept the pulsed stop-start behavior in a supervised short test.

Gate 8B extends this policy validation to the real laptop SUT detection stream and real camera/tag observations while still forbidding physical motion. See `docs/navigation_gate_8B.md`.

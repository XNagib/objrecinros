# Gate 10B Live SUT Dry-Run Notes

Status: PASS.

Topology used for this dry-run:

- Pi camera published `/camera/color/image_raw` at about 1 FPS.
- Laptop/WSL ran SUT-ArUcoNet v1 on CUDA GPU and published `/sut_aruconet/detections`.
- Pi ran `room_tag_navigator` and `room_motion_controller`.
- Controller output was remapped to `/gate10b/cmd_vel_test`.
- Real Create 3 `/cmd_vel` was not present in the Wi-Fi-only dry-run DDS graph and received no messages from this gate.

Network notes:

- Pi Wi-Fi IP: `192.168.1.103`.
- WSL IP: `192.168.1.196`.
- Windows firewall initially blocked Pi-to-WSL traffic.
- Adding the scoped inbound rule for `192.168.1.103` restored DDS discovery.
- The SUT image subscription used `image_reliability:=reliable`; this matched the Pi camera publisher and avoided one-frame stalls on the new router.

Scenario result summary:

- `no_marker`: PASS, produced `no_detection / rotate_search`.
- `non_target_825`: PASS, decoded 825 and stayed `non_target / continue_search`.
- `target_826`: PASS, captured `target_candidate` then `target_found / stop`.
- `sequence_825_then_826`: PASS, 825 stayed non-target before 826 reached target_found.

Undecoded candidates:

One sequence frame contained decoded 826 plus two `decode_failed` candidates. The decoded target policy correctly won. No live case was observed where all candidates were undecoded and no decoded IDs existed, so live `undecoded_marker_visible / center_unknown` remains pending for a dedicated occlusion/off-center dry-run.

Reusable evidence:

- `summary.json`
- `model_identity.json`
- per-scenario `status.jsonl`
- per-scenario `detections.jsonl`
- per-scenario `cmd_vel_test.jsonl`
- per-scenario `real_cmd_vel.jsonl`
- per-scenario `image_manifest.jsonl`
- saved PNG frame snapshots under per-scenario `frames/`

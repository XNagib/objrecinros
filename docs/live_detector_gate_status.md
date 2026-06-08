# Live Detector Gate Status

Date: 2026-06-08

Camera source:

```text
Pi camera node: /camera/color/image_raw
Observed live rate: 1.0 FPS
WSL Ethernet source IP: 169.254.214.49
Pi Ethernet IP: 169.254.214.5
```

## Implemented Detector Nodes

| Detector | Topic | Overlay | Runtime status |
| --- | --- | --- | --- |
| SUT-ArUcoNet v1 | `/sut_aruconet/detections` | green | implemented, live tested, final navigation detector |
| OpenCV ArUco | `/opencv_aruco/detections` | blue | implemented, live tested |
| OpenCV ArUco3 | `/opencv_aruco3/detections` | yellow | implemented, live tested |
| DeepTag | `/deeptag/detections` | orange | implemented, diagnostic for DICT_4X4_1000 decoding |
| DeepArUco++ | `/deeparuco/detections` | magenta | implemented, diagnostic detection-only for DICT_4X4_1000 |

## Live Probe Summary

Generated from `experiments/live_metrics/*_laptop_probe.csv`.

| Detector | Frames | Detections | Decoded | Matched ratio | Mean detect ms | P95 detect ms | Mean logger delta ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SUT-ArUcoNet v1 | 13 | 35 | 13 | 1.000 | 127.658 | 1470.798 | 167.187 |
| OpenCV ArUco | 13 | 13 | 13 | 1.000 | 6.413 | 52.926 | 11.453 |
| OpenCV ArUco3 | 12 | 12 | 12 | 1.000 | 5.889 | 45.679 | 6.242 |
| DeepTag | 45 | 45 | 0 | 1.000 | 106.434 | 115.456 | 106.520 |
| DeepArUco++ | 13 | 28 | 0 | 1.000 | 99.378 | 1151.895 | 112.779 |

Notes:

```text
P95 includes first-frame warmup for short probe runs.
SUT, DeepTag, and DeepArUco++ have large first-frame warmup from model loading/CUDA initialization.
DeepTag detected one candidate per live frame but decoded none with hamming_dist=0 on the current DICT_4X4_1000 tag.
DeepArUco++ intentionally publishes decoded=false and id=-1 for DICT_4X4_1000 in this gate.
```

## Rosbag Replay Probe

Recorded bag:

```text
experiments/rosbags/camera_gate_probe_codex
Duration: 7.999780391 s
Messages: 9
Topic: /camera/color/image_raw
```

Replay was run on a remapped topic:

```text
/camera/color/image_raw := /camera/color/image_raw_bag
```

Generated from `experiments/live_metrics/*_bag_probe.csv`.

| Detector | Frames | Detections | Decoded | Matched ratio | Mean detect ms | P95 detect ms | Mean logger delta ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SUT-ArUcoNet v1 | 9 | 32 | 9 | 0.889 | 147.453 | 1189.473 | 43.764 |
| OpenCV ArUco | 9 | 12 | 12 | 1.000 | 6.558 | 36.236 | 10.353 |
| OpenCV ArUco3 | 9 | 9 | 9 | 1.000 | 9.216 | 67.597 | 35.885 |
| DeepTag | 5 | 1 | 0 | 1.000 | 64.442 | 64.442 | 187.670 |
| DeepArUco++ | 7 | 14 | 0 | 1.000 | 115.615 | 752.216 | 116.096 |

Bag replay timing note:

```text
end_to_end_ms is not meaningful for delayed rosbag replay because message stamps are old.
Use logger_arrival_delta_ms and callback_ms for bag-based detector comparison.
```

## Saved Artifacts

Still-image smoke overlays:

```text
experiments/detector_gate_smoke/sut_aruconet_overlay.png
experiments/detector_gate_smoke/opencv_aruco_overlay.png
experiments/detector_gate_smoke/opencv_aruco3_overlay.png
experiments/detector_gate_smoke/deeptag_overlay.png
experiments/detector_gate_smoke/deeparuco_overlay.png
experiments/detector_gate_smoke/detector_still_smoke_summary.json
```

Live debug overlays:

```text
experiments/live_overlays/sut_aruconet_laptop_probe.png
experiments/live_overlays/opencv_aruco_laptop_probe.png
experiments/live_overlays/opencv_aruco3_laptop_probe.png
experiments/live_overlays/deeptag_laptop_probe.png
experiments/live_overlays/deeparuco_laptop_probe.png
```

CSV summaries:

```text
experiments/live_metrics/detector_summary_live_probe.csv
experiments/live_metrics/detector_summary_bag_probe.csv
```

These generated experiment artifacts are intentionally ignored by Git.

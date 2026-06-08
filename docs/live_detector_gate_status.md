# Live Detector Gate Status

Date: 2026-06-08

Navigation status: detector navigation dry run passed. Autonomous motion is not started.

Robot repo rule: integration-only. Detector/model algorithms are not implemented or modified here. See `docs/detector_asset_audit.md` for copied asset hashes, source paths, source commits, and DeepTag final adapter smoke status.

## Camera And Network

```text
Pi camera topic: /camera/color/image_raw
Observed live rate: 1.0 FPS
Active test route: direct Ethernet
WSL source IP: 169.254.214.49
Pi Ethernet IP: 169.254.214.5
ROS_DOMAIN_ID: 23
RMW_IMPLEMENTATION: rmw_cyclonedds_cpp
```

Time sync was checked before corrected live timing. Good live timing should show `chronyc tracking` with `Leap status: Normal`, stable positive camera age, and no growing multi-second delay.

## SUT-ArUcoNet v1 Identity

```text
Detector project commit: 1730fd31
Public release commit: fb547c5
Canonical deployment model: D:/ObjRecinROS/public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1
Robot-local copied model: src/sut_aruconet_detector/models/SUT-ArUcoNet-v1
Public detector file SHA256: 4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f
Equivalent research detector file SHA256: 6b0a65546f5d761a46679379f11ed19c34d1895bdd530bc7646df6f5bb7f95df
Detector tensor SHA256: 72516d9e108fb1b773174b5db5e27ba0323492294f7bc23912831e4d224f850f
Max tensor difference: 0.0
Corner refiner SHA256: 8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933
```

Thesis-stable SUT settings:

```text
dictionary=4x4_1000
imgsz=416
conf=0.25
iou=0.5
max_hamming=0
```

Any `imgsz=640/conf=0.10` result is live tuning only and is not thesis-stable evidence.

## Implemented Detector Nodes

| Detector | Topic | Overlay | Runtime status |
| --- | --- | --- | --- |
| SUT-ArUcoNet v1 | `/sut_aruconet/detections` | green | implemented, live tested, final navigation detector |
| OpenCV ArUco | `/opencv_aruco/detections` | blue | implemented, live tested |
| OpenCV ArUco3 | `/opencv_aruco3/detections` | yellow | implemented, live tested; current OpenCV build falls back to `detectMarkers` because `ArucoDetector` API is unavailable |
| DeepTag | `/deeptag/detections` | orange | integration smoke tested with copied final validation adapter/codebook; current live smoke published 0 detections, so no live decode claim |
| DeepArUco++ | `/deeparuco/detections` | magenta | implemented, diagnostic detection-only for DICT_4X4_1000 |

All detectors preserve the input image `header.stamp` in `perception_msgs/msg/ArucoDetections`. The viewer requires matching camera/detection stamps for robot-safe overlays.

## GPU And Device Logs

Corrected live runs reported:

| Detector | CUDA available | GPU name | Actual device |
| --- | --- | --- | --- |
| SUT-ArUcoNet v1 | `True` | NVIDIA GeForce RTX 5060 Laptop GPU | `actual_torch_device=cuda:0`, `actual_yolo_device=0` |
| DeepTag | `True` | NVIDIA GeForce RTX 5060 Laptop GPU | `device=0->cuda:0` |
| DeepArUco++ | `True` | NVIDIA GeForce RTX 5060 Laptop GPU | `device=0->0` |

OpenCV ArUco and OpenCV ArUco3 use OpenCV CPU detection.

## Still-Image Smoke

Generated from `experiments/detector_gate_smoke_corrected/detector_still_smoke_summary.json`.

The DeepTag row below is historical from the earlier wrapper path. Final DeepTag ROS integration evidence is the adapter-copy smoke in `docs/detector_asset_audit.md`.

| Detector | Status | Detections | Decoded | Notes |
| --- | --- | ---: | ---: | --- |
| SUT-ArUcoNet v1 | ok | 10 | 5 | corrected public-release model, `imgsz=416/conf=0.25` |
| OpenCV ArUco | ok | 4 | 4 | decoded IDs 42, 999, 1, 0 |
| OpenCV ArUco3 | ok | 4 | 4 | decoded IDs 42, 999, 1, 0 |
| DeepTag | historical | 4 | 0 | older wrapper-path smoke; not final adapter evidence |
| DeepArUco++ | ok | 4 | 0 | detection-only, no validated 4x4 decoder |

## Corrected Live Probe Summary

Generated from `experiments/live_metrics/*corrected.csv`.

DeepTag values in this warmed table are historical from the earlier wrapper path. Rerun DeepTag metrics only after accepting the final-adapter ROS smoke behavior.

The warmed table skips the first two detection rows per detector. Row 1 includes model/CUDA cold start for neural detectors, and row 2 can still include queued-frame delay after startup.

| Detector | Warmup rows skipped | Frames | Detections | Decoded | Matched ratio | Mean detect ms | P95 detect ms | Mean callback ms | P95 callback ms | Mean logger delta ms | P95 logger delta ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SUT-ArUcoNet v1 | 2 | 45 | 90 | 90 | 1.000 | 16.594 | 22.820 | 17.439 | 23.607 | 18.548 | 24.711 |
| OpenCV ArUco | 2 | 43 | 49 | 49 | 1.000 | 2.198 | 3.173 | 2.385 | 3.355 | 2.920 | 4.032 |
| OpenCV ArUco3 | 2 | 46 | 55 | 55 | 1.000 | 2.189 | 2.804 | 2.376 | 2.971 | 3.147 | 5.259 |
| DeepTag | 2 | 70 | 70 | 0 | 1.000 | 65.078 | 134.952 | 65.381 | 135.234 | 65.758 | 137.138 |
| DeepArUco++ | 2 | 56 | 154 | 0 | 1.000 | 12.897 | 16.601 | 13.571 | 17.458 | 14.618 | 18.902 |

Startup rows from the same CSVs:

| Detector | Row 1 detect/e2e/logger ms | Row 2 detect/e2e/logger ms | Interpretation |
| --- | --- | --- | --- |
| SUT-ArUcoNet v1 | 1782.486 / 1811.852 / 1787.969 | 19.368 / 847.297 / 820.183 | cold CUDA/model startup, then queued frame |
| OpenCV ArUco | 17.670 / 46.942 / 18.800 | 2.697 / 31.438 / 3.586 | small first-frame setup |
| OpenCV ArUco3 | 6.776 / 35.526 / 7.392 | 2.343 / 31.491 / 1.715 | small first-frame setup |
| DeepTag | 945.243 / 974.276 / 948.226 | 31.310 / 59.481 / 32.007 | cold model startup, then warm |
| DeepArUco++ | 1169.201 / 1199.172 / 1175.143 | 12.410 / 233.525 / 205.892 | cold model startup, then queued frame |

## Pi Detector Deployment Gate

Generated from `experiments/pi_live_metrics/pi_detector_gate_warmed_summary.csv`.

The Pi was updated to robot repo commit `52724dd`, which includes the required `0c5d331` DeepTag adapter commit plus the codebook byte-preservation fix. The Pi workspace was rebuilt and the copied SUT, DeepTag, and DeepArUco++ asset hashes were verified before timing.

Preflight:

```text
Camera topic: /camera/color/image_raw
Camera rate: 1.001 FPS
Route: direct Ethernet
Pi Ethernet IP: 169.254.214.5
WSL source IP: 169.254.214.49
ROS_DOMAIN_ID: 23
RMW_IMPLEMENTATION: rmw_cyclonedds_cpp
Pi chrony: Leap status Normal, RMS offset 0.000095610 s
WSL camera age check: 12.7/13.9/14.6 ms min/avg/max
Pi temperature after tests: 59.8 C
Pi memory after tests: 586 MB used, 7350 MB available
```

The warmed table skips the first two detection messages per detector. The laptop/WSL ran only the viewer, image capture, and performance logger; detector inference ran on the Pi.

| Detector | Runnable | Frames | Detections | Decoded IDs | Matched ratio | Mean detect ms | P95 detect ms | Mean callback ms | P95 callback ms | Mean logger ms | P95 logger ms | Notes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| SUT-ArUcoNet v1 | yes | 59 | 118 | 118 | 1.000 | 132.078 | 134.249 | 134.313 | 136.471 | 137.909 | 141.667 | Pi CPU, thesis-stable settings, decoded IDs valid |
| OpenCV ArUco | yes | 71 | 142 | 142 | 1.000 | 5.170 | 5.648 | 5.707 | 6.184 | 5.956 | 6.617 | fastest Pi CPU decoded baseline |
| OpenCV ArUco3 | fallback | 70 | 140 | 140 | 0.971 | 5.000 | 5.471 | 5.533 | 6.020 | 5.906 | 6.582 | Pi OpenCV lacks real `ArucoDetector`; this run used fallback `detectMarkers` |
| DeepTag | diagnostic | 49 | 0 | 0 | 1.000 | n/a | n/a | n/a | n/a | 2149.345 | 2930.488 | exact final adapter/codebook loaded, but current live stream published 0 detections; detector logs were about 1.6 s/frame |
| DeepArUco++ | diagnostic | 68 | 136 | 0 | 1.000 | 359.550 | 371.026 | 360.075 | 371.560 | 363.011 | 374.164 | detection-only for `DICT_4X4_1000`, decoded=false and id=-1 |

Pi gate decision:

```text
SUT-ArUcoNet v1: usable on Pi CPU at the current 1 FPS camera rate, but laptop GPU remains much faster.
OpenCV ArUco: passed as the strongest Pi-side real-time CPU baseline.
OpenCV ArUco3: not a true ArUco3 result on this Pi OpenCV build; treat as fallback baseline.
DeepTag: runnable integration smoke only; no live detection/decode claim from this Pi gate.
DeepArUco++: runnable diagnostic detection-only; no decoded-ID claim for 4x4_1000.
Detector navigation dry run passed after this detector gate. Autonomous motion is not started.
```

## Diagnostic Decisions

DeepTag:

```text
ROS wrapper now imports the exact detector-project final validation adapter:
D:/ObjRecinROS/aruco_detection/scripts/export_deeptag_predictions.py
SHA256: fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2

ROS wrapper uses the final validation OpenCV DICT_4X4_1000 codebook:
D:/ObjRecinROS/aruco_detection/runs/final_systematic_benchmark_gate/20260607_213425/codebooks/opencv_dict_4x4_1000.txt
SHA256: 7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb

DeepTag's default aruco_codebook.txt is not used.
hamming_dist=0 is used for strict 4x4_1000 comparison.

ROS smoke result after adapter copy:
device=0->cuda:0, torch.cuda.is_available()=True, frames processed=48, published=0, decoded=0 on the current live camera stream.

Status: ROS integration path is wired to the final validation adapter. No DeepTag live decode claim is made from this smoke because it produced no detections.
```

DeepArUco++:

```text
For DICT_4X4_1000, this wrapper intentionally publishes detection/corner proposals only.
decoded=false and id=-1 are expected.
Status: diagnostic detection-only until a validated 4x4 decoder exists.
```

## Saved Artifacts

Still-image smoke overlays:

```text
experiments/detector_gate_smoke_corrected/sut_aruconet_overlay.png
experiments/detector_gate_smoke_corrected/opencv_aruco_overlay.png
experiments/detector_gate_smoke_corrected/opencv_aruco3_overlay.png
experiments/detector_gate_smoke_corrected/deeptag_overlay.png
experiments/detector_gate_smoke_corrected/deeparuco_overlay.png
experiments/detector_gate_smoke_corrected/detector_still_smoke_summary.json
```

Live debug overlays:

```text
experiments/live_overlays/sut_aruconet_laptop_corrected.png
experiments/live_overlays/opencv_aruco_laptop_corrected.png
experiments/live_overlays/opencv_aruco3_laptop_corrected.png
experiments/live_overlays/deeptag_laptop_corrected.png
experiments/live_overlays/deeparuco_laptop_corrected.png
```

Corrected CSVs:

```text
experiments/live_metrics/sut_aruconet_laptop_stable_corrected.csv
experiments/live_metrics/opencv_aruco_laptop_corrected.csv
experiments/live_metrics/opencv_aruco3_laptop_corrected.csv
experiments/live_metrics/deeptag_laptop_corrected.csv
experiments/live_metrics/deeparuco_laptop_corrected.csv
experiments/live_metrics/live_detector_gate_corrected_summary.csv
experiments/live_metrics/live_detector_gate_corrected_warmed_summary.csv
```

Pi detector gate CSVs and overlays:

```text
experiments/pi_live_metrics/sut_aruconet_pi_cpu.csv
experiments/pi_live_metrics/opencv_aruco_pi_cpu.csv
experiments/pi_live_metrics/opencv_aruco3_pi_cpu.csv
experiments/pi_live_metrics/deeptag_pi_cpu.csv
experiments/pi_live_metrics/deeparuco_pi_cpu.csv
experiments/pi_live_metrics/pi_detector_gate_warmed_summary.csv

experiments/pi_live_overlays/sut_aruconet_pi_cpu.png
experiments/pi_live_overlays/opencv_aruco_pi_cpu.png
experiments/pi_live_overlays/opencv_aruco3_pi_cpu.png
experiments/pi_live_overlays/deeptag_pi_cpu.png
experiments/pi_live_overlays/deeparuco_pi_cpu.png
```

Generated experiment artifacts are intentionally ignored by Git.

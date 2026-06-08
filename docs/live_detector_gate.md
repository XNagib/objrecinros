# Live Detector ROS Gate

Use this gate before navigation. Gate 1 camera transport already passed; this gate validates all detector ROS nodes on the same interface.

All detector nodes subscribe:

```text
/camera/color/image_raw
```

All detector nodes publish:

```text
perception_msgs/msg/ArucoDetections
```

Fixed detector topics:

```text
SUT-ArUcoNet v1: /sut_aruconet/detections
OpenCV ArUco:    /opencv_aruco/detections
OpenCV ArUco3:   /opencv_aruco3/detections
DeepTag:         /deeptag/detections
DeepArUco++:     /deeparuco/detections
```

For fair performance comparison, run one detector at a time. Multiple detectors can run together because topics are separate, but they will compete for CPU/GPU and make timing unfair.

Robot repo rule: integration-only. Do not implement or modify detector/model algorithms here. Copied detector assets and adapter hashes are recorded in `docs/detector_asset_audit.md`.

Authoritative SUT-ArUcoNet v1 robot identity:

```text
Detector project commit: 1730fd31
Public release commit: fb547c5
Canonical model directory: D:/ObjRecinROS/public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1
Robot-local copied model: src/sut_aruconet_detector/models/SUT-ArUcoNet-v1
Public detector file SHA256: 4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f
Equivalent research detector file SHA256: 6b0a65546f5d761a46679379f11ed19c34d1895bdd530bc7646df6f5bb7f95df
Detector tensor SHA256: 72516d9e108fb1b773174b5db5e27ba0323492294f7bc23912831e4d224f850f
Max tensor difference: 0.0
Corner refiner SHA256: 8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933
```

Thesis-stable SUT settings:

```text
imgsz=416
conf=0.25
iou=0.5
max_hamming=0
dictionary=4x4_1000
```

Any `imgsz=640 conf=0.10` run is an extra live-tuning run only. Do not use it as thesis-stable evidence.

DeepTag final validation identity:

```text
Adapter source: D:/ObjRecinROS/aruco_detection/scripts/export_deeptag_predictions.py
Adapter SHA256: fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2
Codebook source: D:/ObjRecinROS/aruco_detection/runs/final_systematic_benchmark_gate/20260607_213425/codebooks/opencv_dict_4x4_1000.txt
Codebook SHA256: 7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb
hamming_dist: 0
```

DeepTag's default `aruco_codebook.txt` is not used for `DICT_4X4_1000`. If DeepTag live ROS decoding differs from the detector-project final validation behavior, report the difference and do not change DeepTag decoding logic in this robot repo.

## 1. Build In WSL

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
cd /mnt/d/ObjRecinROS/objrecinros_robot
colcon build --symlink-install
source install/setup.bash
```

Expected:

```text
Summary: all packages finished
```

Check GPU availability for neural laptop runs:

```bash
python - <<'PY'
import torch
print("cuda available:", torch.cuda.is_available())
print("gpu:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none")
PY
```

Expected on the laptop:

```text
cuda available: True
```

## 2. Still-Image Smoke Test

Run this before ROS live testing:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
cd /mnt/d/ObjRecinROS/objrecinros_robot
python scripts/run_detector_still_smoke.py \
  --device 0 \
  --imgsz 416 \
  --conf 0.25 \
  --output-dir experiments/detector_gate_smoke_corrected
```

Expected:

```text
experiments/detector_gate_smoke_corrected/synthetic_4x4_1000_tags.png
experiments/detector_gate_smoke_corrected/sut_aruconet_overlay.png
experiments/detector_gate_smoke_corrected/opencv_aruco_overlay.png
experiments/detector_gate_smoke_corrected/opencv_aruco3_overlay.png
experiments/detector_gate_smoke_corrected/deeptag_overlay.png
experiments/detector_gate_smoke_corrected/deeparuco_overlay.png
experiments/detector_gate_smoke_corrected/detector_still_smoke_summary.json
```

Interpretation:

```text
OpenCV/OpenCV ArUco3 should decode known IDs on the synthetic image.
SUT and DeepTag should at least load and run; detections depend on their learned model domain.
DeepArUco++ is detection-only for DICT_4X4_1000 in this gate, so decoded stays 0 by design.
```

## 3. Start Pi Camera

Use `docs/ethernet_live_run_commands.md` for the current Ethernet or Wi-Fi DDS setup, then start the Pi camera node.

Verify in WSL:

```bash
ros2 topic list --no-daemon | grep -E 'camera|detection|aruco|deeptag|deeparuco'
ros2 topic hz /camera/color/image_raw
ros2 topic echo --once /camera/color/image_raw --field header
```

Expected:

```text
/camera/color/image_raw appears
rate is close to the configured Pi camera fps
header stamp is current and stable
```

## 4. Laptop Live Runs

Use these commands in WSL. Keep one detector running at a time for fair timing.

Common setup for every WSL terminal:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one active network:
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_wifi.xml

cd /mnt/d/ObjRecinROS/objrecinros_robot
mkdir -p experiments/live_metrics experiments/live_overlays
```

SUT-ArUcoNet v1 thesis-stable run, green overlay:

```bash
ros2 launch sut_aruconet_detector laptop_sut_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=416 \
  conf:=0.25 \
  iou:=0.5 \
  max_hamming:=0 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_csv_path:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics/sut_aruconet_laptop_stable_corrected.csv \
  log_every_n_frames:=1
```

Optional SUT live-tuning run, not thesis-stable evidence:

```bash
ros2 launch sut_aruconet_detector laptop_sut_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  imgsz:=640 \
  conf:=0.10 \
  iou:=0.5 \
  max_hamming:=0 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_csv_path:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics/sut_aruconet_laptop_tuning_640_conf010.csv \
  log_every_n_frames:=1
```

OpenCV ArUco, blue overlay:

```bash
ros2 launch opencv_aruco_detector opencv_aruco_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  dictionary:=DICT_4X4_1000 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_csv_path:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics/opencv_aruco_laptop_corrected.csv \
  log_every_n_frames:=1
```

OpenCV ArUco3, yellow overlay:

```bash
ros2 launch opencv_aruco_detector opencv_aruco3_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  dictionary:=DICT_4X4_1000 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_csv_path:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics/opencv_aruco3_laptop_corrected.csv \
  log_every_n_frames:=1
```

DeepTag, orange overlay:

```bash
ros2 launch external_model_detectors deeptag_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  dictionary:=DICT_4X4_1000 \
  hamming_dist:=0 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_csv_path:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics/deeptag_laptop_corrected.csv \
  log_every_n_frames:=1
```

DeepArUco++, magenta overlay:

```bash
ros2 launch external_model_detectors deeparuco_live.launch.py \
  python_prefix:=/mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/python \
  device:=0 \
  dictionary:=DICT_4X4_1000 \
  imgsz:=640 \
  conf:=0.03 \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true \
  enable_performance_logger:=true \
  performance_csv_path:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics/deeparuco_laptop_corrected.csv \
  log_every_n_frames:=1
```

Expected for each:

```text
The detector node logs frame numbers.
The viewer HUD shows frame_match=exact before drawing overlays.
The performance logger writes the requested CSV.
ros2 topic echo --once DETECTION_TOPIC perception_msgs/msg/ArucoDetections returns a message.
```

DeepTag-specific expected startup line:

```text
adapter=.../share/external_model_detectors/adapters/export_deeptag_predictions.py
codebook=.../share/external_model_detectors/vendor/deeptag/codebook/opencv_dict_4x4_1000.txt
device=0->cuda:0 when laptop CUDA is used
```

The 2026-06-08 DeepTag ROS smoke loaded the exact adapter/codebook and processed 48 live frames, but published 0 detections and decoded 0 IDs on that current camera stream. Treat that as an integration smoke result, not a DeepTag live decoding claim.

Save one overlay screenshot while each detector is running:

```bash
python scripts/save_ros_image_once.py --topic /sut_aruconet/debug_image --output experiments/live_overlays/sut_aruconet_laptop_corrected.png
python scripts/save_ros_image_once.py --topic /opencv_aruco/debug_image --output experiments/live_overlays/opencv_aruco_laptop_corrected.png
python scripts/save_ros_image_once.py --topic /opencv_aruco3/debug_image --output experiments/live_overlays/opencv_aruco3_laptop_corrected.png
python scripts/save_ros_image_once.py --topic /deeptag/debug_image --output experiments/live_overlays/deeptag_laptop_corrected.png
python scripts/save_ros_image_once.py --topic /deeparuco/debug_image --output experiments/live_overlays/deeparuco_laptop_corrected.png
```

## 5. Pi Detector Runs

Use these in a second Pi container terminal after the camera node is running. Keep one detector running at a time.

Common Pi container setup:

```bash
source /opt/ros/jazzy/setup.bash
source /workspaces/ObjRecInROS/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Choose one active network:
export CYCLONEDDS_URI=file:///tmp/cyclonedds_ethernet.xml
# export CYCLONEDDS_URI=file:///tmp/cyclonedds_wifi.xml
```

SUT on Pi CPU:

```bash
source /opt/objrec-ml/bin/activate
ros2 run --prefix /opt/objrec-ml/bin/python sut_aruconet_detector sut_detector_node --ros-args \
  -r __node:=sut_aruconet_detector_node \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/sut_aruconet/detections \
  -p debug_topic:=/sut_aruconet/debug_image \
  -p device:=cpu \
  -p imgsz:=416 \
  -p conf:=0.25 \
  -p iou:=0.5 \
  -p max_hamming:=0 \
  -p log_every_n_frames:=1
```

OpenCV ArUco on Pi:

```bash
ros2 launch opencv_aruco_detector opencv_aruco_detector.launch.py \
  dictionary:=DICT_4X4_1000 \
  image_topic:=/camera/color/image_raw \
  detections_topic:=/opencv_aruco/detections \
  debug_topic:=/opencv_aruco/debug_image \
  log_every_n_frames:=1
```

OpenCV ArUco3 on Pi:

```bash
ros2 launch opencv_aruco_detector opencv_aruco3_detector.launch.py \
  dictionary:=DICT_4X4_1000 \
  image_topic:=/camera/color/image_raw \
  detections_topic:=/opencv_aruco3/detections \
  debug_topic:=/opencv_aruco3/debug_image \
  log_every_n_frames:=1
```

DeepTag on Pi:

```bash
source /opt/objrec-ml/bin/activate
ros2 run --prefix /opt/objrec-ml/bin/python external_model_detectors deeptag_detector_node --ros-args \
  -r __node:=deeptag_detector_node \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/deeptag/detections \
  -p debug_topic:=/deeptag/debug_image \
  -p device:=cpu \
  -p dictionary:=DICT_4X4_1000 \
  -p hamming_dist:=0 \
  -p log_every_n_frames:=1
```

DeepArUco++ on Pi:

```bash
source /opt/objrec-ml/bin/activate
ros2 run --prefix /opt/objrec-ml/bin/python external_model_detectors deeparuco_detector_node --ros-args \
  -r __node:=deeparuco_detector_node \
  -p image_topic:=/camera/color/image_raw \
  -p detections_topic:=/deeparuco/detections \
  -p debug_topic:=/deeparuco/debug_image \
  -p device:=cpu \
  -p dictionary:=DICT_4X4_1000 \
  -p imgsz:=640 \
  -p conf:=0.03 \
  -p log_every_n_frames:=1
```

For Pi detector runs, use WSL viewer/logger only. Example for DeepTag:

```bash
ros2 launch detection_viewer detection_viewer.launch.py \
  detections_topic:=/deeptag/detections \
  overlay_topic:=/deeptag/live_overlay \
  detector_label:=DeepTag \
  overlay_color:=orange \
  window_name:="ObjRecInROS DeepTag Pi" \
  max_detection_age_sec:=0.5 \
  require_matching_stamp:=true
```

Logger example for a Pi detector:

```bash
ros2 launch performance_logger performance_logger.launch.py \
  detections_topic:=/deeptag/detections \
  detector_name:=deeptag_pi_cpu \
  csv_path:=/mnt/d/ObjRecinROS/objrecinros_robot/experiments/live_metrics/deeptag_pi_cpu.csv \
  log_every_n_messages:=1
```

Change `detections_topic`, `detector_name`, and `csv_path` for each detector.

### Pi Detector Gate Result, 2026-06-08

The Pi detector deployment gate was run on direct Ethernet after verifying:

```text
Pi repo commit: 52724dd
Camera topic: /camera/color/image_raw
Camera rate: 1.001 FPS
Pi chrony: Leap status Normal, RMS offset 0.000095610 s
WSL camera age check: 12.7/13.9/14.6 ms min/avg/max
Pi temperature after tests: 59.8 C
```

The table below was generated from `experiments/pi_live_metrics/pi_detector_gate_warmed_summary.csv` with the first two detection rows skipped per detector.

| Detector | Runnable | Frames | Detections | Decoded IDs | Matched ratio | Mean detect ms | P95 detect ms | Mean logger ms | P95 logger ms | Interpretation |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| SUT-ArUcoNet v1 | yes | 59 | 118 | 118 | 1.000 | 132.078 | 134.249 | 137.909 | 141.667 | usable Pi CPU final detector at current 1 FPS, but laptop GPU is much faster |
| OpenCV ArUco | yes | 71 | 142 | 142 | 1.000 | 5.170 | 5.648 | 5.956 | 6.617 | strongest Pi-side CPU real-time baseline |
| OpenCV ArUco3 | fallback | 70 | 140 | 140 | 0.971 | 5.000 | 5.471 | 5.906 | 6.582 | Pi OpenCV lacks real `ArucoDetector`; result is fallback `detectMarkers` |
| DeepTag | diagnostic | 49 | 0 | 0 | 1.000 | n/a | n/a | 2149.345 | 2930.488 | exact final adapter/codebook loaded, but current live stream published 0 detections |
| DeepArUco++ | diagnostic | 68 | 136 | 0 | 1.000 | 359.550 | 371.026 | 363.011 | 374.164 | detection-only for `DICT_4X4_1000`; decoded=false and id=-1 |

Saved Pi gate artifacts:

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

Navigation remains blocked by design until the detector placement decision is made from the laptop-vs-Pi evidence.

## 6. Record One Camera Rosbag

Stop detector nodes first. Keep only the Pi camera node running.

In WSL:

```bash
source /opt/ros/jazzy/setup.bash
source /mnt/d/ObjRecinROS/aruco_detection/.venv-ros-live/bin/activate
source /mnt/d/ObjRecinROS/objrecinros_robot/install/setup.bash
export ROS_DOMAIN_ID=23
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI=file:///home/nagib/cyclonedds_ethernet.xml

cd /mnt/d/ObjRecinROS/objrecinros_robot
mkdir -p experiments/rosbags
ros2 bag record -o experiments/rosbags/camera_gate_$(date +%Y%m%d_%H%M%S) /camera/color/image_raw
```

Record 20 to 30 seconds, then press `Ctrl+C`.

Expected:

```text
rosbag folder appears under experiments/rosbags
metadata.yaml exists in the bag folder
```

## 7. Replay Rosbag For Fair Comparison

Stop the live Pi camera node before replaying, otherwise two publishers will publish `/camera/color/image_raw`.

In one WSL terminal:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
ros2 bag play experiments/rosbags/CAMERA_BAG_FOLDER
```

In another WSL terminal, run one laptop detector live command from section 4 with a unique CSV path such as:

```text
experiments/live_metrics/sut_aruconet_bag.csv
experiments/live_metrics/opencv_aruco_bag.csv
experiments/live_metrics/opencv_aruco3_bag.csv
experiments/live_metrics/deeptag_bag.csv
experiments/live_metrics/deeparuco_bag.csv
```

Replay the same bag once per detector.

Expected:

```text
matched_image ratio should be close to 1.0
logger_arrival_delta_ms gives one-node local timing for fair comparison
```

For delayed rosbag replay, do not compare `end_to_end_ms`; it uses the original camera header stamp and will be large after replay. Use `logger_arrival_delta_ms`, `detect_ms`, and `callback_ms` for bag-based comparisons.

## 8. Export Summary Table

After live and/or bag runs:

```bash
cd /mnt/d/ObjRecinROS/objrecinros_robot
python scripts/summarize_detector_metrics.py \
  --input-dir experiments/live_metrics \
  --output-csv experiments/live_metrics/detector_summary.csv
```

To exclude cold-start and startup queued-frame rows per detector:

```bash
python scripts/summarize_detector_metrics.py \
  --input-dir experiments/live_metrics \
  --glob "*corrected.csv" \
  --skip-first-per-detector 2 \
  --output-csv experiments/live_metrics/live_detector_gate_corrected_warmed_summary.csv
```

Expected table fields:

```text
frames_processed
warmup_rows_skipped
detections_count
decoded_count
matched_timestamp_ratio
mean_detect_ms
p95_detect_ms
mean_callback_ms
p95_callback_ms
mean_logger_arrival_delta_ms
p95_logger_arrival_delta_ms
```

## 9. Gate Pass Criteria

Pass a detector only when:

```text
The still-image smoke test finishes without import/runtime failure.
The live node publishes its fixed detection topic.
The debug overlay image topic publishes.
The viewer draws only exact matching-frame overlays.
The logger CSV has matched_timestamp_ratio close to 1.0.
No detector publishes old-frame detections with a nonmatching header stamp.
```

Current expected limitations:

```text
DeepArUco++ is diagnostic/detection-only for DICT_4X4_1000: decoded=false and id=-1.
OpenCV ArUco/OpenCV ArUco3 are CPU algorithms in this environment.
DeepTag and DeepArUco++ use GPU on the laptop only when Torch/Ultralytics can access CUDA.
```

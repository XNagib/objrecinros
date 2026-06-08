# Detector Asset Audit

Date: 2026-06-08

Robot repo rule: this repository is integration-only. Do not implement or modify detector/model algorithms here. ROS nodes may load copied detector assets/adapters, call them, publish `perception_msgs/msg/ArucoDetections`, draw overlays, and measure timing.

## Source Commits

| Source | Commit / status |
| --- | --- |
| Detector project checkout | `1730fd3186f432c221907683d9d6137d9361f98e` |
| DeepTag final validation report preflight commit | `734b9ab88417ca5a02a5d304392f4ccb8f301a92` |
| SUT public release | `fb547c5787267acda8070a9e0c97e98f122bc42f` |
| Robot repo before this audit | `82c131e0c8280d339296c9bea8763546576654f7` |

The detector-project checkout had unrelated dirty thesis/export files during audit. The copied runtime/model/adapter files listed below were verified by SHA256.

## Copied Asset Results

| Detector | Robot asset | Source path | SHA256 | Capability |
| --- | --- | --- | --- | --- |
| SUT-ArUcoNet v1 | `src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/detector.pt` | `D:/ObjRecinROS/public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1/detector.pt` | `4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f` | decoded ID capable |
| SUT-ArUcoNet v1 | `src/sut_aruconet_detector/models/SUT-ArUcoNet-v1/corner_refiner.pt` | `D:/ObjRecinROS/public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1/corner_refiner.pt` | `8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933` | corner refinement |
| DeepTag | `src/external_model_detectors/adapters/export_deeptag_predictions.py` | `D:/ObjRecinROS/aruco_detection/scripts/export_deeptag_predictions.py` | `fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2` | final validation adapter |
| DeepTag | `src/external_model_detectors/vendor/deeptag/codebook/opencv_dict_4x4_1000.txt` | `D:/ObjRecinROS/aruco_detection/runs/final_systematic_benchmark_gate/20260607_213425/codebooks/opencv_dict_4x4_1000.txt` | `7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb` | OpenCV `DICT_4X4_1000`, strict `hamming_dist=0` |
| DeepTag | `src/external_model_detectors/vendor/deeptag/models/arucotag_roi_detector.pth` | `D:/ObjRecinROS/aruco_detection/external_models/deeptag/models/arucotag_roi_detector.pth` | `38ada58e93b87e193e695d21d1fe20d3cfc9e73e9fd0d03504bfe72462ddeb8e` | ROI detector |
| DeepTag | `src/external_model_detectors/vendor/deeptag/models/arucotag_decoder.pth` | `D:/ObjRecinROS/aruco_detection/external_models/deeptag/models/arucotag_decoder.pth` | `5552e2a1716884c33f8b7467f5413e6a34583592a0d3547673df68fe80e75605` | decoder network |
| DeepArUco++ | `src/external_model_detectors/vendor/deeparuco/models/det_luma_bc_n.pt` | `D:/ObjRecinROS/aruco_detection/external_models/deeparuco/models/det_luma_bc_n.pt` | `68072b451f3874ec8ca08215d997f0b6bf56a189740ad5103132cdaa8d4b0b98` | detection-only for `DICT_4X4_1000` |
| DeepArUco++ | `src/external_model_detectors/vendor/deeparuco/models/reg_hmap_8.h5` | `D:/ObjRecinROS/aruco_detection/external_models/deeparuco/models/reg_hmap_8.h5` | `5dc2599009881d3066e331f888e2c881f239ebcc7a27421981d6163be3814d89` | recorded, not used for 4x4 live ROS |
| DeepArUco++ | `src/external_model_detectors/vendor/deeparuco/models/dec_new.h5` | `D:/ObjRecinROS/aruco_detection/external_models/deeparuco/models/dec_new.h5` | `8b1614433c9135fd4a9aad8cabfdf3fbca5a74dea12cf1fff093c049cbd74a6e` | recorded, no validated 4x4 decoder |

OpenCV ArUco and OpenCV ArUco3 do not copy model files. They use the installed OpenCV ArUco runtime and publish decoded IDs from `cv2.aruco`.

## DeepTag Final Adapter Rule

DeepTag ROS now imports the copied final validation `DeepTagRunner` and calls `predict()` with:

```text
family=aruco
codebook=vendor/deeptag/codebook/opencv_dict_4x4_1000.txt
hamming_dist=0
detect_scale=None
```

DeepTag's default `aruco_codebook.txt` is not used for `DICT_4X4_1000`.

The final validation codebook is protected in Git with `.gitattributes` using `-text` so line-ending normalization cannot change its byte hash on Linux/Pi checkouts.

The ROS wrapper verifies these hashes at startup:

```text
adapter  = fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2
codebook = 7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb
```

If live ROS decoding differs from detector-project final validation behavior, report it and do not change DeepTag decoding logic inside the robot repo.

## ROS Smoke Result

Command result, WSL laptop, 2026-06-08:

```text
DeepTag detector started with device=0->cuda:0
torch.cuda.is_available()=True
gpu=NVIDIA GeForce RTX 5060 Laptop GPU
adapter=/mnt/d/ObjRecinROS/objrecinros_robot/install/external_model_detectors/share/external_model_detectors/adapters/export_deeptag_predictions.py
codebook=/mnt/d/ObjRecinROS/objrecinros_robot/install/external_model_detectors/share/external_model_detectors/vendor/deeptag/codebook/opencv_dict_4x4_1000.txt
frames processed: 48 before timeout stop
published detections: 0 on the current live camera stream
decoded IDs: 0 on the current live camera stream
```

Interpretation: the ROS integration path loads the exact copied final validation adapter/codebook and processes live frames. The current live smoke produced no DeepTag detections, so no DeepTag live decoding claim is made from this smoke. The adapter behavior was not modified.

## Pi Verification Result

Command result, Raspberry Pi container, 2026-06-08:

```text
Robot repo commit: 52724dd
SUT detector/refiner hashes: matched expected public release hashes
DeepTag adapter hash: fa3c12348f38acc40058460eba5879829092716770fa4a3edad180da690eaed2
DeepTag OpenCV 4x4_1000 codebook hash: 7d442c4fd08ca019698e54123a3c1b03be7e0bcedb4a94f5bc58edf09de1accb
DeepTag model hashes: matched expected copied model hashes
DeepArUco++ model hashes: matched expected copied model hashes
```

Pi DeepTag ROS startup confirmed the installed adapter/codebook paths under `share/external_model_detectors`. The Pi live run published 0 detections and 0 decoded IDs on the current camera stream, so DeepTag remains diagnostic for this robot gate. No detector or decoder algorithm was changed in the robot repo.

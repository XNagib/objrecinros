#!/usr/bin/env python3
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import time

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SUT_SRC = ROOT / "src" / "sut_aruconet_detector"
DEEPTAG_ROOT = ROOT / "src" / "external_model_detectors" / "vendor" / "deeptag"
DEEPARUCO_ROOT = ROOT / "src" / "external_model_detectors" / "vendor" / "deeparuco"

sys.path.insert(0, str(SUT_SRC))


def main() -> int:
    parser = argparse.ArgumentParser(description="Still-image smoke test for robot detector runtimes.")
    parser.add_argument("--output-dir", default=str(ROOT / "experiments" / "detector_gate_smoke"))
    parser.add_argument("--device", default="auto", help="auto, cpu, 0, cuda:0")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--conf", type=float, default=0.10)
    parser.add_argument("--ids", default="0,1,42,999")
    args = parser.parse_args()

    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    marker_ids = [int(value.strip()) for value in args.ids.split(",") if value.strip()]
    image = make_test_image(marker_ids)
    input_path = output_dir / "synthetic_4x4_1000_tags.png"
    cv2.imwrite(str(input_path), image)

    results = {
        "input_image": str(input_path),
        "marker_ids": marker_ids,
        "device": args.device,
        "detectors": {},
    }

    for name, fn in [
        ("sut_aruconet", lambda: run_sut(image, output_dir, args.device, args.imgsz, args.conf)),
        ("opencv_aruco", lambda: run_opencv(image, output_dir, "opencv_aruco", use_aruco3=False)),
        ("opencv_aruco3", lambda: run_opencv(image, output_dir, "opencv_aruco3", use_aruco3=True)),
        ("deeptag", lambda: run_deeptag(image, output_dir, args.device)),
        ("deeparuco", lambda: run_deeparuco(image, output_dir, args.device, args.imgsz, args.conf)),
    ]:
        try:
            results["detectors"][name] = fn()
        except Exception as exc:  # noqa: BLE001
            results["detectors"][name] = {"status": "failed", "error": str(exc)}

    summary_path = output_dir / "detector_still_smoke_summary.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    print(f"wrote {summary_path}")
    return 0


def make_test_image(marker_ids: list[int]) -> np.ndarray:
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_1000)
    canvas = np.full((720, 960, 3), 245, dtype=np.uint8)
    positions = [(80, 70), (560, 80), (110, 430), (600, 410)]
    for marker_id, (x, y) in zip(marker_ids, positions):
        marker = cv2.aruco.generateImageMarker(dictionary, marker_id, 220)
        marker_bgr = cv2.cvtColor(marker, cv2.COLOR_GRAY2BGR)
        canvas[y:y + 220, x:x + 220] = marker_bgr
        cv2.putText(canvas, f"id {marker_id}", (x, y + 255), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (30, 30, 30), 2)
    return canvas


def run_sut(image: np.ndarray, output_dir: Path, device: str, imgsz: int, conf: float) -> dict:
    from sut_aruconet import SUTArUcoNet

    model_dir = ROOT / "src" / "sut_aruconet_detector" / "models" / "SUT-ArUcoNet-v1"
    t0 = time.perf_counter()
    model = SUTArUcoNet(model_dir, device=device)
    result = model.detect_image(image, imgsz=imgsz, conf=conf, iou=0.5, max_hamming=0, dictionary="4x4_1000")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    overlay = image.copy()
    decoded_count = 0
    for marker in result.get("markers", []):
        corners = np.asarray(marker.get("corners") or marker.get("geometric_corners"), dtype=np.float32).reshape(4, 2)
        decoded = bool(marker.get("decoded", marker.get("id") is not None))
        decoded_count += int(decoded)
        label = f"SUT id={marker.get('id')}" if decoded else "SUT decode_error"
        draw_poly(overlay, corners, label, (0, 220, 0))
    output = output_dir / "sut_aruconet_overlay.png"
    cv2.imwrite(str(output), overlay)
    return {
        "status": "ok",
        "overlay": str(output),
        "detections": int(result.get("detections", 0)),
        "published": len(result.get("markers", [])),
        "decoded": decoded_count,
        "runtime_ms": result.get("runtime_ms", {}),
        "wall_ms_including_load": elapsed_ms,
    }


def run_opencv(image: np.ndarray, output_dir: Path, name: str, use_aruco3: bool) -> dict:
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_1000)
    params = cv2.aruco.DetectorParameters()
    if hasattr(params, "useAruco3Detection"):
        params.useAruco3Detection = use_aruco3
    detector = cv2.aruco.ArucoDetector(dictionary, params)
    t0 = time.perf_counter()
    corners, ids, _ = detector.detectMarkers(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    runtime_ms = (time.perf_counter() - t0) * 1000.0
    overlay = image.copy()
    decoded_ids = []
    if ids is not None:
        cv2.aruco.drawDetectedMarkers(overlay, corners, ids)
        decoded_ids = [int(value[0]) for value in ids]
    output = output_dir / f"{name}_overlay.png"
    cv2.imwrite(str(output), overlay)
    return {
        "status": "ok",
        "overlay": str(output),
        "detections": len(decoded_ids),
        "decoded": len(decoded_ids),
        "ids": decoded_ids,
        "runtime_ms": runtime_ms,
        "use_aruco3": use_aruco3,
    }


def run_deeptag(image: np.ndarray, output_dir: Path, device: str) -> dict:
    import torch

    sys.path.insert(0, str(DEEPTAG_ROOT))
    if device in {"auto", ""}:
        torch_device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    elif device.isdigit():
        torch_device = torch.device(f"cuda:{device}")
    else:
        torch_device = torch.device(device)

    previous_cwd = Path.cwd()
    try:
        os.chdir(DEEPTAG_ROOT)
        from deeptag_model_setting import load_deeptag_models
        from marker_dict_setting import load_marker_codebook
        from stag_decode.detection_engine import DetectionEngine

        with redirect_stdout(io.StringIO()):
            model_detector, model_decoder, torch_device, tag_type, grid_size_cand_list = load_deeptag_models(
                "aruco",
                torch_device,
            )
            codebook = load_marker_codebook("codebook/opencv_dict_4x4_1000.txt", tag_type)
            engine = DetectionEngine(
                model_detector,
                model_decoder,
                torch_device,
                tag_type,
                grid_size_cand_list,
                stg2_iter_num=2,
                min_center_score=0.2,
                min_corner_score=0.2,
                batch_size_stg2=4,
                hamming_dist=0,
                codebook=codebook,
                tag_real_size_in_meter_dict={-1: 0.05},
            )
            t0 = time.perf_counter()
            decoded_tags = engine.process(image, detect_scale=None)
            runtime_ms = (time.perf_counter() - t0) * 1000.0
    finally:
        os.chdir(previous_cwd)

    overlay = image.copy()
    detections = 0
    decoded = 0
    ids = []
    for idx, roi in enumerate(getattr(engine, "rois_info", []) or []):
        corners = np.asarray(roi.get("ordered_corners"), dtype=np.float32).reshape(4, 2)
        detections += 1
        tag = decoded_tags[idx] if idx < len(decoded_tags) else {}
        valid = bool(tag.get("is_valid", False))
        marker_id = int(tag.get("tag_id", -1)) if valid else -1
        decoded += int(valid and marker_id >= 0)
        if marker_id >= 0:
            ids.append(marker_id)
        draw_poly(overlay, corners, f"DeepTag id={marker_id}" if marker_id >= 0 else "DeepTag decode_error", (0, 140, 255))
    output = output_dir / "deeptag_overlay.png"
    cv2.imwrite(str(output), overlay)
    return {
        "status": "ok",
        "overlay": str(output),
        "detections": detections,
        "decoded": decoded,
        "ids": ids,
        "runtime_ms": runtime_ms,
        "device": str(torch_device),
    }


def run_deeparuco(image: np.ndarray, output_dir: Path, device: str, imgsz: int, conf: float) -> dict:
    import torch
    from ultralytics import YOLO

    if device in {"auto", ""}:
        yolo_device = "0" if torch.cuda.is_available() else "cpu"
    elif device.startswith("cuda:"):
        yolo_device = device.split(":", 1)[1]
    else:
        yolo_device = device
    model = YOLO(str(DEEPARUCO_ROOT / "models" / "det_luma_bc_n.pt"))
    t0 = time.perf_counter()
    results = model.predict(source=image, imgsz=imgsz, conf=conf, iou=0.5, device=yolo_device, verbose=False)
    runtime_ms = (time.perf_counter() - t0) * 1000.0
    overlay = image.copy()
    detections = 0
    if results and results[0].boxes is not None:
        boxes = results[0].boxes.xyxy.detach().cpu().numpy()
        scores = results[0].boxes.conf.detach().cpu().numpy()
        for box, score in zip(boxes, scores):
            x1, y1, x2, y2 = [float(value) for value in box]
            corners = np.asarray([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], dtype=np.float32)
            draw_poly(overlay, corners, f"DeepArUco++ det={score:.2f}", (220, 0, 220))
            detections += 1
    output = output_dir / "deeparuco_overlay.png"
    cv2.imwrite(str(output), overlay)
    return {
        "status": "ok",
        "overlay": str(output),
        "detections": detections,
        "decoded": 0,
        "ids": [],
        "runtime_ms": runtime_ms,
        "device": yolo_device,
        "decode_status": "detection_only_no_validated_4x4_decoder",
    }


def draw_poly(image: np.ndarray, corners: np.ndarray, text: str, color: tuple[int, int, int]) -> None:
    pts = corners.reshape(4, 2).astype(np.int32)
    center = tuple(np.mean(pts, axis=0).astype(int))
    cv2.polylines(image, [pts], True, color, 2, cv2.LINE_AA)
    cv2.putText(
        image,
        text,
        (max(0, center[0] - 120), max(20, center[1] - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        color,
        2,
        cv2.LINE_AA,
    )


if __name__ == "__main__":
    raise SystemExit(main())

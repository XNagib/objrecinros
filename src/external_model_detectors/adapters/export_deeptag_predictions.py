#!/usr/bin/env python3
"""Export DeepTag predictions for marker-json or generated datasets."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aruco_nn.dataset import iter_label_files, load_label_file  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--dataset-kind", choices=("marker-json", "generated"), default="marker-json")
    parser.add_argument("--annotations-dir", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--split", choices=("all", "train", "val"), default="all")
    parser.add_argument("--deeptag-root", type=Path, default=Path("external_models/deeptag"))
    parser.add_argument("--family", default="aruco")
    parser.add_argument("--codebook", type=Path)
    parser.add_argument("--hamming-dist", type=int, default=4)
    parser.add_argument("--device", default=None, help="cpu, cuda:0, or empty for DeepTag auto-select.")
    parser.add_argument("--detect-scale", type=float)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--warmup-frames", type=int, default=0)
    parser.add_argument("--progress-every", type=int, default=10)
    parser.add_argument("--verbose-deeptag", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if args.dataset_kind == "generated":
        frames = _load_generated_frame_paths(args.dataset_root, args.manifest, args.split)
    else:
        frames = _load_marker_json_frame_paths(args.dataset_root, args.annotations_dir)
    if args.limit:
        frames = frames[: args.limit]
    if not frames:
        raise SystemExit("No labeled frames found.")

    print("Loading DeepTag models...", flush=True)
    runner = DeepTagRunner(
        args.deeptag_root,
        args.family,
        args.codebook,
        args.hamming_dist,
        args.device,
        args.verbose_deeptag,
    )
    print("Models loaded.", flush=True)

    for warmup_frame in frames[: max(0, args.warmup_frames)]:
        image = cv2.imread(str(warmup_frame["image"]), cv2.IMREAD_COLOR)
        if image is not None:
            runner.predict(image, args.detect_scale)

    prediction_frames: list[dict[str, Any]] = []
    runtime_ms: list[float] = []
    prediction_count = 0
    for index, frame in enumerate(frames, start=1):
        image = cv2.imread(str(frame["image"]), cv2.IMREAD_COLOR)
        if image is None:
            continue
        start = time.perf_counter()
        predictions = runner.predict(image, args.detect_scale)
        runtime_ms.append((time.perf_counter() - start) * 1000.0)
        prediction_count += len(predictions)
        prediction_frames.append({"image": str(frame["image"]), "predictions": predictions})
        if index == 1 or index % max(1, args.progress_every) == 0 or index == len(frames):
            print(
                f"processed {index}/{len(frames)} frames, "
                f"last={runtime_ms[-1]:.1f} ms, predictions={len(predictions)}",
                flush=True,
            )

    payload = {
        "model": f"DeepTag {args.family}",
        "frames": prediction_frames,
        "summary": {
            "frames": len(prediction_frames),
            "predictions": prediction_count,
            "mean_runtime_ms": statistics.mean(runtime_ms) if runtime_ms else None,
            "p95_runtime_ms": _percentile(runtime_ms, 95) if runtime_ms else None,
            "family": args.family,
            "hamming_dist": args.hamming_dist,
            "device": str(runner.device),
            "detect_scale": args.detect_scale,
            "dataset_kind": args.dataset_kind,
            "warmup_frames": args.warmup_frames,
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload["summary"], indent=2))
    print(f"Wrote {args.output}")
    return 0


class DeepTagRunner:
    def __init__(
        self,
        root: Path,
        family: str,
        codebook_path: Path | None,
        hamming_dist: int,
        device_arg: str | None,
        verbose: bool,
    ) -> None:
        self.root = root.resolve()
        self.verbose = verbose
        self.hamming_dist = hamming_dist
        sys.path.insert(0, str(self.root))

        import torch  # noqa: PLC0415

        original_load = torch.load

        def compat_load(*args: Any, **kwargs: Any) -> Any:
            kwargs.setdefault("weights_only", False)
            return original_load(*args, **kwargs)

        torch.load = compat_load
        cwd = Path.cwd()
        try:
            os.chdir(self.root)
            from deeptag_model_setting import load_deeptag_models  # noqa: PLC0415
            from marker_dict_setting import load_marker_codebook  # noqa: PLC0415
            from stag_decode.detection_engine import DetectionEngine  # noqa: PLC0415

            device = torch.device(device_arg) if device_arg else None
            self.model_detector, self.model_decoder, self.device, tag_type, grid_size_cand_list = load_deeptag_models(
                family,
                device,
            )
            if codebook_path is None:
                codebook_path = Path("codebook") / f"{family}_codebook.txt"
            elif not codebook_path.is_absolute():
                codebook_path = (ROOT / codebook_path).resolve()
            codebook = load_marker_codebook(str(codebook_path), tag_type)
            self.engine = DetectionEngine(
                self.model_detector,
                self.model_decoder,
                self.device,
                tag_type,
                grid_size_cand_list,
                stg2_iter_num=2,
                min_center_score=0.2,
                min_corner_score=0.2,
                batch_size_stg2=4,
                hamming_dist=hamming_dist,
                codebook=codebook,
            )
        finally:
            torch.load = original_load
            os.chdir(cwd)
        self.marker_dict = self.engine.stag_decoder.marker_dict
        self.codebook_bits = np.asarray([list(key) for key in self.marker_dict.codebook.keys()], dtype=np.int32)
        self.codebook_ids = np.asarray([self.marker_dict.codebook[key] for key in self.marker_dict.codebook.keys()])

    def predict(self, image: np.ndarray, detect_scale: float | None) -> list[dict[str, Any]]:
        cwd = Path.cwd()
        try:
            os.chdir(self.root)
            if self.verbose:
                decoded_tags = self.engine.process(image, detect_scale=detect_scale)
            else:
                with contextlib.redirect_stdout(io.StringIO()):
                    decoded_tags = self.engine.process(image, detect_scale=detect_scale)
        finally:
            os.chdir(cwd)

        predictions: list[dict[str, Any]] = []
        rois_info = getattr(self.engine, "rois_info", [])
        for index, decoded in enumerate(decoded_tags):
            roi = rois_info[index] if index < len(rois_info) else {}
            corners = decoded.get("ordered_corners") if decoded.get("is_valid") else None
            if corners is None:
                corners = roi.get("ordered_corners")
            if corners is None:
                continue
            corners_list = np.asarray(corners, dtype=float).reshape(-1, 2).tolist()

            marker_id = None
            distance = None
            decoder_confidence = 0.0
            id_valid = False
            if decoded.get("is_valid") and decoded.get("binary_ids"):
                marker_id, distance = self._match_bits(decoded["binary_ids"])
                id_valid = marker_id is not None and distance is not None and distance <= self.hamming_dist
                decoder_confidence = max(0.0, min(1.0, 1.0 - float(distance or 0) / 36.0))

            detector_confidence = _mean_number(
                [
                    roi.get("center_score"),
                    roi.get("center_link_score"),
                    *_as_list(roi.get("corner_scores")),
                ]
            )
            score = float(decoded.get("score", detector_confidence or 0.0)) if decoded.get("is_valid") else detector_confidence
            predictions.append(
                {
                    "id": int(marker_id) if marker_id is not None else None,
                    "id_valid": bool(id_valid),
                    "corners": corners_list,
                    "confidence": score,
                    "detector_confidence": detector_confidence,
                    "decoder_confidence": decoder_confidence,
                    "hamming_distance": int(distance) if distance is not None else None,
                    "candidate_type": "accepted" if decoded.get("is_valid") else "roi",
                }
            )
        return predictions

    def _match_bits(self, bits: list[int]) -> tuple[int | None, int | None]:
        if not len(self.codebook_bits):
            return None, None
        bits_array = np.asarray(bits, dtype=np.int32)
        best_id: int | None = None
        best_distance: int | None = None
        for rotation in self.marker_dict.rotation_set:
            if max(rotation) >= len(bits_array):
                continue
            rotated = bits_array[rotation]
            distances = np.abs(self.codebook_bits - rotated).sum(axis=1)
            idx = int(np.argmin(distances))
            distance = int(distances[idx])
            if best_distance is None or distance < best_distance:
                best_distance = distance
                best_id = int(self.codebook_ids[idx])
        return best_id, best_distance


def _load_generated_frame_paths(dataset_root: Path, manifest_path: Path | None, split: str) -> list[dict[str, Path]]:
    selected_images = _load_manifest_images(manifest_path, split) if manifest_path else None
    frames: list[dict[str, Path]] = []
    for label_path in iter_label_files(dataset_root):
        label_file = load_label_file(label_path)
        for frame in label_file.frames:
            image_path = label_path.parent / frame["image_file"]
            if selected_images is not None and str(image_path.resolve()) not in selected_images:
                continue
            if frame.get("tag_observations") and image_path.exists():
                frames.append({"annotation": label_path, "image": image_path})
    return frames


def _load_manifest_images(manifest_path: Path | None, split: str) -> set[str]:
    if manifest_path is None:
        return set()
    entries = json.loads(manifest_path.read_text(encoding="utf-8"))
    images: set[str] = set()
    for entry in entries:
        if split != "all" and entry.get("split") != split:
            continue
        images.add(str(Path(entry["source_image"]).resolve()))
    return images


def _load_marker_json_frame_paths(dataset_root: Path, annotations_dir: Path | None) -> list[dict[str, Path]]:
    annotation_root = dataset_root if annotations_dir is None else annotations_dir
    if annotations_dir is not None and not annotation_root.is_absolute():
        annotation_root = dataset_root / annotation_root
    frames: list[dict[str, Path]] = []
    for annotation_path in sorted(annotation_root.rglob("*.json")):
        image_path = _find_image_for_annotation(dataset_root, annotation_root, annotation_path)
        if image_path is None:
            continue
        payload = json.loads(annotation_path.read_text(encoding="utf-8"))
        if payload.get("markers"):
            frames.append({"annotation": annotation_path, "image": image_path})
    return frames


def _find_image_for_annotation(root: Path, annotation_root: Path, annotation_path: Path) -> Path | None:
    image_suffixes = (".jpg", ".jpeg", ".png", ".bmp")
    candidates = [annotation_path.with_suffix(suffix) for suffix in image_suffixes]
    if annotation_root != root:
        try:
            rel = annotation_path.relative_to(annotation_root)
            candidates.extend((root / rel).with_suffix(suffix) for suffix in image_suffixes)
        except ValueError:
            pass
    for candidate in candidates:
        if candidate.exists():
            return candidate
    for suffix in image_suffixes:
        matches = list(root.rglob(f"{annotation_path.stem}{suffix}"))
        if matches:
            return matches[0]
    return None


def _percentile(values: list[float], percentile: float) -> float | None:
    finite = sorted(value for value in values if not np.isnan(value))
    if not finite:
        return None
    idx = min(len(finite) - 1, round((percentile / 100.0) * (len(finite) - 1)))
    return finite[idx]


def _mean_number(values: list[Any]) -> float | None:
    nums = [float(value) for value in values if isinstance(value, int | float) and not np.isnan(float(value))]
    return statistics.mean(nums) if nums else None


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list | tuple):
        return list(value)
    return [value]


if __name__ == "__main__":
    raise SystemExit(main())

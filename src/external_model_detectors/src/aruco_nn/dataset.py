"""Dataset helpers for generated ArUco label files."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class CameraInfo:
    width: int
    height: int
    matrix: list[list[float]]
    distortion: list[float] | None


@dataclass(frozen=True)
class LabelFile:
    path: Path
    dataset_id: str
    camera: CameraInfo
    frames: list[dict]


def iter_label_files(dataset_root: Path) -> Iterable[Path]:
    """Yield every labels.json below the dataset root."""
    root_label = dataset_root / "labels.json"
    if root_label.exists():
        yield root_label
    yield from sorted(path for path in dataset_root.glob("*/labels.json") if path != root_label)


def load_label_file(path: Path) -> LabelFile:
    """Load a generated labels.json file."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    camera = payload["camera"]
    return LabelFile(
        path=path,
        dataset_id=payload.get("dataset_id", path.parent.name),
        camera=CameraInfo(
            width=int(camera["width"]),
            height=int(camera["height"]),
            matrix=camera["K"],
            distortion=camera.get("distortion"),
        ),
        frames=list(payload.get("frames", [])),
    )


def stable_split(value: str, val_fraction: float, seed: int) -> str:
    """Return train or val using a deterministic hash."""
    if not 0.0 < val_fraction < 1.0:
        raise ValueError("val_fraction must be between 0 and 1")
    digest = hashlib.sha1(f"{seed}:{value}".encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) / 0xFFFFFFFF
    return "val" if bucket < val_fraction else "train"


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def normalize_bbox(bbox: dict, width: int, height: int) -> tuple[float, float, float, float]:
    """Convert absolute xyxy bbox to normalized YOLO cx, cy, w, h."""
    x_min = clamp(float(bbox["x_min"]), 0.0, float(width - 1))
    y_min = clamp(float(bbox["y_min"]), 0.0, float(height - 1))
    x_max = clamp(float(bbox["x_max"]), 0.0, float(width - 1))
    y_max = clamp(float(bbox["y_max"]), 0.0, float(height - 1))
    box_w = max(0.0, x_max - x_min)
    box_h = max(0.0, y_max - y_min)
    cx = x_min + box_w / 2.0
    cy = y_min + box_h / 2.0
    return cx / width, cy / height, box_w / width, box_h / height


def normalize_point(point: list[float], width: int, height: int) -> tuple[float, float]:
    x = clamp(float(point[0]), 0.0, float(width - 1))
    y = clamp(float(point[1]), 0.0, float(height - 1))
    return x / width, y / height

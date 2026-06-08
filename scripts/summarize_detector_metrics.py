#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from statistics import mean


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize ObjRecInROS detector performance CSV logs.")
    parser.add_argument("--input-dir", default="experiments/live_metrics")
    parser.add_argument("--glob", default="*.csv")
    parser.add_argument("--output-csv", default="experiments/live_metrics/detector_summary.csv")
    parser.add_argument("--skip-first-per-detector", type=int, default=0)
    args = parser.parse_args()

    input_dir = Path(args.input_dir).expanduser()
    rows_by_detector: dict[str, list[dict[str, str]]] = {}
    for path in sorted(input_dir.glob(args.glob)):
        if path.name == Path(args.output_csv).name:
            continue
        with path.open("r", newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                detector = row.get("detector_name") or path.stem
                rows_by_detector.setdefault(detector, []).append(row)

    summary_rows = []
    for detector, rows in sorted(rows_by_detector.items()):
        original_frames = len(rows)
        warmup_skipped = min(max(0, args.skip_first_per_detector), original_frames)
        rows = rows[warmup_skipped:]
        frames = len(rows)
        detections = sum(to_int(row.get("detections_count")) for row in rows)
        decoded = sum(to_int(row.get("decoded_count")) for row in rows)
        matched = sum(1 for row in rows if str(row.get("matched_image", "")).lower() == "true")
        summary_rows.append({
            "detector_name": detector,
            "warmup_rows_skipped": warmup_skipped,
            "frames_processed": frames,
            "detections_count": detections,
            "decoded_count": decoded,
            "matched_timestamp_ratio": fmt(matched / frames if frames else 0.0),
            "mean_detect_ms": fmt(mean_or_nan(values(rows, "avg_detect_ms"))),
            "p95_detect_ms": fmt(p95(values(rows, "avg_detect_ms"))),
            "mean_callback_ms": fmt(mean_or_nan(values(rows, "avg_callback_ms"))),
            "p95_callback_ms": fmt(p95(values(rows, "avg_callback_ms"))),
            "mean_logger_arrival_delta_ms": fmt(mean_or_nan(values(rows, "logger_arrival_delta_ms"))),
            "p95_logger_arrival_delta_ms": fmt(p95(values(rows, "logger_arrival_delta_ms"))),
        })

    output_csv = Path(args.output_csv).expanduser()
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "detector_name",
        "warmup_rows_skipped",
        "frames_processed",
        "detections_count",
        "decoded_count",
        "matched_timestamp_ratio",
        "mean_detect_ms",
        "p95_detect_ms",
        "mean_callback_ms",
        "p95_callback_ms",
        "mean_logger_arrival_delta_ms",
        "p95_logger_arrival_delta_ms",
    ]
    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)

    print_table(summary_rows, fieldnames)
    print(f"wrote {output_csv}")
    return 0


def values(rows: list[dict[str, str]], key: str) -> list[float]:
    vals = []
    for row in rows:
        value = row.get(key, "")
        if value == "":
            continue
        try:
            vals.append(float(value))
        except ValueError:
            pass
    return vals


def p95(vals: list[float]) -> float:
    if not vals:
        return float("nan")
    ordered = sorted(vals)
    idx = min(len(ordered) - 1, max(0, math.ceil(0.95 * len(ordered)) - 1))
    return ordered[idx]


def mean_or_nan(vals: list[float]) -> float:
    return mean(vals) if vals else float("nan")


def fmt(value: float) -> str:
    if value != value:
        return ""
    return f"{value:.3f}"


def to_int(value: str | None) -> int:
    try:
        return int(float(value or 0))
    except ValueError:
        return 0


def print_table(rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    if not rows:
        print("No CSV rows found.")
        return
    widths = {
        field: max(len(field), *(len(str(row.get(field, ""))) for row in rows))
        for field in fieldnames
    }
    print(" | ".join(field.ljust(widths[field]) for field in fieldnames))
    print("-+-".join("-" * widths[field] for field in fieldnames))
    for row in rows:
        print(" | ".join(str(row.get(field, "")).ljust(widths[field]) for field in fieldnames))


if __name__ == "__main__":
    raise SystemExit(main())

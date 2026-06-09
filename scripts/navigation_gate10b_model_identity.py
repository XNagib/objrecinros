#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


EXPECTED_PUBLIC_DETECTOR_SHA256 = "4ca8eaf57fbc20410548083fd49c8755d9a9327f722e52da4a755253e99c5f6f"
EXPECTED_RESEARCH_STABLE_DETECTOR_SHA256 = "6b0a65546f5d761a46679379f11ed19c34d1895bdd530bc7646df6f5bb7f95df"
EXPECTED_DETECTOR_TENSOR_SHA256 = "72516d9e108fb1b773174b5db5e27ba0323492294f7bc23912831e4d224f850f"
EXPECTED_CORNER_REFINER_SHA256 = "8bd4eadc73b9264832709294370ae18f176818d0cc55d9d620af868645234933"


def main() -> int:
    parser = argparse.ArgumentParser(description="Record Gate 10B SUT-ArUcoNet v1 model identity.")
    parser.add_argument(
        "--robot-model-dir",
        default="src/sut_aruconet_detector/models/SUT-ArUcoNet-v1",
        help="Robot-local copied SUT model directory.",
    )
    parser.add_argument(
        "--public-release-model-dir",
        default="../public_release/SUT-ArUcoNet/models/SUT-ArUcoNet-v1",
        help="Canonical public release model directory, if available on this machine.",
    )
    parser.add_argument(
        "--research-stable-model-dir",
        default="../aruco_detection/model_versions/SUT-ArUcoNet-v1.0.0-live-stable",
        help="Detector-project stable model directory, if available on this machine.",
    )
    parser.add_argument(
        "--output-dir",
        default="experiments/navigation_gate_10/live_sut_dry_run",
        help="Gate 10B evidence output directory.",
    )
    args = parser.parse_args()

    repo_root = Path.cwd()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    robot_model_dir = _resolve(repo_root, args.robot_model_dir)
    public_release_model_dir = _resolve(repo_root, args.public_release_model_dir)
    research_stable_model_dir = _resolve(repo_root, args.research_stable_model_dir)

    result: dict[str, Any] = {
        "status": "PASS",
        "failures": [],
        "robot_model_dir": str(robot_model_dir),
        "canonical_public_release_model_dir": str(public_release_model_dir),
        "detector_project_stable_model_dir": str(research_stable_model_dir),
        "expected_identity": {
            "public_detector_file_sha256": EXPECTED_PUBLIC_DETECTOR_SHA256,
            "research_stable_detector_file_sha256": EXPECTED_RESEARCH_STABLE_DETECTOR_SHA256,
            "detector_tensor_sha256": EXPECTED_DETECTOR_TENSOR_SHA256,
            "corner_refiner_file_sha256": EXPECTED_CORNER_REFINER_SHA256,
        },
        "runtime_settings": {
            "dictionary": "4x4_1000",
            "imgsz": 416,
            "conf": 0.25,
            "iou": 0.5,
            "max_hamming": 0,
            "publish_decode_failures": True,
        },
        "robot_model_files": {},
        "public_release_files": {},
        "research_stable_files": {},
        "runtime_files": {},
        "identity_decision": "",
        "notes": [
            "The robot deployment uses the public release checkpoint file.",
            "The detector-project stable checkpoint has a different file hash, but the recorded detector tensor SHA256 is identical.",
            "SUT-ArUcoNet v1 uses a deterministic code decoder in sut_aruconet/decoder.py; no external codebook file is loaded by the ROS node.",
        ],
    }

    if not robot_model_dir.exists():
        _fail(result, f"robot model directory does not exist: {robot_model_dir}")
    else:
        for name in ("detector.pt", "corner_refiner.pt", "model_manifest.json", "provenance_manifest.json"):
            result["robot_model_files"][name] = _file_record(robot_model_dir / name)

    if public_release_model_dir.exists():
        for name in ("detector.pt", "corner_refiner.pt", "model_manifest.json"):
            result["public_release_files"][name] = _file_record(public_release_model_dir / name)
    else:
        result["public_release_files"]["available"] = False

    if research_stable_model_dir.exists():
        for name in ("detector.pt", "corner_refiner.pt", "model_manifest.json", "README.md"):
            result["research_stable_files"][name] = _file_record(research_stable_model_dir / name)
    else:
        result["research_stable_files"]["available"] = False

    runtime_paths = {
        "sut_detector_runtime": Path("src/sut_aruconet_detector/sut_aruconet/detector.py"),
        "sut_decoder_runtime": Path("src/sut_aruconet_detector/sut_aruconet/decoder.py"),
        "sut_geometry_runtime": Path("src/sut_aruconet_detector/sut_aruconet/geometry.py"),
        "ros_detector_node": Path("src/sut_aruconet_detector/sut_aruconet_detector/detector_node.py"),
        "navigator_node": Path("src/room_navigation/room_navigation/room_tag_navigator_node.py"),
        "motion_controller_node": Path("src/room_navigation/room_navigation/room_motion_controller_node.py"),
        "room_config": Path("src/room_navigation/config/rooms.json"),
    }
    for label, relative_path in runtime_paths.items():
        result["runtime_files"][label] = _file_record(repo_root / relative_path)

    manifest = _read_json(robot_model_dir / "model_manifest.json")
    provenance = _read_json(robot_model_dir / "provenance_manifest.json")
    result["model_manifest"] = manifest
    result["provenance_manifest"] = provenance

    robot_detector_sha = _sha_from_record(result["robot_model_files"].get("detector.pt"))
    robot_refiner_sha = _sha_from_record(result["robot_model_files"].get("corner_refiner.pt"))
    manifest_tensor_sha = (
        manifest.get("model_identity", {}).get("model_identity_key", {}).get("detector_tensor_sha256")
        if isinstance(manifest, dict)
        else None
    )
    manifest_research_sha = (
        manifest.get("model_identity", {}).get("equivalent_research_detector_file_sha256")
        if isinstance(manifest, dict)
        else None
    )

    if robot_detector_sha != EXPECTED_PUBLIC_DETECTOR_SHA256:
        _fail(
            result,
            "robot detector.pt does not match the public release deployment file hash "
            f"({robot_detector_sha} != {EXPECTED_PUBLIC_DETECTOR_SHA256})",
        )
    if robot_refiner_sha != EXPECTED_CORNER_REFINER_SHA256:
        _fail(
            result,
            "robot corner_refiner.pt does not match expected hash "
            f"({robot_refiner_sha} != {EXPECTED_CORNER_REFINER_SHA256})",
        )
    if manifest_tensor_sha != EXPECTED_DETECTOR_TENSOR_SHA256:
        _fail(
            result,
            "model manifest detector tensor identity does not match expected stable tensor hash "
            f"({manifest_tensor_sha} != {EXPECTED_DETECTOR_TENSOR_SHA256})",
        )
    if manifest_research_sha != EXPECTED_RESEARCH_STABLE_DETECTOR_SHA256:
        _fail(
            result,
            "model manifest equivalent research detector hash does not match stable detector hash "
            f"({manifest_research_sha} != {EXPECTED_RESEARCH_STABLE_DETECTOR_SHA256})",
        )

    public_detector_sha = _sha_from_record(result["public_release_files"].get("detector.pt"))
    if public_detector_sha is not None and public_detector_sha != robot_detector_sha:
        _fail(result, "robot detector.pt differs from available public release detector.pt")

    research_detector_sha = _sha_from_record(result["research_stable_files"].get("detector.pt"))
    if research_detector_sha is not None and research_detector_sha != EXPECTED_RESEARCH_STABLE_DETECTOR_SHA256:
        _fail(result, "available detector-project stable detector.pt does not match expected stable hash")

    if result["failures"]:
        result["status"] = "FAIL"
        result["identity_decision"] = "STOP: SUT-ArUcoNet v1 model identity does not match the recorded release/stable identity."
    else:
        result["identity_decision"] = (
            "PASS: robot node uses the public release SUT-ArUcoNet v1 deployment model. "
            "The manifest records equivalence to the detector-project stable checkpoint by tensor SHA256."
        )

    output_path = output_dir / "model_identity.json"
    output_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


def _resolve(repo_root: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return (repo_root / path).resolve()


def _file_record(path: Path) -> dict[str, Any]:
    record: dict[str, Any] = {
        "path": str(path),
        "exists": path.exists(),
    }
    if path.exists() and path.is_file():
        record.update({
            "size_bytes": path.stat().st_size,
            "sha256": _sha256(path),
        })
    return record


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def _sha_from_record(record: Any) -> str | None:
    if not isinstance(record, dict):
        return None
    value = record.get("sha256")
    return str(value).lower() if value else None


def _fail(result: dict[str, Any], message: str) -> None:
    result.setdefault("failures", []).append(message)


if __name__ == "__main__":
    raise SystemExit(main())

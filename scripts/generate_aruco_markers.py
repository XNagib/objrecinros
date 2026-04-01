#!/usr/bin/env python3
import argparse
from pathlib import Path
import cv2


def main():
    parser = argparse.ArgumentParser(description="Generate ArUco markers")
    parser.add_argument("--dictionary", default="DICT_4X4_100", help="OpenCV aruco dictionary name")
    parser.add_argument("--ids", nargs="+", type=int, default=[1, 2, 3, 10, 25], help="Marker IDs")
    parser.add_argument("--size", type=int, default=600, help="Marker image size in pixels")
    parser.add_argument("--border-bits", type=int, default=1, help="Marker border bits")
    parser.add_argument("--out-dir", default="markers/generated", help="Output directory")
    args = parser.parse_args()

    if not hasattr(cv2, "aruco"):
        raise RuntimeError("OpenCV ArUco module is not available")

    if not hasattr(cv2.aruco, args.dictionary):
        raise ValueError(f"Unknown dictionary: {args.dictionary}")

    dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, args.dictionary))

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for marker_id in args.ids:
        path = out_dir / f"{args.dictionary}_id{marker_id}_{args.size}px.png"

        try:
            image = cv2.aruco.generateImageMarker(dictionary, marker_id, args.size, borderBits=args.border_bits)
        except AttributeError:
            image = cv2.aruco.drawMarker(dictionary, marker_id, args.size)

        cv2.imwrite(str(path), image)
        print(f"Saved {path}")


if __name__ == "__main__":
    main()
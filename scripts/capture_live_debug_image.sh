#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 4 ]; then
  echo "usage: $0 PACKAGE LAUNCH_FILE DEBUG_TOPIC OUTPUT_PNG [launch args...]" >&2
  exit 2
fi

package="$1"
launch_file="$2"
debug_topic="$3"
output_png="$4"
shift 4

log_file="/tmp/objrec_capture_${package}_${launch_file}.log"

ros2 launch "$package" "$launch_file" "$@" >"$log_file" 2>&1 &
launch_pid=$!

cleanup() {
  kill "$launch_pid" >/dev/null 2>&1 || true
  wait "$launch_pid" >/dev/null 2>&1 || true
}
trap cleanup EXIT

sleep "${STARTUP_WAIT_SEC:-5}"
python scripts/save_ros_image_once.py \
  --topic "$debug_topic" \
  --output "$output_png" \
  --timeout-sec "${CAPTURE_TIMEOUT_SEC:-30}"

echo "capture log: $log_file"

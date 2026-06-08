#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 4 ]; then
  echo "usage: $0 BAG_DIR PACKAGE LAUNCH_FILE STARTUP_WAIT_SEC [launch args...]" >&2
  exit 2
fi

bag_dir="$1"
package="$2"
launch_file="$3"
startup_wait_sec="$4"
shift 4

bag_topic="/camera/color/image_raw_bag"
log_prefix="/tmp/objrec_bag_${package}_${launch_file}"

ros2 launch "$package" "$launch_file" image_topic:="$bag_topic" "$@" >"${log_prefix}_launch.log" 2>&1 &
launch_pid=$!

cleanup() {
  kill "$launch_pid" >/dev/null 2>&1 || true
  wait "$launch_pid" >/dev/null 2>&1 || true
}
trap cleanup EXIT

sleep "$startup_wait_sec"
ros2 bag play "$bag_dir" --remap /camera/color/image_raw:="$bag_topic" >"${log_prefix}_play.log" 2>&1
sleep 2

echo "launch log: ${log_prefix}_launch.log"
echo "play log: ${log_prefix}_play.log"

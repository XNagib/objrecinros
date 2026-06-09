# Navigation Gate 12B Notes

Gate 12B audited the final RGB-only camera load before physical tag approach. The robot did not run autonomous navigation, and no real `/cmd_vel` publisher was used.

## Runtime

Only the RGB camera bridge was started in the Pi camera graph:

```bash
ros2 launch camera_bridge camera_rgb.launch.py device_index:=0 width:=640 height:=480 fps:=1.0
```

During the camera run, the Pi camera graph contained only:

```text
/rgb_camera_node
```

The camera graph topics were:

```text
/camera/color/camera_info
/camera/color/image_raw
/parameter_events
/rosout
```

The following topics were absent:

```text
/camera/depth/image_raw
/camera/depth/camera_info
/camera/depth/points
/camera/ir/image_raw
/camera/depth_registered/points
```

No OpenNI, NiViewer, SimpleRead, `test_astra_depth`, or `orbbec_openni` process was present on the host or in the Pi container.

## Camera Rate

`ros2 topic hz /camera/color/image_raw` ended at:

```text
average rate: 0.977 Hz
min interval: 0.874 s
max interval: 3.000 s
window: 90
```

There was one early 3 s interval in the `ros2 topic hz` window. The laptop SUT detector still logged 30-frame increments about every 30 s under load, up to frame 150, so the RGB stream was usable under the laptop-detector load. Gate 13 should still repeat a short camera preflight immediately before any physical motion.

## Laptop Detector Load

The laptop SUT detector ran for the 180 s load window using CUDA:

```text
actual_torch_device=cuda:0
gpu=NVIDIA GeForce RTX 5060 Laptop GPU
imgsz=416, conf=0.25, iou=0.5, max_hamming=0
image_reliability=reliable, image_queue_depth=3
```

No marker was in view, so the detector published empty detection arrays. This was acceptable for a camera/power load audit.

The detector log ends with `ExternalShutdownException` because the audit used `timeout` to stop the detector after the load window.

## Power And USB

Pi power stayed healthy:

```text
before: throttled=0x0, temp=64.2'C
during: throttled=0x0, temp=66.4'C
after:  throttled=0x0, temp=63.1'C
```

USB devices during the run:

```text
2bc5:0403 Orbbec Astra Pro
2bc5:0501 Orbbec Astra Pro HD Camera
```

The UVC RGB camera used `uvcvideo`. The Orbbec depth device was present physically but had no active driver in `lsusb -t`, no depth process, and no depth ROS topic.

`dmesg` before/after comparison was empty for the filtered power/USB/camera lines, so no new USB reset, camera disconnect, or undervoltage line appeared during the audit. The dmesg files still contain boot-time USB enumeration lines; those are not new during the Gate 12B run.

## Motion Safety

Create 3 `/cmd_vel` was checked over the USB-C DDS graph:

```text
Publisher count: 0
Subscription count: 1
Node name: motion_control
```

No real `/cmd_vel` command was published.

## Decision

Gate 12B passes with a minor FPS caveat. RGB-only camera operation is confirmed, depth/IR/pointcloud topics are absent, Pi power remained healthy, and no USB reset/disconnect appeared during the audit.

Gate 13 tag approach can proceed only after a fresh preflight confirms:

```text
throttled=0x0
/camera/color/image_raw near 1 Hz
no depth/IR/pointcloud topics
/cmd_vel publisher count is exactly the intended gated controller only
operator supervision and power cutoff available
```

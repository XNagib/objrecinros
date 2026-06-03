# Orbbec Astra OpenNI Depth Notes

These notes preserve the recovered depth-camera work from the Raspberry Pi.

## Hardware And SDK

- Camera: Orbbec Astra Pro NL
- Host: Raspberry Pi 5
- Recovered SDK archive: `OpenNI_2.3.0.86_202210111155_4c8f5aa4_beta6_a311d_arm64.zip`
- Recovered unpacked SDK folder: `orbbec_openni/`

The SDK archive and unpacked SDK are stored outside the source repository under the recovery intake folder because they are large third-party binary artifacts.

## What Worked

The Orbbec/OpenNI runtime was installed and tested on the Pi host. The recovered project summary records that:

- udev rules were installed.
- SDK sample folders and binaries were inspected.
- `NiViewer` was made executable and launched.
- `NiViewer` successfully showed that the depth camera and OpenNI runtime path worked on the Pi host.

This proves host-level depth access through the vendor OpenNI stack.

## Python OpenCV Experiment

Two recovered scripts are kept under `experiments/depth_openni/`:

```text
experiments/depth_openni/test_astra_depth_view.py
experiments/depth_openni/test_astra_depth_save.py
```

Both attempt to open the depth stream through:

```python
cv2.VideoCapture(cv2.CAP_OPENNI2_ASTRA)
```

The summary records that this OpenCV path returned `Opened: False`. The conclusion was that the camera and OpenNI runtime worked, but the installed Python OpenCV build likely did not include the needed OpenNI backend support.

## Design Decision

The project should not implement a low-level depth driver from scratch. The next depth-integration step should use a ROS 2 OpenNI-compatible driver or vendor-supported ROS wrapper to publish standard topics:

```text
/camera/depth/image_raw
/camera/depth/camera_info
```

Point cloud generation should then use standard ROS processing components, with RGB and depth synchronized by timestamps and message filters.

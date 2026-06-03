import cv2
import numpy as np

cap = cv2.VideoCapture(cv2.CAP_OPENNI2_ASTRA)
print("Opened:", cap.isOpened())

if not cap.isOpened():
    raise SystemExit("Failed to open Astra depth stream")

if not cap.grab():
    raise SystemExit("Grab failed")

ok_depth, depth = cap.retrieve(None, cv2.CAP_OPENNI_DEPTH_MAP)
print("Depth ok:", ok_depth)

if not ok_depth or depth is None:
    raise SystemExit("Depth retrieve failed")

depth_f = depth.astype(np.float32)
depth_f[depth_f == 0] = np.nan

maxv = np.nanpercentile(depth_f, 99) if np.isfinite(depth_f).any() else 1.0
preview = np.nan_to_num(depth_f, nan=0.0)
preview = np.clip(preview / max(maxv, 1.0) * 255.0, 0, 255).astype(np.uint8)
color_preview = cv2.applyColorMap(preview, cv2.COLORMAP_JET)

cv2.imwrite("depth_preview.png", color_preview)
print("Saved depth_preview.png")
print("Shape:", depth.shape, "dtype:", depth.dtype, "min:", int(np.nanmin(depth_f)), "max:", int(np.nanmax(depth_f)))

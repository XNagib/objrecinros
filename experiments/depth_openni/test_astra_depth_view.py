import cv2
import numpy as np

cap = cv2.VideoCapture(cv2.CAP_OPENNI2_ASTRA)
print("Opened:", cap.isOpened())

if not cap.isOpened():
    raise SystemExit("Failed to open Astra depth stream")

while True:
    if not cap.grab():
        print("Grab failed")
        continue

    ok_depth, depth = cap.retrieve(None, cv2.CAP_OPENNI_DEPTH_MAP)
    if not ok_depth or depth is None:
        print("Depth retrieve failed")
        continue

    # depth is uint16 in mm
    depth_f = depth.astype(np.float32)

    # ignore zeros
    depth_f[depth_f == 0] = np.nan

    # normalize for display
    maxv = np.nanpercentile(depth_f, 99) if np.isfinite(depth_f).any() else 1.0
    preview = np.nan_to_num(depth_f, nan=0.0)
    preview = np.clip(preview / max(maxv, 1.0) * 255.0, 0, 255).astype(np.uint8)

    # optional colormap
    color_preview = cv2.applyColorMap(preview, cv2.COLORMAP_JET)

    cv2.imshow("Astra Depth Preview", color_preview)

    key = cv2.waitKey(1) & 0xFF
    if key == ord("s"):
        cv2.imwrite("depth_preview.png", color_preview)
        print("Saved depth_preview.png")
    elif key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()

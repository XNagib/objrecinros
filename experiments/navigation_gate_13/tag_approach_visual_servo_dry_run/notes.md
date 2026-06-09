# Navigation Gate 13A Notes

Gate 13A passed as a dry-run only gate. No real `/cmd_vel` publisher from this test was observed, and the controller output stayed on `/gate13a/cmd_vel_proposed_test` plus `/gate13a/cmd_vel_safe_test`.

The SUT-ArUcoNet v1 model identity matches the public release copy. The active detector used the thesis-stable settings: `imgsz=416`, `conf=0.25`, `iou=0.5`, `max_hamming=0`, `dictionary=4x4_1000`.

Live visual-servo evidence:

- No marker: proposed stop/zero.
- Target 826 left: positive `angular.z`, zero linear.
- Target 826 right: negative `angular.z`, zero linear.
- Target 826 centered far: `linear.x=0.05`, zero angular.
- Target 826 centered near: zero linear and zero angular after calibrating `stop_area_ratio=0.0065`.

The steering convention is `center_error_px = center_x - image_center_x`. Negative error means the tag is left of center and the controller proposes positive `angular.z`; positive error means the tag is right of center and the controller proposes negative `angular.z`.

Forward approach to undecoded markers remains disabled. Undecoded candidates are center-only by default. A pure live undecoded-only candidate was not observed in this gate, but synthetic undecoded centering passed.

The safety gate was verified synthetically for clear, blocked, warning, stale, and timeout states. In the live robot graph the safe output stayed zero because the Create 3 safety state was not clear for motion; this is acceptable for Gate 13A because the gate is dry-run only.

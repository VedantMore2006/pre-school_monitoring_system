# Day 10 Final Summary — OpenVINO INT8, Static Geometry Cache & 70%–93% Local CPU Reduction

## 1. What We Built Today
1. **`requirements.txt`** ([requirements.txt](file:///home/vedant/pre-school_monitoring_system/requirements.txt)): Added core runtime dependencies (`ultralytics`, `lapx`, `opencv-python`, `numpy`, `torch`, `fpdf2`, `fastapi`, `uvicorn[standard]`, `python-multipart`).
2. **Containment Deduplication & False-Positive Filtering** ([tracker.py](file:///home/vedant/pre-school_monitoring_system/preschool_monitor/tracker.py), [pipeline.py](file:///home/vedant/pre-school_monitoring_system/preschool_monitor/pipeline.py)):
   - Added `contain < 0.55` check in `deduplicate_detections` (`iou_thresh=0.30`) and raised `conf=0.14` to suppress duplicate/stacked boxes and non-human false positives.
3. **Low-RAM `float16` + Cached Static Geometry** ([calibrator.py](file:///home/vedant/pre-school_monitoring_system/static_geometry_engine/calibrator.py)):
   - Added `load_or_calibrate()` saving `.npz` caches in `static_cache/` with `(width, height, rotate_code)` validation.
4. **Intel CPU Optimization (`OpenVINO INT8`)** ([pipeline.py](file:///home/vedant/pre-school_monitoring_system/preschool_monitor/pipeline.py)):
   - Exported `yolov8s-pose_int8_openvino_model/` (`11.7 MB`) and `yolo11n-pose_int8_openvino_model/` (`3.5 MB`).
   - Added `max_workers=1` on CPU, dynamic resolution-matched `imgsz`, and `back_enhancer` every `45` frames.

---

## 2. Local CPU Benchmark (`super_fast` Mode, Intel Core i5-10210U)

| Metric | `test_video1.mp4` (`PyTorch → v8s INT8 → 11n INT8`) | `test_video6.mkv` (`PyTorch → v8s INT8 → 11n INT8`) |
|---|---|---|
| **`actual_fps`** | `0.81 → 1.59 →` **`5.82 FPS`** (`7.2×`) | `0.94 → 2.35 →` **`4.66 FPS`** (`5.0×`) |
| **`cpu_time_sec`** | `4509.3s → 1437.5s →` **`327.0s`** (`-92.7%`) | `6696.3s → 1952.3s →` **`753.7s`** (`-88.7%`) |
| **`wall_time_sec`** | `753.6s → 402.4s →` **`118.0s`** | `1222.2s → 507.0s →` **`273.5s`** |
| **`peak_rss_mb`** | `1229.0 MB →` **`1017.4 MB`** (`13.3%`) | `758.5 MB →` **`662.5 MB`** (`8.6%`) |
| **Median Kids (Max)** | `26 (33) → 27 (34) →` **`22 (31)`** | `18 (25) → 19 (26) →` **`18 (26)`** |
| **Adult Presence %** | `0.0% → 0.0%` | `32.0% → 31.9%` |

## 3. Honest Limitations & Next Step (Day 11)
- Raising `conf=0.14` and switching to `yolo11n-pose INT8` trimmed some low-confidence seated kids (`26 → 22` on Clip 1; `23 → 18` on Clip 6) and teacher presence (`71.4% → 31.9%` on Clip 6).
- **Day 11**: Recover those dropped detections (especially stationary teachers & seated back-row kids) while maintaining the same low CPU usage.

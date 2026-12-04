# Day 9 Final Summary — Static-First Geometry Engine, 3-Mode Pipeline & 50%–65% CPU Reduction

## 1. What We Built Today
1. **Standalone `static_geometry_engine/` Package**:
   - `calibrator.py`: Lighting-invariant 450-frame calibration (`CALIB_FRAMES = 450`, `dynamic_diff_thresh = 0.45`, `rotate_code` support).
   - `validator.py`: `EdgeBumpValidator` with Back-Zone `CLAHE(2.0) + Blur(3,3) + Canny(15,45)` and `(11, 11)` **Contour Infill** (eliminating hollow torso holes).
   - `cropper.py` & `cli.py`: Asymmetric margin expansion (`+25%` L/R/top, `+75%` bottom) + standalone 7-clip verification.
2. **3-Mode Pipeline + Custom Flags & RAM Profiling** ([pipeline.py](file:///home/vedant/pre-school_monitoring_system/preschool_monitor/pipeline.py)):
   - `super_fast` (JSON + PDF only), `balanced` *(default: JSON + PDF + `_annotated.mp4`)*, and `debug` (all views including `_static_vs_dynamic.mp4`).
   - Added `ram_metrics` (`device_total_ram_mb`, `peak_rss_mb`, `spike_events`) and fixed `imgsz=1088` stride warning.
3. **Experimentation Docs**:
   - [STATIC_GEOMETRY_CALIBRATION_SPEC.md](file:///home/vedant/pre-school_monitoring_system/docs/experimentation/STATIC_GEOMETRY_CALIBRATION_SPEC.md)
   - [EDGE_DETECTION_RESEARCH.md](file:///home/vedant/pre-school_monitoring_system/docs/experimentation/EDGE_DETECTION_RESEARCH.md)

---

## 2. Day 7 → Day 9 Benchmark (`test_video1.mp4` & `test_video6.mkv`)

| Metric | `test_video1.mp4` (Day 7 → Day 9) | `test_video6.mkv` (Day 7 → Day 9) |
|---|---|---|
| **`cpu_time_sec`** | `282.45s` → **`100.11s`** (**`-64.6%`**) | `411.72s` → **`207.28s`** (**`-49.7%`**) |
| **`wall_time_sec`** | `179.92s` → **`98.31s`** (**`-45.4%`**) | `349.81s` → **`203.26s`** (**`-41.9%`**) |
| **`processing_fps`** | `3.3` → **`6.0 FPS`** | `3.2` → **`5.5 FPS`** |
| **`visual_io_overhead_percent`** | `34.5%` → **`12.9%`** | `35.1%` → **`12.8%`** |
| **`avg_static_ignored_percent`** | **`58.0%`** | **`74.9%`** |
| **Median Kids** | `26` → **`32`** (`max: 34 → 41`) | `23` → **`28`** (`max: 32 → 38`) |
| **False Adults (Clip 1)** | `15.8%` → **`0.0%`** | — |

*(Honest note: `test_video6.mkv` `active_adult_presence_percent` dipped `71.4% → 49.2%` when the teacher stood still against the wall.)*

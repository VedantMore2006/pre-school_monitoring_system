# Day 12 Final Summary — 300-Frame Classroom INT8 Calibration, 8S/8N/26N Benchmark & YOLOv8n-Pose Lock-In

## 1. What We Built & Experimented Today
1. **Orange-Black UI & Executive Business Rules** ([style.css](file:///home/vedant/pre-school_monitoring_system/style.css), [pipeline.py](file:///home/vedant/pre-school_monitoring_system/preschool_monitor/pipeline.py), [pdf_report.py](file:///home/vedant/pre-school_monitoring_system/preschool_monitor/pdf_report.py)):
   - Applied `#09090b` / `#f97316` Orange-Black theme.
   - Added **Exit / Re-Entry & Same-Desk Return** tracking (`went_out_count`, `came_back_count`, `same_desk_returns`, `returned_ids`) in JSON & PDF reports.
2. **Codebase Cleanup**:
   - Removed unused `attire_classifier.py` and `static_dynamic.py`, disabled disk crops in `super_fast`, removed `active_trails` (`1,449 → 1,304` lines).
   - Fixed `test_video4.webm` AV1 calibration path (`decoded_path`).
3. **300-Frame Classroom `INT8` Calibration & 3-Model Benchmark**:
   - Extracted 300 real classroom frames (`/tmp/classroom_calib/`) to calibrate `yolov8n-pose_int8_openvino_model/` (`3.5 MB`) and `yolo26n-pose_int8_openvino_model/` (`3.7 MB`).
   - Plotted comparison chart: [day12_model_comparison_chart.png](file:///home/vedant/pre-school_monitoring_system/demos/day12_model_comparison_chart.png).
   - **Locked In**: **`yolov8n-pose_int8_openvino_model`** as the default CPU model (`~2×` faster than `8S` at `6.27–6.35 FPS` with `28–29 / 21` median kids).

---

## 2. Complete Benchmark Figures (`test_video1.mp4` & `test_video6.mkv`)

| Model & Config | V1 Med (Max) | V1 False Adult % | V6 Med (Max) | V6 Adult % | FPS (V1 / V6) | CPU Time (V1 / V6) |
|---|---:|---:|---:|---:|---:|---:|
| **8S** (`yolov8s-pose INT8`) | `30 (39)` | `0.0%` | `22 (28)` | `76.0%` | `3.33 / 2.96` | `621.2s / 1307.9s` |
| **8N** (`yolov8n-pose INT8`, 4 COCO) | `29 (35)` | `9.8%` | `21 (28)` | `69.6%` | `6.35 / 5.50` | `302.1s / 651.6s` |
| **8N** (`yolov8n-pose INT8`, 300f) | `28 (35)` | `9.2%` | `21 (29)` | `60.8%` | `6.27 / 5.63` | `302.7s / 636.4s` |
| **26N** (`yolo26n-pose INT8`, 4 COCO) | `23 (31)` | `0.0%` | `20 (27)` | `43.2%` | `6.42 / 5.58` | `303.6s / 654.6s` |
| **26N** (`yolo26n-pose INT8`, 300f) | `23 (32)` | `0.0%` | `18 (26)` | `52.7%` | `6.36 / 5.61` | `305.3s / 652.4s` |
| **26N** (`300f`, `conf=0.06` V1 only) | `23 (33)` | `0.0%` | — | — | `6.38 / —` | `307.9s / —` |

## 3. Next Step (Day 13)
- Tighten `PerspectiveRoleClassifier` (`1.45× → 1.55×`) to eliminate `8N`'s `9.2%` false adults on `test_video1.mp4`, and prepare `8S → 8N` Knowledge Distillation (auto-labeling 500+ classroom frames on Colab to fine-tune `yolov8n-pose.pt`).

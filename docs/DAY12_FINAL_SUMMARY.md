# Day 12 Final Summary — Knowledge Distillation Experiments (`8S -> 8N`) & Locking `YOLOv8s-Pose INT8`

## 1. Decision: Lock `models/yolov8s-pose_int8_openvino_model` (`8S`)
After testing heuristic tuning (`M1+M2`), 1-class distillation, and 2-class distillation on `yolov8n-pose` (`8N`), we locked **`models/yolov8s-pose_int8_openvino_model`** as our default CPU model because it delivers the cleanest, highest-accuracy detections with **zero false-adult trade-off**.

---

## 2. Complete Day 12 Experiment Figures (`test_video1.mp4` & `test_video6.mkv`)

| Experiment | V1 Med (Max) | V1 False Adult % | V6 Med (Max) | V6 Teacher % | FPS (V1 / V6) | CPU Time (V1 / V6) |
|---|---:|---:|---:|---:|---:|---:|
| **`8S` (`yolov8s-pose INT8`, Locked)** | **`30 (39)`** | **`0.0%`** | **`22 (28)`** | **`76.0%`** | `3.33 / 2.96` | `621.2s / 1307.9s` |
| **`8N` Method 1+2 (`1.55×`, `conf=0.09`, `be%10`)** | `28 (36)` | `9.7%` | `21 (29)` | `56.0%` | `5.67 / 5.32` | `324.3s / 661.2s` |
| **`8N` 1-Class Distilled (`conf=0.20`)** | `30 (35)` | `0.0%` | `22 (26)` | `24.8%` | `5.67 / 5.36` | `323.4s / 652.8s` |
| **`8N` 1-Class Distilled (`conf=0.12`)** | `33 (39)` | `0.0%` | `23 (28)` | `30.9%` | `4.85 / 5.56` | `371.1s / 642.8s` |
| **`8N` 2-Class Distilled (`0:kid, 1:adult`, `2×` adult)** | `28 (34)` | `94.9%` | `21 (27)` | **`77.7%`** | `6.04 / 4.76` | `315.1s / 737.6s` |

---

## 3. Repository Cleanup Completed Today
- Moved research docs (`GROUND_TRUTH_BASELINE.md`, `MENTOR_BRIEF_TECHNICAL_CHALLENGES.md`, `PENDING_DECISIONS.md`) → `docs/`.
- Moved one-off scripts (`benchmark_models.py`, `local_geometry_experiment.py`, `download_weights.py`) → `extra/`.
- Moved all `.pt` and OpenVINO model directories → `models/`.
- Automated 4th code cell in `colab_backend.ipynb`.

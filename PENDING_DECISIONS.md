# Pending Architecture & Engineering Decisions

This file tracks open decisions that are intentionally on hold so we can revisit them with full context.

---

## 1. Final Model Architecture Selection (Day 8 Benchmark) — **STATUS: RESOLVED (`yolov8s-pose.pt`)**

* **Context**: Benchmarked 5 architectures (`yolov8s-pose`, `yolo11s-pose`, `yolo26s-pose`, `yolov9s`, `rtdetr-l`; `mediapipe` skipped due to `mp.solutions` removal) on `test_video1.mp4` and `test_video6.mkv` using `benchmark_models.py`.
* **Source Data**: [all_testing/day8_benchmark/benchmark_results.json](file:///home/vedant/pre-school_monitoring_system/all_testing/day8_benchmark/benchmark_results.json)

### Statistical Comparison

| Model | V1 Med (Max) | V6 Med (Max) | V1 False Adult % | V6 Adult % | Mean Actual FPS | Mean Ideal Core FPS | Mean Overhead % |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`yolov8s_pose`** *(Baseline)* | 26 (34) | 23 (32) | 15.8% | **71.4%** | 5.78 | 9.77 | 40.8% |
| **`yolo11s_pose`** | 20 (31) | 18 (30) | **0.0%** | 61.0% | **5.91** | **10.06** | 41.2% |
| **`yolo26s_pose`** | 22 (32) | 19 (28) | **0.0%** | 41.1% | 5.75 | 9.65 | 40.5% |
| **`yolov9s`** *(Box-only)* | **26 (40)** | **26 (35)** | **0.0%** | 32.1% | 5.20 | 8.21 | 36.8% |
| **`rtdetr_l`** *(Box-only)* | 42 (60) | 34 (48) | **0.0%** | 44.1% | 3.23 | 4.25 | 23.9% |

### Options on the Table
1. **`yolov9s` (Best Overall Balance — Box-only)**:
   - **Pros**: Highest consistent student recall (`26` median on both clips), `0.0%` false adults on `test_video1.mp4`, solid speed (`5.20` Actual / `8.21` Ideal FPS).
   - **Cons**: No 17 pose keypoints (falls back to box aspect ratio for `Seated` vs `Stand`), lower `test_video6` adult recall (`32.1%`).
2. **`yolov8s-pose.pt` (Best Pose + Adult Recall)**:
   - **Pros**: Full 17 pose keypoints, high student recall (`26` / `23`), highest `test_video6` adult recall (`71.4%`).
   - **Cons**: `15.8%` false adult flips on `test_video1.mp4`.
3. **`yolo11s-pose.pt` (Fastest Pose + Clean Adults)**:
   - **Pros**: Fastest (`5.91` Actual / `10.06` Ideal FPS), `0.0%` false adults on `test_video1.mp4`, `61.0%` adult recall on `test_video6`.
   - **Cons**: Drops ~5–6 back-row students in median recall (`20` / `18`).

### Eliminated
- **`rtdetr_l`**: Over-counts (`42`–`60` kids) and slowest (`3.23` Actual FPS).
- **`yolo26s_pose`**: Dominated by `yolo11s_pose` (slightly slower and lower `test_video6` adult recall).

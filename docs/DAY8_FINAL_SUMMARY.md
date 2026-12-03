# Day 8 Final Summary — Multi-Model Benchmark & Static-First Geometry Discovery

## 1. Original Goal vs. Discovery
- **Original Goal**: Benchmark 5 detection architectures (`YOLOv8s-Pose`, `YOLO11s-Pose`, `YOLO26s-Pose`, `YOLOv9s`, `RT-DETR-L`) and add CPU/FPS stage-breakdown formulas.
- **Key Discovery**: Swapping detector models alone did not solve low-resolution vanishing-point recall. Instead, **Static-First Geometry Calibration** (subtracting the static room over 500 frames) isolates the **7.0%–15.9%** dynamic area at **93.5–102.0 CPU FPS**, giving *any* detector clean, clutter-free regions.

## 2. Multi-Model Benchmark (`test_video1.mp4` & `test_video6.mkv`)
- **`YOLOv8s-Pose` (Locked-in Default)**: `26` / `23` median kids, `5.44–6.12` Actual FPS (`9.12–10.41` Ideal Core FPS), `15.8%` false adults on Clip 1, `71.4%` adult presence on Clip 6.
- **`YOLO11s-Pose`**: `20` / `18` median kids, `5.54–6.28` Actual FPS, `0.0%` false adults.
- **`YOLO26s-Pose`**: `22` / `19` median kids, `5.41–6.08` Actual FPS, `0.0%` false adults.
- **`YOLOv9s`**: `26` / `26` median kids, `4.87–5.52` Actual FPS, `0.0%` false adults.
- **`RT-DETR-L`**: `42` / `34` median kids (over-counting), `3.03–3.43` Actual FPS.

## 3. Static-First Geometry Calibration (Local CPU)
- **500-Frame Calibration**:
  - `test_video1.mp4`: **`84.1%` static ignored**, **`15.9%` dynamic**, **`102.0 CPU FPS`** (`5.77s` for 589 frames).
  - `test_video6.mkv`: **`93.0%` static ignored**, **`7.0%` dynamic**, **`93.5 CPU FPS`** (`11.87s` for 1,109 frames).
- **500 vs. 1000 Frames**: `< 0.62%` dynamic-panel difference (`0.06%` on Clip 6), confirming **500 frames** is optimal.

## 4. Next Step (Day 9)
- Feed upscaled dynamic crops from Static-First Geometry into `yolov8s-pose.pt` and remove unnecessary multi-writer overhead in backend mode.

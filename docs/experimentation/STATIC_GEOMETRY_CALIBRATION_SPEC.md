# Static-First Geometry Calibration Specification

This document records the empirically derived calibration constants, thresholds, and parameters from our local CPU experimentation (`local_geometry_experiment.py`), prior to integration into `preschool_monitor`.

---

## 1. Locked Calibration Constant: `CALIB_FRAMES = 450`

### Why `450` Frames?
1. **Eliminates "Briefly-Still Student" Bias**: At `N=50`–`150`, students who sit still for 2–5 seconds are mistakenly classified as part of the static room. By `N=450`, almost every student has shifted at least once, leaving only true static geometry (walls, ceiling, empty desks).
2. **Diminishing Returns Beyond `450`**: Across all 6 decodable test clips, the `450 → 500` delta is consistently **< 1.0%** (`0.00%` to `-0.98%`), and on `test_video7.mkv` it is **`-0.08%`** while `N=500` takes **`27.41s`** vs **`4.06s`** at `N=450` (~6.7× slower).
3. **Extra Margin Over `400`**: Choosing `450` over `400` provides an extra 50-frame safety margin for slower-moving classrooms with minimal extra compute.

---

## 2. Exact Parameters & Thresholds

| Parameter | Value | Purpose |
|---|---|---|
| `CALIB_FRAMES` | `450` | Number of frames sampled for one-time static room calibration |
| `GAUSSIAN_BLUR_KERNEL` | `(5, 5)` | Suppresses CCTV compression grain before gradient extraction |
| `SOBEL_KSIZE` | `3` | Computes horizontal (`gx`) and vertical (`gy`) structural edges |
| `GRAD_CLIP_MAX` | `8.0` | Caps normalized gradient magnitude (`mag / (mean(mag) + 1e-5)`) for lighting invariance |
| `STATIC_STD_THRESH` | `0.45` | Pixels with `std(grad) < 0.45` across 450 frames are marked static geometry |
| `DYNAMIC_DIFF_THRESH` | `0.85` | Per-frame `abs(grad - static_grad_median) > 0.85` marks non-static regions |
| `MORPH_KERNEL` | `(5, 5)` Ellipse | `MORPH_OPEN` (1 iter) + `dilate` (2 iters) to clean noise and merge nearby dynamic pixels |

---

## 3. Empirical `50 → 500` Sweep Results (6 Decodable Clips)

*(Note: `test_video4.webm` was skipped because it is AV1-encoded and not directly decodable by OpenCV without ffmpeg.)*

| Clip | `N=50` | `N=150` | `N=300` | `N=400` | `N=450` | `N=500` | `450→500` Delta |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`test_video1.mp4`** | `73.53%` | `67.48%` | `64.89%` | `59.34%` | `58.19%` | `57.55%` | `-0.64%` |
| **`test_video2.webm`** *(219f max)* | `93.78%` | `89.85%` | `88.94%` | `88.94%` | `88.94%` | `88.94%` | `0.00%` |
| **`test_video3.mkv`** | `90.32%` | `86.22%` | `81.40%` | `78.54%` | `78.07%` | `77.70%` | `-0.37%` |
| **`test_video5.webm`** | `79.60%` | `70.99%` | `63.82%` | `59.39%` | `57.83%` | `56.85%` | `-0.98%` |
| **`test_video6.mkv`** | `87.22%` | `79.69%` | `75.63%` | `73.64%` | `72.64%` | `72.05%` | `-0.59%` |
| **`test_video7.mkv`** | `80.37%` | `76.62%` | `72.83%` | `71.38%` | `70.93%` | `70.85%` | `-0.08%` |

---

## 4. Planned 3-Stage Validation Architecture & 60/40 Weightage Rule

1. **Validation 1 — `450`-Frame Static Calibration**: Separates the static room geometry from dynamic regions.
2. **Validation 2 — Margin Expansion (`40%` Weightage)**: Expands dynamic boxes (`+25%` L/R/top, `+75%` bottom) so head-only motion pulls in the full torso/body.
3. **Validation 3 — Canny Edge-Bump Validation (`60%` Weightage)**: Prioritizes structural Canny edge findings (especially in the back row / vanishing point where pixel motion is weak) and includes the pixels surrounding those edges.

### Execution Order
1. Measure Front / Middle / Back zone edge-bump signatures across all test videos (no assumed thresholds).
2. Implement the 60/40 weighted validation in `static_geometry_engine/`.
3. Visually inspect the final extracted crops before integrating into `preschool_monitor`.

---

## 5. Empirical Front / Middle / Back Canny Edge-Bump Measurements

Measured with `GaussianBlur((5, 5), 0)` + `Canny(40, 120)` across 3 vertical zones (`Back: 0–35% y`, `Mid: 35–68% y`, `Front: 68–100% y`):

| Clip | Back (`0–35%` y) | Middle (`35–68%` y) | Front (`68–100%` y) |
|---|---|---|---|
| **`test_video1.mp4`** (`1280×720`) | `5.02%` edge \| `130` bumps (`68.8px`) | `7.17%` edge \| `152` bumps (`67.1px`) | `4.91%` edge \| `85` bumps (`65.4px`) |
| **`test_video2.webm`** (`640×352`) | `8.88%` edge \| `33` bumps (`85.7px`) | `11.10%` edge \| `53` bumps (`115.1px`) | `11.47%` edge \| `59` bumps (`43.9px`) |
| **`test_video3.mkv`** (`1280×720`) | `9.47%` edge \| `114` bumps (`152.4px`) | `10.11%` edge \| `105` bumps (`61.8px`) | `9.34%` edge \| `88` bumps (`85.5px`) |
| **`test_video5.webm`** (`640×352`) | `10.81%` edge \| `45` bumps (`91.2px`) | `11.13%` edge \| `45` bumps (`42.5px`) | `9.07%` edge \| `38` bumps (`55.2px`) |
| **`test_video6.mkv`** (`1280×720`) | `14.44%` edge \| `210` bumps (`135.7px`) | `11.92%` edge \| `179` bumps (`95.9px`) | `6.41%` edge \| `77` bumps (`81.0px`) |
| **`test_video7.mkv`** (`1280×720`) | `9.99%` edge \| `137` bumps (`106.8px`) | `10.60%` edge \| `204` bumps (`47.9px`) | `6.34%` edge \| `131` bumps (`54.2px`) |

---

## 6. Full `static_geometry_engine` 6-Clip Benchmark & Crop/Validator Thresholds

### Cropper & Validator Parameters
- `DynamicCropExtractor`: `min_area=120`, `pad_x_ratio=0.25`, `pad_top_ratio=0.25`, `pad_bottom_ratio=0.75`, `min_pad_px=12`, `upscale=2.0`, `min_side_px=256`.
- `EdgeBumpValidator`: `canny_weight=0.60`, `motion_weight=0.40`, `accept_thresh=0.45`, Back Zone (`y < 35%`) `CLAHE(2.0) + Blur(3,3) + Canny(15,45)`, Mid/Front `Blur(5,5) + Canny(30,90)`.

### 6-Clip Local CPU Results

| Clip | Calib Time (`450f`) | Processing Speed (Local CPU) | Median Crops / Frame |
|---|---:|---:|---:|
| **`test_video1.mp4`** | `30.76s` | `45.4 CPU FPS` (`589f` in `12.96s`) | `1.0` |
| **`test_video2.webm`** *(219f)* | `2.09s` | `152.3 CPU FPS` (`219f` in `1.44s`) | `5.0` |
| **`test_video3.mkv`** | `32.59s` | `40.1 CPU FPS` (`2150f` in `53.67s`) | `9.0` |
| **`test_video5.webm`** | `6.53s` | `127.9 CPU FPS` (`3392f` in `26.52s`) | `1.0` |
| **`test_video6.mkv`** | `25.73s` | `44.0 CPU FPS` (`1109f` in `25.23s`) | `2.0` |
| **`test_video7.mkv`** | `77.04s` | `47.5 CPU FPS` (`2063f` in `43.42s`) | `3.0` |

---

## 7. Iterative Tuning Progression (`try1` → `try4` Active Dynamic Pixels)

| Trial | Configuration | `test_video1` | `test_video2` | `test_video3` | `test_video4` | `test_video5` | `test_video6` | `test_video7` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`try1`** | `diff=0.85`, edge halo only | `19.0%` | `4.6%` | `11.2%` | `16.3%` | `27.1%` | `11.8%` | `15.8%` |
| **`try2`** | `diff=0.85` + `(9,9)` Contour Infill | `24.5%` | `5.5%` | `13.1%` | `21.3%` | `36.1%` | `15.0%` | `24.3%` |
| **`try3`** | `diff=0.55` + `(11,11)` Contour Infill | `37.3%` | `9.2%` | `27.0%` | `29.6%` | `52.1%` | `21.7%` | `32.3%` |
| **`try4` (Locked)** | `diff=0.45` + `(11,11)` Contour Infill | **`38.4%`** | **`11.7%`** | **`31.9%`** | **`32.1%`** | **`60.4%`** | **`23.8%`** | **`34.8%`** |

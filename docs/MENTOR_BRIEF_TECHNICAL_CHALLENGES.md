# Technical Mentor Brief: Preschool Classroom Spatial Monitoring System

**Purpose**: This document summarizes our current architecture, exact hyperparameters, benchmark results, and the specific computer vision bottlenecks we are facing—prepared for technical mentor review.

---

## 1. System Architecture & Current Configuration (`preschool_monitor` v0.2.0)

- **Detector & Pose**: `yolov8s-pose.pt` (`classes=[0]`, `conf=0.08`, `iou=0.45`, `imgsz=960` if `width < 960` else `1080`).
- **Tracker (`config.py`)**: `BoT-SORT` (`track_high_thresh=0.15`, `track_low_thresh=0.05`, `new_track_thresh=0.18`, `track_buffer=90`, `match_thresh=0.78`, `gmc_method=sparseOptFlow`, `proximity_thresh=0.5`, `appearance_thresh=0.25`, `with_reid=True`, `model=auto`).
- **Pre-Inference Orientation (`orientation.py`)**: Probes frame 0 at `0°`, `90° CW`, `90° CCW` if `0°` yields `< 6` detections.
- **Back-Row Enhancement (`enhancer.py`)**:
  - `apply_clahe_if_dark`: LAB-space CLAHE (`clipLimit=1.5`, `tileGridSize=(8,8)`) when `gray_mean < 140.0`.
  - `MotionGuidedBackRowEnhancer`: Triggers on `y < 0.48 * H` when motion `>= 0.0015` **or** every 15 frames (`frame_idx % 15 == 0`). Upscales `2.0x` (`INTER_CUBIC`) + Unsharp Mask (`1.35 / -0.35`), runs `predict(conf=0.07, imgsz=960)`, merges if `IoU < 0.35` and `containment < 0.60`.
- **Temporal Anchor & Deduplication (`tracker.py`)**: `SeatedDeskAnchorManager(persistence_frames=75, min_confirm_frames=12)`, `deduplicate_detections(iou_thresh=0.40)`, and elevation-based wall mural filter (`y2 < 210`).
- **Role Classifier (`classifier.py`)**: Ground-plane depth formula `expected_adult_h = H * (0.24 + 0.46 * y_bottom_norm)`; `Adult` if `box_h / expected_adult_h >= 0.88` smoothed over `history_len=20` (`avg >= 0.50`).
- **Behaviour Tracker (`behaviour.py`)**: `PeerConsensusBehaviourTracker` using `YOLOv8-Pose` hip-to-knee (`> 0.16 * bh`) / hip-to-ankle (`> 0.30 * bh`) extension, `aspect >= 1.45`, or `disp > 0.18 * H` for `Standing/Jumping`.

---

## 2. Specific Technical Difficulties & Bottlenecks

1. **Adult vs. Kid Classification Edge Cases**:
   - **Missed Teacher (`test_video6.mkv`)**: Standing teacher in the foreground-right (`y_bottom ~ 0.90 * H`) is partially occluded at the feet by a speaker/desk, dropping her box height just below `0.88 * expected_adult_h` → mislabeled `Kid`.
   - **Phantom Adult (`test_video1.mp4`)**: A brief merged/tall box in Row 2 right crossed `0.88` for a few frames and registered as an `Adult` where no adult was standing.
2. **Microsecond (1-Frame) Bounding Box Flickering**:
   - `MotionGuidedBackRowEnhancer` assigns `pseudo_tid = 9000 + ...` for single-frame recovered detections. Because they bypass BoT-SORT's track confirmation, boxes pop in for 1 frame and vanish immediately.
3. **Posture (`Sit` vs. `Stand`) Sensitivity**:
   - `aspect >= 1.85` under-counted standing kids in `test_video1.mp4` (`43.1% Stand` vs. ~90% actual).
   - Relaxing to `aspect >= 1.45` fixed `test_video1.mp4` (`86.7% Stand`), **but** caused upright seated kids in `test_video6.mkv` to be mislabeled `[Stand]` (`76.9% Stand`).
4. **Colab T4 Runtime Bottleneck (~10 Minutes for 2 Clips)**:
   - Enabling `with_reid: True` (`model: auto`) in BoT-SORT runs a ReID CNN on every person crop every frame, slowing down T4 inference significantly.
5. **Wall Mural False Positives (`test_video6.mkv`)**:
   - At `conf=0.07–0.08`, upper-wall cartoon murals ("Kicking" boy) still occasionally trigger detections (`#9882 K`).
6. **4-Role Attire Classification Imbalance**:
   - Google Teachable Machine (MobileNet TFLite) trained on `207` student crops vs. `5` teacher crops collapsed to predicting `students` 100% of the time (`0 teachers`).

---

## 3. Key Questions for Mentor Review
1. What is the cleanest way to separate **standing vs. sitting** in angled, desk-occluded CCTV where lower-body keypoints (`13–16`) are often hidden?
2. How should we fuse **recovered 2× back-row crop detections** into BoT-SORT so they are temporally tracked instead of flickering as 1-frame `pseudo_tid`s?
3. For **Adult vs. Kid** under partial lower-body occlusion, should we normalize against **head-to-shoulder / torso keypoint scale** instead of full-box `y2 - y1`?
4. What is the best lightweight ReID or appearance-matching strategy on T4 GPU that keeps FPS high (`> 15 FPS`)?

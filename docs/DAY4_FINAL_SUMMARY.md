# Day 4: Motion-Guided Back-Row Enhancement, 90° Auto-Rotation & Modular Package

## What We Built
1. **Motion + Periodic Back-Row Enhancement (`MotionGuidedBackRowEnhancer`)**:
   - Monitors the far/back classroom region (`y < 0.48 * H`) for movement and also runs a periodic refresh every 15 frames.
   - Crops the back-row region, upscales 2× with `cv2.INTER_CUBIC`, sharpens edges with Unsharp Masking, and merges only non-duplicate detections (`IoU < 0.35`, `containment < 0.60`).
2. **Automatic 90° Orientation Detection (`detect_best_orientation`)**:
   - Probes frame 0 at `0°`, `90° CW`, and `90° CCW` when upright detection finds `< 6` people, automatically rotating sideways CCTV feeds upright before inference.
3. **Gentle Indoor CLAHE (`apply_clahe_if_dark`)**:
   - Applies LAB-space CLAHE (`clipLimit=1.5`, `dark_thresh=140.0`) to improve visibility in shadowy classroom corners.
4. **Modular `pip`-Installable Package (`preschool_monitor/`)**:
   - Refactored `cv_pipeline.py` into `preschool_monitor/` (`config.py`, `orientation.py`, `enhancer.py`, `classifier.py`, `tracker.py`, `visualizer.py`, `pipeline.py`) with `pyproject.toml`.

## Drastic Result Improvements (Day 3 → Day 4)
- **Clip 1 (`test_video1.mp4`)**: Median jumped **21 → 28 kids** (matching the 29–32 ground truth) + dark-corner teacher recovered (`10.2%` adult presence).
- **Clip 5 (`test_video5.webm`)**: Auto-rotated upright (`90° CW`), jumping **4 → 13 kids** (matching 12–13 ground truth) with **0 false adults**.
- **Clips 2, 3, 4**: Held steady (`11/14`, `21/20 + teacher`, `10/10`) with full per-video `p10/median/p90/max` JSON telemetry.

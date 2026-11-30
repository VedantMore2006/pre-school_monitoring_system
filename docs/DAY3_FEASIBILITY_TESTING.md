# Day 3: 5-Video Real-World Feasibility & Generalization

## Goal
Stress-test the **Day 2 Try 10** pipeline across 5 unseen classrooms (`test_video1`–`test_video5`) with varied angles, lighting, resolutions, and codecs via Google Drive batch processing.

## Key Engineering Upgrades (`4eec1b5`)
1. **Google Drive Batch Runner**: Mounted `My Drive/pre_school_system/test_video_clips` in `colab_backend.ipynb` to batch-process all 5 clips and export annotated videos + JSON reports.
2. **AV1 Auto-Transcode Fallback**: Added `ffmpeg` transcoding to H.264 when OpenCV cannot decode AV1 streams (`test_video4.webm`).
3. **Scale-Aware `imgsz`**: Automatically upscales low-res feeds (`width < 960`) to `960px` during inference, keeping HD feeds at `1080px`.
4. **Tighter Spatial Deduplication**: Lowered `iou_thresh` from `0.50` to `0.40` to eliminate overlapping double-boxes.
5. **Responsive HUD Banner**: Compact font (`0.55`) and no overlapping subtitle when `W < 800` (`640x352` feeds).

## Detailed Results & Self-Audit
- **What Worked**: Standard upright classrooms (`test_video4` 10/10, `test_video3` 23/20 + teacher) and the responsive HUD banner (`W < 800`).
- **What Is Still Missing**: Full per-video min/median/max JSON logging for the 5 clips, exact failure timestamps, and testing a 90° rotation fix for `test_video5.webm`.
- See [`test_video_outputs/FAILURE_ANALYSIS_REPORT.md`](../test_video_outputs/FAILURE_ANALYSIS_REPORT.md) for the full 5-video breakdown.

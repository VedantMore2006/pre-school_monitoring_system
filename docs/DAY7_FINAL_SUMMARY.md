# Day 7 Final Summary (Plain English)

## What We Built Today
1. **Top-Down Floorplan Projection (`Bird's-Eye View`)**: Maps the tilted classroom camera onto a flat `720×720` top-down view, plotting every student (green dot) and teacher (gold dot) on the floorplan.
2. **Canny-Guided Dynamic ROI (`_roi.mp4`)**: Automatically dims blank upper walls and ceilings while keeping desk rows, back-row heads, and side teachers brightly visible.
3. **Live Supervision Ratio & Safety Alerts**: Displays the live `Adult:Kid` ratio (`1:24`) on the video HUD, flashes a red **`0 ADULTS!`** banner when a room is unattended, and logs `unattended_percent` in the PDF report.
4. **CPU Consumption Tracking**: Logs `cpu_time_sec`, `wall_time_sec`, and `avg_cpu_percent` into every JSON and PDF report for future optimization comparisons.

## Key Results (`test_video1` & `test_video6`)
- **`test_video6.mkv`**: Teacher locked at **71.4%** (`Ratio: 1:23`, `28.6%` unattended), with **100%** of back-row heads and the side teacher preserved in both `_birdseye.mp4` and `_roi.mp4`.
- **`test_video1.mp4`**: Median **26 kids**, **`0 ADULTS!`** alert active **84.2%** of frames.

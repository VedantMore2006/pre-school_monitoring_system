# Day 11 Final Summary — Cleanest Detection Run, Multi-Zone ROIs & Self-Describing JSON

## 1. What We Built Today
1. **Accuracy Polish & False-Positive Cleanup** ([pipeline.py](file:///home/vedant/pre-school_monitoring_system/preschool_monitor/pipeline.py)):
   - Tuned `conf=0.11` (recovering seated kids without bringing back `0.08` wall-mural/backpack noise).
   - Added floor-level backpack suppression (`y1 > 0.70*H` & `bh < 0.14*H`) and far-left empty-shelf anchor filtering (`x2 < 0.08*W`).
   - Added **Stationary Teacher Anchoring** (bridging still-against-wall `Adult` tracks up to 60 frames).
2. **Multi-Zone Polygon ROIs & Roaming/Proximity Alerts** ([homography.py](file:///home/vedant/pre-school_monitoring_system/preschool_monitor/homography.py)):
   - Added `project_footpoint()` and `classify_zone()` (`teacher_front`, `desk_row_1`, `desk_row_2`, `desk_row_3`, `aisle_left`, `aisle_right`).
   - Gated `roaming_percent` by `Stand` posture and logged `far_supervision_percent` + `median_teacher_kid_dist_px`.
3. **Self-Describing `scene_snapshot` JSON**:
   - Added `posture_breakdown` (`median_sit`, `median_stand`) and `zone_occupancy_median` to every JSON report so the classroom state can be understood without opening video frames.

---

## 2. Day 11 Local Verification (`test_video1.mp4` & `test_video6.mkv`)
- **`test_video1.mp4`**: `30` median kids (`max 39`), **`0.0%` false adults**, `median_sit: 18`, `median_stand: 12`, `621.21s` CPU (`3.33 FPS`).
- **`test_video6.mkv`**: `22` median kids (`max 28`), **`76.0%` teacher presence** (`1:22` ratio, up from `31.9%` on Day 10 and beating Day 7's `71.4%`), `median_sit: 16`, `median_stand: 6`, `median_teacher_kid_dist_px: 13.6`.

## 3. Next Step (Day 12)
- Sync `index.html`, `app.js`, `app.py`, and `pdf_report.py` with the new `super_fast`/`balanced`/`debug` modes, `scene_snapshot`, and `roaming_percent` / `ram_metrics`.

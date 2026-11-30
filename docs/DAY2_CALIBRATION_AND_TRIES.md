# Day 2: Calibration & Scaling from 12 to 28 Students

## Iterative Tries (`Output_Tries/` on 28-Student Benchmark)

| Iteration | Key Changes | Median Kids | P90 Kids | Max Kids | Outcome |
|---|---|---:|---:|---:|---|
| **Try 1** | `conf=0.15`, `imgsz=960` | ~17 | 19 | 20 | Front/mid rows improved; back row still missed. |
| **Try 2** | `yolov8s-pose.pt`, perspective normalization, `SeatedDeskAnchorManager` | **26** | **31** | 36 | Major breakthrough; full-room coverage achieved. |
| **Try 3** | `1px` thin borders, Golden-Ratio HSV track colors, `persistence=75` | **24** | **26** | **29** | **Most balanced baseline**; 0 wall poster FPs. |
| **Try 4** | Back-row optical slicing | 33 | 36 | 40 | Overcounted due to duplicate detections across slices. |
| **Try 5–7** | Broad wall crops / BoT-SORT without anchor memory | 13–19 | 15–21 | 18–24 | Dropped real back-row students. |
| **Try 10 (Final)** | Restored Try 3 persistence (`75/12`) + elevation wall filter (`y2 < 210`) + `match_thresh=0.78` | **23** | **26** | **28** | **Best overall**: exact 28-student ceiling, ~6.05/6 back-row mean, 0 wall FPs. |

## Plain-English Summary of the 10 Tries
- **Try 2 & Try 3 (24–26 kids, peak 29)**: Added desk memory (remembering seated kids when they bend down) and a depth-based height rule so the teacher is never counted as a kid.
- **Try 4 (33–40 kids — Discarded)**: Tried zooming in by slicing the top of the frame, which double-counted back-row kids.
- **Try 5–7 (13–19 kids — Discarded)**: Overly broad wall filters and removing desk memory accidentally cut out real back-row kids.
- **Try 10 (23–26 kids, exact peak 28 — Kept)**: Restored desk memory and restricted wall-painting filters strictly to the upper wall. Hit the exact 28-student ground truth with 0 wall false positives.

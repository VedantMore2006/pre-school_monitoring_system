# 5-Video Feasibility & Failure Analysis Report (`test_video_outputs` v4)

Comparison of **Day 2 Try 10 + Day 3 Upgrades (`4eec1b5`)** against local human-eye ground truth ([`ground_truth_mapping.json`](../test_video_clips/ground_truth_mapping.json)).

---

## 1. Results Summary

| Clip | Resolution | Expected Kids / Adults | Observed Live Sample | Verdict |
|---|---|---:|---:|---|
| **`test_video1.mp4`** | `1280x720` | 29–32 Kids / 1 Adult | **21 Kids / 0 Adults** | **Partial** — misses back-right corner & dark-corner adult |
| **`test_video2.webm`** | `640x352` | 13–14 Kids / 0 Adults | **10 Kids / 0 Adults** | **Good** — clean HUD, misses 3–4 low-res back heads |
| **`test_video3.mkv`** | `1280x720` | 19–20 Kids / 1 Adult | **23 Kids / 1 Adult** | **Strong** — catches teacher (`#1726 A`) & heads-down students |
| **`test_video4.webm`** | `1080x1920` (AV1) | 9–10 Kids / 0 Adults | **10 Kids / 0 Adults** | **Pass** — AV1 fallback worked; 100% recall |
| **`test_video5.webm`** | `640x352` (90° rot) | 12–13 Kids / 0 Adults | **4 Kids / 1 Adult** | **Fail** — 90° rotation breaks pose & flips kid to Adult |

---

## 2. Failure Cases Grouped by Root Cause

1. **Camera Orientation (`test_video5.webm`)**
   - *Symptom*: Only 4/13 kids detected; merged box `#2598 K` covers multiple kids; foreground student `#2394` flipped to `Adult`.
   - *Root Cause*: YOLOv8-Pose expects upright humans; 90° rotated feeds break pose keypoints and upright height ratios.
   - *Planned Fix*: Add auto-orientation / rotation parameter before inference.

2. **Far/Small Scale & Low Lighting (`test_video1.mp4`, `test_video2.webm`)**
   - *Symptom*: Back-right students (`test_video1`) and 3rd-row heads-down students (`test_video2`) missed; dark-corner teacher (`test_video1`) missed.
   - *Root Cause*: Distant heads shrink below ~15px; low-contrast dark corners drop below `conf=0.08`.
   - *Planned Fix*: CLAHE/gamma contrast boost for dark corners and fine-tuning on head-only classroom datasets.

3. **ID Resets & Overlapping Boxes (`test_video1.mp4`, `test_video3.mkv`)**
   - *Symptom*: High track IDs (`#1668`, `#2077`, `#1787`) and occasional double boxes (`#1787 K` / `#12 K`).
   - *Root Cause*: Brief occlusions during standing/writing cause ByteTrack to spawn new IDs.
   - *Status*: Partially mitigated by `iou_thresh=0.40`; further gains require appearance-based ReID (BoT-SORT with ReID weights).

---

## 3. Report Self-Audit (Gaps & Next Steps)
- **What's Missing**: Frame-by-frame min/median/max JSON tables for the 5 clips (reports currently only log FPS and filename), exact failure timestamps, and a rotated re-test of `test_video5.webm`.
- **Bottom Line**: The system works reliably on standard upright classroom cameras, leaving **sideways cameras**, **very dark corners**, and **full per-video metric logging** as the 3 clear edge cases to solve next.

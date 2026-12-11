# Preschool Ground Truth & Spatial Grid Baseline

This document serves as the permanent ground-truth reference map for the 28 students and staff in the classroom CCTV video (`SECURUS_CCTV_...[6r3TiKlaOgk]`). Use this grid to cross-correlate with the machine-generated telemetry report (`telemetry_summary.json` / `telemetry_audit.txt`) generated after each inference run without needing to re-watch the video.

---

## 1. Classroom Physical Grid & Seating Matrix (28 Students + 1 Adult)

```
[ FRONT LEFT / DOOR ]                                            [ FRONT RIGHT / WHITEBOARD ]
=============================================================================================
FAR BACK ROW (y: 110 - 200)
---------------------------------------------------------------------------------------------
Zone L4: [Seat 1: Girl under window] [Seat 2: Boy next to her]
Zone C4: [Seat 3: Girl at blue wall] [Seat 4: Boy near yellow balloons]
Zone R4: [Seat 5: Boy in orange/brown] [Seat 6: Boy next to chart]

ROW 3 (y: 200 - 320)
---------------------------------------------------------------------------------------------
Zone L3: [Seat 7: Girl in pinafore]  [Seat 8: Boy in uniform]
Zone C3: [Seat 9: Girl in uniform]   [Seat 10: Boy in uniform]
Zone R3: [Seat 11: Boy in dark shirt] [Seat 12: Boy leaning right]

ROW 2 (y: 320 - 460)
---------------------------------------------------------------------------------------------
Zone L2: [Seat 13: Boy in black vest] [Seat 14: Boy leaning forward]
Zone C2: [Seat 15: Boy in red shirt]  [Seat 16: Boy in white shirt]  [Seat 17: Girl in pink hairband]
Zone R2: [Seat 18: Girl facing front] [Seat 19: Girl sitting next]

FRONT ROW (y: 460 - 680)
---------------------------------------------------------------------------------------------
Zone L1: [Seat 20: Boy sleeping/head on desk] [Seat 21: Boy in red shirt, white shoes]
Zone C1: [Seat 22: Boy leaning right desk]    [Seat 23: Girl in white/black pinafore]
Zone R1: [Seat 24: Boy in white shirt/tie]     [Seat 25: Girl in printed top] [Seat 26: Boy far right]
Zone R0: [Seat 27: Boy standing/turning around] [Seat 28: Boy sitting at far right bench]

ADULT / STAFF
---------------------------------------------------------------------------------------------
Teacher 1: Walking between Center and Right columns (wears purple/blue dress initially, or green/red saree).
=============================================================================================
```

---

## 2. Zone Coordinate Lookup (Normalized Coordinates 0.0 - 1.0)

| Zone ID | Desk / Location | X Range (Norm) | Y Range (Norm) | Expected Students | Common Failure Mode |
|---|---|---|---|---|---|
| **L4** | Back Left (Window) | 0.10 - 0.25 | 0.15 - 0.35 | 2 kids | Heavily occluded by front heads & dark lighting |
| **L3** | Row 3 Left | 0.12 - 0.28 | 0.28 - 0.45 | 2 kids | Often occluded when front kid sits up |
| **L2** | Row 2 Left | 0.14 - 0.30 | 0.40 - 0.60 | 2 kids | Occluded by Row 1 |
| **L1** | Front Left | 0.15 - 0.38 | 0.60 - 0.95 | 2 kids | One kid sleeps/puts head down on desk |
| **C4** | Back Center Wall | 0.35 - 0.55 | 0.15 - 0.35 | 2-3 kids | Small bounding boxes (~30px) |
| **C3** | Row 3 Center | 0.36 - 0.58 | 0.28 - 0.48 | 2 kids | Sitting behind desk wooden plank |
| **C2** | Row 2 Center | 0.40 - 0.60 | 0.45 - 0.65 | 3 kids | High visibility |
| **C1** | Front Center | 0.50 - 0.75 | 0.60 - 0.95 | 2-3 kids | High visibility, turning around |
| **R4** | Back Right | 0.55 - 0.75 | 0.15 - 0.35 | 2 kids | Near poster chart |
| **R3** | Row 3 Right | 0.65 - 0.85 | 0.25 - 0.45 | 2 kids | Desk occlusion |
| **R2** | Row 2 Right | 0.75 - 0.90 | 0.40 - 0.60 | 2 kids | Occluded when teacher stands near |
| **R1** | Front Right | 0.85 - 0.98 | 0.55 - 0.85 | 1-2 kids | Bench occlusion |
| **WALL_FP** | Top Right Wall Drawing | 0.78 - 0.88 | 0.00 - 0.30 | 0 (Drawing) | **MUST BE 0** (Chart cartoon) |

---

## 3. How to Audit Any Run Using the Telemetry File
Each run outputs `telemetry_audit.json` containing:
1. `zone_coverage`: Array of boolean/count flags for all 12 zones. If `L4 < 2` or `C4 < 2`, we know exactly which back-row desk was missed.
2. `false_positives`: Detections inside `WALL_FP` or outside classroom boundaries.
3. `teacher_classification_stability`: Percentage of frames where Teacher was labeled `Adult` (target: 100%).
4. `live_count_distribution`: P10, P50, P90 of active detected kids per frame.

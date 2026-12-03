# Day 6 Final Summary (Plain English)

## What Was Wrong on Day 5 (Previous)
1. **Standing Kids Missed (`test_video1`)**: In a classroom where almost everyone was standing behind desks, the system only caught **43.1%** standing (`56.5%` marked seated) because desks hid their legs.
2. **Teacher Missed (`test_video6`)**: The standing teacher on the right was missed (**0%–1.1% Adult**) because our fixed camera height formula didn't match that room's angle.
3. **Bench-Corner Sitting Kids Marked Standing**: When kids sat at the corner of a bench with their legs visible, the system thought they were standing.
4. **1-Frame Box Flicker**: Recovered back-row boxes popped in for a single frame and vanished.

---

## Major Decisions & Updates on Day 6 (Try 5)
1. **Compare Against Nearby Peers (`Relative Depth-Peer Height`)**: Instead of relying only on a fixed camera formula, we compare each person's height against nearby students at the same depth. Anyone **1.45× taller** than their local peers is marked an **Adult**.
2. **Knee-Angle Check for Bench-Corner Sitting**: When a child's hip, knee, and ankle are all visible, we check the knee bend angle. If the knee is bent (`<= 125°`), we veto `Standing` and mark them `Seated`.
3. **Desk-Occluded Fallback + Smooth Voting**: When desks block the legs, we use a balanced `aspect >= 1.60` check smoothed over 7 frames so labels don't flicker.
4. **Confirm Back-Row Boxes Before Drawing**: Recovered back-row detections now pass through desk memory (`SeatedDeskAnchorManager`) instead of flashing for 1 frame.

---

## Before vs. After Results (Day 5 → Day 6 Try 5)
- **`test_video1.mp4` (Active Standing Class)**:
  - **Standing**: Jumped from **43.1% → 74.7%** (+31.6%).
  - **Phantom Adult**: Dropped from **38.9% (Try 1) → 15.8%**.
- **`test_video6.mkv` (Seated Class + Teacher)**:
  - **Teacher (`Adult`) Detection**: Jumped from **0.0%–1.1% → 71.4% (`median: 1 Adult`)**.
  - **Seated**: **48.9% Seated** (up from `22.9%` in Try 1).

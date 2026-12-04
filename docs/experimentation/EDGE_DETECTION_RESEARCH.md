# Edge Detection Research & Threshold Analysis (Back-Row Vanishing Point)

## 1. Current Canny Setup & Why Back-Row Kids Were Missed
- **Current Parameters**: `GaussianBlur((5, 5), 0)` → `Canny(threshold1=40, threshold2=120)`.
- **Why Back-Row Kids Dropped**:
  1. `GaussianBlur((5, 5))` smooths out tiny `10×10`–`15×15` pixel back-row heads.
  2. `threshold2=120` (upper hysteresis) and `threshold1=40` (lower hysteresis) suppress faint, low-contrast edges in dark or compressed CCTV back rows.

---

## 2. Edge Detection Algorithms Compared

| Algorithm | Key Thresholds / Parameters | Pros | Cons | Fit for Preschool Back Row |
|---|---|---|---|---|
| **Canny (Current `40/120`)** | `low=40, high=120`, `blur=(5,5)` | Clean, thin 1px edges; low noise on front/mid rows | Drops faint/blurry back-row heads | **Too strict** for back row |
| **Low-Threshold / CLAHE + Canny** | `CLAHE(clip=2.0)` + `blur=(3,3)` + `Canny(15, 45)` | Recovers faint back-row head/shoulder contours; still thin 1px edges | Slightly more desk/wall texture | **Strong candidate** |
| **Scharr Gradient** | `ksize=-1` (3×3 Scharr) + `thresh` | More accurate than Sobel on curved/diagonal head bumps; never drops weak gradients | Thicker edges; needs thresholding | **Best for weak back-row bumps** |
| **Sobel Gradient** | `ksize=3`, `gx, gy` | Fast, simple, lighting-invariant when normalized | Less rotationally accurate than Scharr | Good baseline (used in `calibrator.py`) |
| **Laplacian of Gaussian (LoG)** | `ksize=3` or `5` | Isotropic; highlights curved blobs/heads | Very sensitive to CCTV compression noise | Too noisy on `test_video1` |
| **Deep Edge (HED / DexiNed)** | Pretrained CNN | Clean semantic human contours | Heavy GPU/CPU cost (~10–20× slower) | Overkill for fast CPU pre-filter |

---

## 3. Recommendation for Our Use Case
- **Front & Middle Zones**: Standard `Canny(30, 90)` is clean and sufficient.
- **Back Zone (`0–35%` y, Vanishing Point)**: Use **`CLAHE(clip=2.0)` + `GaussianBlur((3,3))` + `Canny(15, 45)`** (or **Scharr magnitude**), so faint low-contrast head bumps are never suppressed.

---

## 4. Empirical Back-Row Visual Inspection Results
- **Old Canny (`40/120`)**: `5.29%` edge on `test_video1.mp4`, `14.43%` on `test_video6.mkv` — back-row heads/shoulders broken or missing.
- **CLAHE + Canny (`15/45`)**: `12.36%` edge on `test_video1.mp4`, `22.16%` on `test_video6.mkv` — **recovers every back-row head/shoulder outline** with thin 1px separable contours.
- **CLAHE + Scharr**: `15.61%` on `test_video1.mp4`, `36.60%` on `test_video6.mkv` — too thick, merges adjacent desks/charts into solid blobs.
- **Wired**: Implemented in `static_geometry_engine/validator.py` (`EdgeBumpValidator`) with `0.60 * canny_score + 0.40 * motion_score >= 0.45` (`back_row_score=0.600` verified on `test_video1.mp4`).

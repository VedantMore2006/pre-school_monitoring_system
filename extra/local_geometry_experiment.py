"""Independent Local Experiment: Static-First Geometry Calibration.

Calibrates lighting-invariant static room geometry (walls, desks, ceiling)
over up to 500-600 frames, then isolates only non-static (dynamic) regions
on local CPU without running YOLO.
"""

import argparse
import os
import time
import cv2
import numpy as np


def _normalized_grad(gray: np.ndarray) -> np.ndarray:
    """Compute lighting-invariant normalized gradient magnitude."""
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    gx = cv2.Sobel(blur, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(blur, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    # Normalize per-frame so global light switches don't break static geometry
    mean_val = float(np.mean(mag)) + 1e-5
    return np.clip(mag / mean_val, 0.0, 8.0)


def calibrate_static_geometry(video_path: str, max_calib_frames: int = 500):
    """Build static edge geometry + static stability mask from calibration frames."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open {video_path}")

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    step = max(1, total // max_calib_frames) if total > max_calib_frames else 1

    grads = []
    idx = 0
    while cap.isOpened() and len(grads) < max_calib_frames:
        ret, frame = cap.read()
        if not ret:
            break
        if idx % step == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            grads.append(_normalized_grad(gray))
        idx += 1
    cap.release()

    stack = np.stack(grads, axis=0)
    static_grad_median = np.median(stack, axis=0)
    static_grad_std = np.std(stack, axis=0)
    # Pixels with low structural deviation across 500+ frames = static geometry
    static_mask = (static_grad_std < 0.45).astype(np.uint8) * 255
    return static_grad_median, static_mask, len(grads)


def run_experiment(video_path: str, out_dir: str, max_calib_frames: int = 500):
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(video_path))[0]

    t_cal0 = time.perf_counter()
    static_grad, static_mask, n_calib = calibrate_static_geometry(video_path, max_calib_frames)
    t_cal = time.perf_counter() - t_cal0

    cap = cv2.VideoCapture(video_path)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    dynamic_pcts = []
    t_proc0 = time.perf_counter()
    frames_processed = 0
    sample_vis = None

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        grad = _normalized_grad(gray)
        diff = np.abs(grad - static_grad)

        # Non-static = structural change above threshold
        dyn_mask = (diff > 0.85).astype(np.uint8) * 255
        dyn_mask = cv2.morphologyEx(dyn_mask, cv2.MORPH_OPEN, kernel)
        dyn_mask = cv2.dilate(dyn_mask, kernel, iterations=2)

        dyn_pct = 100.0 * float(np.count_nonzero(dyn_mask)) / float(h * w)
        dynamic_pcts.append(dyn_pct)

        if frames_processed == 30:
            # Save a visual comparison: Left=Static Mask, Right=Isolated Dynamic Regions
            static_vis = cv2.cvtColor(static_mask, cv2.COLOR_GRAY2BGR)
            dyn_vis = cv2.bitwise_and(frame, frame, mask=dyn_mask)
            sample_vis = np.hstack([static_vis, dyn_vis])

        frames_processed += 1

    t_proc = max(1e-6, time.perf_counter() - t_proc0)
    cap.release()

    if sample_vis is not None:
        cv2.imwrite(os.path.join(out_dir, f"{name}_static_vs_dynamic.jpg"), sample_vis)

    fps = frames_processed / t_proc
    med_dyn = float(np.median(dynamic_pcts)) if dynamic_pcts else 0.0
    print(
        f"[{name}] calib_frames={n_calib} ({t_cal:.2f}s) | "
        f"processed={frames_processed} frames in {t_proc:.2f}s ({fps:.1f} CPU FPS) | "
        f"median_dynamic_area={med_dyn:.1f}% (static_ignored={100.0 - med_dyn:.1f}%)"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local Static-First Geometry Experiment")
    parser.add_argument("--videos", nargs="+", default=["test_video_clips/test_video1.mp4", "test_video_clips/test_video6.mkv"])
    parser.add_argument("--out-dir", default="outputs/local_geometry_exp")
    parser.add_argument("--calib-frames", type=int, default=500)
    args = parser.parse_args()

    for vp in args.videos:
        if os.path.exists(vp):
            run_experiment(vp, args.out_dir, args.calib_frames)
        else:
            print(f"[SKIP] Missing: {vp}")

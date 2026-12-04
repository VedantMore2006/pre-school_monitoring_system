"""Standalone CLI for Static-First Geometry & Upscaled Dynamic Crops."""

import argparse
import os
import time
import cv2
import numpy as np

from .calibrator import GeometryConfig, StaticGeometryCalibrator
from .cropper import DynamicCropExtractor
from .validator import EdgeBumpValidator


def run_clip(video_path: str, out_dir: str, calib_frames: int = 450):
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(video_path))[0]

    cal = StaticGeometryCalibrator(GeometryConfig(calib_frames=calib_frames))
    t0 = time.perf_counter()
    n_cal = cal.calibrate(video_path)
    t_cal = time.perf_counter() - t0

    cropper = DynamicCropExtractor()
    validator = EdgeBumpValidator()
    cap = cv2.VideoCapture(video_path)
    frames = 0
    crop_counts = []
    t_proc0 = time.perf_counter()

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        dyn_mask = cal.extract_dynamic_mask(frame)
        edge_map = validator.compute_edge_map(frame)
        crops = [c for c in cropper.extract_crops(frame, dyn_mask) if validator.is_valid(edge_map, dyn_mask, c.bbox)]
        crop_counts.append(len(crops))

        if frames == 30 and crops:
            vis = frame.copy()
            for c in crops:
                x1, y1, x2, y2 = c.bbox
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 230, 118), 2)
            cv2.imwrite(os.path.join(out_dir, f"{name}_expanded_boxes_f30.jpg"), vis)
            cv2.imwrite(os.path.join(out_dir, f"{name}_sample_upscaled_crop0.jpg"), crops[0].image)
        frames += 1

    t_proc = max(1e-6, time.perf_counter() - t_proc0)
    cap.release()
    fps = frames / t_proc
    med_crops = float(np.median(crop_counts)) if crop_counts else 0.0
    print(f"[{name}] calib={n_cal}f ({t_cal:.2f}s) | {frames}f in {t_proc:.2f}s ({fps:.1f} CPU FPS) | median_crops/frame={med_crops:.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Static Geometry Engine CLI")
    parser.add_argument("--videos", nargs="+", default=["test_video_clips/test_video1.mp4", "test_video_clips/test_video6.mkv", "test_video_clips/test_video7.mkv"])
    parser.add_argument("--out-dir", default="outputs/static_geometry_engine")
    parser.add_argument("--calib-frames", type=int, default=450)
    args = parser.parse_args()
    for vp in args.videos:
        if os.path.exists(vp):
            run_clip(vp, args.out_dir, args.calib_frames)

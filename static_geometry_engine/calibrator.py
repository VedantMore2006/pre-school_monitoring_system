"""Lighting-invariant Static-First Geometry Calibrator."""

from dataclasses import dataclass
import os
from typing import Tuple
import cv2
import numpy as np


@dataclass
class GeometryConfig:
    calib_frames: int = 450
    blur_ksize: Tuple[int, int] = (5, 5)
    sobel_ksize: int = 3
    grad_clip_max: float = 8.0
    static_std_thresh: float = 0.45
    dynamic_diff_thresh: float = 0.45
    morph_ksize: Tuple[int, int] = (5, 5)


class StaticGeometryCalibrator:
    """Calibrates static room geometry over N frames and isolates dynamic regions."""

    def __init__(self, config: GeometryConfig | None = None):
        self.cfg = config or GeometryConfig()
        self.static_grad_median: np.ndarray | None = None
        self.static_mask: np.ndarray | None = None
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, self.cfg.morph_ksize)

    def normalized_grad(self, gray: np.ndarray) -> np.ndarray:
        blur = cv2.GaussianBlur(gray, self.cfg.blur_ksize, 0)
        gx = cv2.Sobel(blur, cv2.CV_32F, 1, 0, ksize=self.cfg.sobel_ksize)
        gy = cv2.Sobel(blur, cv2.CV_32F, 0, 1, ksize=self.cfg.sobel_ksize)
        mag = cv2.magnitude(gx, gy)
        mean_val = float(np.mean(mag)) + 1e-5
        return np.clip(mag / mean_val, 0.0, self.cfg.grad_clip_max)

    def calibrate(self, video_path: str, rotate_code: int | None = None) -> int:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open {video_path}")

        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        step = max(1, total // self.cfg.calib_frames) if total > self.cfg.calib_frames else 1

        grads = []
        idx = 0
        while cap.isOpened() and len(grads) < self.cfg.calib_frames:
            ret, frame = cap.read()
            if not ret:
                break
            if idx % step == 0:
                if rotate_code is not None:
                    frame = cv2.rotate(frame, rotate_code)
                grads.append(self.normalized_grad(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)).astype(np.float16))
            idx += 1
        cap.release()

        if not grads:
            raise RuntimeError(f"No frames decoded from {video_path}")

        stack = np.stack(grads, axis=0)
        self.static_grad_median = np.median(stack, axis=0).astype(np.float32)
        static_grad_std = np.std(stack, axis=0).astype(np.float32)
        self.static_mask = (static_grad_std < self.cfg.static_std_thresh).astype(np.uint8) * 255
        return len(grads)

    def load_or_calibrate(
        self, video_path: str, cache_dir: str = "static_cache", rotate_code: int | None = None
    ) -> Tuple[int, bool]:
        """Load validated static geometry from cache if matching, else calibrate once and save."""
        os.makedirs(cache_dir, exist_ok=True)
        cap = cv2.VideoCapture(video_path)
        ret, f0 = cap.read() if cap.isOpened() else (False, None)
        cap.release()
        if ret and f0 is not None:
            if rotate_code is not None:
                f0 = cv2.rotate(f0, rotate_code)
            h, w = f0.shape[:2]
        else:
            h, w = 0, 0

        base = os.path.splitext(os.path.basename(video_path))[0]
        rot_tag = "none" if rotate_code is None else str(rotate_code)
        cache_path = os.path.join(cache_dir, f"{base}_{w}x{h}_r{rot_tag}_f{self.cfg.calib_frames}.npz")

        if os.path.exists(cache_path):
            try:
                data = np.load(cache_path)
                med = data["static_grad_median"].astype(np.float32)
                mask = data["static_mask"].astype(np.uint8)
                if med.shape == (h, w) and mask.shape == (h, w):
                    self.static_grad_median = med
                    self.static_mask = mask
                    return int(data["calib_frames"]), True
            except Exception:
                pass

        n = self.calibrate(video_path, rotate_code=rotate_code)
        if self.static_grad_median is not None and self.static_mask is not None:
            np.savez_compressed(
                cache_path,
                static_grad_median=self.static_grad_median.astype(np.float16),
                static_mask=self.static_mask,
                calib_frames=np.array(n, dtype=np.int32),
            )
        return n, False

    def extract_dynamic_mask(self, frame: np.ndarray) -> np.ndarray:
        if self.static_grad_median is None:
            raise RuntimeError("Calibrator must be calibrated before extracting dynamic mask.")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        grad = self.normalized_grad(gray)
        diff = np.abs(grad - self.static_grad_median)
        dyn_mask = (diff > self.cfg.dynamic_diff_thresh).astype(np.uint8) * 255
        dyn_mask = cv2.morphologyEx(dyn_mask, cv2.MORPH_OPEN, self._kernel)
        dyn_mask = cv2.dilate(dyn_mask, self._kernel, iterations=2)
        return dyn_mask

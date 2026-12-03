"""Static Environment Geometry & Dynamic-Only Motion Extractor.

Implements:
1. One-time static background plate estimation (temporal median).
2. MOG2 foreground motion ROI extraction (isolating moving objects).
3. Blank-canvas dynamic-only visualization (2D boxes/IDs on dark canvas).
"""

from typing import List, Tuple
import cv2
import numpy as np


class StaticEnvironmentModel:
    """Separates static classroom background from dynamic foreground motion."""

    def __init__(self, history: int = 300, var_threshold: float = 20.0):
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=history, varThreshold=var_threshold, detectShadows=False
        )
        self.static_plate: np.ndarray | None = None
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    def build_static_plate(self, frames: List[np.ndarray]) -> np.ndarray | None:
        """Compute a one-time static background plate via temporal median."""
        if not frames:
            return None
        stack = np.stack(frames, axis=0)
        self.static_plate = np.median(stack, axis=0).astype(np.uint8)
        return self.static_plate

    def extract_motion_rois(
        self, frame: np.ndarray, min_area: int = 120, pad: int = 24
    ) -> List[Tuple[int, int, int, int]]:
        """Return merged bounding boxes (x1, y1, x2, y2) of moving foreground regions."""
        h, w = frame.shape[:2]
        fg_mask = self.bg_subtractor.apply(frame)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, self._kernel)
        fg_mask = cv2.dilate(fg_mask, self._kernel, iterations=2)

        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        rois: List[Tuple[int, int, int, int]] = []
        for cnt in contours:
            if cv2.contourArea(cnt) < min_area:
                continue
            x, y, bw, bh = cv2.boundingRect(cnt)
            x1 = max(0, x - pad)
            y1 = max(0, y - pad)
            x2 = min(w, x + bw + pad)
            y2 = min(h, y + bh + pad)
            rois.append((x1, y1, x2, y2))
        return rois

    @staticmethod
    def render_blank_canvas(
        width: int,
        height: int,
        boxes: List[np.ndarray],
        tids: List[int],
        roles: List[str],
    ) -> np.ndarray:
        """Render only dynamic/anchored 2D boxes & IDs on a blank dark canvas."""
        canvas = np.zeros((height, width, 3), dtype=np.uint8)
        for box, tid, role in zip(boxes, tids, roles):
            x1, y1, x2, y2 = [int(v) for v in box]
            color = (0, 200, 255) if role == "Adult" else (0, 230, 118)
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                canvas,
                f"{role[0]}#{tid}",
                (x1, max(14, y1 - 5)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                color,
                1,
                cv2.LINE_AA,
            )
        return canvas

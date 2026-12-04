"""60/40 Canny Edge-Bump + Motion/Margin Double-Validation Rule."""

from typing import Tuple
import cv2
import numpy as np


class EdgeBumpValidator:
    """Validates candidate regions using 60% Canny edge-bump + 40% motion/margin."""

    def __init__(self, canny_weight: float = 0.60, motion_weight: float = 0.40, accept_thresh: float = 0.45):
        self.canny_weight = canny_weight
        self.motion_weight = motion_weight
        self.accept_thresh = accept_thresh
        self._clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

    def compute_edge_map(self, frame: np.ndarray) -> np.ndarray:
        """Use CLAHE + Canny(15,45) on Back Zone (top 35%), Canny(30,90) on Mid/Front."""
        h, _ = frame.shape[:2]
        split_y = int(0.35 * h)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        back_enh = self._clahe.apply(gray[:split_y, :])
        back_edges = cv2.Canny(cv2.GaussianBlur(back_enh, (3, 3), 0), 15, 45)
        front_edges = cv2.Canny(cv2.GaussianBlur(gray[split_y:, :], (5, 5), 0), 30, 90)
        return np.vstack([back_edges, front_edges])

    def score_region(self, edge_map: np.ndarray, dyn_mask: np.ndarray, bbox: Tuple[int, int, int, int]) -> float:
        x1, y1, x2, y2 = bbox
        roi_edges = edge_map[y1:y2, x1:x2]
        roi_dyn = dyn_mask[y1:y2, x1:x2]
        if roi_edges.size == 0:
            return 0.0

        edge_density = float(np.count_nonzero(roi_edges)) / float(roi_edges.size)
        canny_score = min(1.0, edge_density / 0.08)
        motion_score = 1.0 if np.count_nonzero(roi_dyn) > 0 else 0.0
        return self.canny_weight * canny_score + self.motion_weight * motion_score

    def is_valid(self, edge_map: np.ndarray, dyn_mask: np.ndarray, bbox: Tuple[int, int, int, int]) -> bool:
        return self.score_region(edge_map, dyn_mask, bbox) >= self.accept_thresh

    def build_filled_dynamic_mask(self, frame: np.ndarray, dyn_mask: np.ndarray) -> np.ndarray:
        """Combine moving pixels + Canny edge halo and fill interior holes (Contour Infill)."""
        edge_map = self.compute_edge_map(frame)
        k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        k11 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
        halo = cv2.dilate(dyn_mask, k5, iterations=2)
        edge_in_halo = cv2.bitwise_and(edge_map, halo)
        combined = cv2.bitwise_or(dyn_mask, cv2.dilate(edge_in_halo, k5, iterations=1))
        closed = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, k11, iterations=2)
        cnts, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        filled = np.zeros_like(closed)
        cv2.drawContours(filled, cnts, -1, 255, thickness=cv2.FILLED)
        return filled

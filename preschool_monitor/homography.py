import cv2
import numpy as np
from typing import List, Tuple, Optional


class ClassroomHomography:
    """
    Maps a 4-point tilted classroom floor polygon into a flat 1000x1000 top-down floorplan.
    Automatically excludes upper-wall false positives (murals/posters) that project outside the floor.
    """

    def __init__(self, floor_poly_norm: Optional[List[Tuple[float, float]]] = None):
        # Default normalized floor trapezoid (top-left, top-right, bottom-right, bottom-left)
        self.floor_poly_norm = floor_poly_norm or [
            (0.08, 0.22),
            (0.92, 0.22),
            (0.99, 0.99),
            (0.01, 0.99),
        ]
        self._M = None
        self._last_shape = None

    def _ensure_matrix(self, frame_w: int, frame_h: int):
        if self._M is not None and self._last_shape == (frame_w, frame_h):
            return
        src = np.float32([[x * frame_w, y * frame_h] for x, y in self.floor_poly_norm])
        dst = np.float32([[0, 0], [1000, 0], [1000, 1000], [0, 1000]])
        self._M = cv2.getPerspectiveTransform(src, dst)
        self._last_shape = (frame_w, frame_h)

    def project_foot_point(self, bbox: List[float], frame_w: int, frame_h: int) -> Tuple[float, float]:
        """Project the bottom-center (foot) point of a bbox onto the 1000x1000 top-down floorplan."""
        self._ensure_matrix(frame_w, frame_h)
        cx = (bbox[0] + bbox[2]) / 2.0
        y2 = bbox[3]
        pt = np.float32([[[cx, y2]]])
        proj = cv2.perspectiveTransform(pt, self._M)[0][0]
        return float(proj[0]), float(proj[1])

    def is_on_floorplan(self, bbox: List[float], frame_w: int, frame_h: int, margin: float = 80.0) -> bool:
        """Return True if the person's foot point projects within the classroom floorplan (excludes upper walls)."""
        px, py = self.project_foot_point(bbox, frame_w, frame_h)
        return (-margin <= px <= 1000.0 + margin) and (-margin <= py <= 1000.0 + margin)

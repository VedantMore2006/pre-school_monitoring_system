import cv2
import numpy as np
from typing import List, Tuple, Optional, Any


class ClassroomHomography:
    """
    Maps a 4-point tilted classroom floor polygon into a flat 1000x1000 top-down floorplan.
    Automatically excludes upper-wall false positives (murals/posters) that project outside the floor.
    """

    def __init__(self, floor_poly_norm: Optional[List[Tuple[float, float]]] = None):
        self.floor_poly_norm = floor_poly_norm or [
            (0.08, 0.26),
            (0.92, 0.26),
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

    def is_on_floorplan(self, bbox: List[float], frame_w: int, frame_h: int, margin: float = 20.0) -> bool:
        """Return True if the person's foot point projects within the classroom floorplan (excludes upper walls)."""
        px, py = self.project_foot_point(bbox, frame_w, frame_h)
        return (-margin <= px <= 1000.0 + margin) and (-margin <= py <= 1000.0 + margin)

    def render_birdseye(self, frame: np.ndarray, bboxes: List[Any], tids: List[int], roles: List[str], out_size: int = 720) -> np.ndarray:
        """Render a top-down 720x720 bird's-eye view of the floorplan with projected person dots."""
        H, W = frame.shape[:2]
        src = np.float32([[x * W, y * H] for x, y in self.floor_poly_norm])
        dst = np.float32([[0, 0], [out_size, 0], [out_size, out_size], [0, out_size]])
        M_vis = cv2.getPerspectiveTransform(src, dst)
        bird = cv2.warpPerspective(frame, M_vis, (out_size, out_size))
        # Darken floor slightly so projected dots pop
        bird = (bird * 0.55).astype(np.uint8)
        scale = out_size / 1000.0
        for bbox, tid, role in zip(bboxes, tids, roles):
            px, py = self.project_foot_point(bbox, W, H)
            ix, iy = int(px * scale), int(py * scale)
            if 0 <= ix < out_size and 0 <= iy < out_size:
                col = (0, 215, 255) if role == "Adult" else (80, 255, 120)
                cv2.circle(bird, (ix, iy), 7, col, -1)
                cv2.putText(bird, f"#{tid}", (ix + 8, iy + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(bird, "BIRD'S-EYE FLOORPLAN PROJECTION", (15, 30), cv2.FONT_HERSHEY_DUPLEX, 0.70, (255, 255, 255), 2, cv2.LINE_AA)
        return bird

    def render_roi_mask(self, frame: np.ndarray, roi_mode: str) -> np.ndarray:
        """Dim excluded regions (walls/ceiling) so only the active Dynamic ROI is brightly visible."""
        H, W = frame.shape[:2]
        if roi_mode == "DESK_ROI":
            poly_norm = [(0.10, 0.28), (0.90, 0.28), (0.94, 0.92), (0.06, 0.92)]
        else:
            poly_norm = self.floor_poly_norm
        pts = np.array([[int(x * W), int(y * H)] for x, y in poly_norm], dtype=np.int32)
        mask = np.zeros((H, W), dtype=np.uint8)
        cv2.fillPoly(mask, [pts], 255)
        dimmed = (frame * 0.18).astype(np.uint8)
        out = np.where(mask[:, :, None] == 255, frame, dimmed)
        cv2.polylines(out, [pts], True, (0, 255, 180) if roi_mode == "FULL_FLOOR" else (255, 200, 0), 2)
        cv2.putText(out, f"DYNAMIC ROI ACTIVE: {roi_mode} (Excluded = Dimmed)", (15, 32), cv2.FONT_HERSHEY_DUPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
        return out

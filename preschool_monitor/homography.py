import cv2
import numpy as np
from typing import List, Tuple, Optional, Any


class ClassroomHomography:
    """
    Maps a 4-point tilted classroom floor polygon into a flat 720x720 top-down floorplan,
    and uses Canny edge density to dynamically highlight desk/bench structures.
    """

    def __init__(self, floor_poly_norm: Optional[List[Tuple[float, float]]] = None):
        # Wide floor/seating polygon preserving back-row heads (y>=0.14) and side teachers (x<=0.98)
        self.floor_poly_norm = floor_poly_norm or [
            (0.02, 0.14),
            (0.98, 0.14),
            (0.99, 0.99),
            (0.01, 0.99),
        ]
        self._M = None
        self._last_shape = None
        self._canny_mask = None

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

    def is_on_floorplan(self, bbox: List[float], frame_w: int, frame_h: int, margin: float = 35.0) -> bool:
        """Return True if the person's foot point projects within the classroom floorplan."""
        px, py = self.project_foot_point(bbox, frame_w, frame_h)
        return (-margin <= px <= 1000.0 + margin) and (-margin <= py <= 1000.0 + margin)

    def render_birdseye(self, frame: np.ndarray, bboxes: List[Any], tids: List[int], roles: List[str], out_size: int = 720) -> np.ndarray:
        """Render a top-down 720x720 bird's-eye view preserving back-row heads and side teachers."""
        H, W = frame.shape[:2]
        src = np.float32([[x * W, y * H] for x, y in self.floor_poly_norm])
        dst = np.float32([[0, 0], [out_size, 0], [out_size, out_size], [0, out_size]])
        M_vis = cv2.getPerspectiveTransform(src, dst)
        bird = cv2.warpPerspective(frame, M_vis, (out_size, out_size))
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
        """Use Canny edge desk-structure detection inside the floorplan so only blank walls/ceilings are dimmed."""
        H, W = frame.shape[:2]
        pts = np.array([[int(x * W), int(y * H)] for x, y in self.floor_poly_norm], dtype=np.int32)
        floor_mask = np.zeros((H, W), dtype=np.uint8)
        cv2.fillPoly(floor_mask, [pts], 255)

        if roi_mode == "DESK_ROI":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            kernel = np.ones((25, 25), np.uint8)
            desk_mask = cv2.dilate(edges, kernel, iterations=2)
            active_mask = cv2.bitwise_and(floor_mask, desk_mask)
        else:
            active_mask = floor_mask

        dimmed = (frame * 0.20).astype(np.uint8)
        out = np.where(active_mask[:, :, None] == 255, frame, dimmed)
        cv2.polylines(out, [pts], True, (0, 255, 180) if roi_mode == "FULL_FLOOR" else (255, 200, 0), 2)
        cv2.putText(out, f"CANNY-GUIDED ROI: {roi_mode} (Blank Walls = Dimmed)", (15, 32), cv2.FONT_HERSHEY_DUPLEX, 0.62, (255, 255, 255), 2, cv2.LINE_AA)
        return out

    def project_footpoint(self, bbox, w: int, h: int, out_size: int = 720):
        """Project bottom-center footpoint of bbox onto Bird's-Eye (bx, by) coordinates."""
        self._ensure_matrix(w, h)
        cx = 0.5 * (float(bbox[0]) + float(bbox[2]))
        cy = float(bbox[3])
        pts = np.array([[[cx, cy]]], dtype=np.float32)
        proj = cv2.perspectiveTransform(pts, self._M)[0][0]
        bx = float(np.clip(proj[0], 0.0, float(out_size - 1)))
        by = float(np.clip(proj[1], 0.0, float(out_size - 1)))
        return bx, by

    @staticmethod
    def classify_zone(bx: float, by: float, out_size: int = 720) -> str:
        """Map Bird's-Eye (bx, by) to Multi-Zone Polygon ROI name."""
        if bx < 0.18 * out_size:
            return "aisle_left"
        if bx > 0.82 * out_size:
            return "aisle_right"
        if by < 0.30 * out_size:
            return "teacher_front"
        if by < 0.52 * out_size:
            return "desk_row_1"
        if by < 0.74 * out_size:
            return "desk_row_2"
        return "desk_row_3"

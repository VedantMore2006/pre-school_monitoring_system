import numpy as np
from typing import Dict, List, Any, Optional


class PerspectiveRoleClassifier:
    """Classifies tracked persons into Adult vs. Kid using ground-plane depth normalization."""

    def __init__(self, history_len: int = 20):
        self.history_len = history_len
        self.track_scores: Dict[int, List[float]] = {}

    def classify(self, track_id: int, bbox: List[float], keypoints: Optional[np.ndarray], frame_h: int, frame_w: int, all_boxes: Optional[List[Any]] = None) -> str:
        x1, y1, x2, y2 = bbox
        box_h = max(1.0, y2 - y1)
        y_bottom_norm = min(1.0, max(0.0, y2 / float(frame_h)))

        # Layer 1 (Primary): Day 2 Try 10 full-box perspective ratio
        expected_adult_h = frame_h * (0.24 + 0.46 * y_bottom_norm)
        primary_ratio = box_h / max(1.0, expected_adult_h)
        is_adult_now = 1.0 if primary_ratio >= 0.88 else 0.0

        # Layer 2 (Secondary tie-breaker): Torso-keypoint scale when box is borderline (0.72..0.88)
        if 0.72 <= primary_ratio < 0.88 and keypoints is not None and len(keypoints) >= 13:
            nose = keypoints[0] if keypoints[0][2] > 0.30 else None
            hips = [keypoints[i][1] for i in (11, 12) if keypoints[i][2] > 0.30]
            shlds = [keypoints[i][1] for i in (5, 6) if keypoints[i][2] > 0.30]
            est_h = box_h
            if nose is not None and hips:
                est_h = max(1.0, (sum(hips) / len(hips)) - nose[1]) * 2.15
            elif nose is not None and shlds:
                est_h = max(1.0, (sum(shlds) / len(shlds)) - nose[1]) * 4.5
            if (est_h / max(1.0, expected_adult_h)) >= 0.88:
                is_adult_now = 1.0

        # Layer 3 (Relative Depth-Peer Height): Camera-angle-independent comparison against peers at same y depth
        if is_adult_now == 0.0 and all_boxes is not None and len(all_boxes) >= 3:
            peers_h = [
                max(1.0, b[3] - b[1])
                for b in all_boxes
                if abs(b[3] - y2) <= 0.15 * frame_h and abs(b[0] - x1) > 5.0
            ]
            if len(peers_h) >= 2:
                peer_med_h = float(np.median(peers_h))
                if box_h >= 1.45 * peer_med_h and primary_ratio >= 0.72:
                    is_adult_now = 1.0

        if track_id not in self.track_scores:
            self.track_scores[track_id] = []
        self.track_scores[track_id].append(is_adult_now)
        if len(self.track_scores[track_id]) > self.history_len:
            self.track_scores[track_id].pop(0)

        scores = self.track_scores[track_id]
        if len(scores) < 10:
            return "Kid"
        return "Adult" if (sum(scores) / len(scores)) >= 0.55 else "Kid"

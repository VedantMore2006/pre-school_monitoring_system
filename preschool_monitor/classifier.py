import numpy as np
from typing import Dict, List, Any, Optional


class PerspectiveRoleClassifier:
    """Classifies tracked persons into Adult vs. Kid using ground-plane depth normalization."""

    def __init__(self, history_len: int = 20):
        self.history_len = history_len
        self.track_scores: Dict[int, List[float]] = {}

    def classify(self, track_id: int, bbox: List[float], keypoints: Optional[np.ndarray], frame_h: int, frame_w: int) -> str:
        x1, y1, x2, y2 = bbox
        box_h = max(1.0, y2 - y1)
        y_bottom_norm = min(1.0, max(0.0, y2 / float(frame_h)))

        # Q3 Mentor Fix: Keypoint torso-scale fallback chain (robust to lower-body occlusion & merged boxes)
        est_h = box_h
        if keypoints is not None and len(keypoints) >= 13:
            nose = keypoints[0] if keypoints[0][2] > 0.30 else None
            hips = [keypoints[i][1] for i in (11, 12) if keypoints[i][2] > 0.30]
            shlds = [keypoints[i][1] for i in (5, 6) if keypoints[i][2] > 0.30]
            if nose is not None and hips:
                torso_h = max(1.0, (sum(hips) / len(hips)) - nose[1])
                est_h = torso_h * 2.15
            elif nose is not None and shlds:
                hs_h = max(1.0, (sum(shlds) / len(shlds)) - nose[1])
                est_h = hs_h * 4.5

        expected_adult_h = frame_h * (0.24 + 0.46 * y_bottom_norm)
        depth_ratio = est_h / max(1.0, expected_adult_h)
        is_adult_now = 1.0 if depth_ratio >= 0.88 else 0.0

        if track_id not in self.track_scores:
            self.track_scores[track_id] = []
        self.track_scores[track_id].append(is_adult_now)
        if len(self.track_scores[track_id]) > self.history_len:
            self.track_scores[track_id].pop(0)

        scores = self.track_scores[track_id]
        if len(scores) < 10:
            return "Kid"
        return "Adult" if (sum(scores) / len(scores)) >= 0.65 else "Kid"

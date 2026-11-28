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

        expected_adult_h = frame_h * (0.24 + 0.46 * y_bottom_norm)
        depth_ratio = box_h / max(1.0, expected_adult_h)
        is_adult_now = 1.0 if depth_ratio >= 0.88 else 0.0

        if track_id not in self.track_scores:
            self.track_scores[track_id] = []
        self.track_scores[track_id].append(is_adult_now)
        if len(self.track_scores[track_id]) > self.history_len:
            self.track_scores[track_id].pop(0)

        avg_score = sum(self.track_scores[track_id]) / len(self.track_scores[track_id])
        return "Adult" if avg_score >= 0.50 else "Kid"

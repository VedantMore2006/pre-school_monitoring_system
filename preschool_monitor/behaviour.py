from collections import deque
from typing import Dict, List, Optional, Tuple
import numpy as np


class PeerConsensusBehaviourTracker:
    """
    Ring-buffer pose-keypoint & spatial-norm behaviour tracker.
    Detects: 'Seated/Attentive', 'Hand_Raising', 'Prolonged_Head_Down', 'Wandering_Anomaly'.
    """

    def __init__(self, buffer_len: int = 45, head_down_frames: int = 35):
        self.buffer_len = buffer_len
        self.head_down_frames = head_down_frames
        self.history: Dict[int, deque] = {}

    def update_student(self, track_id: int, bbox: List[float], keypoints: Optional[np.ndarray], frame_h: int) -> str:
        if track_id not in self.history:
            self.history[track_id] = deque(maxlen=self.buffer_len)

        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        bh = max(1.0, bbox[3] - bbox[1])

        hand_raised = False
        head_low = False
        if keypoints is not None and len(keypoints) >= 11:
            nose_y = keypoints[0][1] if keypoints[0][2] > 0.25 else None
            lw_y = keypoints[9][1] if keypoints[9][2] > 0.25 else None
            rw_y = keypoints[10][1] if keypoints[10][2] > 0.25 else None
            ls_y = keypoints[5][1] if keypoints[5][2] > 0.25 else None
            if nose_y is not None:
                if (lw_y is not None and lw_y < nose_y) or (rw_y is not None and rw_y < nose_y):
                    hand_raised = True
                if ls_y is not None and (nose_y - ls_y) > 0.12 * bh:
                    head_low = True

        self.history[track_id].append((cx, cy, bh, hand_raised, head_low))

        buf = self.history[track_id]
        if sum(1 for item in buf if item[3]) >= 3:
            return "Hand_Raising"
        if len(buf) >= self.head_down_frames and sum(1 for item in buf if item[4]) >= self.head_down_frames:
            return "Prolonged_Head_Down"
        if len(buf) >= 20:
            xs = [item[0] for item in buf]
            ys = [item[1] for item in buf]
            disp = np.hypot(max(xs) - min(xs), max(ys) - min(ys))
            if disp > 0.35 * frame_h:
                return "Wandering_Anomaly"
        return "Seated/Attentive"

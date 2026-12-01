from collections import deque
from typing import Dict, List, Optional, Any
import numpy as np


class PeerConsensusBehaviourTracker:
    """
    Tracks per-student behaviour states ('Seated', 'Standing/Jumping', 'Moving', 'Head_Down')
    and logs classroom exit/return events with timestamps.
    """

    def __init__(self, fps: float = 20.0, buffer_len: int = 30, head_down_frames: int = 25, crop_dir: Optional[str] = None):
        self.fps = max(1.0, fps)
        self.buffer_len = buffer_len
        self.head_down_frames = head_down_frames
        self.crop_dir = crop_dir
        self.history: Dict[int, deque] = {}
        self.trails: Dict[int, deque] = {}
        self.last_seen_frame: Dict[int, int] = {}
        self.frames_seen: Dict[int, int] = {}
        self.last_state: Dict[int, str] = {}
        self.exited_tracks: Dict[int, float] = {}
        self.events: List[Dict[str, Any]] = []
        self.state_counts: Dict[str, int] = {"Seated": 0, "Standing/Jumping": 0, "Moving": 0, "Head_Down": 0}

    def _fmt_time(self, frame_idx: int) -> str:
        sec = frame_idx / self.fps
        return f"{int(sec // 60):02d}:{int(sec % 60):02d}"

    def update_student(self, track_id: int, bbox: List[float], keypoints: Optional[np.ndarray], frame_h: int, frame_idx: int, frame: Optional[np.ndarray] = None) -> str:
        if track_id not in self.history:
            self.history[track_id] = deque(maxlen=self.buffer_len)
            self.trails[track_id] = deque(maxlen=25)
            self.frames_seen[track_id] = 0

        self.frames_seen[track_id] += 1
        self.last_seen_frame[track_id] = frame_idx

        if track_id in self.exited_tracks:
            exit_sec = self.exited_tracks.pop(track_id)
            ret_sec = frame_idx / self.fps
            dur = round(ret_sec - exit_sec, 1)
            self.events.append({
                "time": self._fmt_time(frame_idx),
                "track_id": track_id,
                "event": f"Returned to room (was out ~{dur}s)",
            })

        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        self.trails[track_id].append((int(cx), int(cy)))
        bw = max(1.0, bbox[2] - bbox[0])
        bh = max(1.0, bbox[3] - bbox[1])
        aspect = bh / bw

        head_low = False
        pose_standing = False
        knee_bent_sit = False
        if keypoints is not None and len(keypoints) >= 17:
            nose_y = keypoints[0][1] if keypoints[0][2] > 0.30 else None
            ls_y = keypoints[5][1] if keypoints[5][2] > 0.30 else None
            if nose_y is not None and ls_y is not None and (nose_y - ls_y) > 0.12 * bh:
                head_low = True

            # Check knee flexion angle when hip, knee, ankle are all visible (bench-corner sitting fix)
            for h_i, k_i, a_i in ((11, 13, 15), (12, 14, 16)):
                if keypoints[h_i][2] > 0.30 and keypoints[k_i][2] > 0.30 and keypoints[a_i][2] > 0.30:
                    a, b, c = keypoints[h_i][:2], keypoints[k_i][:2], keypoints[a_i][:2]
                    rad = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
                    ang = abs(rad * 180.0 / np.pi)
                    if ang > 180.0:
                        ang = 360.0 - ang
                    if ang <= 125.0:
                        knee_bent_sit = True
                    elif ang > 140.0:
                        pose_standing = True

            # If knee angle wasn't conclusive, use torso-normalized leg extension
            if not knee_bent_sit and not pose_standing:
                hips_y = [keypoints[i][1] for i in (11, 12) if keypoints[i][2] > 0.30]
                shlds_y = [keypoints[i][1] for i in (5, 6) if keypoints[i][2] > 0.30]
                knees_y = [keypoints[i][1] for i in (13, 14) if keypoints[i][2] > 0.30]
                ankles_y = [keypoints[i][1] for i in (15, 16) if keypoints[i][2] > 0.30]
                if hips_y and shlds_y:
                    hy = sum(hips_y) / len(hips_y)
                    torso = max(8.0, hy - (sum(shlds_y) / len(shlds_y)))
                    if knees_y and (sum(knees_y) / len(knees_y) - hy) > 0.55 * torso:
                        pose_standing = True
                    if ankles_y and (sum(ankles_y) / len(ankles_y) - hy) > 1.05 * torso:
                        pose_standing = True

        # Fallback when lower body is occluded by desks: aspect >= 1.60
        is_stand_frame = (pose_standing or (not knee_bent_sit and aspect >= 1.60))
        self.history[track_id].append((cx, cy, bh, aspect, head_low, is_stand_frame))
        buf = self.history[track_id]

        raw_state = "Seated"
        if len(buf) >= 3:
            xs = [it[0] for it in buf]
            ys = [it[1] for it in buf]
            disp = float(np.hypot(max(xs) - min(xs), max(ys) - min(ys)))
            stand_votes = sum(1 for it in list(buf)[-7:] if it[5])
            if stand_votes >= 4 or disp > 0.18 * frame_h:
                raw_state = "Standing/Jumping"
            elif disp > 0.08 * frame_h:
                raw_state = "Moving"
            elif len(buf) >= self.head_down_frames and sum(1 for it in buf if it[4]) >= self.head_down_frames:
                raw_state = "Head_Down"
        state = raw_state

        self.state_counts[state] = self.state_counts.get(state, 0) + 1

        if state == "Standing/Jumping" and self.last_state.get(track_id) != "Standing/Jumping" and self.frames_seen[track_id] >= 10:
            crop_p = None
            if self.crop_dir and frame is not None and len(self.events) < 15:
                import os, cv2
                os.makedirs(self.crop_dir, exist_ok=True)
                H, W = frame.shape[:2]
                x1, y1, x2, y2 = max(0, int(bbox[0])), max(0, int(bbox[1])), min(W, int(bbox[2])), min(H, int(bbox[3]))
                if (x2 - x1) > 10 and (y2 - y1) > 10:
                    crop_p = os.path.join(self.crop_dir, f"ev_{len(self.events)}_{track_id}.jpg")
                    cv2.imwrite(crop_p, frame[y1:y2, x1:x2])
            self.events.append({
                "time": self._fmt_time(frame_idx),
                "track_id": track_id,
                "event": "Standing / High Activity",
                "crop_path": crop_p,
            })
        self.last_state[track_id] = state
        return state

    def check_exits(self, frame_idx: int, exit_gap_sec: float = 3.0):
        gap_frames = int(exit_gap_sec * self.fps)
        for tid, last_f in list(self.last_seen_frame.items()):
            if tid not in self.exited_tracks and self.frames_seen.get(tid, 0) >= 15:
                if (frame_idx - last_f) == gap_frames:
                    self.exited_tracks[tid] = last_f / self.fps
                    self.events.append({
                        "time": self._fmt_time(last_f),
                        "track_id": tid,
                        "event": "Left frame / doorway",
                    })

    def get_summary(self, total_frames: int) -> Dict[str, Any]:
        total_obs = max(1, sum(self.state_counts.values()))
        pcts = {k: round(100.0 * v / total_obs, 1) for k, v in self.state_counts.items()}
        end_sec = total_frames / self.fps
        for tid, exit_sec in self.exited_tracks.items():
            dur = round(end_sec - exit_sec, 1)
            if dur >= 3.0:
                self.events.append({
                    "time": self._fmt_time(int(exit_sec * self.fps)),
                    "track_id": tid,
                    "event": f"Remained out until end of clip (~{dur}s)",
                })
        return {"state_percentages": pcts, "events": self.events[:40]}

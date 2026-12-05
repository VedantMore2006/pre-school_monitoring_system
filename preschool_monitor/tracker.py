import numpy as np
from typing import Dict, List, Tuple, Any


def is_wall_drawing_or_chart(bbox: List[float], frame_w: int, frame_h: int) -> bool:
    """High-elevation suppression for the 3 painted wall drawings only."""
    x1, y1, x2, y2 = bbox
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0

    if cx > (0.75 * frame_w) and cy < (0.33 * frame_h):
        return True
    if (240 <= cx <= 390) and (y2 < 210):
        return True
    if (480 <= cx <= 640) and (y2 < 205):
        return True
    return False


def deduplicate_detections(boxes: List[Any], tids: List[int], roles: List[str], iou_thresh: float = 0.40) -> Tuple[List[Any], List[int], List[str]]:
    """Remove overlapping duplicate detections using area-sorted NMS."""
    if len(boxes) <= 1:
        return boxes, tids, roles

    areas = [(b[2] - b[0]) * (b[3] - b[1]) for b in boxes]
    order = list(np.argsort(areas)[::-1])
    keep = []

    while len(order) > 0:
        i = order[0]
        keep.append(i)
        if len(order) == 1:
            break

        bi = boxes[i]
        remaining = []
        for j in order[1:]:
            bj = boxes[j]
            xx1 = max(bi[0], bj[0])
            yy1 = max(bi[1], bj[1])
            xx2 = min(bi[2], bj[2])
            yy2 = min(bi[3], bj[3])
            inter = max(0.0, xx2 - xx1) * max(0.0, yy2 - yy1)
            area_i = (bi[2] - bi[0]) * (bi[3] - bi[1])
            area_j = (bj[2] - bj[0]) * (bj[3] - bj[1])
            union = area_i + area_j - inter
            iou = inter / max(1.0, union)
            contain = inter / max(1.0, area_j)
            if iou < iou_thresh and contain < 0.55:
                remaining.append(j)
        order = remaining

    return [boxes[k] for k in keep], [tids[k] for k in keep], [roles[k] for k in keep]


class SeatedDeskAnchorManager:
    """Temporal desk memory that bridges brief head-down/writing occlusions."""

    def __init__(self, persistence_frames: int = 75, min_confirm_frames: int = 12):
        self.persistence_frames = persistence_frames
        self.min_confirm_frames = min_confirm_frames
        self.anchors: Dict[int, Dict[str, Any]] = {}

    def update(self, detected_tracks: List[Tuple[int, List[float], str]], frame_w: int, frame_h: int) -> List[Tuple[int, List[float], str]]:
        current_tids = set()
        matched_tids = set()

        for tid, bbox, role in detected_tracks:
            current_tids.add(tid)
            matched_tids.add(tid)
            cx = ((bbox[0] + bbox[2]) / 2.0) / frame_w
            cy = ((bbox[1] + bbox[3]) / 2.0) / frame_h

            if tid not in self.anchors:
                self.anchors[tid] = {"pos": (cx, cy), "frames_seen": 1, "missing": 0, "role": role, "bbox": bbox}
            else:
                anc = self.anchors[tid]
                anc["pos"] = (0.9 * anc["pos"][0] + 0.1 * cx, 0.9 * anc["pos"][1] + 0.1 * cy)
                anc["frames_seen"] += 1
                anc["missing"] = 0
                anc["role"] = role
                anc["bbox"] = bbox

        for tid, anc in list(self.anchors.items()):
            if tid not in matched_tids:
                anc["missing"] += 1
                if anc["missing"] > self.persistence_frames:
                    del self.anchors[tid]

        persistent_kids = []
        for tid, anc in self.anchors.items():
            if tid not in current_tids and anc["frames_seen"] >= self.min_confirm_frames and anc["role"] == "Kid":
                persistent_kids.append((tid, anc["bbox"], "Kid"))
        return persistent_kids

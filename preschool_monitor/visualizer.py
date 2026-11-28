import cv2
import numpy as np
from typing import Dict, List, Any, Tuple


def get_track_color(track_id: int) -> Tuple[int, int, int]:
    """Generate a unique, high-contrast BGR color per track ID using the Golden Ratio."""
    hue = int((track_id * 137.508) % 180)
    hsv = np.uint8([[[hue, 225, 245]]])
    bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0][0]
    return int(bgr[0]), int(bgr[1]), int(bgr[2])


def draw_annotations(frame: np.ndarray, bboxes: List[Any], track_ids: List[int], roles: List[str], live_counts: Dict[str, int]) -> np.ndarray:
    """Draw 1px bounding boxes, compact role tags, and a responsive HUD banner."""
    out = frame.copy()
    H, W = out.shape[:2]

    cv2.rectangle(out, (0, 0), (W, 46), (15, 23, 42), -1)
    if W < 800:
        hud_text = f"LIVE COUNTS | Kids: {live_counts.get('kids', 0)} | Adults: {live_counts.get('adults', 0)}"
        cv2.putText(out, hud_text, (10, 27), cv2.FONT_HERSHEY_DUPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    else:
        hud_text = f"LIVE COUNTS  |  Kids: {live_counts.get('kids', 0)}  |  Adults: {live_counts.get('adults', 0)}"
        cv2.putText(out, hud_text, (18, 30), cv2.FONT_HERSHEY_DUPLEX, 0.75, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(out, "PRESCHOOL SPATIAL AI (DAY 2)", (W - 280, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (200, 200, 200), 1, cv2.LINE_AA)

    for bbox, tid, role in zip(bboxes, track_ids, roles):
        x1, y1, x2, y2 = map(int, bbox)
        color = get_track_color(int(tid))
        cv2.rectangle(out, (x1, y1), (x2, y2), color, 1)
        tag = f"#{tid} {'A' if role == 'Adult' else 'K'}"
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.36, 1)
        tag_y = max(y1, th + 4)
        cv2.rectangle(out, (x1, tag_y - th - 4), (x1 + tw + 4, tag_y), color, -1)
        cv2.putText(out, tag, (x1 + 2, tag_y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (10, 10, 10), 1, cv2.LINE_AA)

    return out

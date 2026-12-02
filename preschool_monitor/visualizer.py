import cv2
import numpy as np
from typing import Dict, List, Any, Tuple, Optional


def get_track_color(track_id: int) -> Tuple[int, int, int]:
    """Generate a unique, high-contrast BGR color per track ID using the Golden Ratio."""
    hue = int((track_id * 137.508) % 180)
    hsv = np.uint8([[[hue, 225, 245]]])
    bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0][0]
    return int(bgr[0]), int(bgr[1]), int(bgr[2])


def draw_annotations(
    frame: np.ndarray,
    bboxes: List[Any],
    track_ids: List[int],
    roles: List[str],
    live_counts: Dict[str, int],
    behaviours: Optional[Dict[int, str]] = None,
    trails: Optional[Dict[int, List[Tuple[int, int]]]] = None,
) -> np.ndarray:
    """Draw 1px bounding boxes, behaviour tags, motion trails, and a responsive HUD banner."""
    out = frame.copy()
    H, W = out.shape[:2]

    sit_c = live_counts.get("sit", 0)
    stand_c = live_counts.get("stand", 0)
    kids_c = live_counts.get("kids", 0)
    adults_c = live_counts.get("adults", 0)
    roi_mode = live_counts.get("roi_mode", "DESK_ROI")

    ratio_str = f"1:{kids_c // adults_c}" if adults_c > 0 else "0 ADULTS!"
    alert_active = (adults_c == 0 and kids_c > 0)

    cv2.rectangle(out, (0, 0), (W, 46), (120, 20, 20) if alert_active else (15, 23, 42), -1)
    if W < 800:
        hud_text = f"Kids:{kids_c}(S:{sit_c}|St:{stand_c}) Ad:{adults_c} [{ratio_str}]"
        cv2.putText(out, hud_text, (10, 27), cv2.FONT_HERSHEY_DUPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)
    else:
        hud_text = f"LIVE | Kids: {kids_c} (Sit:{sit_c} | Stand:{stand_c}) | Adults: {adults_c} | Ratio: {ratio_str}"
        cv2.putText(out, hud_text, (15, 30), cv2.FONT_HERSHEY_DUPLEX, 0.64, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(out, f"ROI: {roi_mode}", (W - 185, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (200, 220, 255), 1, cv2.LINE_AA)

    short_map = {"Seated": "Sit", "Standing/Jumping": "Stand", "Moving": "Move", "Head_Down": "Low"}

    for bbox, tid, role in zip(bboxes, track_ids, roles):
        tid_int = int(tid)
        x1, y1, x2, y2 = map(int, bbox)
        color = get_track_color(tid_int)

        # Draw motion trail if available
        if trails and tid_int in trails and len(trails[tid_int]) >= 2:
            pts = trails[tid_int]
            for i in range(1, len(pts)):
                cv2.line(out, pts[i - 1], pts[i], color, 2, cv2.LINE_AA)

        cv2.rectangle(out, (x1, y1), (x2, y2), color, 1)
        beh_str = ""
        if role == "Kid" and behaviours and tid_int in behaviours:
            beh_str = f" [{short_map.get(behaviours[tid_int], 'Sit')}]"
        tag = f"#{tid_int} {'A' if role == 'Adult' else 'K'}{beh_str}"
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.35, 1)
        tag_y = max(y1, th + 4)
        cv2.rectangle(out, (x1, tag_y - th - 4), (x1 + tw + 4, tag_y), color, -1)
        cv2.putText(out, tag, (x1 + 2, tag_y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (10, 10, 10), 1, cv2.LINE_AA)

    return out

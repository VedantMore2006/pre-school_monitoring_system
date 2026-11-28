import cv2
import numpy as np
from typing import Optional


def apply_rotation(frame: np.ndarray, rotate_code: Optional[int]) -> np.ndarray:
    """Rotate a frame if rotate_code is set (e.g. cv2.ROTATE_90_CLOCKWISE)."""
    if rotate_code is None:
        return frame
    return cv2.rotate(frame, rotate_code)


def detect_best_orientation(model, frame: np.ndarray, device, min_ok_count: int = 6) -> Optional[int]:
    """
    Probe frame orientation (0 deg, 90 deg CW, 90 deg CCW) on the first frame.
    Only tests 90-degree rotations if upright (0 deg) finds fewer than `min_ok_count` people.
    Returns the OpenCV rotateCode (or None for 0 deg).
    """
    res0 = model.predict(source=frame, classes=[0], conf=0.15, imgsz=640, device=device, verbose=False)
    count0 = len(res0[0].boxes) if res0[0].boxes is not None else 0
    if count0 >= min_ok_count:
        return None

    best_code = None
    best_count = count0
    for code in (cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE):
        rot = cv2.rotate(frame, code)
        res = model.predict(source=rot, classes=[0], conf=0.15, imgsz=640, device=device, verbose=False)
        cnt = len(res[0].boxes) if res[0].boxes is not None else 0
        if cnt > best_count + 1:
            best_count = cnt
            best_code = code

    return best_code

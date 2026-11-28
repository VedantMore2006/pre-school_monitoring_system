import cv2
import numpy as np
from typing import List, Tuple, Any

from .tracker import is_wall_drawing_or_chart


def apply_clahe_if_dark(frame: np.ndarray, dark_thresh: float = 140.0) -> np.ndarray:
    """Apply gentle LAB-space CLAHE contrast boost for indoor/uneven lighting."""
    gray_mean = float(np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)))
    if gray_mean >= dark_thresh:
        return frame
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    l2 = clahe.apply(l)
    return cv2.cvtColor(cv2.merge((l2, a, b)), cv2.COLOR_LAB2BGR)


class MotionGuidedBackRowEnhancer:
    """
    Monitors the far/back classroom ROI for motion and runs a 2x bicubic + unsharp-mask
    detection pass only when movement is detected, merging non-duplicate boxes cleanly.
    """

    def __init__(self, roi_y_ratio: float = 0.48, upscale: float = 2.0, motion_thresh: float = 0.0015):
        self.roi_y_ratio = roi_y_ratio
        self.upscale = upscale
        self.motion_thresh = motion_thresh
        self.prev_gray = None

    def has_back_row_motion(self, frame: np.ndarray) -> bool:
        h, _ = frame.shape[:2]
        roi_h = int(h * self.roi_y_ratio)
        gray = cv2.cvtColor(frame[:roi_h, :], cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (9, 9), 0)
        if self.prev_gray is None or self.prev_gray.shape != gray.shape:
            self.prev_gray = gray
            return True
        diff = cv2.absdiff(self.prev_gray, gray)
        self.prev_gray = gray
        _, thresh = cv2.threshold(diff, 18, 255, cv2.THRESH_BINARY)
        active_ratio = np.count_nonzero(thresh) / float(thresh.size)
        return active_ratio >= self.motion_thresh

    def enhance_and_detect(self, model, frame: np.ndarray, existing_boxes: List[Any], device) -> List[Tuple[List[float], Any]]:
        h, w = frame.shape[:2]
        roi_h = int(h * self.roi_y_ratio)
        crop = frame[:roi_h, :]
        up_w, up_h = int(w * self.upscale), int(roi_h * self.upscale)
        upscaled = cv2.resize(crop, (up_w, up_h), interpolation=cv2.INTER_CUBIC)
        blurred = cv2.GaussianBlur(upscaled, (0, 0), 1.5)
        enhanced = cv2.addWeighted(upscaled, 1.35, blurred, -0.35, 0)

        res = model.predict(
            source=enhanced,
            classes=[0],
            conf=0.07,
            iou=0.45,
            imgsz=960,
            device=device,
            verbose=False,
        )
        recovered = []
        if res[0].boxes is None or len(res[0].boxes) == 0:
            return recovered

        c_boxes = res[0].boxes.xyxy.cpu().numpy()
        c_kpts = res[0].keypoints.data.cpu().numpy() if res[0].keypoints is not None else [None] * len(c_boxes)

        for cb, ck in zip(c_boxes, c_kpts):
            fx1, fy1, fx2, fy2 = cb[0] / self.upscale, cb[1] / self.upscale, cb[2] / self.upscale, cb[3] / self.upscale
            if is_wall_drawing_or_chart([fx1, fy1, fx2, fy2], w, h):
                continue
            is_dup = False
            area_c = max(1.0, (fx2 - fx1) * (fy2 - fy1))
            for eb in existing_boxes:
                xx1, yy1 = max(fx1, eb[0]), max(fy1, eb[1])
                xx2, yy2 = min(fx2, eb[2]), min(fy2, eb[3])
                inter = max(0.0, xx2 - xx1) * max(0.0, yy2 - yy1)
                area_e = max(1.0, (eb[2] - eb[0]) * (eb[3] - eb[1]))
                iou = inter / max(1.0, area_c + area_e - inter)
                contain = inter / min(area_c, area_e)
                if iou >= 0.35 or contain >= 0.60:
                    is_dup = True
                    break
            if not is_dup:
                if ck is not None:
                    ck_scaled = ck.copy()
                    ck_scaled[:, 0] /= self.upscale
                    ck_scaled[:, 1] /= self.upscale
                else:
                    ck_scaled = None
                recovered.append(([fx1, fy1, fx2, fy2], ck_scaled))
        return recovered

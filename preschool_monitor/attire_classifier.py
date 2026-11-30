import cv2
import numpy as np
from typing import List, Optional, Tuple


def extract_upper_torso_crop(frame: np.ndarray, bbox: List[float], pad_ratio: float = 0.10) -> Optional[np.ndarray]:
    """Extract a square-padded upper-torso crop (top 65% of person bbox) for attire/role classification."""
    H, W = frame.shape[:2]
    x1, y1, x2, y2 = bbox
    bw = max(1.0, x2 - x1)
    bh = max(1.0, y2 - y1)

    ux1 = max(0, int(x1 - pad_ratio * bw))
    uy1 = max(0, int(y1 - pad_ratio * bh))
    ux2 = min(W, int(x2 + pad_ratio * bw))
    uy2 = min(H, int(y1 + 0.65 * bh))

    if (ux2 - ux1) < 16 or (uy2 - uy1) < 16:
        return None
    crop = frame[uy1:uy2, ux1:ux2]
    # Square-pad to preserve aspect ratio for MobileNet / Teachable Machine / CLIP
    ch, cw = crop.shape[:2]
    side = max(ch, cw)
    square = np.zeros((side, side, 3), dtype=np.uint8)
    y_off = (side - ch) // 2
    x_off = (side - cw) // 2
    square[y_off:y_off + ch, x_off:x_off + cw] = crop
    return square


class AttireRoleClassifierPoC:
    """
    Two-stage PoC classifier that wraps a Teachable Machine TFLite model (if provided)
    with a fallback to ground-plane height role ('Kid' vs 'Adult').
    Classes: ['Student_Uniform', 'Teacher', 'Staff', 'Principal']
    """

    def __init__(self, tflite_model_path: Optional[str] = None, labels: Optional[List[str]] = None):
        self.labels = labels or ["Student_Uniform", "Teacher", "Staff", "Principal"]
        self.interpreter = None
        if tflite_model_path:
            try:
                import tensorflow as tf
                self.interpreter = tf.lite.Interpreter(model_path=tflite_model_path)
                self.interpreter.allocate_tensors()
            except Exception as e:
                print(f"[AttireRoleClassifierPoC] TFLite load skipped ({e}); using fallback.")

    def classify_crop(self, crop: Optional[np.ndarray], fallback_role: str = "Kid") -> Tuple[str, float]:
        if self.interpreter is None or crop is None:
            return ("Student_Uniform" if fallback_role == "Kid" else "Teacher"), 1.0

        input_details = self.interpreter.get_input_details()
        output_details = self.interpreter.get_output_details()
        ih, iw = input_details[0]["shape"][1:3]
        img = cv2.resize(crop, (iw, ih))
        inp = np.expand_dims(img.astype(np.float32) / 255.0, axis=0)
        self.interpreter.set_tensor(input_details[0]["index"], inp)
        self.interpreter.invoke()
        probs = self.interpreter.get_tensor(output_details[0]["index"])[0]
        idx = int(np.argmax(probs))
        return self.labels[idx], float(probs[idx])

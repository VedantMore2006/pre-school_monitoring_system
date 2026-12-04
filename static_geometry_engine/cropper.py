"""Margin-Expanded Dynamic Crop Extractor & Upscaler."""

from dataclasses import dataclass
from typing import List, Tuple
import cv2
import numpy as np


@dataclass
class DynamicCrop:
    bbox: Tuple[int, int, int, int]
    image: np.ndarray


class DynamicCropExtractor:
    """Extracts dynamic regions, expands margins to capture full body, and upscales."""

    def __init__(
        self,
        min_area: int = 120,
        pad_x_ratio: float = 0.25,
        pad_top_ratio: float = 0.25,
        pad_bottom_ratio: float = 0.75,
        min_pad_px: int = 12,
        upscale: float = 2.0,
        min_side_px: int = 256,
    ):
        self.min_area = min_area
        self.pad_x_ratio = pad_x_ratio
        self.pad_top_ratio = pad_top_ratio
        self.pad_bottom_ratio = pad_bottom_ratio
        self.min_pad_px = min_pad_px
        self.upscale = upscale
        self.min_side_px = min_side_px

    def _expand_box(self, x: int, y: int, bw: int, bh: int, w: int, h: int) -> Tuple[int, int, int, int]:
        px = max(self.min_pad_px, int(bw * self.pad_x_ratio))
        pt = max(self.min_pad_px, int(bh * self.pad_top_ratio))
        pb = max(self.min_pad_px, int(bh * self.pad_bottom_ratio))
        return (
            max(0, x - px),
            max(0, y - pt),
            min(w, x + bw + px),
            min(h, y + bh + pb),
        )

    @staticmethod
    def _merge_overlapping(boxes: List[Tuple[int, int, int, int]]) -> List[Tuple[int, int, int, int]]:
        if not boxes:
            return []
        merged = list(boxes)
        changed = True
        while changed:
            changed = False
            out: List[Tuple[int, int, int, int]] = []
            while merged:
                a = merged.pop(0)
                ax1, ay1, ax2, ay2 = a
                did_merge = False
                for i, b in enumerate(out):
                    bx1, by1, bx2, by2 = b
                    if ax1 <= bx2 and ax2 >= bx1 and ay1 <= by2 and ay2 >= by1:
                        out[i] = (min(ax1, bx1), min(ay1, by1), max(ax2, bx2), max(ay2, by2))
                        did_merge = True
                        changed = True
                        break
                if not did_merge:
                    out.append(a)
            merged = out
        return merged

    def extract_crops(self, frame: np.ndarray, dyn_mask: np.ndarray) -> List[DynamicCrop]:
        h, w = frame.shape[:2]
        contours, _ = cv2.findContours(dyn_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        raw_boxes: List[Tuple[int, int, int, int]] = []
        for cnt in contours:
            if cv2.contourArea(cnt) < self.min_area:
                continue
            x, y, bw, bh = cv2.boundingRect(cnt)
            raw_boxes.append(self._expand_box(x, y, bw, bh, w, h))

        merged = self._merge_overlapping(raw_boxes)
        crops: List[DynamicCrop] = []
        for x1, y1, x2, y2 in merged:
            roi = frame[y1:y2, x1:x2]
            if roi.size == 0:
                continue
            ch, cw = roi.shape[:2]
            scale = max(self.upscale, self.min_side_px / max(1, min(ch, cw)))
            if scale > 1.0:
                roi = cv2.resize(roi, (int(cw * scale), int(ch * scale)), interpolation=cv2.INTER_CUBIC)
            crops.append(DynamicCrop(bbox=(x1, y1, x2, y2), image=roi))
        return crops

import os
import time
import uuid
import json
import urllib.parse
import asyncio
import subprocess
from typing import Dict, Any, List, Optional, Tuple, Set
import cv2
import numpy as np
import torch
from ultralytics import YOLO

from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

# Working directories
BASE_DIR = os.path.abspath(os.getcwd())
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ByteTrack configuration tuned for seated preschool classroom
BYTETRACK_CONFIG_PATH = os.path.join(BASE_DIR, "preschool_bytetrack.yaml")
with open(BYTETRACK_CONFIG_PATH, "w") as f:
    f.write("""
tracker_type: bytetrack
track_high_thresh: 0.15
track_low_thresh: 0.05
new_track_thresh: 0.18
track_buffer: 90
match_thresh: 0.78
fuse_score: True
""")

# In-memory Task State Registry
tasks: Dict[str, Dict[str, Any]] = {}

# ------------------------------------------------------------------
# Module 1: Distinct Color Palette Generator (Golden Ratio HSV)
# ------------------------------------------------------------------
def get_track_color(track_id: int) -> Tuple[int, int, int]:
    """
    Generates a unique, high-contrast BGR color for each track ID
    so overlapping bounding boxes can be immediately distinguished.
    """
    hue = int((track_id * 137.508) % 180)
    hsv = np.uint8([[[hue, 225, 245]]])
    bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0][0]
    return (int(bgr[0]), int(bgr[1]), int(bgr[2]))

# ------------------------------------------------------------------
# Module 2: Perspective-Aware Role Classifier
# ------------------------------------------------------------------
class PerspectiveRoleClassifier:
    """
    Classifies tracked individuals into 'Adult' vs 'Kid' with
    perspective depth normalization along the downward-looking CCTV plane.
    """
    def __init__(self):
        self.track_history: Dict[int, List[str]] = {}

    def classify(self, track_id: int, bbox: List[float], keypoints: Optional[np.ndarray], frame_height: int, frame_width: int) -> str:
        x1, y1, x2, y2 = bbox
        box_h = max(1.0, y2 - y1)
        bottom_y = y2
        norm_bottom_y = np.clip(bottom_y / float(frame_height), 0.1, 1.0)

        # Expected adult height in pixels at this ground-plane Y position
        expected_adult_h = frame_height * (0.24 + 0.46 * norm_bottom_y)
        height_ratio = box_h / max(1.0, expected_adult_h)

        torso_score = 0.0
        if keypoints is not None and len(keypoints) >= 13:
            try:
                l_sh, r_sh = keypoints[5][:2], keypoints[6][:2]
                l_hip, r_hip = keypoints[11][:2], keypoints[12][:2]
                conf_kpts = [keypoints[5][2], keypoints[6][2], keypoints[11][2], keypoints[12][2]]
                if min(conf_kpts) > 0.20:
                    mid_sh_y = (l_sh[1] + r_sh[1]) / 2.0
                    mid_hip_y = (l_hip[1] + r_hip[1]) / 2.0
                    torso_pixels = abs(mid_hip_y - mid_sh_y)
                    expected_torso_h = expected_adult_h * 0.35
                    torso_score = torso_pixels / max(1.0, expected_torso_h)
            except Exception:
                pass

        is_adult = (height_ratio >= 0.78) or (torso_score >= 0.80)
        vote = "Adult" if is_adult else "Kid"

        if track_id not in self.track_history:
            self.track_history[track_id] = []
        self.track_history[track_id].append(vote)

        recent = self.track_history[track_id][-45:]
        adult_votes = sum(1 for v in recent if v == "Adult")
        return "Adult" if adult_votes >= (len(recent) * 0.45) else "Kid"

    def get_cumulative_counts(self) -> Dict[str, int]:
        adults, kids = 0, 0
        for tid, votes in self.track_history.items():
            if len(votes) < 8:
                continue
            recent = votes[-30:]
            if sum(1 for v in recent if v == "Adult") >= (len(recent) * 0.45):
                adults += 1
            else:
                kids += 1
        return {"adults": adults, "kids": kids}

# ------------------------------------------------------------------
# Module 3: Wall Poster & Static Drawing Suppressor
# ------------------------------------------------------------------
def is_wall_drawing_or_chart(bbox: List[float], frame_w: int, frame_h: int) -> bool:
    """
    High-elevation suppression for the 3 painted wall drawings only.
    Real seated students in row 4 always extend down into desks (y2 >= 225).
    Drawings on the wall end high up (y2 < 210).
    1. Top-right alphabet chart: x > 0.75 * W, y < 0.33 * H
    2. 'Kicking' boy mural: x in [240..390], y2 < 210
    3. 'Crying' boy mural: x in [480..640], y2 < 205
    """
    x1, y1, x2, y2 = bbox
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0

    # 1. Top-right alphabet chart
    if cx > (0.75 * frame_w) and cy < (0.33 * frame_h):
        return True

    # 2. 'Kicking' painted mural on back wall (strictly upper plaster wall)
    if (240 <= cx <= 390) and (y2 < 210):
        return True

    # 3. 'Crying' painted mural on back wall (strictly upper plaster wall)
    if (480 <= cx <= 640) and (y2 < 205):
        return True

    return False


# ------------------------------------------------------------------
# Module 3.5: Motion-Guided Back-Row Enhancement Pipeline
# ------------------------------------------------------------------
class MotionGuidedBackRowEnhancer:
    def __init__(self, roi_y_ratio: float = 0.48, upscale: float = 2.0, motion_thresh: float = 0.0015):
        self.roi_y_ratio = roi_y_ratio
        self.upscale = upscale
        self.motion_thresh = motion_thresh
        self.prev_gray = None

    def has_back_row_motion(self, frame: np.ndarray) -> bool:
        h, w = frame.shape[:2]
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
        # Gentle detail sharpening for distant heads
        blurred = cv2.GaussianBlur(upscaled, (0, 0), 1.5)
        enhanced = cv2.addWeighted(upscaled, 1.35, blurred, -0.35, 0)

        res = model.predict(
            source=enhanced,
            classes=[0],
            conf=0.07,
            iou=0.45,
            imgsz=960,
            device=device,
            verbose=False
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
            # Check overlap/containment against existing main-frame boxes to prevent duplicate counting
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

# ------------------------------------------------------------------
# Module 4: Spatial Deduplication (Removes Recurring Overlapping Boxes)
# ------------------------------------------------------------------
def deduplicate_detections(boxes: List[Any], tids: List[int], roles: List[str], iou_thresh: float = 0.40) -> Tuple[List[Any], List[int], List[str]]:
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
            w = max(0.0, xx2 - xx1)
            h = max(0.0, yy2 - yy1)
            inter = w * h
            area_i = (bi[2] - bi[0]) * (bi[3] - bi[1])
            area_j = (bj[2] - bj[0]) * (bj[3] - bj[1])
            union = area_i + area_j - inter
            iou = inter / max(1.0, union)
            if iou < iou_thresh:
                remaining.append(j)
        order = remaining

    return [boxes[k] for k in keep], [tids[k] for k in keep], [roles[k] for k in keep]

# ------------------------------------------------------------------
# Module 5: Seated Desk Anchor Manager (Temporal Persistence)
# ------------------------------------------------------------------
class SeatedDeskAnchorManager:
    def __init__(self, persistence_frames: int = 75, min_confirm_frames: int = 15):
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
                self.anchors[tid] = {
                    "pos": (cx, cy),
                    "frames_seen": 1,
                    "missing": 0,
                    "role": role,
                    "bbox": bbox
                }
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

# ------------------------------------------------------------------
# Module 6: Spatial Telemetry Auditor
# ------------------------------------------------------------------
class SpatialTelemetryAuditor:
    ZONES = {
        "L4_back_left_window": (0.08, 0.12, 0.26, 0.35, 2),
        "L3_row3_left":        (0.10, 0.28, 0.28, 0.46, 2),
        "L2_row2_left":        (0.12, 0.40, 0.30, 0.62, 2),
        "L1_front_left":       (0.14, 0.60, 0.40, 0.98, 2),
        "C4_back_center_wall": (0.32, 0.12, 0.56, 0.35, 2),
        "C3_row3_center":      (0.35, 0.28, 0.58, 0.48, 2),
        "C2_row2_center":      (0.38, 0.45, 0.62, 0.66, 3),
        "C1_front_center":     (0.48, 0.60, 0.76, 0.98, 3),
        "R4_back_right_chart": (0.54, 0.12, 0.76, 0.36, 2),
        "R3_row3_right":       (0.62, 0.25, 0.86, 0.46, 2),
        "R2_row2_right":       (0.72, 0.40, 0.92, 0.62, 2),
        "R1_front_right":      (0.84, 0.55, 0.99, 0.88, 2),
        "WALL_FP_chart":       (0.75, 0.00, 0.88, 0.33, 0),
    }

    def __init__(self, frame_w: int, frame_h: int):
        self.frame_w = frame_w
        self.frame_h = frame_h
        self.zone_detections = {z: [] for z in self.ZONES}
        self.live_kid_counts = []
        self.live_adult_counts = []
        self.adult_active_frames = 0

    def update_frame(self, bboxes: List[Any], track_ids: List[int], roles: List[str]):
        k_count = sum(1 for r in roles if r == "Kid")
        a_count = sum(1 for r in roles if r == "Adult")
        self.live_kid_counts.append(k_count)
        self.live_adult_counts.append(a_count)
        if a_count > 0:
            self.adult_active_frames += 1

        zone_counts = {z: 0 for z in self.ZONES}
        for bbox, role in zip(bboxes, roles):
            cx = ((bbox[0] + bbox[2]) / 2.0) / self.frame_w
            cy = ((bbox[1] + bbox[3]) / 2.0) / self.frame_h
            for z_name, (x1, y1, x2, y2, _) in self.ZONES.items():
                if x1 <= cx <= x2 and y1 <= cy <= y2:
                    zone_counts[z_name] += 1
                    break

        for z, c in zone_counts.items():
            self.zone_detections[z].append(c)

    def generate_audit_report(self) -> Dict[str, Any]:
        k_arr = np.array(self.live_kid_counts) if self.live_kid_counts else np.array([0])
        a_arr = np.array(self.live_adult_counts) if self.live_adult_counts else np.array([0])

        zone_report = {}
        weak_zones = []
        for z, (x1, y1, x2, y2, exp) in self.ZONES.items():
            c_arr = np.array(self.zone_detections[z]) if self.zone_detections[z] else np.array([0])
            avg_c = float(np.mean(c_arr))
            coverage_ratio = round(avg_c / max(1, exp), 2) if exp > 0 else 0.0
            status = "PASS" if coverage_ratio >= 0.70 else ("WARNING" if coverage_ratio >= 0.40 else "FAIL")
            if status != "PASS" and exp > 0:
                weak_zones.append(z)
            zone_report[z] = {
                "expected": exp,
                "mean_detected": round(avg_c, 2),
                "max_detected": int(np.max(c_arr)),
                "coverage": coverage_ratio,
                "status": status
            }

        return {
            "ground_truth_target": 28,
            "live_student_metrics": {
                "p10_lowest_frame_count": int(np.percentile(k_arr, 10)),
                "median_frame_count": int(np.median(k_arr)),
                "p90_highest_frame_count": int(np.percentile(k_arr, 90)),
                "max_simultaneous_kids": int(np.max(k_arr)),
            },
            "adult_metrics": {
                "active_adult_presence_percent": round((self.adult_active_frames / max(1, len(k_arr))) * 100, 1),
                "median_adults": int(np.median(a_arr))
            },
            "false_positive_checks": {
                "wall_poster_detections": int(np.sum(self.zone_detections["WALL_FP_chart"])),
                "status": "CLEAN" if np.sum(self.zone_detections["WALL_FP_chart"]) == 0 else "LEAKAGE"
            },
            "weak_zones_needing_tuning": weak_zones,
            "zone_spatial_breakdown": zone_report
        }

# ------------------------------------------------------------------
# Module 7: Clean Thin-Line Visual Annotation Renderer
# ------------------------------------------------------------------
def draw_detections(frame: np.ndarray, bboxes: List[Any], track_ids: List[int], roles: List[str], live_counts: Dict[str, int]) -> np.ndarray:
    out = frame.copy()
    H, W = out.shape[:2]

    # Sleek HUD Bar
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
        color = get_track_color(tid) if role == "Kid" else (245, 158, 11)  # Distinct track color for kids

        # Thin, crisp 1-pixel bounding box
        cv2.rectangle(out, (x1, y1), (x2, y2), color, 1, cv2.LINE_AA)

        # Corner brackets for easy visual distinction
        c_len = min(10, max(4, (x2 - x1) // 5))
        cv2.line(out, (x1, y1), (x1 + c_len, y1), color, 2)
        cv2.line(out, (x1, y1), (x1, y1 + c_len), color, 2)
        cv2.line(out, (x2, y2), (x2 - c_len, y2), color, 2)
        cv2.line(out, (x2, y2), (x2, y2 - c_len), color, 2)

        # Compact, unobtrusive label tag
        label = f"#{tid} {role[0]}"  # e.g. '#204 K' or '#204 A'
        (lw, lh), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.38, 1)
        tag_y1 = max(0, y1 - lh - 4)
        cv2.rectangle(out, (x1, tag_y1), (x1 + lw + 4, y1), color, -1)
        cv2.putText(out, label, (x1 + 2, y1 - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 0), 1, cv2.LINE_AA)

    return out

# ------------------------------------------------------------------
# Module 8: End-to-End CV Inference Pipeline
# ------------------------------------------------------------------
def run_cv_pipeline(task_id: str, input_path: str, output_path: str):
    print(f"[Task {task_id}] Initializing Day 2 Production Pipeline (Tuned High-Resolution Back-Row Recall)...")
    device = 0 if torch.cuda.is_available() else "cpu"
    model = YOLO("yolov8s-pose.pt")

    cap = cv2.VideoCapture(input_path)
    ret_test, _ = cap.read() if cap.isOpened() else (False, None)
    if not cap.isOpened() or not ret_test:
        if cap.isOpened():
            cap.release()
        print(f"[Task {task_id}] OpenCV could not decode {input_path} (e.g. AV1). Transcoding to H.264 via ffmpeg...")
        fixed_input = os.path.join(UPLOAD_DIR, f"decoded_{task_id}.mp4")
        subprocess.run(["ffmpeg", "-y", "-i", input_path, "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", fixed_input], check=True)
        cap = cv2.VideoCapture(fixed_input)
        if not cap.isOpened():
            tasks[task_id]["status"] = "failed"
            tasks[task_id]["error"] = "Failed to read input video even after ffmpeg transcode."
            return
    else:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

    temp_raw_output = os.path.join(OUTPUT_DIR, f"temp_raw_{task_id}.avi")
    fourcc = cv2.VideoWriter_fourcc(*"MJPG")
    writer = cv2.VideoWriter(temp_raw_output, fourcc, fps, (width, height))

    classifier = PerspectiveRoleClassifier()
    auditor = SpatialTelemetryAuditor(width, height)
    anchor_mgr = SeatedDeskAnchorManager(persistence_frames=75, min_confirm_frames=12)
    back_enhancer = MotionGuidedBackRowEnhancer(roi_y_ratio=0.48, upscale=2.0, motion_thresh=0.0015)

    tasks[task_id].update({
        "total_frames": total_frames,
        "current_frame": 0,
        "progress": 0,
        "status": "processing",
        "message": "Executing High-Detail YOLOv8s-Pose & ByteTrack..."
    })

    start_time = time.time()
    frame_idx = 0

    try:
        while cap.isOpened():
            if tasks[task_id].get("cancelled", False):
                print(f"[Task {task_id}] Cancelled by user.")
                tasks[task_id]["status"] = "failed"
                tasks[task_id]["error"] = "Cancelled by user."
                break

            ret, frame = cap.read()
            if not ret:
                break

            frame_idx += 1

            # Run high-detail inference at 1080px resolution for back rows
            results = model.track(
                source=frame,
                classes=[0],
                conf=0.08,                    # Ultra-sensitive confidence threshold to capture back row heads
                iou=0.45,
                imgsz=1080,                   # Full 1080 resolution on T4 GPU for tiny back row features
                tracker=BYTETRACK_CONFIG_PATH,
                persist=True,
                verbose=False,
                device=device
            )

            detected_boxes = []
            detected_tids = []
            detected_roles = []
            raw_track_tuples = []

            if results and len(results) > 0 and results[0].boxes is not None and results[0].boxes.id is not None:
                boxes = results[0].boxes.xyxy.cpu().numpy()
                tids = results[0].boxes.id.int().cpu().numpy()
                kpts = results[0].keypoints.data.cpu().numpy() if results[0].keypoints is not None else [None] * len(boxes)

                for bbox, tid, kp in zip(boxes, tids, kpts):
                    if is_wall_drawing_or_chart(bbox, width, height):
                        continue
                    role = classifier.classify(int(tid), bbox, kp, height, width)
                    detected_boxes.append(bbox)
                    detected_tids.append(int(tid))
                    detected_roles.append(role)
                    raw_track_tuples.append((int(tid), bbox, role))

            # Motion-Guided Back-Row Enhancement Pass (only when motion is detected in far ROI)
            if back_enhancer.has_back_row_motion(frame):
                recovered_back = back_enhancer.enhance_and_detect(model, frame, detected_boxes, device)
                for r_idx, (rb, rkp) in enumerate(recovered_back):
                    pseudo_tid = 9000 + (frame_idx % 50) * 20 + r_idx
                    role = classifier.classify(pseudo_tid, rb, rkp, height, width)
                    detected_boxes.append(rb)
                    detected_tids.append(pseudo_tid)
                    detected_roles.append(role)

            # Seated desk anchor memory
            persistent_kids = anchor_mgr.update(raw_track_tuples, width, height)
            for p_tid, p_box, p_role in persistent_kids:
                detected_boxes.append(p_box)
                detected_tids.append(p_tid)
                detected_roles.append(p_role)

            # Deduplicate overlapping boxes
            final_boxes, final_tids, final_roles = deduplicate_detections(detected_boxes, detected_tids, detected_roles, iou_thresh=0.45)

            live_frame_counts = {
                "kids": sum(1 for r in final_roles if r == "Kid"),
                "adults": sum(1 for r in final_roles if r == "Adult")
            }

            auditor.update_frame(final_boxes, final_tids, final_roles)
            annotated_frame = draw_detections(frame, final_boxes, final_tids, final_roles, live_frame_counts)
            writer.write(annotated_frame)

            if frame_idx % 5 == 0 or frame_idx == total_frames:
                elapsed = time.time() - start_time
                cur_fps = frame_idx / max(1e-5, elapsed)
                progress = int((frame_idx / max(1, total_frames)) * 100)
                tasks[task_id].update({
                    "current_frame": frame_idx,
                    "progress": min(98, progress),
                    "fps": round(cur_fps, 1),
                    "live_counts": live_frame_counts
                })
                print(f"[Task {task_id}] Frame {frame_idx}/{total_frames} ({progress}%) - {cur_fps:.1f} FPS | Active: Kids={live_frame_counts['kids']}, Adults={live_frame_counts['adults']}")

    except Exception as e:
        print(f"[Task {task_id}] Error: {str(e)}")
        tasks[task_id]["status"] = "failed"
        tasks[task_id]["error"] = str(e)
        return
    finally:
        cap.release()
        writer.release()

    if tasks[task_id].get("status") == "failed":
        return

    # Re-encode to browser-streamable H.264 MP4 with ffmpeg
    tasks[task_id].update({
        "message": "Re-encoding video to H.264 for web streaming & download...",
        "progress": 99
    })
    print(f"[Task {task_id}] Re-encoding video to H.264 via ffmpeg: {output_path}")
    ffmpeg_cmd = [
        "ffmpeg", "-y", "-i", temp_raw_output,
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        output_path
    ]
    ffmpeg_res = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
    if ffmpeg_res.returncode != 0:
        print(f"[Task {task_id}] FFmpeg error: {ffmpeg_res.stderr}")
    else:
        print(f"[Task {task_id}] FFmpeg successfully encoded {output_path} ({os.path.getsize(output_path)} bytes)")

    if os.path.exists(temp_raw_output):
        os.remove(temp_raw_output)

    total_time = time.time() - start_time
    final_counts = classifier.get_cumulative_counts()
    audit_report = auditor.generate_audit_report()
    out_filename = os.path.basename(output_path)
    audit_filename = f"audit_{task_id}.json"
    audit_filepath = os.path.join(OUTPUT_DIR, audit_filename)
    with open(audit_filepath, "w") as f:
        json.dump(audit_report, f, indent=2)

    tasks[task_id].update({
        "status": "completed",
        "progress": 100,
        "message": "Completed",
        "result": {
            "filename": out_filename,
            "download_url": f"/api/v1/download/{out_filename}",
            "audit_url": f"/api/v1/telemetry/{task_id}",
            "counts": final_counts,
            "total_frames": frame_idx,
            "processing_time_sec": round(total_time, 2),
            "avg_fps": round(frame_idx / max(1e-5, total_time), 1),
            "spatial_audit": audit_report
        }
    })
    print(f"[Task {task_id}] Finished! Total unique Kids: {final_counts['kids']}, Adults: {final_counts['adults']}")
    print(f"[Task {task_id}] Audit report saved to {audit_filepath}")

# ------------------------------------------------------------------
# Module 9: FastAPI Server & Application Routing
# ------------------------------------------------------------------
app = FastAPI(title="Preschool Spatial Monitoring System - Day 2 Clean Visuals", version="2.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "version": "Day 2 Clean Visuals (1px, Unique Track Colors, Deduplication)",
        "gpu": torch.cuda.is_available(),
        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        "uploads_count": len(os.listdir(UPLOAD_DIR)),
        "outputs_count": len(os.listdir(OUTPUT_DIR))
    }

@app.post("/api/v1/process")
async def process_video(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    task_id = str(uuid.uuid4())[:8]
    raw_name = os.path.basename(file.filename or "video.mp4")
    stem, ext = os.path.splitext(raw_name)
    clean_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in stem).strip("_")
    clean_ext = ext.lower() if ext else ".mp4"
    
    input_filename = f"{task_id}_{clean_stem}{clean_ext}"
    output_filename = f"annotated_{task_id}_{clean_stem}.mp4"
    
    input_path = os.path.join(UPLOAD_DIR, input_filename)
    output_path = os.path.join(OUTPUT_DIR, output_filename)

    with open(input_path, "wb") as buffer:
        while content := await file.read(1024 * 1024):  # 1MB chunks
            buffer.write(content)

    tasks[task_id] = {
        "task_id": task_id,
        "status": "queued",
        "progress": 0,
        "current_frame": 0,
        "total_frames": 0,
        "fps": 0.0,
        "live_counts": {"kids": 0, "adults": 0},
        "message": "Task queued in Colab GPU pipeline..."
    }

    background_tasks.add_task(run_cv_pipeline, task_id, input_path, output_path)
    return {"task_id": task_id, "status": "queued", "message": "Video uploaded successfully."}

@app.get("/api/v1/status/{task_id}")
def get_task_status(task_id: str):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]

@app.get("/api/v1/telemetry/{task_id}")
def get_task_telemetry(task_id: str):
    audit_filename = f"audit_{task_id}.json"
    audit_filepath = os.path.join(OUTPUT_DIR, audit_filename)
    if not os.path.exists(audit_filepath):
        raise HTTPException(status_code=404, detail="Audit report not found")
    with open(audit_filepath, "r") as f:
        return json.load(f)

@app.get("/api/v1/download/{filename}")
def download_video(filename: str):
    decoded_filename = urllib.parse.unquote(filename)
    file_path = os.path.join(OUTPUT_DIR, decoded_filename)
    if not os.path.exists(file_path):
        file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        for f in os.listdir(OUTPUT_DIR):
            if f.endswith(".mp4") and filename in f:
                file_path = os.path.join(OUTPUT_DIR, f)
                break

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"File {filename} not found in outputs folder.")
    return FileResponse(file_path, media_type="video/mp4", filename=os.path.basename(file_path))

@app.post("/api/v1/cancel/{task_id}")
def cancel_task(task_id: str):
    if task_id in tasks:
        tasks[task_id]["cancelled"] = True
        return {"status": "cancelled"}
    raise HTTPException(status_code=404, detail="Task not found")

print("FastAPI Server & Day 2 Clean Visuals Modules successfully loaded!")


# ------------------------------------------------------------------
# Batch Evaluation Runner for Google Drive Test Clips
# ------------------------------------------------------------------
def run_batch_drive_evaluation(input_dir: str, output_dir: str):
    if not os.path.exists(input_dir):
        print(f"Input directory not found: {input_dir}")
        return
    os.makedirs(output_dir, exist_ok=True)
    video_files = sorted([f for f in os.listdir(input_dir) if f.lower().endswith(('.mp4', '.mkv', '.webm', '.avi'))])
    print(f"=== Starting Batch Evaluation on {len(video_files)} clips ===")
    summary_all = {}

    for vf in video_files:
        in_path = os.path.join(input_dir, vf)
        base_name = os.path.splitext(vf)[0]
        out_vid_path = os.path.join(output_dir, f"{base_name}_annotated.mp4")
        out_json_path = os.path.join(output_dir, f"{base_name}_report.json")
        tid = f"batch_{base_name}"
        tasks[tid] = {"status": "queued", "progress": 0, "cancelled": False}

        print(f"\n>>> Processing: {vf} ...")
        run_cv_pipeline(tid, in_path, out_vid_path)

        if tasks[tid].get("status") == "completed":
            # Save telemetry JSON alongside the annotated video
            report = tasks[tid].get("telemetry_summary", {})
            report["video_file"] = vf
            report["processing_fps"] = tasks[tid].get("fps", 0)
            with open(out_json_path, "w") as jf:
                json.dump(report, jf, indent=2)
            summary_all[vf] = report.get("live_student_metrics", {})
            print(f"<<< Completed {vf}: {summary_all[vf]} | Saved to {out_vid_path}")
        else:
            print(f"<<< FAILED {vf}: {tasks[tid].get('error')}")

    with open(os.path.join(output_dir, "batch_summary.json"), "w") as sf:
        json.dump(summary_all, sf, indent=2)
    print("\n=== Batch Evaluation Complete! Download outputs from Google Drive. ===")



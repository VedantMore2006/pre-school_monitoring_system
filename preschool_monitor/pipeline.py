import os
import json
import time
import resource
import subprocess
from typing import Dict, Any
import cv2
import numpy as np
import torch
from ultralytics import YOLO, RTDETR

from .config import UPLOAD_DIR, OUTPUT_DIR, ensure_bytetrack_config
from .orientation import detect_best_orientation, apply_rotation
from .enhancer import MotionGuidedBackRowEnhancer, apply_clahe_if_dark
from .classifier import PerspectiveRoleClassifier
from .tracker import SeatedDeskAnchorManager, deduplicate_detections, is_wall_drawing_or_chart
from .visualizer import draw_annotations
from .behaviour import PeerConsensusBehaviourTracker
from .pdf_report import generate_behaviour_pdf
from .homography import ClassroomHomography
from static_geometry_engine import GeometryConfig, StaticGeometryCalibrator, EdgeBumpValidator

tasks: Dict[str, Dict[str, Any]] = {}


def _get_total_ram_mb() -> float:
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return round(int(line.split()[1]) / 1024.0, 1)
    except Exception:
        pass
    return 0.0


def _get_rss_mb() -> float:
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return round(int(line.split()[1]) / 1024.0, 1)
    except Exception:
        pass
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)


def run_cv_pipeline(
    task_id: str,
    input_path: str,
    output_path: str,
    model_weights: str = "yolov8s-pose.pt",
    custom_model: Any = None,
    dynamic_mode: bool = True,
    mode: str = "balanced",
    save_annotated: bool | None = None,
    save_birdseye: bool | None = None,
    save_roi: bool | None = None,
    save_dynamic: bool | None = None,
    save_static_vs_dynamic: bool | None = None,
    frame_skip: int = 1,
    conf_thresh: float = 0.11,
):
    """Run the Pose/Detection + ByteTrack + Static-First Geometry pipeline.

    Modes:
      - 'super_fast': JSON + PDF only (no video writers).
      - 'balanced' (default): JSON + PDF + _annotated.mp4 only.
      - 'debug': All videos (_annotated, _birdseye, _roi, _dynamic, _static_vs_dynamic).
    """
    m = mode.lower()
    if m == "super_fast":
        defaults = (False, False, False, False, False)
    elif m == "debug":
        defaults = (True, True, True, True, True)
    else:
        defaults = (True, False, False, False, False)

    do_ann = defaults[0] if save_annotated is None else save_annotated
    do_bird = defaults[1] if save_birdseye is None else save_birdseye
    do_roi = defaults[2] if save_roi is None else save_roi
    do_dyn = defaults[3] if save_dynamic is None else save_dynamic
    do_svd = defaults[4] if save_static_vs_dynamic is None else save_static_vs_dynamic
    total_ram_mb = _get_total_ram_mb()
    ram_start_mb = _get_rss_mb()
    ram_spikes: List[Dict[str, Any]] = []

    def _log_ram(stage: str, package: str, prev_mb: float) -> float:
        cur_mb = _get_rss_mb()
        delta = round(cur_mb - prev_mb, 1)
        if delta > 200.0:
            ram_spikes.append({"stage": stage, "package": package, "rss_mb": cur_mb, "delta_mb": delta})
        return cur_mb

    bytetrack_cfg = ensure_bytetrack_config()
    device = 0 if torch.cuda.is_available() else "cpu"
    if custom_model is not None:
        model = custom_model
    elif str(model_weights).lower().startswith("rtdetr"):
        model = RTDETR(model_weights)
    elif device == "cpu" and model_weights in ("yolov8s-pose.pt", "yolov8n-pose.pt") and os.path.exists("models/yolov8n-pose_int8_openvino_model"):
        model = YOLO("models/yolov8n-pose_int8_openvino_model", task="pose")
        model_weights = "models/yolov8n-pose_int8_openvino_model"
    elif device == "cpu" and model_weights == "yolov8s-pose.pt" and os.path.exists("models/yolov8s-pose_int8_openvino_model"):
        model = YOLO("models/yolov8s-pose_int8_openvino_model", task="pose")
        model_weights = "models/yolov8s-pose_int8_openvino_model"
    elif device == "cpu" and model_weights == "yolov8s-pose.pt" and os.path.exists("models/yolov8s-pose_openvino_model"):
        model = YOLO("models/yolov8s-pose_openvino_model", task="pose")
        model_weights = "models/yolov8s-pose_openvino_model"
    else:
        model = YOLO(model_weights)
    ram_after_model = _log_ram("model_load", "ultralytics/torch", ram_start_mb)

    decoded_path = input_path
    cap = cv2.VideoCapture(input_path)
    ret_test, first_frame = cap.read() if cap.isOpened() else (False, None)
    if not cap.isOpened() or not ret_test:
        if cap.isOpened():
            cap.release()
        print(f"[Task {task_id}] OpenCV could not decode {input_path}. Transcoding to H.264 via ffmpeg...")
        fixed_input = os.path.join(UPLOAD_DIR, f"decoded_{task_id}.mp4")
        subprocess.run(
            ["ffmpeg", "-y", "-i", input_path, "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", fixed_input],
            check=True,
        )
        decoded_path = fixed_input
        cap = cv2.VideoCapture(fixed_input)
        ret_test, first_frame = cap.read() if cap.isOpened() else (False, None)
        if not cap.isOpened() or not ret_test:
            tasks[task_id]["status"] = "failed"
            tasks[task_id]["error"] = "Failed to read input video even after ffmpeg transcode."
            return

    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

    # Auto-detect 90-degree rotation on frame 0
    rotate_code = detect_best_orientation(model, first_frame, device)
    if rotate_code is not None:
        print(f"[Task {task_id}] Auto-detected sideways orientation; applying rotation code {rotate_code}.")
    sample_rot = apply_rotation(first_frame, rotate_code)
    height, width = sample_rot.shape[:2]

    temp_raw_output = os.path.join(OUTPUT_DIR, f"temp_raw_{task_id}.avi")
    temp_bird_output = os.path.join(OUTPUT_DIR, f"temp_bird_{task_id}.avi")
    temp_roi_output = os.path.join(OUTPUT_DIR, f"temp_roi_{task_id}.avi")
    temp_dyn_output = os.path.join(OUTPUT_DIR, f"temp_dyn_{task_id}.avi")
    temp_svd_output = os.path.join(OUTPUT_DIR, f"temp_svd_{task_id}.avi")
    writer = cv2.VideoWriter(temp_raw_output, cv2.VideoWriter_fourcc(*"MJPG"), fps, (width, height)) if do_ann else None
    bird_writer = cv2.VideoWriter(temp_bird_output, cv2.VideoWriter_fourcc(*"MJPG"), fps, (720, 720)) if do_bird else None
    roi_writer = cv2.VideoWriter(temp_roi_output, cv2.VideoWriter_fourcc(*"MJPG"), fps, (width, height)) if do_roi else None
    dyn_writer = cv2.VideoWriter(temp_dyn_output, cv2.VideoWriter_fourcc(*"MJPG"), fps, (width, height)) if (dynamic_mode and do_dyn) else None
    svd_writer = cv2.VideoWriter(temp_svd_output, cv2.VideoWriter_fourcc(*"MJPG"), fps, (width * 2, height)) if (dynamic_mode and do_svd) else None

    classifier = PerspectiveRoleClassifier()
    anchor_mgr = SeatedDeskAnchorManager(persistence_frames=75, min_confirm_frames=12)
    back_enhancer = MotionGuidedBackRowEnhancer(roi_y_ratio=0.48, upscale=2.0, motion_thresh=0.0015)
    beh_tracker = PeerConsensusBehaviourTracker(fps=fps, crop_dir=None if m == "super_fast" else os.path.join(OUTPUT_DIR, f"crops_{task_id}"))
    homography = ClassroomHomography()
    static_geom = StaticGeometryCalibrator(GeometryConfig(calib_frames=450, dynamic_diff_thresh=0.45)) if dynamic_mode else None
    edge_validator = EdgeBumpValidator() if dynamic_mode else None
    static_cache_hit = False
    if static_geom is not None:
        _, static_cache_hit = static_geom.load_or_calibrate(decoded_path, rotate_code=rotate_code)
    ram_after_calib = _log_ram("static_geometry_calibration", "static_geometry_engine/numpy", ram_after_model)
    ram_peak_mb = ram_after_calib
    motion_active_frames = 0
    static_ignored_pcts = []

    frame_kid_counts = []
    frame_adult_counts = []
    roaming_frames = 0
    far_supervision_frames = 0
    teacher_kid_dists = []
    zone_counts = {"teacher_front": [], "desk_row_1": [], "desk_row_2": [], "desk_row_3": [], "aisle_left": [], "aisle_right": []}
    sit_counts, stand_counts = [], []
    last_adult_state: Dict[int, Tuple[Any, int]] = {}
    kid_home_zone: Dict[int, str] = {}
    kid_last_seen: Dict[int, int] = {}
    kid_exited_at: Dict[int, int] = {}
    reentry_events: List[Dict[str, Any]] = []
    tasks[task_id].update({"total_frames": total_frames, "current_frame": 0, "progress": 0, "status": "processing"})

    start_time = time.time()
    start_cpu = time.process_time()
    t_core_sum = 0.0
    t_spatial_sum = 0.0
    t_io_sum = 0.0
    frame_idx = 0
    last_boxes, last_tids, last_roles, last_behaviours = [], [], [], {}

    try:
        while cap.isOpened():
            if tasks[task_id].get("cancelled", False):
                tasks[task_id]["status"] = "failed"
                tasks[task_id]["error"] = "Cancelled by user."
                return

            ret, frame = cap.read()
            if not ret:
                break

            frame = apply_rotation(frame, rotate_code)
            frame_infer = apply_clahe_if_dark(frame)

            _t0 = time.perf_counter()
            if frame_skip > 1 and (frame_idx % frame_skip != 0) and last_boxes:
                final_boxes, final_tids, final_roles, frame_behaviours = last_boxes, last_tids, last_roles, last_behaviours
                filled_mask = None
            else:
                run_detector = True
                infer_src = frame_infer
                filled_mask = None
                if dynamic_mode and static_geom is not None and edge_validator is not None:
                    dyn_mask = static_geom.extract_dynamic_mask(frame)
                    filled_mask = edge_validator.build_filled_dynamic_mask(frame, dyn_mask)
                    static_ignored_pcts.append(100.0 * (1.0 - float(np.count_nonzero(filled_mask)) / float(filled_mask.size)))
                    if np.count_nonzero(filled_mask) > 0:
                        motion_active_frames += 1
                        infer_src = cv2.bitwise_and(frame_infer, frame_infer, mask=filled_mask)
                    elif frame_idx % 30 != 0:
                        run_detector = False

                results = (
                    model.track(
                        source=infer_src,
                        classes=[0],
                        conf=conf_thresh,
                        iou=0.45,
                        imgsz=min(1088, max(320, ((max(width, height) + 31) // 32) * 32)),
                        tracker=bytetrack_cfg,
                        persist=True,
                        device=device,
                        verbose=False,
                    )
                    if run_detector
                    else [type("EmptyRes", (), {"boxes": None, "keypoints": None})()]
                )

                detected_boxes, detected_tids, detected_roles, raw_track_tuples = [], [], [], []
                frame_behaviours = {}
                if results[0].boxes is not None and results[0].boxes.id is not None:
                    boxes = results[0].boxes.xyxy.cpu().numpy()
                    tids = results[0].boxes.id.cpu().numpy().astype(int)
                    kpts = results[0].keypoints.data.cpu().numpy() if results[0].keypoints is not None else [None] * len(boxes)

                    for bbox, tid, kp in zip(boxes, tids, kpts):
                        if is_wall_drawing_or_chart(bbox, width, height) or not homography.is_on_floorplan(bbox.tolist(), width, height):
                            continue
                        bh_ratio = (float(bbox[3]) - float(bbox[1])) / max(1.0, float(height))
                        if float(bbox[1]) > 0.70 * height and bh_ratio < 0.14:
                            continue
                        role = classifier.classify(int(tid), bbox, kp, height, width, all_boxes=boxes)
                        if role == "Kid":
                            frame_behaviours[int(tid)] = beh_tracker.update_student(int(tid), bbox.tolist(), kp, height, frame_idx, frame=frame)
                        detected_boxes.append(bbox)
                        detected_tids.append(int(tid))
                        detected_roles.append(role)
                        raw_track_tuples.append((int(tid), bbox, role))

                beh_tracker.check_exits(frame_idx)

                if back_enhancer.has_back_row_motion(frame_infer) or (frame_idx % 10 == 0):
                    recovered_back = back_enhancer.enhance_and_detect(model, frame_infer, detected_boxes, device)
                    for r_idx, (rb, rkp) in enumerate(recovered_back):
                        # Q2 Mentor Fix: Feed recovered boxes into raw_track_tuples for anchor confirmation (no 1-frame flicker)
                        pseudo_tid = 9000 + r_idx
                        role = classifier.classify(pseudo_tid, rb, rkp, height, width)
                        raw_track_tuples.append((pseudo_tid, rb, role))

                for p_tid, p_box, p_role in anchor_mgr.update(raw_track_tuples, width, height):
                    if float(p_box[2]) < 0.08 * width:
                        continue
                    detected_boxes.append(p_box)
                    detected_tids.append(p_tid)
                    detected_roles.append(p_role)

                cur_adults = {int(t): b for b, t, r in zip(detected_boxes, detected_tids, detected_roles) if r == "Adult"}
                for atid, abox in cur_adults.items():
                    last_adult_state[atid] = (abox, frame_idx)
                if not cur_adults:
                    for atid, (abox, seen_f) in list(last_adult_state.items()):
                        if frame_idx - seen_f <= 60:
                            detected_boxes.append(abox)
                            detected_tids.append(atid)
                            detected_roles.append("Adult")

                final_boxes, final_tids, final_roles = deduplicate_detections(detected_boxes, detected_tids, detected_roles, iou_thresh=0.30)
                last_boxes, last_tids, last_roles, last_behaviours = final_boxes, final_tids, final_roles, frame_behaviours

            kids_c = sum(1 for r in final_roles if r == "Kid")
            adults_c = sum(1 for r in final_roles if r == "Adult")
            sit_c = sum(1 for t, r in zip(final_tids, final_roles) if r == "Kid" and frame_behaviours.get(int(t), "Seated") in ("Seated", "Head_Down"))
            stand_c = max(0, kids_c - sit_c)
            frame_kid_counts.append(kids_c)
            frame_adult_counts.append(adults_c)
            sit_counts.append(sit_c)
            stand_counts.append(stand_c)

            # Multi-Zone Roaming (gated by Stand posture) & Teacher-Proximity Alerts
            kid_pts, adult_pts = [], []
            has_roaming = False
            f_zones = {z: 0 for z in zone_counts}
            for fb, ft, fr in zip(final_boxes, final_tids, final_roles):
                bx, by = homography.project_footpoint(fb, width, height, out_size=720)
                zname = homography.classify_zone(bx, by, out_size=720)
                if zname in f_zones:
                    f_zones[zname] += 1
                if fr == "Kid":
                    kid_pts.append((bx, by))
                    kt = int(ft)
                    if kt not in kid_home_zone and zname.startswith("desk_row"):
                        kid_home_zone[kt] = zname
                    if kt in kid_exited_at:
                        ex_f = kid_exited_at.pop(kt)
                        hz = kid_home_zone.get(kt, zname)
                        reentry_events.append({
                            "track_id": kt,
                            "exited_sec": round(ex_f / max(1.0, fps), 1),
                            "returned_sec": round(frame_idx / max(1.0, fps), 1),
                            "home_zone": hz,
                            "returned_zone": zname,
                            "same_desk": hz == zname,
                        })
                    kid_last_seen[kt] = frame_idx
                    is_standing = frame_behaviours.get(kt, "Seated") in ("Standing/Jumping", "Moving")
                    if is_standing and zname in ("aisle_left", "aisle_right"):
                        has_roaming = True
                elif fr == "Adult":
                    adult_pts.append((bx, by))
            for kt, last_f in list(kid_last_seen.items()):
                if frame_idx - last_f == 25 and kt not in kid_exited_at:
                    kid_exited_at[kt] = last_f
            for z, cnt in f_zones.items():
                zone_counts[z].append(cnt)
            if has_roaming:
                roaming_frames += 1
            if adult_pts and kid_pts:
                min_d = min(float(np.hypot(ax - kx, ay - ky)) for ax, ay in adult_pts for kx, ky in kid_pts)
                teacher_kid_dists.append(min_d)
                if min_d > 220.0:
                    far_supervision_frames += 1

            roi_mode = "FULL_FLOOR" if stand_c > 0 else "DESK_ROI"
            _t1 = time.perf_counter()
            t_core_sum += (_t1 - _t0)

            bird_img = homography.render_birdseye(frame, final_boxes, final_tids, final_roles, out_size=720) if bird_writer is not None else None
            roi_img = homography.render_roi_mask(frame, roi_mode) if roi_writer is not None else None
            _t2 = time.perf_counter()
            t_spatial_sum += (_t2 - _t1)

            if writer is not None:
                annotated_frame = draw_annotations(frame, final_boxes, final_tids, final_roles, {"kids": kids_c, "adults": adults_c, "sit": sit_c, "stand": stand_c, "roi_mode": roi_mode}, behaviours=frame_behaviours)
                writer.write(annotated_frame)
            if bird_writer is not None and bird_img is not None:
                bird_writer.write(bird_img)
            if roi_writer is not None and roi_img is not None:
                roi_writer.write(roi_img)
            if dyn_writer is not None and static_env is not None:
                dyn_writer.write(static_env.render_blank_canvas(width, height, final_boxes, final_tids, final_roles))
            if svd_writer is not None and static_geom is not None and static_geom.static_mask is not None:
                static_vis = cv2.cvtColor(static_geom.static_mask, cv2.COLOR_GRAY2BGR)
                dyn_vis = cv2.bitwise_and(frame, frame, mask=filled_mask) if filled_mask is not None else frame.copy()
                for b, r in zip(final_boxes, final_roles):
                    x1, y1, x2, y2 = [int(v) for v in b]
                    cv2.rectangle(dyn_vis, (x1, y1), (x2, y2), (0, 200, 255) if r == "Adult" else (0, 230, 118), 2)
                svd_writer.write(np.hstack([static_vis, dyn_vis]))
            _t3 = time.perf_counter()
            t_io_sum += (_t3 - _t2)

            frame_idx += 1
            if frame_idx % 50 == 0:
                ram_peak_mb = max(ram_peak_mb, _get_rss_mb())
            elapsed = time.time() - start_time
            tasks[task_id]["current_frame"] = frame_idx
            tasks[task_id]["fps"] = round(frame_idx / elapsed, 1) if elapsed > 0 else 0.0
            tasks[task_id]["progress"] = min(90, int((frame_idx / max(1, total_frames)) * 90))

    finally:
        wall_sec = max(0.01, time.time() - start_time)
        cpu_sec = max(0.0, time.process_time() - start_cpu)
        cap.release()
        if writer is not None:
            writer.release()
        if bird_writer is not None:
            bird_writer.release()
        if roi_writer is not None:
            roi_writer.release()
        if dyn_writer is not None:
            dyn_writer.release()
        if svd_writer is not None:
            svd_writer.release()

    base_out = os.path.splitext(output_path)[0]
    if base_out.endswith("_annotated"):
        base_prefix = base_out[:-len("_annotated")]
    else:
        base_prefix = base_out
    encode_pairs = []
    if do_ann and os.path.exists(temp_raw_output):
        encode_pairs.append((temp_raw_output, output_path))
    if do_bird and os.path.exists(temp_bird_output):
        encode_pairs.append((temp_bird_output, f"{base_prefix}_birdseye.mp4"))
    if do_roi and os.path.exists(temp_roi_output):
        encode_pairs.append((temp_roi_output, f"{base_prefix}_roi.mp4"))
    if dynamic_mode and do_dyn and os.path.exists(temp_dyn_output):
        encode_pairs.append((temp_dyn_output, f"{base_prefix}_dynamic.mp4"))
    if dynamic_mode and do_svd and os.path.exists(temp_svd_output):
        encode_pairs.append((temp_svd_output, f"{base_prefix}_static_vs_dynamic.mp4"))
    for tmp_p, dst_p in encode_pairs:
        subprocess.run(
            ["ffmpeg", "-y", "-i", tmp_p, "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst_p],
            check=True,
        )
        if os.path.exists(tmp_p):
            os.remove(tmp_p)

    telemetry_summary = {
        "rotation_applied": rotate_code is not None,
        "live_student_metrics": {
            "p10_lowest_frame_count": int(np.percentile(frame_kid_counts, 10)) if frame_kid_counts else 0,
            "median_frame_count": int(np.median(frame_kid_counts)) if frame_kid_counts else 0,
            "p90_highest_frame_count": int(np.percentile(frame_kid_counts, 90)) if frame_kid_counts else 0,
            "max_simultaneous_kids": int(max(frame_kid_counts)) if frame_kid_counts else 0,
        },
        "adult_metrics": {
            "active_adult_presence_percent": round(100.0 * sum(1 for a in frame_adult_counts if a > 0) / max(1, len(frame_adult_counts)), 1),
            "median_adults": int(np.median(frame_adult_counts)) if frame_adult_counts else 0,
        },
        "behaviour_summary": beh_tracker.get_summary(frame_idx),
        "safety_alerts": {
            "unattended_percent": round(100.0 * sum(1 for k, a in zip(frame_kid_counts, frame_adult_counts) if k > 0 and a == 0) / max(1, len(frame_kid_counts)), 1),
            "median_ratio": f"1:{int(np.median(frame_kid_counts)) // max(1, int(np.median(frame_adult_counts)))}" if frame_adult_counts and np.median(frame_adult_counts) > 0 else "0 Adults",
            "roaming_percent": round(100.0 * roaming_frames / max(1, len(frame_kid_counts)), 1),
            "far_supervision_percent": round(100.0 * far_supervision_frames / max(1, len(teacher_kid_dists)), 1) if teacher_kid_dists else 0.0,
            "median_teacher_kid_dist_px": round(float(np.median(teacher_kid_dists)), 1) if teacher_kid_dists else 0.0,
        },
        "scene_snapshot": {
            "posture_breakdown": {
                "median_sit": int(np.median(sit_counts)) if sit_counts else 0,
                "median_stand": int(np.median(stand_counts)) if stand_counts else 0,
            },
            "zone_occupancy_median": {z: int(np.median(vals)) if vals else 0 for z, vals in zone_counts.items()},
        },
        "exit_reentry_summary": {
            "went_out_count": len(kid_exited_at) + len(reentry_events),
            "came_back_count": len(reentry_events),
            "same_desk_returns": sum(1 for e in reentry_events if e["same_desk"]),
            "returned_ids": sorted({e["track_id"] for e in reentry_events}),
            "events": reentry_events[:25],
        },
        "cpu_metrics": {
            "model_weights": model_weights,
            "dynamic_mode": dynamic_mode,
            "avg_static_ignored_percent": round(float(np.mean(static_ignored_pcts)), 1) if static_ignored_pcts else 0.0,
            "motion_active_frames_percent": round(100.0 * motion_active_frames / max(1, frame_idx), 1) if dynamic_mode else 100.0,
            "cpu_time_sec": round(cpu_sec, 2),
            "wall_time_sec": round(wall_sec, 2),
            "avg_cpu_percent": round(100.0 * cpu_sec / wall_sec, 1),
            "avg_t_core_ms": round(1000.0 * t_core_sum / max(1, frame_idx), 2),
            "avg_t_spatial_ms": round(1000.0 * t_spatial_sum / max(1, frame_idx), 2),
            "avg_t_io_ms": round(1000.0 * t_io_sum / max(1, frame_idx), 2),
            "avg_t_total_ms": round(1000.0 * (t_core_sum + t_spatial_sum + t_io_sum) / max(1, frame_idx), 2),
            "actual_fps": round(frame_idx / max(1e-6, t_core_sum + t_spatial_sum + t_io_sum), 2),
            "ideal_core_fps": round(frame_idx / max(1e-6, t_core_sum), 2),
            "visual_io_overhead_percent": round(100.0 * (t_spatial_sum + t_io_sum) / max(1e-6, t_core_sum + t_spatial_sum + t_io_sum), 1),
        },
        "ram_metrics": {
            "device_total_ram_mb": total_ram_mb,
            "start_rss_mb": ram_start_mb,
            "after_model_load_mb": ram_after_model,
            "after_static_calib_mb": ram_after_calib,
            "peak_rss_mb": max(ram_peak_mb, _get_rss_mb()),
            "peak_ram_percent": round(100.0 * max(ram_peak_mb, _get_rss_mb()) / max(1.0, total_ram_mb), 1),
            "spike_events": ram_spikes,
        },
    }
    tasks[task_id]["telemetry_summary"] = telemetry_summary
    tasks[task_id]["progress"] = 100
    tasks[task_id]["status"] = "completed"


def run_batch_drive_evaluation(input_dir: str, output_dir: str, only_videos: Any = None, mode: str = "balanced"):
    """Batch-process test clips in `input_dir` and save annotated MP4s + JSON + PDF reports to `output_dir`."""
    if not os.path.exists(input_dir):
        print(f"Input directory not found: {input_dir}")
        return
    os.makedirs(output_dir, exist_ok=True)
    video_files = sorted([f for f in os.listdir(input_dir) if f.lower().endswith((".mp4", ".mkv", ".webm", ".avi"))])
    if only_videos:
        video_files = [f for f in video_files if f in set(only_videos)]
    print(f"=== Starting Batch Evaluation on {len(video_files)} clips ===")
    summary_all = {}

    from concurrent.futures import ThreadPoolExecutor

    def _process_one(vf: str):
        in_path = os.path.join(input_dir, vf)
        base_name = os.path.splitext(vf)[0]
        out_vid_path = os.path.join(output_dir, f"{base_name}_annotated.mp4")
        out_json_path = os.path.join(output_dir, f"{base_name}_report.json")
        tid = f"batch_{base_name}"
        tasks[tid] = {"status": "queued", "progress": 0, "cancelled": False}

        print(f"\n>>> Processing: {vf} (mode={mode}) ...")
        run_cv_pipeline(tid, in_path, out_vid_path, mode=mode)

        if tasks[tid].get("status") == "completed":
            report = tasks[tid].get("telemetry_summary", {})
            report["video_file"] = vf
            report["processing_fps"] = tasks[tid].get("fps", 0)
            with open(out_json_path, "w") as jf:
                json.dump(report, jf, indent=2)
            out_pdf_path = os.path.join(output_dir, f"{base_name}_behaviour_report.pdf")
            generate_behaviour_pdf(report, out_pdf_path)
            summary_all[vf] = report.get("live_student_metrics", {})
            print(f"<<< Completed {vf}: {summary_all[vf]} | Saved to {out_vid_path}")
        else:
            print(f"<<< FAILED {vf}: {tasks[tid].get('error')}")

    workers = 1 if not torch.cuda.is_available() else min(2, max(1, len(video_files)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(_process_one, video_files))

    with open(os.path.join(output_dir, "batch_summary.json"), "w") as sf:
        json.dump(summary_all, sf, indent=2)
    print("\n=== Batch Evaluation Complete! ===")

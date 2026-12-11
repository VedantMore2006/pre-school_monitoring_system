"""Temporary Day 8 Multi-Architecture Benchmark Module.

Benchmarks YOLOv8s-Pose (baseline), YOLO11s-Pose, YOLO26s-Pose, YOLOv9s,
RT-DETR-L, and MediaPipe Pose through `preschool_monitor.pipeline.run_cv_pipeline`
and outputs a unified comparison table (recall, false-adult rate, FPS, CPU).
"""

import argparse
import json
import os
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from preschool_monitor.pipeline import run_cv_pipeline, tasks


DEFAULT_MODELS = [
    ("yolov8s_pose", "yolov8s-pose.pt"),
    ("yolo11s_pose", "yolo11s-pose.pt"),
    ("yolo26s_pose", "yolo26s-pose.pt"),
    ("yolov9s", "yolov9s.pt"),
    ("rtdetr_l", "rtdetr-l.pt"),
    ("mediapipe", "mediapipe"),
]


class _TensorWrap:
    def __init__(self, arr: np.ndarray):
        self._arr = arr

    def cpu(self):
        return self

    def numpy(self):
        return self._arr


class MediaPipeAdapter:
    """Minimal Ultralytics-compatible adapter for MediaPipe Pose."""

    def __init__(self):
        import mediapipe as mp  # type: ignore

        self._mp_pose = mp.solutions.pose.Pose(
            static_image_mode=False,
            model_complexity=0,
            min_detection_confidence=0.35,
            min_tracking_confidence=0.35,
        )

    def _infer(self, source: np.ndarray):
        h, w = source.shape[:2]
        rgb = cv2.cvtColor(source, cv2.COLOR_BGR2RGB)
        res = self._mp_pose.process(rgb)
        if not res.pose_landmarks:
            return [SimpleNamespace(boxes=None, keypoints=None)]

        lm = res.pose_landmarks.landmark
        xs = [p.x * w for p in lm]
        ys = [p.y * h for p in lm]
        x1, y1 = max(0.0, min(xs)), max(0.0, min(ys))
        x2, y2 = min(float(w), max(xs)), min(float(h), max(ys))
        boxes_arr = np.array([[x1, y1, x2, y2]], dtype=np.float32)
        ids_arr = np.array([1], dtype=np.int32)
        boxes_obj = SimpleNamespace(
            xyxy=_TensorWrap(boxes_arr),
            id=_TensorWrap(ids_arr),
            conf=_TensorWrap(np.array([0.8], dtype=np.float32)),
        )
        return [SimpleNamespace(boxes=boxes_obj, keypoints=None)]

    def track(self, source: np.ndarray, **kwargs) -> List[Any]:
        return self._infer(source)

    def predict(self, source: np.ndarray, **kwargs) -> List[Any]:
        return self._infer(source)


def run_benchmark(input_dir: str, output_dir: str, videos: List[str], model_keys: Optional[List[str]] = None):
    os.makedirs(output_dir, exist_ok=True)
    selected = [m for m in DEFAULT_MODELS if not model_keys or m[0] in model_keys]
    all_results: List[Dict[str, Any]] = []

    for tag, weights in selected:
        model_out_dir = os.path.join(output_dir, tag)
        os.makedirs(model_out_dir, exist_ok=True)

        custom_model = None
        if weights == "mediapipe":
            try:
                custom_model = MediaPipeAdapter()
            except Exception as exc:
                print(f"[SKIP] {tag}: MediaPipe unavailable ({exc})")
                all_results.append({"model": tag, "weights": weights, "status": f"skipped: {exc}"})
                continue

        for vf in videos:
            in_path = os.path.join(input_dir, vf)
            if not os.path.exists(in_path):
                print(f"[SKIP] Missing video: {in_path}")
                continue
            base = os.path.splitext(vf)[0]
            tid = f"bench_{tag}_{base}"
            out_vid = os.path.join(model_out_dir, f"{base}_annotated.mp4")
            tasks[tid] = {"status": "queued", "progress": 0, "cancelled": False}

            print(f"\n=== Benchmarking {tag} ({weights}) on {vf} ===")
            try:
                run_cv_pipeline(tid, in_path, out_vid, model_weights=weights, custom_model=custom_model)
                summary = tasks[tid].get("telemetry_summary", {})
                cpu = summary.get("cpu_metrics", {})
                kids = summary.get("live_student_metrics", {})
                adults = summary.get("adult_metrics", {})
                safety = summary.get("safety_alerts", {})
                row = {
                    "model": tag,
                    "weights": weights,
                    "video": vf,
                    "status": tasks[tid].get("status", "unknown"),
                    "median_kids": kids.get("median_frame_count", 0),
                    "max_kids": kids.get("max_simultaneous_kids", 0),
                    "adult_presence_pct": adults.get("active_adult_presence_percent", 0.0),
                    "unattended_pct": safety.get("unattended_percent", 0.0),
                    "actual_fps": cpu.get("actual_fps", 0.0),
                    "ideal_core_fps": cpu.get("ideal_core_fps", 0.0),
                    "overhead_pct": cpu.get("visual_io_overhead_percent", 0.0),
                    "avg_cpu_pct": cpu.get("avg_cpu_percent", 0.0),
                }
            except Exception as exc:
                print(f"[ERROR] {tag} on {vf}: {exc}")
                row = {"model": tag, "weights": weights, "video": vf, "status": f"error: {exc}"}
            all_results.append(row)

    json_path = os.path.join(output_dir, "benchmark_results.json")
    with open(json_path, "w") as f:
        json.dump(all_results, f, indent=2)

    md_path = os.path.join(output_dir, "benchmark_comparison.md")
    lines = [
        "# Day 8 Multi-Architecture Benchmark",
        "",
        "| Model | Video | Status | Median Kids | Max Kids | Adult % | Unattended % | Actual FPS | Ideal Core FPS | Overhead % | Avg CPU % |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in all_results:
        lines.append(
            f"| {r.get('model')} | {r.get('video', '-')} | {r.get('status')} | "
            f"{r.get('median_kids', '-')} | {r.get('max_kids', '-')} | "
            f"{r.get('adult_presence_pct', '-')} | {r.get('unattended_pct', '-')} | "
            f"{r.get('actual_fps', '-')} | {r.get('ideal_core_fps', '-')} | "
            f"{r.get('overhead_pct', '-')} | {r.get('avg_cpu_pct', '-')} |"
        )
    with open(md_path, "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"\nSaved benchmark results to {json_path} and {md_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Day 8 Multi-Architecture Benchmark")
    parser.add_argument("--input-dir", default="test_video_clips")
    parser.add_argument("--output-dir", default="benchmark_outputs")
    parser.add_argument("--videos", nargs="+", default=["test_video1.mp4", "test_video6.mkv"])
    parser.add_argument("--models", nargs="*", default=None)
    args = parser.parse_args()
    run_benchmark(args.input_dir, args.output_dir, args.videos, args.models)

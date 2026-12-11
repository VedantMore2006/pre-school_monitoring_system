"""Scan local system for YOLO weights and download any missing ones."""

import glob
import os
from ultralytics import YOLO

TARGET_WEIGHTS = [
    "yolov8s-pose.pt",
    "yolov8n-pose.pt",
    "yolo11n-pose.pt",
    "yolo26n-pose.pt",
]


def main():
    print("=== Scanning Local Weights ===")
    local_pts = sorted(set(glob.glob("*.pt") + glob.glob("models/*.pt")))
    local_ov = sorted(glob.glob("*_openvino_model"))
    print("Local .pt files:", local_pts or "None")
    print("Local OpenVINO dirs:", local_ov or "None")

    print("\n=== Checking / Downloading Target Weights ===")
    for w in TARGET_WEIGHTS:
        if os.path.exists(w) or os.path.exists(os.path.join("models", w)):
            print(f"[OK - LOCAL] {w}")
            continue
        try:
            YOLO(w)
            print(f"[DOWNLOADED] {w}")
        except Exception as exc:
            print(f"[FAILED] {w} -> {exc}")


if __name__ == "__main__":
    main()

"""Knowledge Distillation Pipeline: YOLOv8s-Pose (8S) -> YOLOv8n-Pose (8N).

1. Extracts ~500 classroom frames from input videos.
2. Auto-labels boxes + 17 keypoints using yolov8s-pose.pt (Teacher).
3. Fine-tunes yolov8n-pose.pt (Student) for 40 epochs on T4 GPU.
4. Exports the distilled Student to OpenVINO INT8.
"""

import argparse
import glob
import os
import cv2
import numpy as np
from ultralytics import YOLO
from preschool_monitor.classifier import PerspectiveRoleClassifier


def extract_and_autolabel(video_dir: str, dataset_dir: str, teacher_weights: str = "yolov8s-pose.pt", target_frames: int = 500):
    img_dir = os.path.join(dataset_dir, "images", "train")
    lbl_dir = os.path.join(dataset_dir, "labels", "train")
    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(lbl_dir, exist_ok=True)

    videos = sorted([
        os.path.join(video_dir, f)
        for f in os.listdir(video_dir)
        if f.lower().endswith((".mp4", ".mkv", ".webm", ".avi")) and "_old" not in f
    ])
    per_video = max(1, target_frames // max(1, len(videos)))
    teacher = YOLO(teacher_weights)
    role_clf = PerspectiveRoleClassifier()

    saved = 0
    for vp in videos:
        cap = cv2.VideoCapture(vp)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        step = max(1, total // per_video) if total > per_video else 1
        idx, count = 0, 0
        while cap.isOpened() and count < per_video:
            ret, frame = cap.read()
            if not ret:
                break
            if idx % step == 0:
                h, w = frame.shape[:2]
                res = teacher.predict(frame, classes=[0], conf=0.12, imgsz=1088, verbose=False)[0]
                if res.boxes is not None and len(res.boxes) > 0 and res.keypoints is not None:
                    stem = f"cls_{saved:04d}"
                    cv2.imwrite(os.path.join(img_dir, f"{stem}.jpg"), frame)
                    lines = []
                    boxes_px = res.boxes.xyxy.cpu().numpy()
                    boxes = res.boxes.xyxyn.cpu().numpy()
                    kpts_px = res.keypoints.data.cpu().numpy()
                    kpts = res.keypoints.xyn.cpu().numpy()
                    kconf = res.keypoints.conf.cpu().numpy() if res.keypoints.conf is not None else None
                    has_adult = False
                    for bi, b in enumerate(boxes):
                        role = role_clf.classify(bi, boxes_px[bi], kpts_px[bi], h, w, all_boxes=boxes_px)
                        cls_id = 1 if role == "Adult" else 0
                        if cls_id == 1:
                            has_adult = True
                        xc = (b[0] + b[2]) / 2.0
                        yc = (b[1] + b[3]) / 2.0
                        bw = b[2] - b[0]
                        bh = b[3] - b[1]
                        kp_vals = []
                        for ki in range(17):
                            kx, ky = kpts[bi][ki]
                            kv = 2 if (kconf is None or kconf[bi][ki] > 0.3) else 1
                            kp_vals.append(f"{kx:.6f} {ky:.6f} {kv}")
                        lines.append(f"{cls_id} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f} " + " ".join(kp_vals))
                    lbl_txt = "\n".join(lines) + "\n"
                    with open(os.path.join(lbl_dir, f"{stem}.txt"), "w") as lf:
                        lf.write(lbl_txt)
                    # Oversample frames containing an Adult (2x) so 8N learns teachers strongly
                    if has_adult:
                        cv2.imwrite(os.path.join(img_dir, f"{stem}_ad.jpg"), frame)
                        with open(os.path.join(lbl_dir, f"{stem}_ad.txt"), "w") as lf:
                            lf.write(lbl_txt)
                    saved += 1
                    count += 1
            idx += 1
        cap.release()

    yaml_path = os.path.join(dataset_dir, "classroom_distill.yaml")
    with open(yaml_path, "w") as yf:
        yf.write(
            f"path: {os.path.abspath(dataset_dir)}\n"
            "train: images/train\n"
            "val: images/train\n"
            "names:\n  0: kid\n  1: adult\n"
            "kpt_shape: [17, 3]\n"
        )
    print(f"Auto-labeled {saved} frames into {dataset_dir}")
    return yaml_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video-dir", default="test_video_clips")
    parser.add_argument("--dataset-dir", default="Knowledge_Distillation_Colab_Setup/dataset")
    parser.add_argument("--epochs", type=int, default=40)
    args = parser.parse_args()

    yaml_path = extract_and_autolabel(args.video_dir, args.dataset_dir)
    student = YOLO("yolov8n-pose.pt")
    student.train(data=yaml_path, epochs=args.epochs, imgsz=640, batch=16, project="Knowledge_Distillation_Colab_Setup/runs", name="v8n_distilled")
    import glob
    matches = glob.glob("**/v8n_distilled/weights/best.pt", recursive=True)
    best_pt = matches[0] if matches else "Knowledge_Distillation_Colab_Setup/runs/v8n_distilled/weights/best.pt"
    YOLO(best_pt).export(format="openvino", dynamic=True, int8=True, data=yaml_path)
    print("Distillation & OpenVINO INT8 export complete:", best_pt)


if __name__ == "__main__":
    main()

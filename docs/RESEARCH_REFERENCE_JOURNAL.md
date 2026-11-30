# Research Reference Journal

A living journal of external computer vision resources, libraries, and datasets referenced during development, along with what we adopted from each.

| Source / Reference | Topic | What We Adopted for `preschool_monitor` |
|---|---|---|
| **PyImageSearch** (`pyimagesearch.com`) | People counting, centroid/ByteTrack tracking, OpenCV DNN & ROI processing | Two-stage **detect-then-classify** pattern, temporal tracking to bridge brief occlusions, and ROI-based processing for fixed CCTV cameras. |
| **Ultralytics YOLOv8** (`docs.ultralytics.com`) | `YOLOv8-Pose` + `ByteTrack` / `BoT-SORT` | Single-pass pose + bounding-box inference (`yolov8s-pose.pt`) and skeleton keypoints for posture/behaviour analysis. |
| **SAHI (Slicing Aided Hyper Inference)** | Small/distant object detection in wide-angle feeds | Inspired our **Motion-Guided Back-Row Enhancement** (`MotionGuidedBackRowEnhancer`), which upscales only active far-row regions (`2x INTER_CUBIC` + Unsharp Masking) and merges with IoU/containment filtering to avoid duplicate counts. |
| **Google Teachable Machine** (`teachablemachine.withgoogle.com`) | Browser-based MobileNet transfer learning (TFLite / TF.js export) | Rapid PoC workflow for **dress-code & role classification** (`Student_Uniform`, `Teacher`, `Staff`, `Principal`) from cropped person images. |
| **SCB-Dataset5 & STBD-08** | Student-teacher classroom behaviour & dense occlusion benchmarks (Non-Commercial) | Behaviour taxonomy (*Seated/Writing*, *Hand-Raising*, *Head-Down/Sleeping*, *Wandering*) and temporal sliding-window evaluation. Kept strictly isolated for R&D. |
| **SCUT-HEAD (Part A) & CrowdHuman (`hbox`)** | Head-only detection in dense crowds & classrooms (Non-Commercial) | Blueprint for stride-4 P2/4 tiny-head detection (`10–30px` back-row heads) and `NWD` tiny-box loss. |
| **UPAR, PA-100K & RAP** | Surveillance Pedestrian Attribute Recognition (PAR) | Two-stage square-padded upper-torso crop classification for attire, formalwear, and lanyard/dress-code differentiation. |
| **Deep OC-SORT + OSNet / LightMBN** | Appearance-based ReID under identical uniforms | Upper-body ReID embeddings to prevent track ID resets during desk occlusion. |

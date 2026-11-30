# Project Readiness Audit & Next-Phase Requirements

## 1. Where We Stand (What We Have)
- **Installable Core Package (`preschool_monitor/` v0.2.0)**: Modular `pip`-installable pipeline (`orientation.py`, `enhancer.py`, `classifier.py`, `tracker.py`, `visualizer.py`, `pipeline.py`).
- **Proven Counting & Role Separation (Kid vs. Adult)**:
  - **28/28** students on the primary benchmark (`day2_try10`).
  - **5/5** unseen classrooms passing (`test_video1`–`test_video5`), including auto-90° rotation and motion-guided back-row upscaling.
- **Cloud & Local Tooling**: Static 4-cell Colab launcher (`colab_backend.ipynb`), Vanilla JS dashboard (`index.html`, `app.js`), and organized docs/testing archives (`docs/`, `all_testing/`, `demos/`).

---

## 2. What Is Missing (The Gaps)

| Gap | Why It Matters Now | How & Where to Obtain It |
|---|---|---|
| **1. Staff / Teacher / Principal Dress-Code Dataset** | We only have 31 student crops (`datasets/role_classification_prelim/`). YouTube clips don't clearly show principals or support staff. | **Pilot School Footage (with consent)** or staged internal recordings of different uniforms, sarees/formals, and lanyards under varied lighting. |
| **2. Commercially-Safe Behaviour Dataset** | `SCB-Dataset` is non-commercial only. We need legal data to train posture/behaviour models. | **Roboflow Universe (`CC BY 4.0`)** (*Student-Classroom-Behaviour*) + **custom annotations** from pilot school feeds. |
| **3. Behaviour & Anomaly Engine (Code)** | Currently documented in `DAY5_ROLE_AND_BEHAVIOUR_FRAMEWORK.md`, not yet implemented in `preschool_monitor/`. | Build a `behaviour.py` module using our existing `YOLOv8-Pose` keypoints + sliding-window rules (*hand-raising*, *head-down/sleeping*, *wandering*). |
| **4. Appearance-Based ReID & Head-Only Weights** | Long occlusions still reset track IDs, and static `640x352` back rows miss 2–3 heads. | Enable **BoT-SORT with ReID** (`osnet_x0_25`) and fine-tune `yolov8s` on **head-only** classroom crops. |
| **5. Production SaaS Infrastructure** | Currently runs batch/single-upload on Colab. | Multi-camera **RTSP stream ingestion**, PostgreSQL/Redis event store, and institution-level config (dress codes, zone maps). |

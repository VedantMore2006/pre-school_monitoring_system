# Preschool Spatial Monitoring System

A computer vision and AI-based monitoring and analytics system designed for preschool environments to automate attendance, spatial safety monitoring, activity recognition, and role classification.

---

## 📁 Repository Structure

| Folder / File | Purpose |
|---|---|
| `colab_backend.ipynb` | Static 4-cell Google Colab launcher (installs deps, mounts Drive, pulls GitHub, runs `cv_pipeline.py`). |
| `cv_pipeline.py` | Core YOLOv8-Pose + ByteTrack + `MotionGuidedBackRowEnhancer` computer vision pipeline. |
| `index.html`, `style.css`, `app.js` | Local Vanilla HTML/CSS/JS dashboard for live uploads and telemetry. |
| `docs/` | Per-day engineering logs (`DAY1_MVP_BASELINE.md`, `DAY2_CALIBRATION_AND_TRIES.md`, `DAY3_FEASIBILITY_TESTING.md`). |
| `demos/` | LinkedIn-ready demo & side-by-side comparison videos (`comparison_day1_vs_day2*.mp4`, `day3_5video_feasibility_showcase.mp4`). |
| `Output_Tries/` | Day 2 iterative benchmark runs (`day2_try1` through `day2_try10`) on the 28-student classroom. |
| `test_video_clips/` | 5-video real-world feasibility test clips + local `ground_truth_mapping.json`. |
| `test_video_outputs/` | Latest Day 4 batch outputs (with Motion-Guided Back-Row Enhancement) + `test_video_outputs_day3_baseline/` (preserved Day 3 baseline & failure report). |
| `debug_artifacts/` | Extracted inspection frames and wall-mask diff images. |
| `models/` | Local YOLO weights (`yolov8s-pose.pt`). |

---

## 🌟 Day 1 MVP Architecture

The Day 1 MVP is designed as a clean, decoupled architecture:
1. **Google Colab Backend (`colab_backend.ipynb`)**:
   - Runs on **NVIDIA T4 GPU** in Google Colab.
   - **Computer Vision Pipeline**: Executes **YOLOv8-Pose** coupled with **ByteTrack** for persistent multi-person tracking.
   - **Modular Role Classifier**: Classifies tracked individuals into **`Adult`** (staff/faculty) vs. **`Kid`** (students) using vertical height ratios and keypoint torso scales smoothed over temporal history.
   - **Annotation & HUD**: Draws track IDs, role tags, color-coded bounding boxes (Green for Kids, Amber for Adults), and top HUD with live counts.
   - **H.264 Encoder**: Uses `ffmpeg` to re-encode the output to H.264 MP4 with faststart flags for seamless web playback.
   - **FastAPI Async Server**: Exposes health checks, file upload with progress tracking, async processing status polling, direct video download, and task cancellation.
   - **Cloudflare Tunnel (`cloudflared`)**: Creates an instant, zero-config public HTTPS tunnel (`https://*.trycloudflare.com`) without ngrok accounts or port forwarding.

2. **Local Web Interface (`index.html`, `style.css`, `app.js`)**:
   - Zero-dependency, framework-free pure HTML5, CSS3, and Vanilla JavaScript.
   - Dark engineering UI with live system telemetry, file drag-and-drop, and connection status dots.
   - **Live Upload Progress**: Uses `XMLHttpRequest` upload progress events.
   - **Live Processing Progress**: Real-time polling showing frame count, processing speed (FPS), and progress bar.
   - **Video Player & Direct Download**: In-browser video preview and 1-click download of the annotated video.

---

## 🚀 Quickstart Guide

### 1. Launch Backend on Google Colab
1. Upload [colab_backend.ipynb](file:///home/vedant/pre-school_monitoring_system/colab_backend.ipynb) to [Google Colab](https://colab.research.google.com).
2. Go to **Runtime** > **Change runtime type** > Select **T4 GPU** > Click **Save**.
3. Run all cells:
   - **Cell 1**: Installs `ultralytics`, `lapx`, `fastapi`, and downloads `cloudflared`.
   - **Cell 2**: Loads the CV pipeline, role classifier, and FastAPI endpoints.
   - **Cell 3**: Starts Uvicorn and launches the Cloudflare Tunnel.
4. Copy the printed Public Backend URL (e.g., `https://xxxx-xxxx.trycloudflare.com`).

### 2. Launch Local Frontend
1. Open [index.html](file:///home/vedant/pre-school_monitoring_system/index.html) in any modern browser (or serve locally):
   ```bash
   python3 -m http.server 3000
   ```
2. Paste your Cloudflare Tunnel URL into the top connection bar and click **Connect**.
3. Drag & drop a classroom video file and click **⚡ Run CV Pipeline**.
4. Watch live processing progress, preview the annotated video, and download the output.

---

## 📁 Repository Structure
```text
.
├── colab_backend.ipynb   # Google Colab T4 GPU notebook (FastAPI + YOLO Pose + ByteTrack + Tunnel)
├── index.html            # Local frontend web interface
├── style.css             # Dark engineering theme styling
├── app.js                # Frontend controller (upload progress, polling, preview & download)
├── .gitignore            # Git exclusion rules
└── README.md             # System documentation
```

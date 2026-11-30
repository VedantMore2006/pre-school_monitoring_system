# Day 1: End-to-End Hybrid Cloud MVP

## Goal
Build a working, zero-install browser interface connected to a cloud GPU backend for real-time classroom monitoring within 24 hours.

## Architecture & Stack
- **Frontend**: Pure Vanilla HTML/CSS/JS (`index.html`, `style.css`, `app.js`) with XHR upload progress, live FPS/frame polling, annotated video preview, and 1-click `.mp4` download.
- **Backend**: FastAPI server running on Google Colab (NVIDIA Tesla T4 GPU) exposed via a public Cloudflare Tunnel (`colab_backend.ipynb`).
- **CV Pipeline**: `yolov8n-pose` + ByteTrack + static vertical height ratio (`h / H >= 0.45`).

## Plain-English Summary
- The AI scanned each video frame and drew boxes around people, separating **Kids** from **Adults/Teachers**.
- On Day 1, it only caught **9–12 students** in the front row because back-row students were too small/blurry and the teacher flipped to "Kid" when walking to the back.

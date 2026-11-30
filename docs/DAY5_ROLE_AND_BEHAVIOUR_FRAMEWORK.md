# Day 5: Role Differentiation & Student Behaviour Framework

## 1. Student, Teacher, Staff & Principal Differentiation Methodology
- **Two-Stage Pipeline**:
  1. **Locate & Track**: `preschool_monitor` (`YOLOv8-Pose` + `ByteTrack`) extracts person crops and ground-plane height ratios.
  2. **Attire & Role Classification**: Classify each crop into `Student_Uniform`, `Teacher`, `Staff`, or `Principal` using:
     - **Visual Dress-Code Features**: Uniform color/pattern (students), formal/saree/lanyard attire (teachers), support-staff uniform (staff), formal blazer/attire (principal).
     - **Context Fusion**: Combine visual classifier confidence with **ground-plane height** (`Adult` vs `Kid`) and **classroom zone** (e.g., front podium vs. student desks).
- **Google Teachable Machine Evaluation**:
  - *Strengths*: Zero-code rapid prototyping, fast MobileNet transfer learning, exports to TFLite/Keras.
  - *Limitations*: Sensitive to low-res CCTV blur (`< 40px` crops) and lighting shifts—requires diverse crops across lighting/angles (included in `datasets/role_classification_prelim/`).

---

## 2. Student Behaviour Training & Anomaly Framework
1. **Observation & Baseline Period (e.g., First 5–10 Minutes / Multi-Day Calibration)**:
   - Record normal per-zone pose distributions (head height, wrist-to-head distance, movement velocity).
2. **Behaviour States (via `YOLOv8-Pose` Keypoints + Tracking)**:
   - **Normal**: *Seated/Writing*, *Attentive/Upright*, *Hand-Raising* (wrist above nose), *Teacher-Led Activity*.
   - **Anomalous**: *Prolonged Head-Down/Sleeping* (head keypoint below desk threshold > 60s), *Out-of-Zone Wandering*, *Sudden Erratic Motion*.
3. **Temporal Smoothing**: Trigger alerts only when an anomalous state persists across a sliding time window (preventing single-frame false alarms).

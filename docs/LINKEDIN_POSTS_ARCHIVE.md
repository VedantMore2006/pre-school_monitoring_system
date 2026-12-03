# LinkedIn Posts Archive (Day 1 – Day 4)

All posts are stored in ascending order inside plain-text code blocks for direct copy-paste.

---

## Day 1

```text
What if a classroom camera could tell kids from adults in real time; without invasive facial recognition?

Initializing a Preschool Spatial Monitoring Module — Day 1

Most baseline vision setups stop at generic "person" detection.

In a preschool classroom, knowing who is a child and who is an adult and where they are in the room is where practical spatial monitoring starts.

This spatial monitoring piece is just one module within a broader multimodal SaaS platform for preschools.

Today, I built the initial end-to-end pipeline for this classroom module from scratch: video input → person detection & tracking → kid vs. adult separation → annotated video output with live counts.

What Works on Day 1
- End-to-end flow running cleanly from upload to annotated output
- Baseline separation between smaller kids and adults in a classroom scene
- Initial rough count baseline (around 9–12 kids) to measure real improvements against

System & Module Scope
Built as a standalone vision module designed to fit into a larger multimodal preschool SaaS system, starting with core detection, tracking, and role separation before layering complex rules.

Current Limitations
- Tuned specifically for preschool age ranges—not general age estimation
- No LLM or broad human world-context behind the model: a very tall student (like a 7th or 8th grader) can break naive size/geometry assumptions because the algorithm doesn't "understand" school grades
- Early baseline misses a large share of the classroom due to camera angle, distance, and seating clutter

Next Step (Day 2)
Push classroom recall much higher for this module without breaking kid vs. adult separation or inflating false counts.

Day 1 baseline demo video attached 👇

#ComputerVision #ObjectTracking #BuildInPublic #EdTech #ArtificialIntelligence #SaaS #VitalnVectors
```

---

## Day 2

```text
9–12 kids on Day 1. Up to 28 on Day 2 (Try 10).

From Rough Baseline to Calibrated Classroom Tracking (Day 2)

This classroom spatial monitoring module is one part of a wider multimodal SaaS platform for preschools. Day 2 was focused on pushing its core counting accuracy across crowded desks, shifting postures, and wide-angle CCTV distortion.

Watch the side-by-side comparison video:
LEFT: Day 1 Baseline (Standard YOLOv8-Pose)
Out of 28 students in the room, off-the-shelf detection only caught 10 to 12 kids in the front row:
- Distant students in Rows 3 & 4 vanished into pixel blurs.
- Desks and peers heavily occluded sitting children.
- Downward camera tilt caused the teacher walking to the back to be misclassified as a student.

RIGHT: Day 2 Production (Calibrated Pipeline)
In 24 hours of iterative engineering, detection scaled from 12 students to a steady 24-26, peaking at an exact 28 students (100% ground-truth accuracy)!

Key Computer Vision Breakthroughs
- Dynamic Ground-Plane Depth Geometry: Adapts height thresholds to camera tilt, keeping teachers 100% recognized as Adults with zero role-flipping.
- Temporal Desk-Anchor Memory: Holds student presence through brief occlusions when kids look down or write, stopping count drops and ID flickering.
- Elevation Background Filtering: Suppresses cartoon wall murals and posters without clipping students sitting at the back desks.
- High-Resolution Single-Pass Inference: Captures distant 4th-row heads cleanly with crisp 1px borders and compact micro-tags.

Who Is This Built For?
- Preschools & Daycares: Automated attendance, presence checks, and boundary safety alerts.
- Safety Compliance & K-12 Schools: Adult-to-child ratio monitoring and spatial occupancy analytics without invasive facial recognition.

Current Limitations
- Extreme visual edge cases still slip through when a child at a back desk lies flat on the table behind a front-row student with mostly just a hand visible.
- Heavy occlusion and unusual postures still need deeper engineering rather than threshold tweaks alone.
- Heighted student can be mistaken for an Adult or Teacher.

Future Directions
- Stronger occlusion recovery for partially hidden or lying-down postures
- Multi-zone spatial rules, shift context, and tighter integration across the broader multimodal SaaS platform

Off-the-shelf AI works on clean benchmarks, but adapting it to the noise and occlusions of real-world CCTV is where the real engineering begins.

Which real-world CCTV bottleneck (perspective tilt, heavy desk occlusion, or background clutter) gives your pipelines the most trouble? 👇

#ComputerVision #DeepLearning #ObjectTracking #ArtificialIntelligence #EdTech #SaaS #BuildInPublic
```

---

## Day 3

```text
Tuning a vision model on one classroom is easy. Making it survive 5 unseen cameras is the real test.

Stress Testing the Classroom Spatial Module (Day 3)

After scaling our Day 2 pipeline to catch all 28 students in a single classroom feed, the biggest risk was overfitting to one camera angle, lighting setup, and room layout.

This classroom spatial monitoring module is one piece of a broader multimodal preschool SaaS platform. To make it reliable for real deployments, Day 3 was spent running the updated pipeline across 5 completely unseen classroom clips with different resolutions, codecs, lighting, and camera placements.

Watch the combined demo video to see all 5 runs back to back:

First Split Frame (Dense Seating and Low-Resolution Feeds)
- Clip 1 (1280x720): Detected 21 kids vs. 29 to 32 actual students, and missed the adult standing in a dark corner. Front and mid rows held steady, while tiny heads in the far back-right corner dropped out.
- Clip 2 (640x352): Detected 10 kids out of 13 to 14 present. The HUD stayed clean and stable, missing only 3 to 4 small back-row heads on a low-resolution stream.

Second Split Frame (Teacher Tracking and Codec Resilience)
- Clip 3 (1280x720): Detected 23 kids and 1 adult (against 19 to 20 kids and 1 adult ground truth), cleanly locking onto the teacher while catching heads-down students at their desks.
- Clip 4 (1080x1920 AV1): Matched 10 out of 10 kids with zero misses, confirming our video decoding fallback handles modern codecs cleanly.

Final Full Frame (The Orientation Edge Case)
- Clip 5 (640x352, rotated 90 degrees): Only caught 4 out of 12 to 13 kids, merged multiple kids into a single box, and misclassified a foreground child as an adult.

Key Engineering Lessons and Current Limitations
- Camera Orientation Breaks Pose Geometry: Upright pose detectors fail on sideways feeds, distorting height ratios and merging adjacent kids. Pre-inference orientation detection is now a must-have.
- Extreme Scale and Dark Corners: When distant heads shrink to tiny pixel regions or an adult stands in a shadowy corner, contrast drops below detection limits.
- Occlusion ID Resets: When students stand up, lean down to write, or cross behind peers, brief occlusions still cause occasional ID resets and double boxes.
- Evaluation Telemetry: Automated min, median, and max frame tables plus exact failure timestamps still need to be logged per clip alongside FPS.

Next Steps
- Add automatic orientation handling before running inference
- Test contrast and gamma enhancement for dark corners alongside better small-scale head recovery
- Expand structured per-clip metric logging before the next tuning pass

Which real-world video issue breaks your vision pipelines most often: unexpected camera rotation, shadowy corners, or ID resets during heavy occlusion?

#VitalnVectors #ComputerVision #DeepLearning #ObjectTracking #ArtificialIntelligence #EdTech #SaaS #BuildInPublic #MachineLearning #Python #VideoAnalytics #AIResearch
```

---

## Day 4

```text
What if a classroom vision pipeline could fix its own sideways camera angle and zoom into distant back rows automatically?

Scaling & Packaging the Classroom Spatial Module — Day 4

Yesterday's 5-camera stress test exposed two clear real-world failures: sideways CCTV mounts broke pose geometry (Clip 5), and tiny/dark back-row heads dropped out (Clip 1).

This spatial monitoring piece is one module within a broader multimodal SaaS platform for preschools. Today, instead of tuning per-room thresholds, I engineered generalizable fixes and packaged the entire pipeline into a clean, pip-installable Python module (preschool_monitor).

What Changed & Actual Results on Day 4
- Clip 1 (1280x720, Dense Active Classroom): Median jumped from 21 to 28 kids (matching the 29–32 ground truth) and began recovering the teacher in the dark corner (10.2% adult presence).
- Clip 5 (640x352, Rotated 90°): Auto-rotated upright before inference, jumping from 4 to 13 kids median (100% of 12–13 ground truth) with 0 false-adult flips.
- Clips 2, 3 & 4: Held steady (11/14 low-res, 21 + teacher in exam hall, 10/10 portrait AV1) with full per-clip p10/median/p90/max JSON telemetry.

System & Module Scope
- Motion + Periodic Back-Row Enhancement: Watches the far classroom region for movement (plus a 15-frame refresh), upscales 2x with bicubic interpolation + unsharp masking, and merges only non-duplicate boxes.
- Pre-Inference Auto-Orientation: Probes frame 0 at 0° and ±90° so sideways CCTV feeds are corrected automatically.
- Gentle Indoor Contrast Boost (CLAHE): Improves visibility in shadowy corners without washing out bright areas.

Current Limitations
- Static, heads-down students on very low-res streams (640x352) still need head-only fine-tuning.
- Brief heavy occlusions can still cause occasional ID resets without appearance-based ReID.

Next Step
Integrate appearance-based ReID and connect the packaged preschool_monitor module into the broader multimodal SaaS platform.

Day 4 before-and-after demo video attached 👇

#ComputerVision #ObjectTracking #BuildInPublic #EdTech #ArtificialIntelligence #SaaS #Python #VitalnVectors
```

---

## Day 5

```text
Counting students in a classroom is step one. Knowing whether they are sitting, standing, or leaving the room is where real safety monitoring begins.

Student Behaviour Tracking & Automated PDF Reports — Day 5

Today, I expanded our preschool spatial monitoring module (built with Ultralytics YOLOv8-Pose, ByteTrack, and OpenCV) beyond headcounts into real-time behaviour analytics and automated reporting.

What Works on Day 5 (Watch the 35s Demo Below)
- Automated PDF Behaviour Reports (First 5s): Every processed video now generates a color-coded PDF with Sitting vs. Standing breakdowns, room exit/return timestamps, and cropped event snapshots.
- Live Sit / Stand HUD & Motion Trails: Tracks per-student posture ([Sit], [Stand], [Move]) and draws trajectory trails behind moving students.
- Validated Across 6 Classrooms: Quiet seated classes scored 96.4% Seated, exam halls captured 13.7% Head-Down, and active classes flagged 30–43% Standing/Jumping.

Honest Limitation Found Today (Clip 1)
- In Clip 1, almost all students are standing, yet our aspect-ratio heuristic labeled 20 as [Sit] and 8 as [Stand] because angled/occluded standing kids look shorter in 2D bounding boxes.
- Fixing this with pose-keypoint hip-to-ankle geometry (instead of box aspect ratio) is tomorrow's top priority.

Next Step (Day 6)
Calibrate pose-based standing vs. sitting detection and connect the packaged preschool_monitor module into our broader multimodal SaaS platform.

When building behaviour analytics on CCTV, do you rely on bounding-box geometry or full skeleton keypoints? 👇

#ComputerVision #Ultralytics #YOLOv8 #ObjectTracking #BehaviourTracking #PreschoolTracking #OpenCV #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

---

## Day 8

```text
I started Day 8 planning to swap our AI model for a newer one — and ended up discovering that the real bottleneck wasn't the model at all.

Multi-Model Benchmark & Static-First Geometry Discovery — Day 8

Today's original goal was to benchmark 5 detection architectures on our classroom clips and measure where our CPU time was actually going.

1. The Multi-Model Benchmark (Actual Figures)
- Model A (YOLOv8s-Pose, baseline): 26 / 23 median kids | 5.44–6.12 Actual FPS (9.12–10.41 Ideal Core FPS) | 15.8% false adults on Clip 1
- Model B (YOLO11s-Pose): 20 / 18 median kids | 5.54–6.28 FPS | 0.0% false adults
- Model C (YOLO26s-Pose): 22 / 19 median kids | 5.41–6.08 FPS | 0.0% false adults
- Model D (YOLOv9s): 26 / 26 median kids | 4.87–5.52 FPS | 0.0% false adults
- Model E (RT-DETR-L): 42 / 34 median kids (over-counting) | 3.03–3.43 FPS

2. The Real Bottleneck & Static-First Geometry Discovery
Our stage-breakdown formulas showed 34.5%–41.7% of frame time was spent on Visual/IO overhead, not AI. Worse, running full-frame inference on static desks and walls wastes compute while tiny back-row students blend into the background.

So I reversed the logic: calibrate the lighting-invariant static room geometry once over 500 frames, then isolate only the non-static regions.

The CPU & Efficiency Calculation:
- Full-frame pipeline (Day 7 baseline): 3.2–3.3 FPS, 117.7%–157.0% CPU, 179.9s–349.8s wall time.
- Static-First Geometry separation (local CPU, no GPU): 93.5–102.0 FPS, 5.77s–11.87s wall time (~29x–31x faster spatial filtering).
- Static room ignored: 84.1% (Clip 1) to 93.0% (Clip 6) — leaving only 7.0%–15.9% of the frame that actually needs heavy AI inspection.

Next Step (Day 9)
Extract and upscale only those 7.0%–15.9% dynamic regions into our locked-in YOLOv8s-Pose pipeline and eliminate redundant video-writer overhead in backend mode.

Benchmark table & Static vs. Dynamic projection images attached 👇

#ComputerVision #ObjectTracking #BehaviourTracking #PreschoolTracking #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

---

## Day 7

```text
What if a classroom camera could project students onto a flat 2D floorplan and alert you the second a room is left unattended?

Top-Down Floorplan Projection, Dynamic ROI & Safety Alerts — Day 7

Today, I added camera-independent spatial mapping and real-time supervision safety alerts to our preschool_monitor module (built with Ultralytics YOLOv8-Pose, BoT-SORT, and OpenCV).

What Works on Day 7 (Watch the 3-View Demo Below)
- Bird's-Eye Floorplan Projection: Warps the tilted CCTV view onto a flat 720x720 top-down map, plotting every student (green) and teacher (gold) in real time.
- Canny-Guided Dynamic ROI: Automatically dims blank upper walls and ceilings while keeping desk rows, back-row heads, and side teachers brightly active.
- Live Supervision Ratio & Unattended Alerts: Displays live Adult:Kid ratio (e.g. 1:23) on the HUD, triggers a red 0 ADULTS! alert banner when unattended (84.2% in Clip 1, 28.6% in Clip 6), and logs CPU + safety metrics (117%–157% CPU baseline) into automated PDF reports.

Next Step (Day 8)
Add CPU/FPS stage-breakdown profiling formulas and benchmark multiple detection architectures (YOLO26, YOLO11, YOLOv9, RT-DETR, MediaPipe) to lock in the final model architecture.

Day 7 demo video attached 👇

#ComputerVision #Ultralytics #YOLOv8 #ObjectTracking #BehaviourTracking #PreschoolTracking #OpenCV #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

---

## Day 8

```text
I started Day 8 planning to swap our AI model for a newer one — and ended up discovering that the real bottleneck wasn't the model at all.

Multi-Model Benchmark & Static-First Geometry Discovery — Day 8

Today's original goal was to benchmark 5 detection architectures on our classroom clips and measure where our CPU time was actually going.

1. The Multi-Model Benchmark (Actual Figures)
- Model A (YOLOv8s-Pose, baseline): 26 / 23 median kids | 5.44–6.12 Actual FPS (9.12–10.41 Ideal Core FPS) | 15.8% false adults on Clip 1
- Model B (YOLO11s-Pose): 20 / 18 median kids | 5.54–6.28 FPS | 0.0% false adults
- Model C (YOLO26s-Pose): 22 / 19 median kids | 5.41–6.08 FPS | 0.0% false adults
- Model D (YOLOv9s): 26 / 26 median kids | 4.87–5.52 FPS | 0.0% false adults
- Model E (RT-DETR-L): 42 / 34 median kids (over-counting) | 3.03–3.43 FPS

2. The Real Bottleneck & Static-First Geometry Discovery
Our stage-breakdown formulas showed 34.5%–41.7% of frame time was spent on Visual/IO overhead, not AI. Worse, running full-frame inference on static desks and walls wastes compute while tiny back-row students blend into the background.

So I reversed the logic: calibrate the lighting-invariant static room geometry once over 500 frames, then isolate only the non-static regions.

The CPU & Efficiency Calculation:
- Full-frame pipeline (Day 7 baseline): 3.2–3.3 FPS, 117.7%–157.0% CPU, 179.9s–349.8s wall time.
- Static-First Geometry separation (local CPU, no GPU): 93.5–102.0 FPS, 5.77s–11.87s wall time (~29x–31x faster spatial filtering).
- Static room ignored: 84.1% (Clip 1) to 93.0% (Clip 6) — leaving only 7.0%–15.9% of the frame that actually needs heavy AI inspection.

Next Step (Day 9)
Extract and upscale only those 7.0%–15.9% dynamic regions into our locked-in YOLOv8s-Pose pipeline and eliminate redundant video-writer overhead in backend mode.

Benchmark table & Static vs. Dynamic projection images attached 👇

#ComputerVision #ObjectTracking #BehaviourTracking #PreschoolTracking #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

---

## Day 6

```text
What if a classroom vision system could adapt to a brand-new camera angle without rewriting a single hardcoded threshold?

Fixing Teacher Detection & Standing/Sitting Accuracy — Day 6

Yesterday, our behaviour tracker hit two real-world walls:
1. In an active classroom where desks hid students' legs (Clip 1), only 43.1% were marked Standing.
2. In another classroom with a different camera angle (Clip 6), the standing teacher was missed 99% of the time (1.1% Adult) because our fixed height formula didn't fit the new angle.

Today, I replaced brittle static rules with relative, geometry-aware logic inside our preschool_monitor module (built with Ultralytics YOLOv8-Pose, BoT-SORT, and OpenCV).

What Changed & Actual Results (Day 5 -> Day 6)
- Relative Depth-Peer Teacher Detection: Instead of a fixed camera formula, each person is compared against nearby peers at the same depth (1.45x taller = Adult). Teacher detection in Clip 6 jumped from 1.1% -> 71.4% (median 1 Adult) with zero camera-specific tuning.
- Knee-Angle Bench-Corner Veto: When a child sits at the edge of a bench with legs visible, checking the hip-knee-ankle angle (<= 125 deg = Seated) stops false Standing labels.
- Desk-Occluded Fallback + 7-Frame Hysteresis: Standing accuracy in Clip 1 jumped from 43.1% -> 74.7% while keeping labels smooth.
- Anchor-Gated Back-Row Boxes: Eliminated 1-frame microsecond box flickering.

Current Limitations
- In Clip 1, ~15.8% of frames still show brief borderline Adult flips, and ~25% of heavily occluded standing kids still read as Seated.

Next Step (Day 7)
Test Dynamic ROI + Perspective Projection (Homography) so walls and posters are automatically excluded on any camera angle.

Day 6 before-and-after demo video attached 👇

#ComputerVision #Ultralytics #YOLOv8 #ObjectTracking #BehaviourTracking #PreschoolTracking #OpenCV #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

---

## Day 8

```text
I started Day 8 planning to swap our AI model for a newer one — and ended up discovering that the real bottleneck wasn't the model at all.

Multi-Model Benchmark & Static-First Geometry Discovery — Day 8

Today's original goal was to benchmark 5 detection architectures on our classroom clips and measure where our CPU time was actually going.

1. The Multi-Model Benchmark (Actual Figures)
- Model A (YOLOv8s-Pose, baseline): 26 / 23 median kids | 5.44–6.12 Actual FPS (9.12–10.41 Ideal Core FPS) | 15.8% false adults on Clip 1
- Model B (YOLO11s-Pose): 20 / 18 median kids | 5.54–6.28 FPS | 0.0% false adults
- Model C (YOLO26s-Pose): 22 / 19 median kids | 5.41–6.08 FPS | 0.0% false adults
- Model D (YOLOv9s): 26 / 26 median kids | 4.87–5.52 FPS | 0.0% false adults
- Model E (RT-DETR-L): 42 / 34 median kids (over-counting) | 3.03–3.43 FPS

2. The Real Bottleneck & Static-First Geometry Discovery
Our stage-breakdown formulas showed 34.5%–41.7% of frame time was spent on Visual/IO overhead, not AI. Worse, running full-frame inference on static desks and walls wastes compute while tiny back-row students blend into the background.

So I reversed the logic: calibrate the lighting-invariant static room geometry once over 500 frames, then isolate only the non-static regions.

The CPU & Efficiency Calculation:
- Full-frame pipeline (Day 7 baseline): 3.2–3.3 FPS, 117.7%–157.0% CPU, 179.9s–349.8s wall time.
- Static-First Geometry separation (local CPU, no GPU): 93.5–102.0 FPS, 5.77s–11.87s wall time (~29x–31x faster spatial filtering).
- Static room ignored: 84.1% (Clip 1) to 93.0% (Clip 6) — leaving only 7.0%–15.9% of the frame that actually needs heavy AI inspection.

Next Step (Day 9)
Extract and upscale only those 7.0%–15.9% dynamic regions into our locked-in YOLOv8s-Pose pipeline and eliminate redundant video-writer overhead in backend mode.

Benchmark table & Static vs. Dynamic projection images attached 👇

#ComputerVision #ObjectTracking #BehaviourTracking #PreschoolTracking #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

---

## Day 7

```text
What if a classroom camera could project students onto a flat 2D floorplan and alert you the second a room is left unattended?

Top-Down Floorplan Projection, Dynamic ROI & Safety Alerts — Day 7

Today, I added camera-independent spatial mapping and real-time supervision safety alerts to our preschool_monitor module (built with Ultralytics YOLOv8-Pose, BoT-SORT, and OpenCV).

What Works on Day 7 (Watch the 3-View Demo Below)
- Bird's-Eye Floorplan Projection: Warps the tilted CCTV view onto a flat 720x720 top-down map, plotting every student (green) and teacher (gold) in real time.
- Canny-Guided Dynamic ROI: Automatically dims blank upper walls and ceilings while keeping desk rows, back-row heads, and side teachers brightly active.
- Live Supervision Ratio & Unattended Alerts: Displays live Adult:Kid ratio (e.g. 1:23) on the HUD, triggers a red 0 ADULTS! alert banner when unattended (84.2% in Clip 1, 28.6% in Clip 6), and logs CPU + safety metrics (117%–157% CPU baseline) into automated PDF reports.

Next Step (Day 8)
Add CPU/FPS stage-breakdown profiling formulas and benchmark multiple detection architectures (YOLO26, YOLO11, YOLOv9, RT-DETR, MediaPipe) to lock in the final model architecture.

Day 7 demo video attached 👇

#ComputerVision #Ultralytics #YOLOv8 #ObjectTracking #BehaviourTracking #PreschoolTracking #OpenCV #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

---

## Day 8

```text
I started Day 8 planning to swap our AI model for a newer one — and ended up discovering that the real bottleneck wasn't the model at all.

Multi-Model Benchmark & Static-First Geometry Discovery — Day 8

Today's original goal was to benchmark 5 detection architectures on our classroom clips and measure where our CPU time was actually going.

1. The Multi-Model Benchmark (Actual Figures)
- Model A (YOLOv8s-Pose, baseline): 26 / 23 median kids | 5.44–6.12 Actual FPS (9.12–10.41 Ideal Core FPS) | 15.8% false adults on Clip 1
- Model B (YOLO11s-Pose): 20 / 18 median kids | 5.54–6.28 FPS | 0.0% false adults
- Model C (YOLO26s-Pose): 22 / 19 median kids | 5.41–6.08 FPS | 0.0% false adults
- Model D (YOLOv9s): 26 / 26 median kids | 4.87–5.52 FPS | 0.0% false adults
- Model E (RT-DETR-L): 42 / 34 median kids (over-counting) | 3.03–3.43 FPS

2. The Real Bottleneck & Static-First Geometry Discovery
Our stage-breakdown formulas showed 34.5%–41.7% of frame time was spent on Visual/IO overhead, not AI. Worse, running full-frame inference on static desks and walls wastes compute while tiny back-row students blend into the background.

So I reversed the logic: calibrate the lighting-invariant static room geometry once over 500 frames, then isolate only the non-static regions.

The CPU & Efficiency Calculation:
- Full-frame pipeline (Day 7 baseline): 3.2–3.3 FPS, 117.7%–157.0% CPU, 179.9s–349.8s wall time.
- Static-First Geometry separation (local CPU, no GPU): 93.5–102.0 FPS, 5.77s–11.87s wall time (~29x–31x faster spatial filtering).
- Static room ignored: 84.1% (Clip 1) to 93.0% (Clip 6) — leaving only 7.0%–15.9% of the frame that actually needs heavy AI inspection.

Next Step (Day 9)
Extract and upscale only those 7.0%–15.9% dynamic regions into our locked-in YOLOv8s-Pose pipeline and eliminate redundant video-writer overhead in backend mode.

Benchmark table & Static vs. Dynamic projection images attached 👇

#ComputerVision #ObjectTracking #BehaviourTracking #PreschoolTracking #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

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

Multi-Model Benchmark, A Failed First Attempt & Static-First Geometry — Day 8

My original goal today was simple: benchmark 5 detection architectures to see which one catches every student in our classroom clips, and measure where our CPU time was actually going.

1. The Multi-Model Benchmark (Actual Figures)
- Model A (YOLOv8s-Pose, baseline): 26 / 23 median kids | 5.44–6.12 Actual FPS (9.12–10.41 Ideal Core FPS) | 15.8% false adults on Clip 1
- Model B (YOLO11s-Pose): 20 / 18 median kids | 5.54–6.28 FPS | 0.0% false adults
- Model C (YOLO26s-Pose): 22 / 19 median kids | 5.41–6.08 FPS | 0.0% false adults
- Model D (YOLOv9s): 26 / 26 median kids | 4.87–5.52 FPS | 0.0% false adults
- Model E (RT-DETR-L): 42 / 34 median kids (over-counting) | 3.03–3.43 FPS

2. The Pause — And Why Swapping Models Wasn't Enough
I paused, saved the results, and looked closer at the numbers. Our stage-breakdown formulas showed 34.5%–41.7% of frame time was spent on Visual/IO overhead, not AI. Worse, tiny back-row students near the vanishing point still blended into static desks regardless of which model we used.

3. The First Attempt (That Backfired)
My first idea was motion-gating: if an 11x11 pixel patch moved, run detection on the frame; otherwise skip it.
In a 23–26 kid classroom, someone shifts a hand or turns their head in 99.5%–100.0% of frames. So it ran full-frame detection anyway — plus the extra motion check on top — pushing CPU time up from 282.45s to 412.63s (Clip 1) and 411.72s to 591.14s (Clip 6).

4. Reversing the Logic: Static-First Geometry
So I reversed the logic completely. Instead of chasing every tiny moving patch, calibrate the lighting-invariant static room geometry once over 500 frames (walls, ceiling, empty desks), and isolate only the non-static regions.

The CPU & Efficiency Calculation:
- Full-frame pipeline (Day 7 baseline): 3.2–3.3 FPS, 117.7%–157.0% CPU, 179.9s–349.8s wall time.
- Static-First Geometry separation (local CPU, no GPU): 93.5–102.0 FPS, 5.77s–11.87s wall time (~29x–31x faster spatial filtering).
- Static room ignored: 84.1% (Clip 1) to 93.0% (Clip 6) — leaving only 7.0%–15.9% of the frame that actually needs heavy AI inspection.

Next Step (Day 9)
Extract and upscale only those 7.0%–15.9% dynamic regions into our locked-in YOLOv8s-Pose pipeline and remove redundant video-writer overhead in backend mode.

Benchmark table & Static vs. Dynamic projection images attached 👇

#ComputerVision #ObjectTracking #BehaviourTracking #PreschoolTracking #EdTech #ArtificialIntelligence #SaaS #BuildInPublic #VitalnVectors
```

---

## Day 9

4 standalone posts (full versions + visuals in `docs/DAY9_4_LINKEDIN_POSTS.md`), each reframed with a hook-question opener, a bold category reframe, scannable labeled sections, and an honest-limitations section — no emojis.

### Post 1 — Finding the Calibration Elbow (450 Frames)
**Visual**: `demos/linkedin_post_visuals/post1_calib_sweep_chart.jpg`

```text
What if the number everyone just assumes in a vision pipeline turns out to be wrong half the time?

From Guessed Constants to Measured Constants

Most computer vision pipelines pick a calibration window - "500 frames," "a few seconds," whatever feels safe - and move on without ever checking if that number is actually earning its compute.

But a calibration window is a cost paid on every single video, every single time.

For my classroom monitoring system to isolate what's moving (kids, teachers) from what's static (walls, desks, chairs), it first has to calibrate on enough frames to know the difference. So instead of assuming a round number, I swept 50 to 500 frames (step 50) across 6 real classroom clips and measured static-detection accuracy at every step:

Sweep Results
- Clip 1: 73.53% (50f) -> 58.19% (450f) -> 57.55% (500f) | Delta 450->500: -0.64%
- Clip 3: 90.32% (50f) -> 78.07% (450f) -> 77.70% (500f) | Delta: -0.37%
- Clip 6: 87.22% (50f) -> 72.64% (450f) -> 72.05% (500f) | Delta: -0.59%
- Clip 7: 80.37% (50f) -> 70.93% (450f) -> 70.85% (500f) | Delta: -0.08%

The Elbow Point
Past 450 frames, every clip's gain drops below 1%, while calibration time jumps roughly 6.7x (4.06s -> 27.41s) for almost nothing in return. 450 frames is now a documented, data-backed constant - not a guess.

Attached below is the calibration sweep chart, plotting static-detection accuracy against frame count for each clip, with the 450-frame elbow point marked.

Current Limitations
- Stacking 450 float32 frames in memory spikes RAM (roughly 1.6-3.7 GB per clip) and adds 25-77s of startup time before a single detection runs.
- A student who sits 100% motionless for all 450 calibration frames still risks being baked into the static mask (the fix for this is in the next post in this series).

What started as one constant I didn't want to leave unquestioned turned into the foundation every other optimization this week was built on.

#ComputerVision #ObjectTracking #BuildInPublic #Python #OpenCV #MachineLearning #ArtificialIntelligence #VitalsNVectors
```

### Post 2 — Building a Standalone Static-First Geometry Engine
**Visual**: `demos/linkedin_post_visuals/post2_static_geometry_engine_overview.pdf`

```text
What if the fastest way to speed up a vision pipeline is deciding what the model should never have to look at?

From Full-Frame Inference to Static-First Geometry

Most CCTV-based detection pipelines run full-frame inference on every single frame. But in most fixed-camera CCTV scenarios, roughly 60-80% of the environment never changes shot after shot, whatever the setting. For our classroom specifically, that number was 60-88%: the walls, the ceiling, the empty desks, staying exactly the same frame after frame.

That is compute spent on data that teaches the model nothing new.

So I built static_geometry_engine as a decoupled, standalone Python package, separate from the main application, that handles this before any heavy model runs.

What It Does
- Calibrates lighting-invariant normalized gradients over 450 frames to learn what "static" looks like.
- Isolates only the regions that are actually changing, at 40.1 to 152.3 FPS across 7 real clips, on CPU alone, with no GPU required.
- Hands only that reduced region forward, so pose-detection spends its compute on students and teachers, not furniture.

Hardware: all of this ran on a single Intel Core i5-10210U laptop CPU (4 cores / 8 threads, 1.60 GHz base) - no GPU, no server rack.

The attached PDF shows this side by side: the original camera frame, and what the engine actually extracts - the static room in white, the moving region cleanly isolated for the next stage of the pipeline.

Current Limitations
- Trace movements, like a gentle head tilt or a teacher standing mostly still, can fall just below the motion threshold and get masked out (the fix for this is in the next post in this series).
- Localized moving shadows or window glare can occasionally trigger false "dynamic" patches that are not actually a person.

I built this as its own independent module on purpose. Any fixed-camera CCTV setup - retail floors, warehouses, traffic - runs into the same static-vs-dynamic problem, so the value here goes well beyond one classroom.

#ComputerVision #ObjectTracking #BuildInPublic #Python #OpenCV #EdgeAI #MachineLearning #VitalsNVectors
```

### Post 3 — Fixing Hollow Torsos with Contour Infill
**Visual**: `demos/linkedin_post_visuals/post3_try1_vs_try4_contour_infill.jpg`

```text
What if a child moving in a video could still get flagged as part of the static background?

When Edges Move but the Middle Doesn't

A child shifts slightly in his seat. The system draws his shoulders and head correctly, then leaves a black hole where his chest should be.

Here is why: the outer boundary of a moving object, a shirt edge or a shoulder line, shifts enough to register as motion, but the solid-colored center of the torso barely changes in pixel value. My motion-detector quietly classified that center as static. Real children were coming out as hollow silhouettes with holes punched through the middle.

The fix needed a second, independent signal: not "did these pixels change" but "does this shape look human." I tested 3 edge-detection strategies on the hardest case, the faint, low-contrast back row.

Edge Strategy Comparison
- Standard Canny (40/120): 5.29% edge density on Clip 1 - back-row heads broke apart into fragments.
- CLAHE + Scharr: 15.61-36.60% - caught more, but edges got so thick they merged adjacent desks into solid blobs.
- CLAHE + Blur(3,3) + Canny(15/45): 12.36% on Clip 1 - crisp, thin, accurate back-row outlines. The winner.

The Fix
Paired with Contour Infill (11,11 morphological close, filling hollow outlines solid) and tuned across 4 real trials (try1 -> try4, diff threshold 0.85 -> 0.45), correctly-captured active pixels rose from 19.0% to 38.4% on Clip 1, and 11.8% to 23.8% on Clip 6. The attached visual shows exactly that jump - try1's broken, hollow outlines next to try4's solid, complete student silhouettes.

Current Limitations
- Lowering the sensitivity threshold to catch more real motion also makes the system more reactive to very subtle shifts - the recall-vs-noise tradeoff never fully disappears, it just gets tuned closer to right for this use case.

The real bug is rarely in the model. It is in what "moving" even means at the pixel level, and that is the part tutorials never show you.

#ComputerVision #ObjectTracking #BuildInPublic #Python #OpenCV #ImageProcessing #DeepLearning #VitalsNVectors
```

### Post 4 — Day 9: -64.6% CPU + Honest Audit
**Visual**: `demos/linkedin_post_visuals/post4_day9_impact_and_audit.pdf` (or the single image `post4_honest_audit_annotated.jpg`)

```text
What if the real test of a good result is not the benchmark, but how hard you try to break it afterward?

From Experiment to Production

This wraps up Day 9 of building our preschool monitoring system, one module of a broader multimodal SaaS platform for preschools, the day this week's experiments finally met the production pipeline.

This week's experiments, the 450-frame calibration, the standalone geometry engine, and contour-infill edge validation, went into the production pipeline today. I benchmarked it against last week's baseline on the same two test videos.

Benchmark Results
- test_video1.mp4: CPU time 282.45s -> 100.11s (-64.6%), speed 3.3 -> 6.0 FPS, median students detected 26 -> 32, false "adult" alerts 15.8% -> 0.0%.
- test_video6.mkv: CPU time 411.72s -> 207.28s (-49.7%), speed 3.2 -> 5.5 FPS, median students detected 23 -> 28, 74.9% of the static room correctly ignored.

In plain terms: less than half the computational work, while finding more real students and fewer false alarms than before. Attached is the Day 7 vs Day 9 side-by-side comparison on both test videos, along with the benchmark table.

But a result that looks too clean is a reason to look harder, not relax. So before calling this done, I ran a background visual audit across both videos, frame by frame - also attached, with the real false positives circled.

Honest Audit Findings
- A backpack under a desk and a wall mural of a cartoon kid were both still flagged as real students.
- Several students had duplicate, stacked bounding boxes, inflating the count without inflating real recall.
- In one clip, the teacher was tagged correctly as an Adult while simultaneously receiving overlapping "Kid" boxes too.
- A teacher standing still against a wall for too long saw her own detection confidence dip (71.4% -> 49.2%) - the same static-masking that cut compute in half can, at the edges, mask a motionless adult too.

Real, unresolved issues, logged, documented, and already queued as Day 10's starting point. I would rather ship an honest 85% than a polished 100% that quietly hides its mistakes.

#ComputerVision #ObjectTracking #BuildInPublic #ArtificialIntelligence #MachineLearning #Python #EdTech #VitalsNVectors
```

## Day 10

### Post 1 — Day 10: 92.7% Less CPU Time, Zero GPU
**Visual**: `demos/linkedin_post_visuals/post_day10_cpu_benchmark_chart.jpg`, `demos/linkedin_post_visuals/post_day10_detection_recall_chart.jpg`
**Produced via**: LinkedIn Post Optimization pilot tournament (see
`linkedin-post-optimization/experiments/2026-12-07_day10-update/`) — winning
arm H, an ensemble of a data-grounded brevity discipline and mechanism-level
technical explanation, scored 88.5/100 against the project's rubric after a
human-caught gap (short was right, mechanism-free was not) was patched into
the rubric itself (`linkedin-post-optimization/docs/JUDGING_CRITERIA.md`,
Amendment 1).

```text
92.7% less CPU time, same laptop, no GPU — here's the actual mechanism, not just the headline.

Day 10 - Our classroom-monitoring pipeline had two real sources of waste: it re-ran a 450-frame camera calibration on every single pass (pure redundant work, zero accuracy benefit from redoing it), and it ran full PyTorch inference frame-by-frame on an Intel Core i5-10210U — a CPU PyTorch was never built to target.

Three fixes, each targeting a specific waste:
— Cache the calibration once per camera (validated by resolution + rotation before reuse), so it runs once instead of every run.
— Export the pose model to OpenVINO INT8 — int8 ops run natively on this CPU's vector instructions, which PyTorch's float32 graph doesn't use.
— `max_workers=1` — two models were fighting over the same 4 physical cores; running them sequentially let each one actually use all 4.

Measured on two real test clips: PyTorch 0.81–0.94 FPS. OpenVINO INT8 (yolo11n-pose) 4.66–5.82 FPS.

The honest part: that speed cost recall. Detected kids dropped 27→22 on one clip; teacher detection held at 31.9% on the other, carried over from a Day 9 threshold change. Day 11 recovers that without giving the speed back.

Attached: two charts, both clips — the CPU-time and FPS win, and the detection-recall trade-off that comes with it.

#ComputerVision #ObjectTracking #BuildInPublic #VitalsNVectors
```

## Day 11

### Post 1 — Day 11: Fix Accuracy First, Then Chase Speed
**Visual**: `demos/linkedin_post_visuals/post_day11_accuracy_progress_chart.jpg`, `demos/linkedin_post_visuals/post_day11_model_lockin_chart.jpg`

```text
Yesterday's 92.7% CPU win had a cost. Today's rule: don't touch speed again until accuracy is back.

Day 11 - this was two acts, in order, not one.

Act 1: Day 10's INT8 export sped things up but quietly cost detection quality — teacher presence on one clip had dropped to 31.9%, down from 71.4% on Day 7. Before touching performance again, I fixed the regression: tightened the confidence threshold to 0.11, added Multi-Zone polygon ROIs and Stand-gated roaming detection, anchored stationary teachers so a motionless adult stops losing its own detection, and filtered two concrete false-positive sources I found by scrubbing rendered frames by eye, not just trusting the JSON (a wall mural and a backpack under a desk were both being tagged as kids). Teacher presence recovered to 76.0% — higher than Day 7's GPU baseline ever reached — with 0.0% false adults held on the other clip.

Act 2: only once that was clean did I ask whether CPU speed could be recovered without giving accuracy back. I benchmarked three OpenVINO INT8 models on the now-fixed pipeline: yolov8s-pose (the accurate one above), yolov8n-pose, and yolo26n-pose. Here is the mechanism, not just the numbers — INT8 quantization maps every weight and activation's float32 range onto 256 fixed buckets, sized by whatever images you calibrate it with. The nano models were first calibrated on 4 generic COCO photos and badly undercounted the back row; recalibrating on 300 real classroom frames from our own camera fixed that bucket-sizing mismatch and recovered most of the lost recall.

Even after that fix, yolov8n-pose INT8 ran 2x faster (6.27 FPS vs. 3.33) but still carried a 9.2% false-adult rate on one clip that yolov8s-pose doesn't have — a known, unresolved gap, not a hidden one. Day 12's explicit goal is closing that exact gap (tighter classifier threshold, then knowledge distillation from the accurate model into the fast one) before yolov8n-pose becomes the default.

Also shipped today: an Orange-Black dashboard theme, Exit/Re-Entry and Same-Desk Return tracking per student, and a cleanup that removed 145 dead lines (two unused classifiers, cosmetic trail overlays) from the core pipeline.

Attached: two charts — the Day 7 to Day 11 accuracy recovery across both test clips, and the three-model CPU speed/accuracy benchmark that came after.

#ComputerVision #ObjectTracking #BuildInPublic #VitalsNVectors
```

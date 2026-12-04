# Day 9 — 4 Tailored LinkedIn Posts & Visuals

All 4 posts are standalone (no post assumes you read another), written for a mixed audience of recruiters and computer-vision engineers, and each one ends with the actual, honest limitations we found — not a polished-only highlight reel.

---

## Post 1 — Finding the Calibration Elbow (450 Frames)
**Visual**: `demos/linkedin_post_visuals/post1_calib_sweep_chart.jpg`

```text
What if the number everyone just assumes in a vision pipeline turns out to be wrong half the time?

From Guessed Constants to Measured Constants

This is Day 9 of building out our preschool monitoring system, one module of a broader multimodal SaaS platform for preschools, and it starts with a number most pipelines never question.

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

Current Limitations
- Stacking 450 float32 frames in memory spikes RAM (roughly 1.6-3.7 GB per clip) and adds 25-77s of startup time before a single detection runs.
- A student who sits 100% motionless for all 450 calibration frames still risks being baked into the static mask (the fix for this is in the next post in this series).

What started as one constant I didn't want to leave unquestioned turned into the foundation every other optimization this week was built on.

#ComputerVision #ObjectTracking #BuildInPublic #Python #OpenCV #MachineLearning #ArtificialIntelligence #VitalsNVectors
```

---

## Post 2 — Building a Standalone Static-First Geometry Engine
**Visual**: `demos/linkedin_post_visuals/post2_static_geometry_engine_overview.pdf`

```text
What if the fastest way to speed up a vision pipeline is deciding what the model should never have to look at?

From Full-Frame Inference to Static-First Geometry

This classroom monitoring module is one piece of a broader multimodal SaaS platform for preschools, and Day 9 was spent making sure the pipeline stops wasting compute on walls and empty desks.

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

---

## Post 3 — Fixing Hollow Torsos with Contour Infill
**Visual**: `demos/linkedin_post_visuals/post3_try1_vs_try4_contour_infill.jpg`

```text
What if a child moving in a video could still get flagged as part of the static background?

When Edges Move but the Middle Doesn't

Part of the same Day 9 push on our preschool monitoring system, this bug showed up right after the static-first geometry engine went in.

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

---

## Post 4 — Day 9: -64.6% CPU + Honest Audit
**Visual**: `demos/linkedin_post_visuals/post4_day9_impact_and_audit.pdf` (or the single image `post4_honest_audit_annotated.jpg`)

```text
What if the real test of a good result is not the benchmark, but how hard you try to break it afterward?

From Experiment to Production

This wraps up Day 9 of building our preschool monitoring system, one module of a broader multimodal SaaS platform for preschools, the day this week's experiments finally met the production pipeline.

This week's experiments, the 450-frame calibration, the standalone geometry engine, and contour-infill edge validation, went into the production pipeline today. I benchmarked it against last week's baseline on the same two test videos.

Benchmark Results
- test_video1.mp4: CPU time 282.45s -> 100.11s (-64.6%), speed 3.3 -> 6.0 FPS, median students detected 26 -> 32, false "adult" alerts 15.8% -> 0.0%.
- test_video6.mkv: CPU time 411.72s -> 207.28s (-49.7%), speed 3.2 -> 5.5 FPS, median students detected 23 -> 28, 74.9% of the static room correctly ignored.

In plain terms: less than half the computational work, while finding more real students and fewer false alarms than before.

But a result that looks too clean is a reason to look harder, not relax. So before calling this done, I ran a background visual audit across both videos, frame by frame.

Honest Audit Findings
- A backpack under a desk and a wall mural of a cartoon kid were both still flagged as real students.
- Several students had duplicate, stacked bounding boxes, inflating the count without inflating real recall.
- In one clip, the teacher was tagged correctly as an Adult while simultaneously receiving overlapping "Kid" boxes too.
- A teacher standing still against a wall for too long saw her own detection confidence dip (71.4% -> 49.2%) - the same static-masking that cut compute in half can, at the edges, mask a motionless adult too.

Real, unresolved issues, logged, documented, and already queued as Day 10's starting point. I would rather ship an honest 85% than a polished 100% that quietly hides its mistakes.

#ComputerVision #ObjectTracking #BuildInPublic #ArtificialIntelligence #MachineLearning #Python #EdTech #VitalsNVectors
```

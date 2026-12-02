# PitchVision · Technical interview guide

**Field edition, December 2026**

## Start with a result you can defend

Open **Research** and show the first panoramic window. At 5 sampled frames per second, 22 labeled players produced 3,300 reference boxes. Full-frame YOLOv8s and ByteTrack matched 183. Six overlapping crops raised that to 1,378. The tiled run still missed 1,922 boxes and made 54 identity switches. An interviewer can check every number against the reference table and the exported predictions.

For a one-minute demonstration, spend the first 15 seconds in Film Room. Click a visible player, step one frame, and point out how the highlight and map follow the video. Save a notebook observation. Spend the final 30 seconds on the university benchmark. Show one missed player and explain what changed when the detector received a larger image of that person.

## From footage to a tracking row

1. FFmpeg trims, mutes and prepares a constant-frame-rate working copy. The manifest pins the source bytes and the clip start. The football examples run during preparation or offline analysis. Opening the viewer reads the results.
2. A pretrained Ultralytics YOLOv8 model predicts person boxes and confidence values. Its COCO person category includes officials, coaches and spectators. An optional grass mask rejects observations whose bottom-center point falls outside the largest connected patch of grass. It can also reject a genuine player near the touchline or in shadow.
3. ByteTrack or BoT-SORT associates boxes across frames. A local identifier is meaningful within its segment. The scene-cut heuristic resets associations. A missed cut can preserve an invalid ID. Two players crossing can trigger a swap without a cut.
4. PitchVision writes the observed box, timestamp, confidence, segment and track ID. It estimates the foot position as the bottom center. The player table, occupancy map and browser overlay trace back to these rows. A prepared frame with no observations remains part of the coverage denominator.
5. A homography maps a valid, planar view into the supplied coordinate system. A view-change guard can expire it. The full-pitch university footage here uses uncalibrated camera pixels. The Metrica and SkillCorner views have provider-supplied field geometry and provenance.

**Try it.** Pause the stadium view, select a person, and switch to Clean. The source picture stays at the same time. Choose Research to see the box and confidence. Open Player Lab and check where the observed path ends. A line across a missing interval would imply movement the camera never measured.

## Why did tiling help?

The university source is 6,500 × 1,000 pixels. The prepared copy is 3,900 × 600. A far-side player's box may be only a few pixels wide after a full frame is reduced to the detector's input size. Tiling gives that person more pixels in the model input. The six crop predictions are mapped back into one image, duplicate boxes are suppressed, and one ByteTrack instance assigns IDs for that frame.

| Held-out source window | Method | Box precision | Box recall | IDF1 | ID switches |
| --- | --- | ---: | ---: | ---: | ---: |
| 1,680–1,710 s | Full frame | 51.8% | 5.5% | 6.1% | 2 |
| 1,680–1,710 s | Six crops | 72.2% | 41.8% | 35.9% | 54 |
| 1,740–1,770 s | Full frame | 0.0% | 0.0% | 0.0% | 0 |
| 1,740–1,770 s | Six crops | 62.2% | 18.5% | 17.5% | 56 |

The second full-frame run emitted 134 tracked boxes. None cleared the overlap threshold. Zero recorded switches in that run tells you little about identity continuity. An identity switch can only be counted when the evaluator associates a reference player with a prediction.

For timing, each method saw 25 frames from the first five seconds of each window with the same three-thread CPU budget. The authors' test split is independent of the shipped detector configuration. Both windows come from a single university recording. The results support a claim about these 60 seconds. A claim about a league or other stadiums would need additional matches.

## How does the evaluator know what matched?

The reference video and the reference boxes share source frame numbers. The prepared frame rate stays at 25 Hz for these runs. Tracking samples frames 0, 5, 10 and so on. MOT files are one-based, so prepared frame 250 joins reference frame 251. Reference boxes scale from the source dimensions to the prepared dimensions. This is an image resize, not a pitch calibration.

IoU is the area of the box intersection divided by the area of their union. At IoU below 0.5, the evaluator disallows that pairing. Python motmetrics uses the remaining cost matrix and the frame history to count matches, missed objects, false positives, switches and fragmentations. Reference identities 0–21 are the two 11-player squads. Reference 22 is the ball and is excluded from this person-only task.

- Precision = matched predictions / all predictions. Recall = matched reference boxes / all reference boxes.
- IDF1 = 2 × IDTP / (2 × IDTP + IDFP + IDFN). It tests whether a predicted trajectory retains a reference identity over time.
- MOTA = 1 − (misses + false positives + switches) / reference boxes. It can be negative.
- Detection confidence records a model score. It does not establish a player's name, team or the probability of an unbroken identity.

To reproduce a result, inspect the two correspondingly named source files in data/teamtrack, the tracks.csv under outputs/field_teamside, and scripts/teamtrack_benchmark.py. Labels enter the evaluator after inference. Supplying them to the detector or selecting IDs from the reference would invalidate the result.

## When can you call a distance a meter?

On a moving camera, a stationary player can move across hundreds of image pixels. A defensible physical distance requires a valid transformation tied to known field measurements. On a flat field with a suitable lens, a homography maps the ground-contact image point using at least four well-spaced, non-collinear correspondences. Validate it with landmarks excluded from the fit. A low fit error alone says little about a far corner.

PitchVision sums the length of consecutive, observed steps in one track. A missing sample, scene boundary, coordinate failure or rejected outlier breaks the run. Speed divides step length by elapsed media time. A box can jitter even when a player stands still, which makes the raw distance and speed noisy. Filtering trades precision against missed changes in direction. The synthetic fixture provides known distances for unit tests. It provides no evidence about real-world speed accuracy.

The external Data Room supplies a different kind of evidence. In Metrica Sample Game 1, a pass event and the player positions belong to the same game and clock. SkillCorner supplies detection flags alongside extrapolated coordinates. Switch off extrapolations and watch how many visible markers disappear. Neither provider series is paired with an Ajax video.

## What can go wrong in the interface?

**Playback drift.** Film Room reads the media clock and selects the appropriate sampled frame. A separate interval that increments a tactical clock would drift during buffering or speed changes. Compare uses a master video and corrects the other video's time when the difference exceeds its tolerance.

**An appealing but false path.** A single track can disappear and reappear. The viewer draws trails and computes distance only on valid contiguous runs. Spotlight coverage can be small even when a selected track looks convincing for the visible two seconds.

**An unrepeatable demo.** The offline viewer loads local scripts, packaged observations and MP4s. A separate loopback server accepts a user-selected video, runs Python inference and returns a new analysis. Completed artifacts are written before the result becomes selectable. Notebook entries live in browser storage and can be exported to JSON.

**Mixed evidence.** A screen can show model output, publisher-provided positions, reference labels or synthetic test measurements. Point to the provenance of the particular page before interpreting its chart. The benchmark's two box colors let a reviewer find concrete disagreements.

## Five interview questions to rehearse

| Question | A defensible answer |
| --- | --- |
| Did you train the detector? | The project ran pretrained YOLOv8 weights. The experiments changed preprocessing, association, thresholds or sampling. Model and input hashes are recorded. |
| Why do the tiled runs have more switches? | The tracker matches many more player observations and has more opportunities to switch. Compare recall and IDF1 together, then inspect individual crossings before attributing a cause. |
| Could the green mask bias a result? | Yes. Segmentation can fail under stadium lighting and green on clothing can confuse it. It is enabled selectively on pro recordings. The TeamTrack comparison uses the same unmasked input for both methods. |
| How would you improve this honestly? | Select additional stadiums before tuning, reserve entire matches for testing, label a representative set of occlusions, and compare detection, identity and compute costs under a fixed protocol. |
| What did the student personally do? | Describe the original project's scope in your own words. This reconstruction was built and tested with Codex. Identify which code, comparisons and failures you have personally reproduced or changed. |

**Practice task.** Explain why 56 switches can coexist with higher IDF1 than a zero-switch baseline. Then find the 134 unmatched predictions in the later full-frame report and explain why they contribute false positives despite a score above the model's confidence threshold.

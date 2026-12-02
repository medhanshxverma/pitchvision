# Following one player across a moving camera

The simplest question in the Film Room is “Where did this player go?” Answering it takes three separate pieces of evidence. The detector must find the person, the tracker must keep the identity, and the camera must support the coordinates used for the path. The Field Edition lets a visitor inspect each step. It also shows where the evidence runs out.

## Starting point

Medhansh Verma’s earlier Soccer Analysis & Visualization project was documented by March 2025 as Python, OpenCV and YOLOv8 work on soccer positions, movement and spacing. Its source and evaluation data were unavailable for the reconstruction. Medhansh specified the new project. Codex implemented and executed the reconstructed pipeline, acquired footage, ran the experiments, built the interfaces and drafted the documentation. The repository records the Field Edition work. Its Git history begins with the audited distribution. [Project history](reconstruction_history.md)

## Pick footage that can answer the question

A supporter’s recording gives a good test of camera shake and crowd clutter. It usually offers no ground truth about the identity under a box. TeamTrack v6 supplies reference identities, but far-side players on its university panorama are tiny. The collection uses both kinds of footage for different purposes. Several excerpts come from the same recording, so 15 sequences should never be presented as 15 independent matches.

Acquisition scripts record source URLs, authors, license terms and SHA-256 digests. Field footage is excerpted, muted and resampled. Rendered overlays and screenshots retain the source-specific credits. The publication ships prepared runs and keeps training weights, original TeamTrack reference files and machine-readable Metrica samples outside Git. A synthetic fixture has known positions for testing coordinate arithmetic. The fixture contributes no evidence about player detection in real matches. [Sources](field/sources.md) · [Publication audit](publication/AUDIT.md)

## Put the same frame under every view

FFmpeg produces a constant-frame-rate copy of the chosen passage. OpenCV decodes it. A pretrained YOLOv8 model detects people, then ByteTrack or BoT-SORT associates detections across sampled frames. The observation key combines the segment, tracker ID and frame index. The CSV and video clock refer to the prepared excerpt. Source timestamps can be reconstructed from its metadata.

One clock drives the Film Room overlay, player selector, tactical map and notebook bookmarks. At a sampling stride of three on a 12 fps input, observations are 0.25 seconds apart. Treating that as a 12 fps observation stream would put the overlay on the wrong frame. Browser tests pause, seek and step through the actual videos to check the join. [System architecture](architecture.md) · [Observation schema](output_schema.md)

## Identity through a pan

The ground-level training sequence provided a controlled comparison. The ten trials varied detector size, confidence, association, motion compensation and sampling. On the same 144 sampled frames, default ByteTrack produced 964 observations across 131 track segments. BoT-SORT with motion compensation produced 2,097 observations across 99 segments. With looser association it produced 2,319 across 66 segments. Disabling compensation in another BoT-SORT configuration produced 956 observations across 132 segments.

Those counts argue for inspecting the motion-compensated replay. A lower segment count can also mean that two people were merged. This sequence lacks reference identities, so it cannot establish ID accuracy. The viewer keeps the original replay beside the revised one. An abrupt cut can reset the tracker, while a gradual pan or a similar-looking cut can escape the cut detector. [All tracker trials](../evidence/experiments.json)

## Recovering small players has a cost

On the university panorama, resizing a full frame made some distant people occupy very few model-input pixels. Tiled inference applies the same detector to six overlapping crops. Boxes are translated into the full-frame coordinate system, duplicate boxes are suppressed, and the tracker receives one merged observation set per sampled frame.

Two 30-second windows from the same match were scored at IoU ≥ 0.5. Each contains 3,300 labeled player boxes. In the first window, matches rose from 183 to 1,378 and IDF1 rose from 6.1% to 35.9%. The tiled run also had 531 false positives and 54 identity switches. In the second window tiling recovered 610 matches and still missed 2,690 boxes. The full-frame run returned predictions there, but none met the matching threshold.

Separate three-thread CPU trials on the first 25 sampled frames per window took 5.72 seconds in total for full-frame inference and association, versus 32.32 seconds for tiles. One timing trial per configuration and window is enough to show a cost on this machine. It cannot predict latency on a different GPU or across an entire match. [Raw results](field/reference-results.csv) · [Timing records](../evidence/timing.json)

## Deciding what a dot means

The bottom midpoint of a tracked box estimates contact with the ground. Four corresponding landmarks can fit a homography on a stable view. For the overhead small-sided game, four portable-goal posts define a local normalized window. The distances between those posts were not surveyed. Projected values therefore have no defensible conversion to meters. Optical-flow and RANSAC checks can disable projection when the camera moves. Other clips can still show paths in image pixels.

Distances sum accepted consecutive displacements for the same segment and track. Gaps break a line. A 32-by-20 occupancy grid counts observed positions within its bounds. A hot cell means a track was detected there frequently. Missed detections, a moving camera and off-screen players affect that pattern. Kit-color uncertainty is retained, and a coach or official can enter person detections. [Calculation details](methodology.md)

![Occupancy measured from the Amsterdam match-night sequence in image coordinates](../assets/evidence/madrid-occupancy.png)

## Make an observation inspectable

The Film Room connects a selectable video box to a position, timeline and history. Player Spotlight dims other detections. The notebook saves the selected tracks and moment locally. Research Lab shows failures as well as scores. The separate Data Room uses a provider’s own match clock so that SkillCorner or Metrica positions are never mistaken for outputs from the detector.

Packaging was an engineering constraint. Whole-match downloads would delay a recruiter’s first interaction, and serving model inference would require a backend. The static demo loads a small recording on demand and draws precomputed boxes in the browser. The local Python application runs new inference. Nine checksummed media packs restore all 15 sequences without putting hundreds of megabytes in Git. [Interface gallery](GALLERY.md) · [Installation](../README.md#the-full-offline-field-edition)

## What passed and what remains open

The original full archive recorded 45 Python passes. The audited distribution with both provider samples recorded 44 passes and two expected skips for omitted historical stock runs. The full viewer passed 140 browser checks with both providers, and the packaged SkillCorner-only configuration passed 139. These totals cover different configurations. A fresh two-second inference run produced an annotated H.264 replay and an observation CSV. Re-evaluation against the publisher’s labels reproduced all four TeamTrack score rows. [Validation receipts](publication/VERIFICATION.md)

A useful next experiment would label identity changes across additional games and camera types, then score the same association settings on held-out matches. A separate calibration study would compare projected positions with independent surveyed landmarks after pans. Both would answer questions this release leaves open. A longer list of detected boxes cannot answer either one.

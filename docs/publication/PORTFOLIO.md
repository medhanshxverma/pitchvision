# Portfolio copy

**Repository description**

Soccer player tracking with YOLOv8, OpenCV and a synchronized Film Room. Includes measured TeamTrack benchmarks and an offline demo.

**LinkedIn project**

PitchVision grew out of my earlier soccer analysis project. I specified a reconstruction that lets someone pause a match, pick a player and inspect the detector box behind the track. I used Codex to implement and test the Field Edition. It covers 15 real sequences and includes two labeled windows from the same university game. In one, tiled inference raised player recall from 5.5% to 41.8%, while identity switches rose from 2 to 54. The Film Room lets you see what that trade-off looks like in the footage.

**Résumé options** · Choose one that reflects work you can discuss personally.

- Specified an AI-assisted reconstruction of a soccer tracking application using YOLOv8, OpenCV and ByteTrack, with an offline Film Room covering 3,100 sampled frames across 15 sequences.
- Directed an AI-assisted computer vision portfolio project comparing full-frame and tiled player detection against 6,600 labeled player boxes across two windows of one university match.
- Defined a soccer analysis workflow connecting synchronized video, player tracks and tactical views with exportable data and a reproducible tracking benchmark.

**A useful interview question**

A recruiter points at 25,263 and asks how many players took part. Explain why the number counts repeated box observations. Then pull up the first labeled university window. Show the 54 identity switches, explain the effect on an individual player’s heatmap, and describe what you would evaluate on a second game. The repository records which parts Codex wrote and tested.

## Résumé description

PitchVision is an AI-assisted reconstruction of my soccer computer vision project. It connects YOLOv8 detections to a synchronized video player, tactical views and an evaluation against labeled university footage.

## LinkedIn announcement

The most interesting result in PitchVision came from a failure. On one university match window, a full-frame detector matched just 183 of 3,300 labeled player boxes. Splitting the frame into overlapping tiles brought that to 1,378. It also produced 54 identity switches. Losing track of which player is which matters when you’re drawing someone’s movement history.

I specified this reconstruction of my earlier soccer analysis project and used Codex for implementation and testing. The Film Room lets you pause an actual clip, click a player and see the observations behind the path. The case study explains the experiments and where the tracker still struggles.

## 30-second recruiter explanation

I wanted someone watching a soccer clip to be able to ask, “Where did that line on the map come from?” In PitchVision you can stop the video, pick a player and inspect the track frame by frame. I specified an AI-assisted reconstruction of my earlier OpenCV project. It includes 15 real sequences and a benchmark that shows how often a seemingly plausible track actually matches the labeled player.

## 60-second technical explanation

The Python pipeline prepares a constant-frame-rate clip, detects people with pretrained YOLOv8 and associates boxes with ByteTrack or BoT-SORT. The video and map use the same frame index. On a stable camera, known landmarks can support a local projection. Other views stay in pixels. One question was whether tiling a panorama would recover far-side players. In the first university window recall rose from 5.5% to 41.8%, but the tiled run had 54 identity switches. That is why the project reports identity and detection metrics separately. The static demo replays the saved observations, while the local application can process a new video.

## Two-minute engineering walkthrough

Start on the overhead clip. Pause, select a player and point to the corresponding dot. Scrub forward until the selection lacks a detection. Explain why a line breaks there and why a goalpost-based normalized map gives no measured sprint speed.

Switch to the ground-level camera. Show how much a pan moves the image even when a player stays in roughly the same place on the field. In the full replay comparison, the default run has 131 segments and the revised run has 66. Explain that fewer fragments can also hide a mistaken merge.

Open Research Lab. Read the first TeamTrack row, then compare it with the tiled result. Both configurations saw the same sampled frames. More distant players were recovered, but 1,922 labeled boxes were still missed and 54 identity switches remained. The next window was harder still. Close by opening the CSV for one frame and the case study. Credit the original idea, the specification, the pretrained detector, the public footage and Codex’s implementation work separately.

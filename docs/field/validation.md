# PitchVision · Validation report

## What was tested

The release contains 15 real sequences, 464 seconds of footage and 25,263 timestamped person observations. Checks decoded every prepared and annotated video and joined each observation to its sampled frame. The two independent provider views display published positions on their own clocks.

## Matching against reference player identities

| Window | Method | Matches | Misses | False positives | ID switches | IDF1 | MOTA |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1680 s | Full frame | 183 | 3,117 | 170 | 2 | 6.1% | 0.3% |
| 1680 s | Tiled | 1,378 | 1,922 | 531 | 54 | 35.9% | 24.0% |
| 1740 s | Full frame | 0 | 3,300 | 134 | 0 | 0.0% | -4.1% |
| 1740 s | Tiled | 610 | 2,690 | 371 | 56 | 17.5% | 5.5% |

Each window comprises 150 sampled frames and 3,300 ground-truth player boxes. Both use the authors’ TeamTrack test split and the same university game. Source frame numbers, dimensions, file hashes and the 1-based reference convention were checked before matching. The evaluator excludes ball ID 22 and uses IoU ≥ 0.5. The data is sparse in time because tracking runs at 5 Hz. Faster occlusions can be missed entirely.

Tiling recovered far-side players on the first window. It also produced 531 unmatched boxes. In the later window 2,690 of 3,300 reference boxes remained unmatched. Full-frame inference returned detections in that window, but none qualified as a match. Thus a lower switch count alone is weak evidence for identity continuity.

## Runtime

Separate paired trials timed the first 25 sampled frames of each window on a Linux CPU with three PyTorch threads. The methods ran in reverse order on the second window. Aggregated inference and association took 5.72 s full-frame and 32.32 s tiled, a 5.7× time cost on this host. This is a two-window sample with one trial per condition. Decode, reporting and encoding are excluded from this comparison. Full-length run metadata preserves wall time under varying host load. See evidence/timing.json for the paired measurements.

## Verification and provenance

The browser tests cover four viewport widths, source and collection filters, synchronized overlays, track selection, keyboard stepping, notebook persistence, JSON and CSV exports, paired replay, external data imports and malformed input. They open the viewer with browser networking disabled. A separate loopback test submitted an actual clip, received a completed analysis, exercised the cache, rejected invalid options and checked that undecodable input failed cleanly.

The full package includes machine-readable verification records in docs/field, original and annotated MP4s, reference and model detections, SHA-256 checksums and scripts to repeat the tests. See docs/field/sources.md for rights and the separate source of each type of data. No real-world speed-error or league-wide tracking accuracy was measured.

## Test receipts

The final suite recorded 45 Python passes and three JavaScript geometry passes. The dedicated browser suite records 140 assertions. The compatibility browser suite records another 56, including the historical calibration fixture, the retained 131-segment comparison and offline export paths. The packaged video inventory covers 15 prepared/annotated pairs. Each check category has its own receipt, since a viewport assertion and an inference test exercise different properties.

## Pre-filter audit

Replaying all seven professional-camera sequences yielded 18,162 raw tracked boxes. The grass filter retained 8,565. All seven replays matched the original retained coordinates within 0.02 image pixels. Each CSV in evidence/grass preserves the raw box and its inclusion decision. These data measure the effect of filtering. Player-level accuracy on the professional footage requires additional reference annotation.

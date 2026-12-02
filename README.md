# PitchVision

**Football. Decoded.**

[**Open the live Film Room →**](https://medhanshxverma.github.io/pitchvision/) · [Download Field Edition v2.0.0](https://github.com/medhanshxverma/pitchvision/releases/tag/v2.0.0)

**Field Edition** · Soccer player tracking, from video frame to inspectable evidence.

Pause a clip and select a player. PitchVision shows the detector box, the track’s visible history and its position on a synchronized map. Each point can be traced to an exported observation. A Python pipeline processes new footage. The offline Film Room replays its results.

![The Field Edition Film Room with soccer footage, a selected track and synchronized tactical view](assets/screenshots/field/film-room.png)

**Try it in 30 seconds.** Open the live Film Room above, or extract the current repository and open **PitchVision.html**. Press **Play**, pause, then select a track in the video or the menu. Choose between the 14-second overhead game (686 observed boxes) and 12 seconds of ground-level training (2,319 observed boxes). Switch on occupancy to see the spatial distribution up to the current frame. It works offline without Python. Installing the [release packs](#the-full-offline-field-edition) opens the full application at the same entry point.

[Watch genuine annotated training footage](site/ground-annotated.mp4) · [Watch the 69-second Field Edition walkthrough](assets/demo/PitchVision-Field-Demo.mp4) · [Interview study guide](docs/PitchVision-Field-Interview-Guide.pdf) · [Validation report](docs/PitchVision-Field-Validation.pdf)

[Engineering case study](docs/CASE_STUDY.md) · [Interface gallery](docs/GALLERY.md) · [Publication validation](docs/publication/VERIFICATION.md)

## The problem

In a panorama, resizing a frame can shrink a far-side player to a few pixels. A pan moves every box even when players stand still. Two players crossing can exchange tracker IDs, and a cut can make a trajectory jump across the screen. PitchVision exposes the frames behind each path so these failures can be inspected.

## Where the tracker loses players

The Field Edition contains **15 sequences, 464 seconds of footage and 25,263 observed person boxes on 3,100 sampled frames**. The collection includes multiple excerpts from the same fixtures. A box counts one observation of a person on one frame. A tracker ID can change at an occlusion or a cut.

Two labeled windows from TeamTrack’s test split expose the difficulty of following distant players. Both windows come from the same university match. Each contains 22 labeled players on 150 sampled frames. We compared full-frame inference with overlapping tiles using pretrained YOLOv8s, ByteTrack and a minimum intersection-over-union of 0.5.

| Window | Inference | Recall | IDF1 | Identity switches |
|---|---|---:|---:|---:|
| 28:00–28:30 | Full frame | 5.5% | 6.1% | 2 |
| 28:00–28:30 | Tiled | 41.8% | 35.9% | 54 |
| 29:00–29:30 | Full frame | 0.0% | 0.0% | 0 |
| 29:00–29:30 | Tiled | 18.5% | 17.5% | 56 |

In the first window, tiling recovered 1,378 of 3,300 reference boxes. The full-frame run recovered 183. The extra observations came with more identity changes. In separate three-thread CPU timing runs on 25 frames per window, summed inference time rose from 5.72 s to 32.32 s. The sample is too narrow for a league-wide accuracy claim.

[Raw benchmark CSV](docs/field/reference-results.csv) · [Paired timing measurements](evidence/timing.json) · [Per-sequence counts](docs/field/run-table.md)

## Inside the Film Room

![Four seconds from the recorded Field Edition walkthrough](assets/demo/film-room.gif)

| Player Spotlight | Research Lab |
|---|---|
| ![Player Lab with track-level coverage](assets/screenshots/field/player-lab.png) | ![Research Lab showing measured comparisons](assets/screenshots/field/research.png) |

The full viewer lets you select a box, inspect a track’s heatmap, scrub the Tactical Lens, compare two detectors on the same frames and bookmark moments with notes. The portfolio demo includes two camera views. Ground-level training uses image-space footpoints because the camera pans. Its pitch view uses four portable-goal posts and normalized coordinates. The other camera views generally report pixels. Officials and spectators can enter person detections. The system does not identify people by name or measure physical speed on an uncalibrated camera.

![Observed occupancy in image pixels from the licensed Madrid sequence](assets/evidence/madrid-occupancy.png)

The published configuration with both provider samples passed **44 Python tests** and **140 full-viewer browser checks**. Two tests cover historical stock runs omitted from the distribution and were skipped. These are software checks. The university table above is the identity and detection evaluation.

## From footage to a track

```mermaid
flowchart TD
  A["User video or verified source excerpt"] --> B["FFmpeg normalization and OpenCV decoding"]
  B --> C{"Inference view"}
  C --> D["Full-frame YOLOv8"]
  C --> E["Overlapping tiles and duplicate suppression"]
  D --> F["ByteTrack or BoT-SORT"]
  E --> F
  F --> G["Frame, segment and track observations"]
  G --> H["Footpoint projection where calibration holds"]
  G --> I["Annotated H.264 replay"]
  H --> J["Movement, spacing and coverage"]
  I --> K["Film Room and exports"]
  J --> K
```

The video timestamp drives both the overlay and tactical view. Scene cuts reset IDs. The track key includes the segment so reused IDs do not silently join two people. A jersey-color estimate can remain unknown. The Data Room uses separate provider clocks for external tracking. [Architecture](docs/architecture.md) · [Methodology](docs/methodology.md) · [Output schema](docs/output_schema.md)

| Directory | Contents |
|---|---|
| `pitchvision/`, `app.py` | Python inference, tracking, projection, analytics, local HTTP service and Streamlit |
| `web/`, `site/` | Full offline interface and self-contained static portfolio demo |
| `scripts/`, `configs/`, `tests/` | Acquisition, processing, asset verification, model pins and automated checks |
| `data/`, `evidence/`, `docs/` | Source receipts, numeric benchmark data, measured reports and documentation |
| `outputs/` | Per-sequence videos, tracks, charts and reports installed from release assets |

The stack includes Python, PyTorch, Ultralytics, OpenCV, NumPy, pandas, SciPy, FFmpeg, motmetrics, Streamlit, Plotly and browser-native JavaScript and Canvas.

## The full offline Field Edition

From a source checkout with Python 3.11 or 3.12, point the installer at the folder containing all nine **publication** packs. Extract only the source. Leave the pack ZIPs intact.

```bash
python3 scripts/field_assets.py install ../release-assets
```

Open **PitchVision.html** again. Its launcher detects the installed catalog. SkillCorner supplies the default external tracking sample. Metrica’s sample is an optional local import. If you have the original nine Field Edition archives, build the publication packs directly instead of downloading the footage again.

```bash
python3 scripts/field_assets.py build "/path/to/original-nine-archives" ../release-assets
python3 scripts/field_assets.py install ../release-assets
```

## Run genuine inference

Use Python 3.11 or 3.12, FFmpeg with libx264 and ffprobe. The CPU runs were tested on Linux. On macOS, Homebrew can install prerequisites with `brew install python@3.12 ffmpeg`. From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
# Linux CPU only, before installing the rest of the project
# python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.7.1 torchvision==0.22.1
python -m pip install -e '.[test,research]'
python scripts/download_model.py yolov8n
python -m pitchvision.cli analyze --input site/overhead.mp4 --output local_runs/first-look --duration 2 --fps 8 --imgsz 640 --device cpu
```

Substitute your video for `site/overhead.mp4` and choose a new output directory. Open its `report.html` or inspect `tracks.csv` and `annotated.mp4`. The 640-pixel command is a smoke test. Reproducing the published overhead result requires the original rendition and its tiled configuration.

For the full **New analysis** form, install the nine packs, download the second model with `python scripts/download_model.py yolov8s` and start `python -m pitchvision.local_server`. Visit **http://127.0.0.1:8765**. The separate `streamlit run app.py` entry point includes interactive calibration. The local service runs one job at a time and accepts excerpts up to three minutes. Model downloads are hash-verified and excluded from both source and release assets.

## Reproduce and test

```bash
python -m pytest -q
node --test tests/geometry.test.js
# Full edition: run after installing the packs, with the research extra
python -m scripts.reference_inputs
python -m scripts.teamtrack_benchmark
# Optional local provider import, credited to Metrica Sports and SkillCorner
python -m scripts.import_samples
```

Install `.[browser]` for the browser checks. Run `python -m scripts.check_preview --browser /path/to/chrome` for the portfolio demo and `python -m scripts.check_field --browser /path/to/chrome` for the installed full edition. Use a disposable checkout for full browser checks because they refresh screenshots and result files. Source-only tests report skips for uninstalled optional inputs. [Publication test results](docs/publication/VERIFICATION.md) · [Full evaluation recipe](docs/field/reproduce.md)

## Rights, history and authorship

The source retains AGPL-3.0. Video, screenshots, fonts and provider data have individual licenses. The hosted preview uses overhead footage by Maximilian Schönherr (CC BY-SA 4.0) and ground-level footage by Evworo (CC BY-SA 3.0). The full edition adds licensed Wikimedia footage and two processed TeamTrack v6 excerpts. The publication excludes weights, raw TeamTrack downloads, Metrica position files and restricted research footage. SoccerTrack v2 was investigated. The measured university results use **TeamTrack**.

Medhansh Verma specified this December 2026 reconstruction of his earlier OpenCV and YOLOv8 soccer project. Codex wrote and ran the reconstruction, acquired the footage, produced the measurements and drafted the documentation. The earlier student source was unavailable. The portfolio release tag is **v2.0.0**. The preserved Field Edition engine reports **3.0.0**.

[Software license](LICENSE) · [Third-party credits](THIRD_PARTY_NOTICES.md) · [Footage and dataset register](docs/field/sources.md) · [Dependency inventory](docs/publication/DEPENDENCIES.md) · [Reconstruction record](docs/reconstruction_history.md) · [Publication audit](docs/publication/AUDIT.md) · [Maintainer publishing guide](docs/publication/PUBLISH.md) · [Portfolio wording](docs/publication/PORTFOLIO.md)

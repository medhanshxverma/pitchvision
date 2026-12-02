# Architecture

```mermaid
flowchart TD
  A["Upload or source file"] --> B["FFmpeg excerpt and CFR normalization"]
  B --> C["OpenCV frame stream"]
  C --> D["YOLOv8 full frame or overlapping tiles"]
  D --> E["ByteTrack or BoT-SORT"]
  E --> F["Footpoint, jersey estimate and track CSV"]
  F --> G["Image coordinates"]
  F --> H{"Landmarks and stable view?"}
  H -->|yes| I["Bounded pitch coordinates"]
  H -->|no| G
  G --> J["Movement, spacing and coverage"]
  I --> J
  E --> K["H.264 overlay"]
  J --> L["Plots, CSV and HTML report"]
  K --> M["Streamlit and offline viewer"]
  L --> M
```

The CLI and upload form call the same pipeline. The detector lives for one analysis, and each frame updates its persistent tracker. Crop inference merges detections before association. A cut resets association and starts a segment namespace. The observation key is (segment_id, track_id, frame_id).

A staging directory holds the prepared clip, decoded frame observations and encoded output. PitchVision publishes the directory after verification. It refuses an existing destination. The dashboard discovers completed runs by metadata.json and caches table reads by file modification time. Job directories for uploads use random identifiers. The interactive application expects one trusted local user. No account, cloud service or API key is needed.

Frames stream through the detector. Postprocessing loads the observation table into pandas. Split long recordings into excerpts to bound memory and limit the time that a fixed homography would need to remain valid.

| Module | Responsibility |
| --- | --- |
| media.py | Decode checks, checksums, CFR normalization |
| pipeline.py | Lifecycle, cuts, timestamps, video export |
| tiled.py, tracking.py | Crop reconciliation, association, kit color, overlays |
| calibration.py | Landmark geometry and view validity |
| metrics.py | Unit-aware movement, coverage and tactics |
| report.py, charts.py | Tables, static report and interactive plots |
| app.py, dashboard.py | Local analysis UI and run discovery |
| scripts/build_offline.py | Package existing runs for immediate viewing |

## V2 runtime

The primary viewer starts in PitchVision.html. The V2 compiler in pitchvision/workspace.py writes the catalog, per-clip data and compressed export payloads. The DOM and Canvas code in web/workspace.js shares timing and coordinate functions with web/geometry.js. The legacy Streamlit viewer is available for its landmark and advanced analysis tools. Its random upload directories are separate from V2's reusable results.

The V2 server binds to loopback and accepts one processing job at a time. Upload bytes stream to a temporary file. A digest of the source, model weights, settings and implementation version identifies the completed result. One worker processes the prepared frames and returns progress. The final workspace receipt is written only after the analysis and browser assets are ready. The browser clock then looks up observations by clip, frame, segment and ID. Downloaded files and clip metadata remain inspectable outside the UI. No inference runs when a user changes a display layer.

## Field edition

web/edition.js owns the editorial pages, replay comparator and hit testing. web/notebook.js stores selected moments, coordinate labels, tracks, groups and snapshots. web/providers.js draws external series against their own timestamps. pitchvision/providers.py reads the two published schemas. The provider renderer has no dependency on a video ID.

scripts/teamtrack_benchmark.py joins predictions to publisher reference frames after inference. scripts/field_timing.py times a separate paired subset with the same CPU budget. scripts/grass_audit.py replays the professional clips and retains every pre-filter box with its inclusion decision. Research Lab reads those receipts and figures directly.

# Reading a run

| File | Meaning |
| --- | --- |
| original.mp4 | Prepared silent segment, CFR timestamps; source offset in metadata |
| annotated.mp4 | Same sampled timeline with selected overlays; final displayed frame may extend by up to one stride |
| tracks.csv | One observed tracked person per segment, ID and analyzed frame |
| observations.csv | One row per observation and usable coordinate system, plus edge, spacing and zone fields |
| player_metrics.csv | One row per segment, ID and unit |
| team_metrics.csv | Per-frame group statistics; Unknown excluded |
| metadata.json | Source hash, detector settings, landmark configuration, frame counts and machine timing |
| processing.log | One tab-separated pair per analyzed frame: prepared frame index, confirmed observations |
| preview.jpg | Frame from the run with the highest confirmed track count |
| trajectories_UNIT.png, heatmap_UNIT.png | Static paths and occupancy for that unit; the UI supports filtering |
| report.html | Portable report with embedded chart images and a summary table |

The raw frame and segment IDs start at zero. Track IDs are tracker-generated integers. The footpoint is recorded in image_x and image_y. pitch_x and pitch_y are populated only for a valid, in-bounds projection. coordinate_system is px, normalized or m. observed is true for all exported records. No gap rows are fabricated. Source timestamps are relative to the selected excerpt, with an explicit absolute source offset in metadata. A segmentation key is required to interpret any ID that reappears after a cut.

The observations export repeats each calibrated observation in both coordinate systems. Count observations in tracks.csv or filter observations.csv to exactly one unit. Empty CSV cells mean unavailable. Speeds are in units per second, distances in the corresponding unit, and hull areas in squared units. kmh_peak exists only for meter data. The run column in observations identifies contiguous movement runs within a track. A skipped time interval or rejected jump starts another run.

V2 adds tracking.json (the raw observed rows), configuration.json (source and model settings), quality.json (aggregate run counts and throughput), plus a self-contained HTML report with embedded images. The full metadata JSON records calibration and tracker choices. web/data is a generated browser representation; outputs is the source of record. In Reports & Exports, image exports and tabular downloads reproduce the files on disk byte for byte.

# Third-party notices

PitchVision source is licensed under GNU AGPL version 3. The full text is in LICENSE. Ultralytics distributes its open-source software and YOLOv8 pretrained weights under AGPL-3.0. Keep source and notices available under the applicable terms when distributing the application or serving a modified version over a network. Fetch weights separately from the official Ultralytics v8.3.0 assets release. Their exact hashes and upstream locations are in configs/models.json. Ultralytics is not a sponsor of this project.

* [Ultralytics licensing](https://www.ultralytics.com/license)
* [Ultralytics source and license](https://github.com/ultralytics/ultralytics)
* [Upstream release assets](https://github.com/ultralytics/assets/releases/tag/v8.3.0)

## Media

| Source / creator | License | Use |
| --- | --- | --- |
| [Footballers](https://commons.wikimedia.org/wiki/File:Footballers.webm) · Evworo | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | Moving ground-level training view with large changes in image position. |
| [Amateurfußball Torschuss von oben.webm](https://commons.wikimedia.org/wiki/File:Amateurfu%C3%9Fball_Torschuss_von_oben.webm) · Maximilian Schönherr | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | Stable overhead small-sided game with two portable goals. |
| [Football training.webm](https://commons.wikimedia.org/wiki/File:Football_training.webm) · Anasskoko | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | Ground-level beach training; sand, contact and occlusion. |
| [Match de football France-Allemagne - 16 octobre 2018 - Entraînement français aux tirs (1).ogv](https://commons.wikimedia.org/wiki/File:Match_de_football_France-Allemagne_-_16_octobre_2018_-_Entra%C3%AEnement_fran%C3%A7ais_aux_tirs_(1).ogv) · Like tears in rain | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | View from behind a goal during shooting practice; includes sideline staff and spectators. |
| [Barcelona goal.ogv](https://commons.wikimedia.org/wiki/File:Barcelona_goal.ogv) · Niels Elgaard Larsen | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | Elevated oblique view from the stands, including a late camera pan. |
| [Football injuries during a match.webm](https://commons.wikimedia.org/wiki/File:Football_injuries_during_a_match.webm) · Samson Ssemakadde | [CC0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | Short stoppage with medical personnel; excluded from match demos. |
| [This is soccer.webm](https://commons.wikimedia.org/wiki/File:This_is_soccer.webm) · Evworo | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | Moving courtyard camera and a few visible people. |

PitchVision's six V2 demo excerpts, annotated replays and individual derived stills retain their source media licenses. The V2 showcase and composite screenshots are licensed CC BY-SA 4.0. Changes include excerpts, silent CFR encoding, resizing, bounding boxes, ID labels, charts and UI composition. Attribution is included here, in the run metadata, and in video metadata. Keep these credits with redistributed media. Raw stock videos and stock excerpts are excluded. Historical V1 documentation describes that release only. [Media terms and source inventory](docs/data_sources.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)

Runtime dependencies are installed separately and keep their upstream notices. PyTorch and torchvision use BSD-style licenses. OpenCV uses Apache-2.0 for library source; wheel notices cover its bundled codecs. NumPy, pandas and SciPy use BSD licenses. Matplotlib uses its PSF-based license. Plotly.py uses MIT and Streamlit uses Apache-2.0. The lap package implements assignment under a BSD license. FFmpeg is an external program and its build options determine the relevant LGPL/GPL terms. This archive contains no FFmpeg executable. Read the LICENSE files distributed with each exact dependency for its complete terms.

## Field edition

Real Madrid and FCUFAN provided the professional recordings under CC BY 3.0. The two processed TeamTrack excerpts are derived from Atom Scott and colleagues' version 6 Kaggle release under MIT. Changes and individual source links appear in [the field source register](docs/field/sources.md) and [the recipe manifest](data/field_manifest.json). The playback and inference copies are resized, muted and sampled. The annotated copies add boxes, IDs and an analysis clock.

Metrica Sports supplied the Sample Game 1 positions and events. SkillCorner supplied match 1874553 positions. The publication bundles SkillCorner. Metrica’s position files are an optional local import. Both use their provider clocks. SkillCorner's MIT notice travels with the samples. The Field Edition demo video and composite screenshots incorporate attributed excerpts and are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The underlying recordings retain their individual terms.

Navigation symbols are a small subset of DejaVu Sans. The license and upstream attribution are in web/fonts/LICENSE-DejaVu.txt. Text uses system font fallbacks.

## Portfolio preview and release archives

The 14-second preview uses Maximilian Schönherr’s overhead recording (linked above). The resized silent MP4, poster, goal-window view and player overlay retain CC BY-SA 4.0. The field screenshots and screen recording carry the composite credits above. MIT notices for TeamTrack and SkillCorner are included with each release pack. Neither the source nor the release packs contain model weights, Metrica position files or unedited TeamTrack reference material. Numeric predictions, configurations, charts and annotated replays travel with the source-specific credits. No team or provider endorses PitchVision.

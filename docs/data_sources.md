# Footage and attribution

Across V1 and V2, fourteen distinct source files were acquired and identified by SHA-256. Seven are Commons sources; seven came from the historical stock-footage screening. Six Commons sources became the V2 demonstrations. The remaining Commons clip shows a stoppage and medical personnel. Its high person count made it a poor choice for measuring play. The 48-second elevated demo retains a late camera pan, which exposes the distinction between frame coverage and coverage of the field.

| Source / creator | License | Use |
| --- | --- | --- |
| [Footballers](https://commons.wikimedia.org/wiki/File:Footballers.webm) · Evworo | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | Moving ground-level training view with large changes in image position. |
| [Amateurfußball Torschuss von oben.webm](https://commons.wikimedia.org/wiki/File:Amateurfu%C3%9Fball_Torschuss_von_oben.webm) · Maximilian Schönherr | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | Stable overhead small-sided game with two portable goals. |
| [Football training.webm](https://commons.wikimedia.org/wiki/File:Football_training.webm) · Anasskoko | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | Ground-level beach training; sand, contact and occlusion. |
| [Match de football France-Allemagne - 16 octobre 2018 - Entraînement français aux tirs (1).ogv](https://commons.wikimedia.org/wiki/File:Match_de_football_France-Allemagne_-_16_octobre_2018_-_Entra%C3%AEnement_fran%C3%A7ais_aux_tirs_(1).ogv) · Like tears in rain | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | View from behind a goal during shooting practice; includes sideline staff and spectators. |
| [Barcelona goal.ogv](https://commons.wikimedia.org/wiki/File:Barcelona_goal.ogv) · Niels Elgaard Larsen | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | Elevated oblique view from the stands, including a late camera pan. |
| [Football injuries during a match.webm](https://commons.wikimedia.org/wiki/File:Football_injuries_during_a_match.webm) · Samson Ssemakadde | [CC0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | Short stoppage with medical personnel; excluded from match demos. |
| [This is soccer.webm](https://commons.wikimedia.org/wiki/File:This_is_soccer.webm) · Evworo | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | Moving courtyard camera and a few visible people. |

## Rights and modifications

The six prepared excerpts, replays, previews and individual screenshot derivatives use the matching source license above. Changes include trimming in time, resizing, frame-rate normalization, muting, bounding boxes, track IDs and analytical overlays. The combined V2 showcase and composite UI screenshots with multiple ShareAlike versions are distributed under CC BY-SA 4.0. The CC BY-SA 3.0 license permits adaptations under a later version with the same license elements. Code and model licensing are documented separately. No creator or depicted organization has endorsed this application. [CC BY-SA 3.0 §4(b)](https://creativecommons.org/licenses/by-sa/3.0/legalcode) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The full inventory includes source pages, licensed original URLs, technical metadata, download dates, palette-independent file hashes and distribution scope. Each real run also records the exact source hash and model weight hash. Downloading seven pinned Commons files requires about 146 MiB. The ZIP includes the prepared excerpts and all observations so the demo can run without downloads. [Full manifest](../data/source_manifest.json) · [Commons download set](../data/commons_manifest.json)

The suggested Pexels pages were considered during screening, including the stadium view (29564707), goalkeeper (2932306), additional aerial views (4729194 and 31184781) and green-turf view (41047793). V2 uses the Commons route for automated acquisition and distribution. Pexels restricts automated extraction and standalone content distribution, and a trimmed or resized source can still be standalone. Its prior source references and computed historical tables remain in the manifest and outputs. The two stock demo media pairs are omitted from the V2 distribution. [Pexels terms](https://www.pexels.com/terms-of-service/) · [Pexels license](https://www.pexels.com/license/)

Protected SoccerNet match recordings may require an agreement or approval. No agreement was accepted. No challenge labels, specialized soccer weights or broadcast rips were used. This build evaluates general COCO person detections and includes a small independent-in-procedure visual point check. [SoccerNet data access](https://www.soccer-net.org/data) · [Ultralytics weights](https://github.com/ultralytics/assets/releases/tag/v8.3.0)

Per-source, three-timestamp detector screenings are saved in `data/frames/samples`. Use the JSON rows to inspect time, detector, image size, count, median box height and a blur proxy. The 4K source resolution alone says little about how many usable observations survive resizing.

## Field edition

The new professional and university recordings, independent provider series, data licenses, rejected sources and access outcomes are in [the Field Edition register](field/sources.md). Use [the pinned recipes](../data/field_manifest.json) to identify each source interval. The root asset inventory records one entry per unique content hash.

# Publication verification · 2 December 2026

## Public launch

A signed-out clone of [the public repository](https://github.com/medhanshxverma/pitchvision) contained 181 tracked files. Git verified the original annotated tag `d811b5ab` and its commit `9ec8c085` as an ancestor of the published main branch. The profile shows PitchVision as a pinned project.

- [GitHub Pages](https://medhanshxverma.github.io/pitchvision/) serves two precomputed sequences. Both videos played from the public URL. Track selection, occupancy and the research table worked. All 12 public site payloads matched the deployment files by SHA-256.
- The [v2.0.0 release](https://github.com/medhanshxverma/pitchvision/releases/tag/v2.0.0) has 16 uploaded assets plus the two source archives GitHub generates. All 16 uploaded files were downloaded anonymously and matched the staged release by SHA-256. The nine packs restore the 432 assets used by the full viewer.
- The public README rendered with five images, three tables and a working live-demo link. The signed-out GitHub profile displayed the pin.
- [GitHub Actions](https://github.com/medhanshxverma/pitchvision/actions/runs/46960391867) installed the CPU dependencies and a separately acquired YOLOv8n weight file. The source checkout passed 29 Python tests and three Node geometry tests. Seventeen Python cases skipped without the optional full-edition inputs. The fully installed results are below.

## Archived distribution checks

The original Field Edition and the GitHub distribution are separate builds. Tests below ran in a Linux environment against the publication copy. The full suite ran with optional weights acquired separately. No Mac, public GitHub repository, GitHub Release or live Pages deployment was used for these tests.

| Check | Observed outcome |
|---|---|
| Source checkout without weights or release assets | 28 Python tests passed, 18 asset-dependent cases skipped. |
| Hydrated edition with weights and the bundled SkillCorner provider | 43 Python tests passed, 3 skipped. Two skip historical stock runs intentionally omitted. One skips the optional Metrica sample. |
| Same install with both provider samples | 44 Python tests passed, 2 historical-stock cases skipped. |
| Browser-native geometry tests | All 3 passed under Node. |
| Full Film Room, notebook, providers, exports and responsive layout | 139 Chromium checks passed in the bundled configuration. After fetching Metrica, 140 passed. Browser tests covered 390, 768, 1280 and 1440 px widths. |
| Earlier workspace navigation and compatibility | 56 checks passed, zero recorded browser exceptions. |
| Portfolio preview | Real H.264 playback, seek to frame 16, box hit testing, selected-track coverage, clearing selection and a 390-pixel layout passed in offline file mode and over local HTTP. The source-only root launcher opened the preview. |
| Fresh CLI inference on the distributed preview | YOLOv8n, 640-pixel inference, CPU, 2 seconds at 8 fps. Produced 16 sampled frames, 16 observations and one track segment. Wrote an H.264 annotated video, report and CSVs. |
| New analysis through the loopback website | HTTP 202 for a new job. Six frames produced 48 observations. Repeat upload hit cache, invalid options returned 400, an undecodable clip failed, and the annotated download succeeded. |
| Publisher-label evaluation | The reference fetcher recovered six SHA-256-verified TeamTrack v6 inputs. Recomputing all four evaluation rows reproduced the archived benchmark JSON byte for byte. |
| Release reconstruction | Rebuilt nine deterministic packs from only the nine original split ZIPs. All nine digests matched the publication manifest. A second install over the first verified the same 432 assets. |
| Source and release scan | Each archive member was classified. Known weight and withheld raw-data digests were compared against all published payloads. Pattern scanning covered source text, release metadata and decompressed browser exports. No credential, private key or signed download URL was identified. |
| Packaging and local Git | The largest tracked asset is the 1,691,677-byte walkthrough video. The static site is about 0.72 MB. The source bundle includes main and the annotated v2.0.0 tag. A clean clone built an installable Python wheel, rebuilt and installed all nine packs, and passed the preview tests. The locally rendered README had four verified images and three tables. A local Git remote accepted the Pages commit containing only the static site. |

The three Python totals represent different installations of the same suite. The 139 and 140 browser checks overlap. The fresh inference clip was re-encoded for the web demo and processed with the smoke-test settings; its count is separate from the published 686-box overhead run. Evaluation for both university windows uses recorded predictions from the Field Edition. The source archive retains its earlier logs under docs/field.

The published tag retains the original distribution. The public main branch adds the second portfolio clip, case study, gallery and launch documentation. [Maintainer publishing guide](PUBLISH.md)

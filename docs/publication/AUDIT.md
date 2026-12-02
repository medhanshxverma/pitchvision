# Publication inventory and rights decisions

The preserved Field Edition archive contains 715 files (429,085,666 bytes). SHA-256: `c9020dffbd9fbcc1d88c36cc0a6e64c1b7546c9144b87f42d51556ba55974d03`. Its full directory and the user's nine original ZIPs were read as inputs. The publication was assembled in a separate directory. The archive’s historical manifests, reports and source register describe that full edition; the table below describes the smaller GitHub distribution.

| Original disposition | Files | Publication treatment |
|---|---:|---|
| Source candidates | 140 | Pipeline, UI, scripts, tests, configs, attribution, selected current screenshots, measured results and the Field Edition video. README, packaging, optional provider handling and CI were adapted for the publication. |
| Release payload | 432 | Whitelisted frozen assets for all 15 current sequences, baseline, fixture, compressed browser exports and research. Each byte digest is checked against the preserved archive. |
| Upstream only | 8 | Two raw TeamTrack MP4s, two reference tables, two sequence INIs and both forms of the Metrica position sample. The fetcher verifies the six TeamTrack inputs against their original hashes. |
| Original archive only | 135 | Weights, historic deliverables and redundant UI captures, screening thumbnails, earlier stock experiments and redundant timing replays. |

[Archive file inventory and duplicate hashes](archive-audit.csv) · [Exact release allowlist](../../configs/field-assets.json) · [Pack checksums](release-SHA256SUMS.txt)

The 715 entries have 690 distinct SHA-256 hashes. The inventory identifies identical bytes and their first occurrence. Some identical files have distinct playback or evidence paths expected by the original viewer. The installer preserves those paths. In the expanded working tree, the additional pending job directories, caches, local upload, build metadata and compiled Python files were excluded before staging. The separate build environment, dependency downloads, acquisition workspace and the user's project attachments are outside the source checkout.

## What can travel with the project

| Material | Grant and handling |
|---|---|
| PitchVision Python, browser and tooling | The preserved project carries GNU AGPL-3.0, consistent with the open-source Ultralytics dependency. Source and full license included. The static demo includes its source and a local license copy. |
| Ultralytics weights | Pin both official download URLs and SHA-256 hashes. No weight or exported model file in Git or the nine packs. |
| Professional Wikimedia clips | The file-specific author and reviewer receipts identify Real Madrid or FCUFAN and CC BY 3.0. The nine field recipes identify individual source passages and editing steps. Each excerpt, replay and still keeps its attribution. |
| Six earlier Wikimedia demos | File-by-file grants in THIRD_PARTY_NOTICES.md. CC BY-SA 3.0 or 4.0 as indicated for each recording. Silent re-encoding, boxes, IDs, previews and screenshots are adaptations. Keep the applicable attribution and share-alike terms. The seventh candidate was screened only. |
| TeamTrack university windows | The archived version-6 **dataset** record lists MIT. Two dataset excerpts are resized, sampled and annotated. The two raw videos, reference files and sequence metadata are acquired upstream. The release packs include MIT text. |
| SkillCorner | MIT. The downsampled positions and observed/extrapolated flags may be shared with the included upstream license. Match 1874553 uses a separate clock. |
| Metrica Sports | The provider requests acknowledgment for public use. Credited visual examples are retained. Machine-readable position files are excluded. Local users may fetch the optional sample from the provider. |
| SoccerTrack v2, original SoccerTrack and other candidates | SoccerTrack v2 lists CC BY 4.0 for data and has its own access process. The original SoccerTrack dataset has a separate LGPL 3.0 listing. Neither supplies the scored windows. No SoccerTrack, SoccerNet, SportsMOT or Alfheim footage in this publication. Earlier stock assets and derived pictures are excluded. |
| Composite Field Edition screenshots and screen recording | Selected real application captures and a four-second resized GIF excerpt from the credited Field Edition walkthrough. The original notices state CC BY-SA 4.0 for the composites. Underlying media retain their terms. The independent preview uses only Maximilian Schönherr’s CC BY-SA 4.0 recording. |
| Metrics, track tables and plots | Original computed predictions and aggregate measurements. Tables containing image content, linked reports and overlays retain the source-specific notices. A numeric result supplies no permission to redistribute a source recording. |
| Fonts and software dependencies | DejaVu subset and notice travel together. Other Python packages, FFmpeg and browser executables install separately. See the dependency inventory. |

Publisher notices and receipts record the stated grants. They do not establish personal endorsements or independent clearance for other uses. No private model service, API keys, environment, personal documents, arbitrary user uploads or raw research corpus are included.

## GitHub size and hosting

GitHub warns about files larger than 50 MiB and blocks ordinary Git files larger than 100 MiB. Each prepared release asset is below 50 MiB, well below the 2 GiB per-release-asset limit. The source tree and the Pages site are smaller still. The publisher creates a private repository. The optional Pages instructions publish only the contents of `site/` after the owner elects to make the repository public. Private-repository CI is skipped. Actual publication size and test outcomes are in [verification](VERIFICATION.md).

[GitHub large-file rules](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) · [Release asset rules](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) · [Ultralytics licensing](https://www.ultralytics.com/license) · [Field source register](../field/sources.md) · [Third-party notices](../../THIRD_PARTY_NOTICES.md)

# PitchVision Field Edition — v2.0.0

The portfolio release separates the inference source and 14-second offline preview from nine media and analysis packs. The complete viewer uses the same 15 published runs as the preserved Field Edition. The Git tag identifies this distribution. The reconstructed Python engine retains its existing package version, 3.0.0.

- Open `PitchVision.html` in an extracted source checkout for Player Spotlight and a goal-aligned Tactical Lens. A browser with H.264 support is sufficient.
- Download all nine `pitchvision-v2.0.0-assets-NN.zip` files and `SHA256SUMS.txt` from this release into one folder. Run `python3 scripts/field_assets.py install /path/to/that-folder` from the source checkout. Reopen `PitchVision.html` for the full collection. The installer checks every asset against the source-controlled SHA-256 manifest.
- Read `THIRD_PARTY_NOTICES.md` and `docs/field/sources.md` before using clips outside the project. Each pack includes the credits and dataset notices. Obtain the weights and optional raw reference data from the original providers with the commands in the README.
- The two TeamTrack windows come from one game. Tiled YOLOv8s achieved IDF1 of 35.9% and 17.5% on them. Frequent identity switches remain visible in the evaluation.

The original student project informed the specification. Codex implemented and tested the Field Edition reconstruction under Medhansh Verma’s direction. The original project history is in the repository.

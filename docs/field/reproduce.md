# Reproducing one measured result

From the extracted repository, install the Python dependencies and FFmpeg as described in the main README. Install the release packs and the research extra, then run `python -m scripts.reference_inputs` and `python scripts/download_model.py yolov8s`. The verified file in data/teamtrack/teamside.mp4 is the original author-released input. Its digest is recorded in data/field_manifest.json.

1. Run `python -m scripts.process_field --only teamside --destination local_runs/reproduction`. This processes the first university sequence from its original frames and writes into a separate directory. Existing demo outputs remain available.
2. Compare the new tracks.csv with outputs/field_teamside/tracks.csv. Floating-point kernels, thread counts and library versions can affect borderline matches. The saved metadata records source and weight digests, model, dimensions, tracker and device.
3. Run `python -m scripts.teamtrack_benchmark` to score the shipped run tables. To score a fresh run, use the same metrics function from that module, passing the fresh directory and metadata, the source MP4, the associated .gt.txt file and .ini file.
4. For the paired timing test on Linux, allocate the same three cores to all four cases and set OMP_WAIT_POLICY=PASSIVE and OPENBLAS_NUM_THREADS=1. Run `python -m scripts.field_timing` in a clean checkout without the prior evidence/timing run folders. The two configurations run in reversed order on the second window.
5. Run `python -m scripts.grass_audit` to produce per-box keep decisions on the professional clips. Keep/reject receipts live in evidence/grass. Each summary reports whether the retained sequence agrees with the originally stored boxes within 0.02 image pixels.
6. Use `python -m scripts.import_samples` to rebuild the external open-data samples. Metrica’s source is its public Game 1 CSV release. The SkillCorner download pins the Git tree revision. No provider positions enter the vision tracker.

Both labeled windows have a matching dimensions file. There are 750 source frames at 25 fps in each. Frame zero is reference frame one. The benchmark covers every fifth source frame, including frame zero. After loading all 22 player labels in each sampled frame, the evaluator excludes the separate ball label. Ground truth enters only at the comparison step. The original and prepared video dimensions scale the reference boxes before the evaluator tests image-space overlap.

For the actual runs and receipts, see docs/field/release-checks.json, evidence/field_benchmark.json, evidence/timing.json and evidence/upload_check.json. Browser screenshots and tests come from headless Chrome on Linux. Native Apple silicon, CUDA and Safari were outside the tested matrix.

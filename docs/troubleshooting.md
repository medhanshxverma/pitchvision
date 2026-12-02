# Installation notes

Use CPython 3.12 (3.11 is accepted by the project metadata). Installation and tests ran on Linux x86-64. macOS and GPU execution were not available in this run. Use a native arm64 Python on Apple Silicon and create a fresh virtual environment rather than mixing Intel and arm64 packages. macOS needs no CUDA package. A Linux CPU environment can install the pinned CPU PyTorch wheels before installing the project. See README.

Both ffmpeg and ffprobe must be on PATH. The H.264 exporter requires an FFmpeg build with libx264. If OpenCV cannot read a MOV or WebM directly, the normal CLI still preprocesses it with FFmpeg. Unsupported or truncated inputs surface as decoder errors. Very short excerpts and start offsets beyond the source duration can yield no frames.

CPU is the default. A requested MPS or CUDA device falls back to CPU when PyTorch reports it unavailable. If an installed backend cannot run a particular operator, select cpu and start a new run. BoT-SORT uses full-frame inference; six-tile mode uses ByteTrack. Start with a short segment at 640 pixels on a modest laptop. Larger resolutions, tiled inference and video encoding can take longer than playback.

If player metrics are blank, check interval continuity, the requested unit and the current time filter. If a calibrated view expires, inspect calibration_invalid_from, verify source_sha256 and mark a new stable segment. Preserve local_runs or move its results elsewhere before clearing a working directory. The packaged outputs are reusable and require no model download for browsing.

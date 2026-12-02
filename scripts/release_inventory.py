"""Decode each packaged viewer clip, check timestamps and association counts, and hash media."""

import json
from pathlib import Path
import cv2
import pandas as pd
from pitchvision.media import sha256


def main():
    runs = json.loads(
        Path("web/data/index.js").read_text().split("window.PV_INDEX=", 1)[1][:-1]
    )["runs"]
    evidence = []
    for r in runs:
        folder = Path(r["path"])
        meta = json.loads((folder / "metadata.json").read_text())
        tracks = pd.read_csv(folder / "tracks.csv")
        assert (
            len(tracks) == r["observations"]
            and not tracks.duplicated(["frame_id", "segment_id", "track_id"]).any()
        )
        assert tracks.frame_id.max() < meta["frames_analyzed"] * meta["stride"]
        assert abs(tracks.timestamp_seconds - tracks.frame_id / r["fps"]).max() < 1e-5
        media = {}
        for name in ["annotated", "original"]:
            path = folder / (name + ".mp4")
            cap = cv2.VideoCapture(str(path))
            assert cap.isOpened()
            count = 0
            while cap.grab():
                count += 1
            fps = cap.get(cv2.CAP_PROP_FPS)
            cap.release()
            assert abs(count / fps - r["duration"]) < 0.12
            if name == "annotated":
                assert count == r["frames"]
            media[name] = {"frames_decoded": count, "fps": fps, "sha256": sha256(path)}
        evidence.append(
            dict(
                key=r["key"],
                title=r["title"],
                frames=r["frames"],
                duration=r["duration"],
                observations=r["observations"],
                segments=r["segments"],
                media=media,
            )
        )
    Path("docs/field/release-checks.json").write_text(
        json.dumps(evidence, indent=2) + "\n"
    )
    print(
        len(runs),
        "complete clip pairs; all media decode and timestamp/track invariants pass",
    )


if __name__ == "__main__":
    main()

"""Regenerate the recruiter preview from the measured overhead run. Requires FFmpeg."""
import json
import subprocess
from pathlib import Path

def main():
    src = Path("outputs/v2_overhead")
    target = Path("site")
    metadata = json.loads((src / "metadata.json").read_text())
    original = Path("web/data/overhead.js").read_text()
    rows = json.loads(original.split("=", 1)[1].rstrip(";\n"))
    data = dict(fps=metadata["prepared"]["fps"], width=metadata["prepared"]["width"],
                height=metadata["prepared"]["height"], frames=metadata["frames_analyzed"],
                rows=[r[:10] for r in rows])
    (target / "observations.js").write_text("window.PREVIEW=" + json.dumps(data, separators=(",", ":")) + ";\n")
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(src/"original.mp4"),"-an",
                    "-vf","scale=960:-2","-c:v","libx264","-threads","2","-crf","26",
                    "-pix_fmt","yuv420p","-movflags","+faststart",str(target/"overhead.mp4")],check=True)
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(target/"overhead.mp4"),
                    "-frames:v","1",str(target/"poster.jpg")],check=True)

if __name__ == "__main__":
    main()

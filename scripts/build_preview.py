"""Export the lightweight portfolio clips from the installed, measured runs."""
import json
import subprocess
from pathlib import Path

def export(key, name, variable, quality):
    root = Path("outputs") / ("v2_" + key)
    target = Path("site")
    metadata = json.loads((root / "metadata.json").read_text())
    original = Path("web/data", key + ".js").read_text()
    rows = json.loads(original.split("=", 1)[1].rstrip(";\n"))
    data = {k:metadata["prepared"][k] for k in ("fps","width","height")}
    data.update(frames=metadata["frames_analyzed"], rows=[r[:10] for r in rows])
    (target/name).write_text("window."+variable+"="+json.dumps(data,separators=(",",":"))+";\n")
    videos = [("original",key)]
    if key == "ground":
        videos.append(("annotated","ground-annotated"))
    for source, dest in videos:
        subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(root/(source+".mp4")),
                        "-an","-vf","scale=960:-2","-c:v","libx264","-threads","2","-crf",str(quality),
                        "-pix_fmt","yuv420p","-movflags","+faststart",str(target/(dest+".mp4"))],check=True)
    poster = "poster" if key == "overhead" else key
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(target/(key+".mp4")),
                    "-frames:v","1",str(target/(poster+".jpg"))],check=True)

if __name__ == "__main__":
    export("overhead","observations.js","PREVIEW",26)
    export("ground","ground.js","GROUND",24)

"""Loopback-only workspace server. Runs one bounded upload job at a time."""

import argparse
import hashlib
import json
import mimetypes
import re
import tempfile
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .media import sha256
from .workspace import build_run

LOCK = threading.Lock()
JOBS = {}
ROOT = Path.cwd().resolve()


def fingerprint(digest, settings):
    return hashlib.sha256(
        json.dumps(
            ["3.0.0", digest, settings], sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def public_runs():
    return [
        json.loads(p.read_text())
        for p in sorted(
            Path("local_runs").glob("v2_*/workspace.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    ]


def options(opts):
    model = opts.get("model", "yolov8n")
    tracker = opts.get("tracker", "motion")
    if model not in ("yolov8n", "yolov8s") or tracker not in ("motion", "byte", "bot"):
        raise ValueError("Unknown model or tracker")

    def number(k, default, low, high, kind=float):
        v = kind(opts.get(k, default))
        if not low <= v <= high:
            raise ValueError(f"{k} must be between {low} and {high}")
        return v

    device = opts.get("device", "cpu")
    if device not in ("cpu", "auto", "mps", "cuda"):
        raise ValueError("Unknown device")
    colors = opts.get("jerseys")
    if colors and (
        len(colors) != 2 or not all(re.fullmatch(r"#[a-fA-F0-9]{6}", v) for v in colors)
    ):
        raise ValueError("Invalid jersey colors")
    if not isinstance(opts.get("grass_filter", False), bool):
        raise ValueError("Grass filter requires a boolean")
    return dict(
        grass_filter=opts.get("grass_filter", False),
        model=f"models/{model}.pt",
        tracker={
            "motion": "configs/botsort_motion.yaml",
            "byte": "bytetrack.yaml",
            "bot": "botsort.yaml",
        }[tracker],
        device=device,
        start=number("start", 0, 0, 86400),
        duration=number("duration", 12, 0.5, 180),
        imgsz=number("imgsz", 960, 320, 1536, int),
        fps=number("fps", 12, 2, 30, int),
        stride=number("stride", 1, 1, 8, int),
        width=number("width", 1280, 320, 1920, int),
        conf=number("conf", 0.12, 0.01, 0.95),
        smooth_window=number("smooth_window", 5, 1, 21, int),
        jerseys=colors,
        calibration=opts.get("calibration"),
    )


def execute(job, src, settings, name, key):
    from .pipeline import analyze

    dest = Path("local_runs") / key
    try:
        if not (dest / "metadata.json").exists():
            analyze(
                src,
                dest,
                title=name,
                progress=lambda v: JOBS[job].update(progress=v * 0.94),
                **settings,
            )
        item = build_run(
            dest,
            "Local upload",
            dict(
                creator="Local upload",
                title=name,
                license="User-supplied",
                source_url="",
                license_url="",
            ),
            Path("web/data"),
            key,
        )
        tmp = dest / "workspace.tmp"
        tmp.write_text(json.dumps(item))
        tmp.replace(dest / "workspace.json")
        JOBS[job].update(status="complete", progress=1, item=item)
    except Exception as e:
        JOBS[job].update(status="failed", error=str(e)[:800])
    finally:
        src.unlink(missing_ok=True)
        LOCK.release()


class Handler(BaseHTTPRequestHandler):
    def response(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed_host(self):
        return self.headers.get("Host", "") in (
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        )

    def do_GET(self):
        if not self.allowed_host():
            return self.send_error(403)
        path = unquote(urlsplit(self.path).path)
        if path == "/api/runs":
            return self.response(public_runs())
        if path.startswith("/api/jobs/"):
            return self.response(JOBS.get(path.split("/")[-1], dict(status="missing")))
        p = (ROOT / (path.lstrip("/") or "PitchVision.html")).resolve()
        if not p.is_relative_to(ROOT) or not p.is_file():
            return self.send_error(404)
        rel = p.relative_to(ROOT)
        if not (
            str(rel) in ("PitchVision.html", "FieldEdition.html")
            or rel.parts[0] in ("web", "evidence", "site")
            or rel.parts[0] in ("outputs", "local_runs")
            and len(rel.parts) == 3
            and not rel.parts[1].startswith(".")
        ):
            return self.send_error(404)
        size = p.stat().st_size
        start = 0
        end = size - 1
        range_ = self.headers.get("Range")
        if range_:
            match = re.fullmatch(r"bytes=(\d+)-(\d*)", range_)
            if not match:
                return self.send_error(416)
            start = int(match[1])
            end = min(int(match[2]), end) if match[2] else end
            if start > end:
                return self.send_error(416)
        self.send_response(206 if range_ else 200)
        self.send_header(
            "Content-Type",
            mimetypes.guess_type(str(p))[0] or "application/octet-stream",
        )
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if range_:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with p.open("rb") as f:
                f.seek(start)
                left = end - start + 1
                while left:
                    chunk = f.read(min(left, 65536))
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        if (
            not self.allowed_host()
            or self.headers.get("Origin") != "http://" + self.headers.get("Host", "")
            or self.path != "/api/analyze"
        ):
            return self.send_error(403)
        if not LOCK.acquire(blocking=False):
            return self.response({"error": "An analysis is already running"}, 409)
        src = None
        handed = False
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 200 * 1024**2:
                raise ValueError("Select a video up to 200 MiB")
            settings = options(
                json.loads(self.headers.get("X-PitchVision-Options", "{}"))
            )
            with tempfile.NamedTemporaryFile(suffix=".video", delete=False) as f:
                src = Path(f.name)
                left = length
                while left:
                    part = self.rfile.read(min(65536, left))
                    if not part:
                        raise ValueError("Incomplete upload")
                    f.write(part)
                    left -= len(part)
            preset = Path(settings["tracker"])
            key = (
                "v2_"
                + fingerprint(
                    sha256(src),
                    dict(
                        settings,
                        weight_hash=sha256(settings["model"]),
                        preset_hash=sha256(preset) if preset.is_file() else None,
                    ),
                )[:24]
            )
            receipt = Path("local_runs") / key / "workspace.json"
            if receipt.exists():
                return self.response(
                    dict(
                        status="complete",
                        cached=True,
                        item=json.loads(receipt.read_text()),
                    )
                )
            job = uuid.uuid4().hex
            JOBS[job] = dict(status="processing", progress=0)
            name = unquote(self.headers.get("X-PitchVision-Name", "Uploaded clip"))[:90]
            threading.Thread(
                target=execute, args=(job, src, settings, name, key), daemon=True
            ).start()
            handed = True
            self.response(dict(status="processing", job=job), 202)
        except Exception as exc:
            self.response(dict(error=str(exc)[:800]), 400)
        finally:
            if not handed:
                if src:
                    src.unlink(missing_ok=True)
                LOCK.release()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8765)
    a = p.parse_args()
    s = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"http://127.0.0.1:{s.server_port}", flush=True)
    s.serve_forever()


if __name__ == "__main__":
    main()

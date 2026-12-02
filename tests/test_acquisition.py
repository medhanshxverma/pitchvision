import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

import pytest

from scripts.download_footage import fetch


@pytest.mark.parametrize(
    "partial,support_range", [(False, False), (True, True), (True, False)]
)
def test_verified_download_resume_and_reuse(tmp_path, partial, support_range):
    src = Path("outputs/v2_overhead/original.mp4")
    if not src.exists():
        pytest.skip("Needs packaged sample")
    buf = src.read_bytes()
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            header = self.headers.get("Range")
            requests.append(header)
            offset = int(header[6:-1]) if header and support_range else 0
            self.send_response(206 if offset else 200)
            if offset:
                self.send_header(
                    "Content-Range", f"bytes {offset}-{len(buf) - 1}/{len(buf)}"
                )
            self.send_header("Content-Length", str(len(buf) - offset))
            self.end_headers()
            self.wfile.write(buf[offset:])

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    item = dict(
        original_filename="sample.mp4",
        bytes=len(buf),
        download_url=f"http://127.0.0.1:{server.server_port}/sample",
        sha256=hashlib.sha256(buf).hexdigest(),
    )
    try:
        if partial:
            (tmp_path / "sample.mp4.part").write_bytes(buf[:333])
        _, path = fetch(item, tmp_path)
        assert path.read_bytes() == buf
        assert fetch(item, tmp_path)[0] == "verified existing"
        assert requests == (
            ["bytes=333-", None]
            if partial and not support_range
            else ["bytes=333-" if partial else None]
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

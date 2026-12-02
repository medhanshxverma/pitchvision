"""Optional browser test. Launch a loopback service, process real video, test cache and errors."""

import argparse
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

from playwright.sync_api import sync_playwright


def run(python, browser):
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) / "upload-check.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                "outputs/v2_ground/original.mp4",
                "-t",
                "1",
                "-vf",
                "scale=640:-2",
                "-metadata",
                "comment=" + str(time.time_ns()),
                "-threads",
                "1",
                "-y",
                str(source),
            ],
            check=True,
        )
        with (Path(temp) / "server.log").open("w") as log:
            srv = subprocess.Popen(
                [python, "-m", "pitchvision.local_server", "--port", "0"],
                env={**os.environ, "PYTHONPATH": "."},
                stdout=log,
                stderr=log,
            )
            try:
                for _ in range(100):
                    line = (Path(temp) / "server.log").read_text().splitlines()
                    if line and line[0].startswith("http://"):
                        break
                    time.sleep(0.1)
                url = line[0]
                client = build_opener(ProxyHandler({}))
                assert client.open(url + "/api/runs").status == 200
                with sync_playwright() as pw:
                    b = pw.chromium.launch(
                        executable_path=browser, args=["--no-sandbox"]
                    )
                    page = b.new_page(accept_downloads=True)
                    page.goto(url)
                    page.wait_for_function(
                        "document.querySelector('#runtime').textContent==='Local analysis'"
                    )
                    page.locator("#new").click()
                    page.locator("#file").set_input_files(source)
                    page.locator("details summary").click()
                    page.locator('[data-setting="imgsz"]').select_option("640")
                    page.locator('[data-setting="fps"]').fill("6")
                    page.locator('[data-setting="duration"]').fill("1")
                    page.locator('[data-setting="width"]').select_option("640")
                    with page.expect_response(
                        lambda r: r.url.endswith("/api/analyze")
                    ) as response:
                        page.locator("#uploadForm button[type=submit]").click()
                    assert response.value.status == 202
                    page.wait_for_function(
                        "m.category==='Local upload'&&document.querySelector('#film')?.readyState>=2",
                        timeout=120000,
                    )
                    item = page.evaluate("m")
                    assert item["frames"] == 6 and item["observations"] > 0
                    page.locator("#new").click()
                    page.locator("#file").set_input_files(source)
                    cached = page.evaluate(
                        """async()=>await(await fetch('/api/analyze',{method:'POST',headers:{'X-PitchVision-Options':JSON.stringify(cfg)},body:document.querySelector('#file').files[0]})).json()"""
                    )
                    assert (
                        cached.get("cached") and cached["item"]["key"] == item["key"]
                    ), cached
                    page.locator("#close").click()
                    invalid = page.evaluate(
                        """async()=>{let r=await fetch('/api/analyze',{method:'POST',headers:{'X-PitchVision-Options':JSON.stringify({fps:-1})},body:'x'});return [r.status,await r.json()]}"""
                    )
                    assert invalid[0] == 400 and "fps" in invalid[1]["error"]
                    job = page.evaluate(
                        """async()=>await(await fetch('/api/analyze',{method:'POST',body:'unplayable input'})).json()"""
                    )
                    for _ in range(100):
                        state = json.load(client.open(url + "/api/jobs/" + job["job"]))
                        if state["status"] == "failed":
                            break
                        time.sleep(0.1)
                    assert state["status"] == "failed"
                    page.locator('#menu').click()
                    page.locator('[data-page="Reports & Exports"]').click()
                    with page.expect_download() as video:
                        page.locator('a[href$="/annotated.mp4"]').first.click()
                    assert video.value.path().stat().st_size > 1000
                    b.close()
                    Path("evidence/upload_check.json").write_text(
                        json.dumps(
                            dict(
                                fresh_status=response.value.status,
                                frames=item["frames"],
                                observations=item["observations"],
                                cache_hit=True,
                                invalid_options=invalid[0],
                                undecodable_media=state["status"],
                                http_video_download=True,
                            ),
                            indent=2,
                        )
                    )
            finally:
                srv.terminate()
                srv.wait()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--python", required=True)
    p.add_argument("--browser")
    a = p.parse_args()
    run(a.python, a.browser)

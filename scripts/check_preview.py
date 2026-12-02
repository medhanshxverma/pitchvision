"""Test the precomputed portfolio player offline in Chromium and over local HTTP."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def run(browser_path):
    root = Path(__file__).resolve().parents[1]
    count = 0
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root))) as server, sync_playwright() as pw:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        browser = pw.chromium.launch(executable_path=browser_path, args=["--no-sandbox"])
        try:
            for local in (True, False):
                ctx = browser.new_context(offline=local)
                page = ctx.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                url = (root / "site/index.html").as_uri() if local else f"http://127.0.0.1:{server.server_port}/site/index.html"
                page.goto(url)
                page.wait_for_function("video.readyState >= 2")
                assert page.locator("#counts").text_content() == "686 observed boxes / 112 frames"
                assert page.locator("#player option").count() == 39
                page.click("#play")
                page.wait_for_function("video.currentTime > .25")
                page.click("#play")
                page.locator("#seek").evaluate("(e)=>{e.value=16;e.dispatchEvent(new Event('input'))}")
                page.wait_for_function("video.paused && !video.seeking && current() === 16")
                assert page.locator("#time").inner_text() == "2.00 s"
                row = page.evaluate("frames[current()][0]")
                dims = page.locator("#boxes").bounding_box()
                pos = {"x": (row[2]+row[4])/2*dims["width"]/1280,"y":(row[3]+row[5])/2*dims["height"]/720}
                page.locator("#boxes").click(position=pos)
                assert page.locator("#player").input_value() == row[1]
                assert "Visible now" in page.locator("#coverage").inner_text()
                page.select_option("#player","")
                assert "people detected" in page.locator("#coverage").inner_text()
                page.set_viewport_size({"width":390,"height":844})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator("#research tbody tr").count() == 4 and not errors
                page.locator("#groundLink").click()
                page.wait_for_function("video.readyState >= 2 && groundView")
                assert page.locator("#counts").text_content() == "2319 observed boxes / 144 frames"
                assert page.locator("#player option").count() == 67
                page.locator("#seek").evaluate("(e)=>{e.value=60;e.dispatchEvent(new Event('input'))}")
                page.wait_for_function("!video.seeking && current() === 60")
                page.select_option("#player", index=1)
                before = page.locator("#field").evaluate("c=>c.toDataURL()")
                page.check("#heat")
                assert before != page.locator("#field").evaluate("c=>c.toDataURL()")
                page.click("#play")
                page.wait_for_function("video.currentTime > 5.2")
                page.click("#play")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors
                count += 1
                ctx.close()
        finally:
            browser.close()
            server.shutdown()
    print(f"Passed {count} playback scenarios (offline file and served subdirectory).")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--browser",required=True)
    run(p.parse_args().browser)

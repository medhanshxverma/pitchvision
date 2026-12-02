"""Exercise the offline interface, capture real screenshots and optional motion frames."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path.cwd()


def main(browser_path, motion):
    out = Path("assets/screenshots/compatibility")
    out.mkdir(exist_ok=True, parents=True)
    errors = []
    checks = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=browser_path, args=["--no-sandbox"])
        page = b.new_page(
            viewport={"width": 1440, "height": 910},
            device_scale_factor=1,
            accept_downloads=True,
        )
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(9000)
        page.goto((ROOT / "PitchVision.html").as_uri())

        def check(label, pred=True):
            assert pred, label
            checks.append(label)

        def nav(name):
            if page.locator("#navigation").is_hidden(): page.locator("#menu").click()
            page.locator('#navigation [data-page="' + name + '"]').click()
            page.get_by_role("heading", name=name, exact=True).first.wait_for()
            check("Page " + name, not page.locator("main [role=alert]").count())

        def snap(name):
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=out / (name + ".png"))

        def scrub(at):
            page.locator("#scrub").evaluate(
                "(el,t)=>{el.value=t;el.dispatchEvent(new Event('input'))}", at
            )
            page.wait_for_function(
                "t=>Math.abs(document.querySelector('#film').currentTime-t)<.02&&!document.querySelector('#film').seeking",
                arg=at,
            )

        page.wait_for_selector("#heroFilm");page.locator("#heroFilm").click()
        page.select_option("#clip","shooting")
        page.wait_for_function("m.key==='shooting' && document.querySelector('#film')?.readyState>=2")
        scrub(3)
        check(
            "Seek and frame join",
            page.evaluate(
                "current()===30&&+$('visible').textContent===byFrame.get(30).length"
            ),
        )
        page.locator("#next").click()
        check("Next frame", page.evaluate("current()===31"))
        page.locator("#prev").click()
        page.locator("#play").click()
        page.wait_for_timeout(400)
        page.locator("#play").click()
        check("Playback advances", page.evaluate("t>3.1"))
        page.locator('[data-layer="Shape"]').click()
        snap("film-room")
        if motion:
            motion = Path(motion)
            motion.mkdir(exist_ok=True, parents=True)
            for i in range(48):
                scrub(1 + i * 0.2)
                page.screenshot(path=motion / f"{i:03d}.jpg", type="jpeg", quality=85)
        page.locator(".lane").nth(2).click()
        check(
            "Timeline selects and seeks",
            page.evaluate("Math.abs(t-byID.get(selection)[0][0]/m.fps)<.02"),
        )
        page.locator("#laneFilter").select_option("With missing intervals")
        check(
            "Gap filter",
            page.evaluate(
                "[...document.querySelectorAll('.lane')].every(b=>G.gaps(byID.get(b.dataset.track),m).length)"
            ),
        )
        page.locator('[data-mode="Baked"]').click()
        page.wait_for_function(
            "document.querySelector('#film')?.readyState>=2&&document.querySelector('#film').currentSrc.endsWith('annotated.mp4')"
        )
        check("Baked H.264 playback")
        page.locator('[data-mode="Overlay"]').click()
        page.locator("#help").click()
        check("Keyboard help", page.locator("#dialog").is_visible())
        page.locator("#close").click()
        page.locator("#play").click()
        nav("Match Library")
        check("All demo cards", page.locator(".card").count() == page.evaluate("runs.length"))
        snap("match-library")
        page.locator("#query").fill("sand")
        check("Footage search", page.locator(".card").count() == 1)
        page.locator("#query").fill("")
        page.locator('[data-open="overhead"]').click()
        page.wait_for_function(
            "m.key==='overhead'&&document.querySelector('#film')?.readyState>=2"
        )
        scrub(2)
        nav("Tactical Board")
        check(
            "Normalized real footage",
            "normalized" in page.locator("main").inner_text().lower(),
        )
        snap("tactical-board")
        nav("Player Lab")
        page.select_option("#playerSel", index=0)
        snap("player-lab")
        page.locator("#findTrack").fill("999999")
        check(
            "Track search", page.locator("#playerSel option:not([hidden])").count() <= 1
        )
        page.locator("#findTrack").fill("")
        page.locator("#fix").click()
        page.select_option("#fixValue", "B")
        page.locator("#modalBody button").last.click()
        check(
            "Local team correction", page.evaluate("fixes[m.key+'|'+selection]==='B'")
        )
        page.locator("#spot").click()
        page.locator("#film").wait_for()
        check("Spotlight", page.evaluate("opts.spot"))
        page.wait_for_function("document.querySelector('#film')?.readyState>=2")
        scrub(1.5)
        snap("spotlight")
        nav("Tracking Quality")
        page.select_option("#clip", "ground")
        page.wait_for_function("m.key==='ground'&&document.querySelector('#retain')")
        page.locator("#retain").fill("100")
        check(
            "Coverage audit",
            " of 66 segments" in page.locator("#retained").inner_text(),
        )
        snap("tracking-quality")
        nav("Comparison Lab")
        page.locator("#comparison table").wait_for()
        check("Paired clip windows", page.locator("#comparison video").count() == 2)
        for mode in ["Tracks", "Time intervals", "Tracker configurations"]:
            page.locator('[data-cmp="' + mode + '"]').click()
            page.locator("#comparison table").wait_for()
            check("Comparison " + mode)
        check(
            "Baseline and revised rows",
            "2319" in page.locator("#comparison").inner_text(),
        )
        snap("comparison-lab")
        nav("Reports & Exports")
        for name in [
            "tracks.csv",
            "tracking.json",
            "report.html",
            "configuration.json",
            "summary.pdf",
            "ball.json",
            "wide_angle.json",
        ]:
            a = page.locator('a[href$="/' + name + '"]').first
            with page.expect_download() as d:
                a.click()
            check("Download " + name, d.value.path().stat().st_size > 10)
        with page.expect_popup() as v:
            page.locator('a[href$="/annotated.mp4"]').click()
        v.value.wait_for_function("document.querySelector('video')?.readyState>=2")
        v.value.close()
        check("Open exported video offline")
        snap("reports")
        nav("Overview")
        snap("overview")
        nav("Settings")
        page.locator('[data-setting="conf"]').fill(".22")
        page.locator("#saveDefaults").click()
        check(
            "Save preferences",
            page.evaluate(
                "JSON.parse(localStorage.getItem('pv2-settings')).conf===.22"
            ),
        )
        nav("Methodology")
        page.locator("#openFixture").click()
        page.locator("#snap").wait_for()
        check(
            "Synthetic pitch view",
            page.evaluate("m.kind==='synthetic'&&fmtUnit()==='m'"),
        )
        page.locator("#new").click()
        check(
            "Offline upload directions",
            "local_server" in page.locator("#modalBody").inner_text(),
        )
        page.locator("#close").click()
        page.set_viewport_size({"width": 390, "height": 844})
        for name in [
            "Film Room",
            "Match Library",
            "Player Lab",
            "Tactical Board",
            "Comparison Lab",
            "Tracking Quality",
            "Reports & Exports",
            "Settings",
        ]:
            page.locator("#menu").click()
            nav(name)
            page.wait_for_timeout(100)
            check(
                "Mobile width " + name,
                page.evaluate("document.body.scrollWidth<=innerWidth"),
            )
            if name == "Film Room":
                snap("mobile-film-room")
        check("No script exceptions", not errors)
        b.close()
    Path("docs/field/compatibility-browser.json").write_text(
        json.dumps(
            {
                "passed": checks,
                "exceptions": errors,
                "desktop": [1440, 910],
                "mobile": [390, 844],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--browser")
    p.add_argument("--motion")
    args = p.parse_args()
    main(args.browser, args.motion)

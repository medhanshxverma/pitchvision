"""Acceptance tests for the downloaded offline field edition, using a real browser."""

import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def run(executable):
    checks = []
    errors = []
    out = Path("assets/screenshots/field")
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        context = browser.new_context(
            offline=True, accept_downloads=True, viewport={"width": 1440, "height": 900}
        )
        p = context.new_page()
        p.set_default_timeout(12000)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "console",
            lambda msg: errors.append(msg.text) if msg.type == "error" else None,
        )
        p.goto(Path("PitchVision.html").resolve().as_uri())

        def check(ok, label):
            assert ok, label
            checks.append(label)

        def go(name):
            p.locator("#menu").click()
            p.locator("#navigation").get_by_role(
                "button",
                name={
                    "Research Lab": "Research",
                    "Match Library": "Match collection",
                }.get(name, name),
                exact=True,
            ).click()
            p.wait_for_function(
                'n=>document.body.dataset.page===n && !document.querySelector("main > p[role=status]")',
                arg=name,
            )
            check(not p.locator("main [role=alert]").count(), "Navigate to " + name)

        def snap(name):
            p.evaluate("window.scrollTo(0,0)")
            p.screenshot(path=out / (name + ".png"), animations="disabled")

        def media():
            p.wait_for_function("document.querySelector('#film')?.readyState>=2")

        def scrub(value):
            p.locator("#scrub").evaluate(
                "(e,v)=>{e.value=v;e.dispatchEvent(new Event('input'))}", value
            )
            p.wait_for_function(
                "v=>Math.abs($('film').currentTime-v)<.03&&!$('film').seeking",
                arg=value,
            )

        p.wait_for_selector("#heroMap")
        snap("explore")
        check(
            p.locator(".coverCards article").count() == 3,
            "Homepage contains three measured sequences",
        )
        p.locator("#heroFilm").click()
        media()
        scrub(12)
        check(
            p.evaluate(
                "Number($('visible').textContent)===(byFrame.get(current())||[]).length"
            ),
            "Video clock and lens share the frame",
        )
        p.locator("#next").click()
        p.wait_for_timeout(150)
        check(p.evaluate("current()") == 73, "Frame step advances one sample")
        p.locator("#visualPreset").select_option("Research")
        check(p.evaluate("opts.confidence&&opts.boxes"), "Research overlay preset")
        p.locator("#lens").evaluate(
            """el=>{const p=(byFrame.get(current())||[])[0];if(!p)throw Error('Expected a visible target');let xy=project(p,activeField(),el.width,el.height),r=el.getBoundingClientRect();el.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+xy[0]*r.width/el.width,clientY:r.top+xy[1]*r.height/el.height}));}"""
        )
        check(
            p.evaluate("opts.spot && selection!=null"),
            "Select a real synchronized player on tactical map",
        )
        p.locator("#screen").evaluate(
            """el=>{const z=(byFrame.get(current())||[])[0],r=el.getBoundingClientRect(),s=Math.min(r.width/m.width,r.height/m.height);const x=(r.width-m.width*s)/2+(z[2]+z[4])*s/2,y=(r.height-m.height*s)/2+(z[3]+z[5])*s/2;el.dispatchEvent(new MouseEvent('click',{clientX:r.left+x,clientY:r.top+y,bubbles:true}));}"""
        )
        p.locator("#focusFilm").click()
        check(
            not p.locator("#mast").is_visible(),
            "Distraction-free mode hides navigation",
        )
        p.locator("#focusFilm").click()
        p.locator("#spotHeat").click()
        check(p.locator("#spotCanvas").is_visible(), "Selected player heatmap")
        p.locator("#close").click()
        p.evaluate("document.activeElement.blur();document.body.focus()")
        before = p.evaluate("current()")
        p.keyboard.press(".")
        p.wait_for_timeout(130)
        check(p.evaluate("current()") == before + 1, "Keyboard frame shortcut")
        p.locator("#play").click()
        p.wait_for_timeout(420)
        p.locator("#play").click()
        check(p.evaluate("t") > 12.19, "Video plays and pauses")
        snap("film-room")
        p.locator("#bookmarkNow").click()
        p.locator("#noteText").fill("Check the selected track across this camera cut.")
        p.locator("#noteGroup").fill("Camera review")
        saved = p.evaluate("t")
        p.locator("#momentForm button[type=submit]").click()
        p.locator("#viewNotes").click()
        check(
            p.locator(".savedNote").count() == 1,
            "Bookmark saved with snapshot and group",
        )
        snap("notebook")
        with p.expect_download() as dl:
            p.locator("#exportNotes").click()
        data = json.loads(Path(dl.value.path()).read_text())
        check(
            data[0]["frame"] >= 72 and data[0]["snapshot"].startswith("data:image/png"),
            "Notebook export contains frame and snapshot",
        )
        p.reload()
        p.wait_for_selector("#heroFilm")
        go("Match Notebook")
        p.locator("[data-return]").click()
        media()
        check(
            abs(p.evaluate("t") - saved) < 0.06,
            "Notebook timestamp survives reload and restores",
        )
        p.locator("#inspectPlayer").click()
        p.wait_for_selector("h1")
        snap("player-lab")
        go("Match Library")
        p.locator("#query").fill("zzzz-nothing")
        check(p.get_by_text("No matching clips.").count() == 1, "Empty search state")
        p.locator("#query").fill("")
        check(
            p.locator("#cards article").count() == p.evaluate("runs.length"),
            "Collection includes all processed runs",
        )
        snap("collection")
        p.locator("#sourceFilter").select_option("Real Madrid")
        check(p.locator("#cards article").count() == 2, "Filter by credited source")
        p.locator("#sourceFilter").select_option("All sources")
        p.locator("#collectionFilter").select_option("University reference")
        check(
            p.locator("#cards article").count() == 2, "Filter by reference collection"
        )
        go("Data Room")
        p.locator("#provider").select_option("skillcorner")
        p.locator("#detectedOnly").check()
        p.locator("#externalPlay").click()
        p.wait_for_timeout(550)
        p.locator("#externalPlay").click()
        check(
            p.evaluate("providerFrame") > 0,
            "External tracking playback and detected-only filter",
        )
        if (Path("data/external/metrica.json")).exists():
            p.locator("#provider").select_option("metrica")
            p.locator("#externalSeek").evaluate(
                "e=>{e.value=140;e.dispatchEvent(new Event('input'))}"
            )
            check(
                p.locator("#eventFeed time").count() > 0,
                "Metrica events respond to provider clock",
            )
        snap("data-room")
        p.locator("#importPositions").set_input_files(
            {"name": "invalid.json", "mimeType": "application/json", "buffer": b"{}"}
        )
        check(
            p.locator("#modalTitle").inner_text() == "Import failed",
            "Malformed provider import rejected",
        )
        p.locator("#close").click()
        p.locator("#importPositions").set_input_files("data/external/skillcorner.json")
        p.wait_for_function("providerKey==='imported'")
        check(p.locator("#providerMap").count() == 1, "Local external tracking import")
        go("Research Lab")
        snap("research")
        p.locator("#researchReplay").click()
        p.wait_for_function("$('dual0')?.readyState>=2 && $('dual1')?.readyState>=2")
        p.locator("#dualNext").click()
        p.locator("#dualPlay").click()
        p.wait_for_timeout(600)
        p.locator("#dualPlay").click()
        check(
            p.evaluate(
                "Math.abs($('dual0').currentTime-$('dual1').currentTime)<.15 && $('dual0').currentTime>.2"
            ),
            "Synchronized paired video playback",
        )
        snap("comparison")
        p.locator("#replayPair").select_option("teamside")
        p.wait_for_function("$('dual0')?.readyState>=2 && $('dual1')?.readyState>=2")
        p.locator("#dualNext").click()
        check(
            abs(p.evaluate("$('dual0').currentTime") - 0.2) < 0.01,
            "Same-source panoramic pair steps one retained frame",
        )
        for name in [
            "Comparison Lab",
            "Tracking Quality",
            "Tactical Board",
            "Methodology",
            "Settings",
            "Reports & Exports",
        ]:
            go(name)
        with p.expect_download() as dl:
            p.locator('a[data-file="tracks.csv"]').click()
        check(
            Path(dl.value.path()).read_text().startswith("frame_id,timestamp_seconds"),
            "Offline CSV download is readable",
        )
        go("Explore")
        p.locator("#new").click()
        check(p.locator("#dialog").is_visible(), "Offline processing instructions")
        p.locator("#close").click()
        for width in [1440, 1280, 768, 390]:
            p.set_viewport_size({"width": width, "height": 900 if width > 768 else 844})
            for name in [
                "Explore",
                "Film Room",
                "Player Lab",
                "Data Room",
                "Match Notebook",
                "Research Lab",
                "Match Library",
                "Reports & Exports",
                "Comparison Lab",
                "Tracking Quality",
                "Tactical Board",
                "Settings",
                "Replay comparison",
            ]:
                go(name)
                p.wait_for_timeout(50)
                check(
                    p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),
                    f"No horizontal spill at {width} / {name}",
                )
                if name == "Explore" or width == 390 and name == "Film Room":
                    snap(name.lower().replace(" ", "-") + "-" + str(width))
        check(not errors, "No browser console or page errors: " + str(errors))
        browser.close()
    Path("docs/field/browser-results.json").write_text(
        json.dumps({"checks": checks, "errors": errors}, indent=2) + "\n"
    )
    print(len(checks), "checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", required=True)
    run(parser.parse_args().browser)

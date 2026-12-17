"""Browser smoke test: python -m pip install playwright; playwright install chromium."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
source = "\n".join(f"x{i} <- {i}" for i in range(160)) + "\n"
name = "synthetic.R"
meta = {"name": name, "sha256": hashlib.sha256(source.encode()).hexdigest(),
        "line_count": len(source.split("\n"))}
sections = [
    {"start_line": a, "end_line": b, "title": f"Stage {i}",
     "explanation": f"Purpose: Stage {i} reads synthetic data.\n\nImplementation: Lines {a}–{b} assign values to variables.",
     "code_refs": [{"start_line": a+7, "end_line": a+9, "label": "Assignment"}]}
    for i, (a, b) in enumerate([(1, 40), (41, 80), (81, 120), (121, 161)], 1)
]
annotations = {"schema": "codelabs.annotations.v1", "source": meta, "sections": sections}

def upload(page, data):
    page.locator("#annotationFile").set_input_files(
        {"name": "synthetic.annotations.json", "mimeType": "application/json",
         "buffer": json.dumps(data).encode()})

def run():
    server = subprocess.Popen([sys.executable, str(ROOT / "launch.py")], cwd=ROOT)
    try:
        for _ in range(50):
            try:
                with urlopen("http://127.0.0.1:8080/api/ready", timeout=1) as r:
                    assert json.load(r)["studio"]
                break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError("launcher did not start")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM_PATH") or None)
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto("http://127.0.0.1:8080")
            expect(page.locator("#heading")).to_have_text("Pair each day with a height")
            expect(page.locator("#lab")).to_be_hidden()
            page.locator("#files").set_input_files({"name": name, "mimeType": "text/plain", "buffer": source.encode()})
            expect(page.locator("#file")).to_have_text(name)
            page.locator("#walk").click()
            expect(page.locator("#walkStatus")).to_contain_text("161 lines")
            assert meta["sha256"] in page.locator("#brief").input_value()
            page.locator("#depth").select_option("expert")
            assert "expert methods-review" in page.locator("#brief").input_value()
            upload(page, {**annotations, "source": {**meta, "sha256": "wrong"}})
            expect(page.locator("#walkStatus")).to_contain_text("do not match")
            bad = [dict(s) for s in sections]
            bad[2]["start_line"] = 82
            upload(page, {**annotations, "sections": bad})
            expect(page.locator("#walkStatus")).to_contain_text("consecutive")
            upload(page, annotations)
            expect(page.locator("#heading")).to_have_text("Stage 1")
            expect(page.locator("#desc")).to_contain_text("Implementation")
            expect(page.locator("#quotes")).to_contain_text("Lines 8–10")
            expect(page.locator("#quotes")).to_contain_text("x7 <- 7")
            expect(page.locator(".line.active.cited")).to_have_count(3)
            page.locator("#quotes button").first.click()
            expect(page.locator("#heading")).to_have_text("Stage 1")
            page.locator("#approve").click()
            expect(page.locator("#reviewState")).to_have_text("Approved · 1/4")
            # Scroll to third section. The explanation follows without jumping back.
            page.locator("#source").evaluate("(el) => el.scrollTop = el.querySelector('.line').offsetHeight * 85")
            expect(page.locator("#heading")).to_have_text("Stage 3")
            expect(page.locator("#range")).to_have_text("Lines 81–120")
            expect(page.locator("#quotes")).to_contain_text("Lines 88–90")
            expect(page.locator(".line.active.cited")).to_have_count(3)
            page.reload()
            expect(page.locator("#heading")).to_have_text("Stage 3")
            page.locator("#prev").click()
            page.locator("#prev").click()
            expect(page.locator("#reviewState")).to_have_text("Approved · 1/4")
            page.locator("#editSection").click()
            page.locator("#body").fill("Purpose: Revised explanation.")
            page.locator("#quoteRanges").fill("15–16")
            page.locator("#apply").click()
            expect(page.locator("#reviewState")).to_have_text("Awaiting review · 0/4")
            expect(page.locator("#desc")).to_contain_text("Revised explanation")
            expect(page.locator("#quotes")).to_contain_text("Lines 15–16")
            expect(page.locator(".line.active.cited")).to_have_count(2)
            page.locator("#approve").click()
            with page.expect_download() as event:
                page.locator("#save").click()
            path = event.value.path()
            export = context.new_page()
            export.on("pageerror", lambda e: errors.append(str(e)))
            export.goto(Path(path).as_uri())
            expect(export.locator("#desc")).to_contain_text("Revised explanation")
            expect(export.locator("#quotes")).to_contain_text("Lines 15–16")
            expect(export.locator("#reviewState")).to_have_text("Approved · 1/4")
            # Direct generation automatically applies one whole-source reply.
            requests = []
            def fake_agent(route):
                requests.append(route.request.post_data_json)
                route.fulfill(json={"text": json.dumps(annotations)})
            page.route("**/api/whole-source", fake_agent)
            page.locator("#walk").click()
            expect(page.locator("#runWalk")).to_be_enabled()
            page.locator("#runWalk").click()
            expect(page.locator("#walkDialog")).to_be_hidden()
            expect(page.locator("#heading")).to_have_text("Stage 1")
            assert len(requests) == 1
            assert requests[0]["provider"] == "claude"
            assert requests[0]["source"] == source
            assert requests[0]["start_line"] == 1
            expect(page.locator("#reviewState")).to_have_text("Awaiting review · 0/4")
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)

if __name__ == "__main__":
    run()
    print("PASS: source verification, range validation, technical depth, scroll, edit, approval, reload, HTML export")

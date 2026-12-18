"""Browser smoke test: python -m pip install playwright; playwright install chromium."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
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
def make_op(stage, number, a, b):
    return {"start_line":a,"end_line":b,"title":f"Stage {stage} · Operation {number}",
            "what":f"Define synthetic values in operation {number}.",
            "how":f"Lines {a}–{b} assign the variables.",
            "why":"Prepare the next stage.",
            "implications":"These are synthetic variables, not clinical results.",
            "code_refs":[{"start_line":a+1,"end_line":a+2,"label":"Assignment"}]}
detailed_sections=[]
for i,section in enumerate(sections,1):
    a,b=section["start_line"],section["end_line"]
    midpoint=(a+b)//2
    detailed_sections.append({**section,"explanation":f"Stage {i} overview.",
                              "operations":[make_op(i,1,a,midpoint),make_op(i,2,midpoint+1,b)]})
detailed_annotations={"schema":"codelabs.annotations.v2","source":meta,"sections":detailed_sections}


def upload(page, data):
    page.locator("#annotationFile").set_input_files(
        {"name": "synthetic.annotations.json", "mimeType": "application/json",
         "buffer": json.dumps(data).encode()})

def run():
    project_temp = tempfile.TemporaryDirectory()
    server = subprocess.Popen([sys.executable, str(ROOT / "launch.py")], cwd=ROOT,
                              env={**os.environ, "CODELABS_PROJECT_DIR": project_temp.name})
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
                route.fulfill(json={"text": json.dumps(detailed_annotations)})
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
            assert "codelabs.annotations.v2" in requests[0]["prompt"]
            expect(page.locator("#reviewState")).to_have_text("Awaiting review · 0/4")
            expect(page.locator("#operationTitle")).to_have_text("Stage 1 · Operation 1")
            expect(page.locator("#desc")).to_contain_text("What:")
            expect(page.locator("#desc")).to_contain_text("How:")
            expect(page.locator("#desc")).to_contain_text("Why:")
            expect(page.locator("#desc")).to_contain_text("Implications:")
            expect(page.locator(".line.focused")).to_have_count(20)
            expect(page.locator("#quotes")).to_contain_text("Lines 2–3")
            # Small vertical movement must not jump to the last operation.
            page.locator("#source").evaluate("(el) => el.scrollTop = el.querySelector('.line').offsetHeight * 3")
            expect(page.locator("#operationTitle")).to_have_text("Stage 1 · Operation 1")
            before_pos = page.locator("#source").evaluate("el => el.scrollTop")
            page.locator("main article").evaluate("el => el.scrollTop = el.scrollHeight")
            assert page.locator("#source").evaluate("el => el.scrollTop") == before_pos
            # Advance within the same section by scrolling to the actual next range.
            page.locator("#source").evaluate("(el) => el.scrollTop = el.querySelector('.line').offsetHeight * 22")
            expect(page.locator("#operationTitle")).to_have_text("Stage 1 · Operation 2")
            page.locator("#prev").click()
            expect(page.locator("#operationTitle")).to_have_text("Stage 1 · Operation 1")
            page.locator("#next").click()
            expect(page.locator("#heading")).to_have_text("Stage 1")
            expect(page.locator("#operationTitle")).to_have_text("Stage 1 · Operation 2")
            expect(page.locator("#range")).to_have_text("Lines 21–40")
            page.reload()
            expect(page.locator("#operationTitle")).to_have_text("Stage 1 · Operation 2")
            page.locator("#next").click()
            expect(page.locator("#operationTitle")).to_have_text("Stage 2 · Operation 1")
            page.locator("#source").evaluate("(el) => el.scrollTop = el.querySelector('.line').offsetHeight * 64")
            expect(page.locator("#operationTitle")).to_have_text("Stage 2 · Operation 2")
            page.locator("#approve").click()
            expect(page.locator("#reviewState")).to_have_text("Approved · 1/4")
            # Personal notes are local, per-operation, and independent of approval.
            page.locator("#noteAction").click()
            page.locator("#myNoteText textarea").fill("My additional methodological note.")
            page.locator("#myNoteText button", has_text="Save").click()
            expect(page.locator("#myNotes")).to_be_visible()
            expect(page.locator("#myNoteText")).to_have_text("My additional methodological note.")
            expect(page.locator("#myNotes")).to_have_css("background-color", "rgb(37, 31, 56)")
            expect(page.locator("#reviewState")).to_have_text("Approved · 1/4")
            page.locator("#prev").click()
            expect(page.locator("#myNotes")).to_be_hidden()
            page.locator("#next").click()
            expect(page.locator("#myNoteText")).to_have_text("My additional methodological note.")
            page.locator("#desc [data-edit-field=how]").dblclick()
            page.locator("#desc textarea").fill("Directly revised how field.")
            page.locator("#desc textarea").press("Control+Enter")
            expect(page.locator("#desc")).to_contain_text("Directly revised how field.")
            expect(page.locator("#reviewState")).to_have_text("Awaiting review · 0/4")
            page.reload()
            expect(page.locator("#desc")).to_contain_text("Directly revised how field.")
            expect(page.locator("#myNoteText")).to_have_text("My additional methodological note.")
            page.locator("#myNoteText").dblclick()
            page.locator("#myNoteText textarea").fill("Discard this draft")
            page.locator("#myNoteText textarea").press("Escape")
            expect(page.locator("#myNoteText")).to_have_text("My additional methodological note.")
            page.locator("#desc [data-edit-field=why]").dblclick()
            page.locator("#desc textarea").fill(" ")
            page.locator("#desc button", has_text="Save").click()
            expect(page.locator(".inlineStatus")).to_have_text("The explanation cannot be empty.")
            page.locator("#desc button", has_text="Cancel").click()
            page.locator("#editSection").click()
            page.locator("#opHow").fill("Revised implementation explanation.")
            page.locator("#opQuotes").fill("65–66")
            page.locator("#apply").click()
            expect(page.locator("#desc")).to_contain_text("Revised implementation explanation.")
            expect(page.locator("#quotes")).to_contain_text("Lines 65–66")
            expect(page.locator("#reviewState")).to_have_text("Awaiting review · 0/4")
            with page.expect_download() as detailed_export:
                page.locator("#save").click()
            reopened=context.new_page()
            reopened.on("pageerror",lambda e: errors.append(str(e)))
            reopened.goto(Path(detailed_export.value.path()).as_uri())
            expect(reopened.locator("#operationTitle")).to_have_text("Stage 2 · Operation 2")
            expect(reopened.locator("#desc")).to_contain_text("Revised implementation explanation.")
            expect(reopened.locator("#myNoteText")).to_have_text("My additional methodological note.")
            # Save the complete instance to a local directory and reopen it in a fresh browser.
            expect(page.locator("#folderPath")).to_contain_text(project_temp.name)
            page.locator("#approve").click()
            page.locator("#saveProject").click()
            expect(page.locator("#folderStatus")).to_contain_text("Saved ")
            disk_files=list(Path(project_temp.name).glob("*.codelabs.json"))
            assert len(disk_files)==1
            saved=json.loads(disk_files[0].read_text())
            assert saved["project"]["code"]==source
            assert saved["project"]["steps"][1]["approved"]
            assert saved["project"]["steps"][1]["operations"][1]["personalNote"]=="My additional methodological note."
            assert saved["project"]["currentStep"]==1 and saved["project"]["currentOperation"]==1
            with page.expect_download() as project_download:
                page.locator("#downloadProject").click()
            assert json.loads(Path(project_download.value.path()).read_text())["project"]["code"]==source
            fresh=browser.new_context(viewport={"width":1440,"height":1000})
            fresh_page=fresh.new_page()
            fresh_page.on("pageerror",lambda e: errors.append(str(e)))
            fresh_page.goto("http://127.0.0.1:8080")
            fresh_page.locator("#projectList button",has_text="Saved on disk").click()
            expect(fresh_page.locator("#operationTitle")).to_have_text("Stage 2 · Operation 2")
            expect(fresh_page.locator("#desc")).to_contain_text("Revised implementation explanation.")
            expect(fresh_page.locator("#myNoteText")).to_have_text("My additional methodological note.")
            expect(fresh_page.locator("#reviewState")).to_have_text("Approved · 1/4")
            expanded_width=fresh_page.locator("main").bounding_box()["width"]
            fresh_page.locator("#closeSidebar").click()
            expect(fresh_page.locator("#projectSidebar")).to_be_hidden()
            expect(fresh_page.locator("#toggleProjects")).to_have_attribute("aria-expanded","false")
            assert fresh_page.locator("main").bounding_box()["width"] > expanded_width
            expect(fresh_page.locator("#operationTitle")).to_have_text("Stage 2 · Operation 2")
            fresh_page.reload()
            expect(fresh_page.locator("#projectSidebar")).to_be_hidden()
            expect(fresh_page.locator("#operationTitle")).to_have_text("Stage 2 · Operation 2")
            fresh_page.locator("#toggleProjects").click()
            expect(fresh_page.locator("#projectSidebar")).to_be_visible()
            expect(fresh_page.locator("#toggleProjects")).to_have_attribute("aria-expanded","true")
            fresh_page.reload()
            expect(fresh_page.locator("#projectSidebar")).to_be_visible()
            fresh.close()
            # The real final line remains reachable by scrolling, without a forced early jump.
            page.locator("#source").evaluate("el => el.scrollTop = el.scrollHeight")
            expect(page.locator("#operationTitle")).to_have_text("Stage 4 · Operation 2")
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
        project_temp.cleanup()

if __name__ == "__main__":
    run()
    print("PASS: source verification, range validation, technical depth, scroll, edit, approval, reload, HTML export")

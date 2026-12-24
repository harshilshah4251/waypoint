import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8770/robotics/"
OUT = Path(__file__).parent / "shots"
OUT.mkdir(exist_ok=True)
EXE = str(Path.home() / ".cache/ms-playwright/chromium_headless_shell-1234/chrome-linux/headless_shell")
jobs = [
    ("", 1440, "landing-1440"), ("", 390, "landing-390"),
    ("courses/robotics-basics/", 1440, "course-1440"), ("courses/robotics-basics/", 390, "course-390"),
    ("courses/robotics-basics/d-matrices/", 1440, "module-d-1440"), ("courses/robotics-basics/d-matrices/", 390, "module-d-390"),
    ("notes/shift-before-you-rotate/", 1440, "note-1440"),
]
only = sys.argv[1:]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=EXE)
    for path, w, name in jobs:
        if only and name not in only:
            continue
        pg = b.new_page(viewport={"width": w, "height": 900 if w > 500 else 844})
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.goto(BASE + path, wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(500)
        if name.startswith("module-d-1440"):
            # answer the first two questions: one right, one wrong
            qs = pg.query_selector_all(".q")
            for qi, want_right in ((0, True), (1, False)):
                q = qs[qi]
                ans = q.get_attribute("data-answer")
                choices = q.query_selector_all("input")
                pick = ans if want_right else next(c.get_attribute("value") for c in choices if c.get_attribute("value") != ans)
                q.query_selector(f'input[value="{pick}"]').check()
                q.query_selector(".q-check").click()
        pg.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
        pg.screenshot(path=str(OUT / f"{name}-first.png"))
        h = pg.evaluate("document.documentElement.scrollHeight")
        sw = pg.evaluate("document.documentElement.scrollWidth")
        print(name, "height", h, "scrollWidth", sw, "errors", errs[:3])
    b.close()

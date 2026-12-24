"""Open each module notebook in JupyterLite, run all cells, and count errors and figures."""
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

EXE = str(Path.home() / ".cache/ms-playwright/chromium_headless_shell-1234/chrome-linux/headless_shell")
BASE = "http://127.0.0.1:8770/robotics/lab/notebooks/index.html?path="
names = sys.argv[1:] or ["a-state", "b-angles", "c-vectors", "d-matrices", "e-simulation-loop",
                         "f-noise", "g-noisy-sensor", "h-plots", "i-capstone"]
OUT = Path(__file__).parent / "shots"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=EXE)
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    for n in names:
        pg = ctx.new_page()
        pg.goto(BASE + n + ".ipynb", wait_until="domcontentloaded")
        pg.wait_for_selector(".jp-Notebook", timeout=120000)
        # wait for the kernel to be idle
        t0 = time.time()
        pg.wait_for_timeout(5000)
        pg.get_by_role("menuitem", name="Run").first.click()
        pg.get_by_text("Run All Cells", exact=True).first.click()
        ok = False
        for _ in range(240):
            pg.wait_for_timeout(1000)
            busy = pg.evaluate("[...document.querySelectorAll('.jp-InputPrompt')].some(e => e.textContent.includes('*'))")
            prompts = pg.evaluate("[...document.querySelectorAll('.jp-CodeCell .jp-InputPrompt')].map(e => e.textContent.trim())")
            if prompts and not busy and all(x not in ("[ ]:", "") for x in prompts):
                ok = True
                break
        errs = pg.evaluate("[...document.querySelectorAll('.jp-RenderedText[data-mime-type=\"application/vnd.jupyter.error\"]')].map(e => e.textContent.slice(0, 200))")
        imgs = pg.evaluate("document.querySelectorAll('.jp-OutputArea-output img').length")
        print(n, "finished" if ok else "TIMEOUT", "secs", round(time.time() - t0), "errors", len(errs), "images", imgs, errs[:1])
        if n == names[0]:
            pg.screenshot(path=str(OUT / f"lite-{n}.png"))
        pg.close()
    b.close()

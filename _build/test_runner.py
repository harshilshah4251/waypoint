"""Run every cell of every module on the page with Pyodide and count errors and plots."""
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

EXE = str(Path.home() / ".cache/ms-playwright/chromium_headless_shell-1234/chrome-linux/headless_shell")
BASE = "http://127.0.0.1:8770/robotics/courses/robotics-basics/"
names = sys.argv[1:] or ["a-state", "b-angles", "c-vectors", "d-matrices", "e-simulation-loop",
                         "f-noise", "g-noisy-sensor", "h-plots", "i-capstone"]
OUT = Path(__file__).parent / "shots"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=EXE)
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    for n in names:
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE + n + "/", wait_until="networkidle")
        t0 = time.time()
        pg.click(".run-all")
        pg.wait_for_function("document.querySelector('.py-status').dataset.state === 'ready' || document.querySelector('.py-status').dataset.state === 'error'", timeout=180000)
        total = pg.evaluate("document.querySelectorAll('.cell:not(.cell-scratch)').length")
        pg.wait_for_function(f"document.querySelectorAll('.cell:not(.cell-scratch) .cell-output.is-live').length === {total}", timeout=180000)
        bad = pg.evaluate("document.querySelectorAll('.cell-output.has-error').length")
        imgs = pg.evaluate("[...document.querySelectorAll('.cell-output.is-live .out-body img')].filter(i => i.src.startsWith('data:')).length")
        # edit one cell and rerun it: change the first number we find
        pg.fill(".cell-scratch textarea", "print('scratch ok', 2 + 3)")
        pg.click(".cell-scratch .cell-run")
        pg.wait_for_function("document.querySelector('.cell-scratch .cell-output').classList.contains('is-live')", timeout=60000)
        scratch = pg.inner_text(".cell-scratch .out-body")
        print(n, "cells", total, "errors", bad, "plots", imgs, "secs", round(time.time() - t0), "scratch:", scratch.strip(), "pageerrors", errs[:1])
        if n in ("d-matrices",):
            first = pg.query_selector(".cell")
            first.scroll_into_view_if_needed()
            pg.screenshot(path=str(OUT / f"run-{n}.png"))
            first.screenshot(path=str(OUT / f"run-{n}-cell.png"))
        pg.close()
    b.close()

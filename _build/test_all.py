"""Open every runnable lesson, press Run all, and report errors per cell. Usage: test_all.py [module-prefix ...]"""
import asyncio
import json
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

EXE = str(Path.home() / ".cache/ms-playwright/chromium_headless_shell-1234/chrome-linux/headless_shell")
DIST = Path(__file__).resolve().parents[1] / "dist"
BASE = "http://127.0.0.1:8770/robotics/"
CONCURRENCY = 6
TIMEOUT_MS = int(__import__("os").environ.get("TMO", "420000"))

prefixes = sys.argv[1:]
pages = []
for f in sorted((DIST / "courses").glob("*/*/*/index.html")):
    rel = f.relative_to(DIST).parent.as_posix()
    html = f.read_text()
    if 'class="btn btn-primary btn-sm run-all"' not in html:
        continue
    if prefixes and not any(f"/{p}" in "/" + rel for p in prefixes):
        continue
    pages.append(rel)


async def test(browser, rel, sem, results):
    async with sem:
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
        pg = await ctx.new_page()
        t0 = time.time()
        try:
            await pg.goto(BASE + rel + "/", wait_until="networkidle")
            await pg.click(".run-all")
            await pg.wait_for_function("['ready','error'].includes(document.querySelector('.py-status').dataset.state)", timeout=TIMEOUT_MS)
            await pg.wait_for_function(
                "(() => { const cs=[...document.querySelectorAll('.cell:not(.cell-scratch):not(.local-only)')];"
                " return document.querySelector('.py-status').dataset.state==='error' || cs.every(c=>c.querySelector('.cell-output').classList.contains('is-live')) })()",
                timeout=TIMEOUT_MS)
            info = await pg.evaluate("""(() => {
              const cs=[...document.querySelectorAll('.cell:not(.cell-scratch):not(.local-only)')];
              const errs=cs.map((c,i)=>[i+1,c.querySelector('.out-error')]).filter(x=>x[1]).map(x=>'cell '+x[0]+': '+x[1].textContent.trim().split('\\n').slice(-1)[0].slice(0,160));
              return {cells:cs.length, local:document.querySelectorAll('.cell.local-only').length, errors:errs,
                      plots:document.querySelectorAll('.cell-output.is-live .out-body img').length,
                      status:document.querySelector('.py-status').textContent}})()""")
            info["secs"] = round(time.time() - t0)
        except Exception as e:
            try:
                st = await pg.evaluate("""(() => ({status: document.querySelector('.py-status').textContent,
                  live: document.querySelectorAll('.cell-output.is-live').length,
                  runnable: document.querySelectorAll('.cell:not(.cell-scratch):not(.local-only)').length,
                  running: [...document.querySelectorAll('.cell')].findIndex(c => c.classList.contains('is-running')) + 1}))()""")
            except Exception:
                st = {}
            info = {"timeout": str(e)[:80], "secs": round(time.time() - t0), **st}
        results[rel] = info
        print(rel, json.dumps(info), flush=True)
        await ctx.close()


async def main():
    results = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=EXE)
        sem = asyncio.Semaphore(CONCURRENCY)
        await asyncio.gather(*(test(browser, r, sem, results) for r in pages))
        await browser.close()
    Path(__file__).with_name("test_all.json").write_text(json.dumps(results, indent=1))
    bad = {k: v for k, v in results.items() if v.get("errors") or v.get("timeout")}
    print(f"\n{len(results)} lessons, {len(bad)} with problems")


asyncio.run(main())

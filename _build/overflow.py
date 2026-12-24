import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

EXE = str(Path.home() / ".cache/ms-playwright/chromium_headless_shell-1234/chrome-linux/headless_shell")
url, w = sys.argv[1], int(sys.argv[2])
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=EXE)
    pg = b.new_page(viewport={"width": w, "height": 844})
    pg.goto("http://127.0.0.1:8770/robotics/" + url, wait_until="networkidle")
    pg.wait_for_timeout(400)
    print(pg.evaluate("""(w) => [...document.querySelectorAll('body *')]
        .filter(e => e.getBoundingClientRect().right > w + 1 && !e.closest('.table-wrap, .katex-display, pre, textarea, .ed-scroll'))
        .filter(e => ![...e.children].some(c => c.getBoundingClientRect().right > w + 1))
        .slice(0, 8).map(e => e.tagName + '.' + e.className + ' w=' + Math.round(e.getBoundingClientRect().width) + ' parent=' + e.parentElement.className)""", w))
    b.close()

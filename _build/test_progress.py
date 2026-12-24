from pathlib import Path
from playwright.sync_api import sync_playwright

EXE = str(Path.home() / ".cache/ms-playwright/chromium_headless_shell-1234/chrome-linux/headless_shell")
B = "http://127.0.0.1:8770/robotics/"
S = Path(__file__).with_name("shots")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=EXE)
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    pg = ctx.new_page()
    for slug in ["overview", "lidar-maps-and-grids", "grid-map-lib"]:
        pg.goto(B + f"courses/robotics/04-mapping/{slug}/", wait_until="domcontentloaded")
        pg.click(".bar-actions .mark-done")
    pg.goto(B + "courses/robotics/04-mapping/ray-casting-grid-map/", wait_until="domcontentloaded"); pg.wait_for_timeout(400)
    print("button:", pg.inner_text(".bar-actions .mark-done"), "| side count:", pg.inner_text(".side-count"))
    print("ticks in sidebar:", pg.evaluate("document.querySelectorAll('.side-lessons [data-lesson].is-done').length"))
    pg.screenshot(path=str(S / "p-side.png"), clip={"x": 0, "y": 56, "width": 270, "height": 640})
    pg.screenshot(path=str(S / "p-head.png"), clip={"x": 290, "y": 80, "width": 880, "height": 240})
    pg.goto(B + "courses/robotics/04-mapping/", wait_until="domcontentloaded"); pg.wait_for_timeout(400)
    print("module bar:", pg.inner_text(".intro .ptext"))
    pg.screenshot(path=str(S / "p-module.png"), clip={"x": 290, "y": 80, "width": 1130, "height": 430})
    pg.goto(B + "courses/robotics/", wait_until="domcontentloaded"); pg.wait_for_timeout(400)
    print("course bar:", pg.inner_text(".course-progress .ptext"), "| 04 card:", pg.inner_text('.mod-card[data-progress-module="robotics/04-mapping"] .ptext'))
    pg.screenshot(path=str(S / "p-course.png"), clip={"x": 290, "y": 80, "width": 1130, "height": 560})
    pg.goto(B, wait_until="domcontentloaded"); pg.wait_for_timeout(300)
    print("catalog:", pg.inner_text(".mod-card .ptext"))
    pg.goto(B + "courses/robotics/", wait_until="domcontentloaded")
    pg.on("dialog", lambda d: d.accept())
    pg.click(".progress-reset"); pg.wait_for_timeout(200)
    print("after reset:", pg.inner_text(".course-progress .ptext"), "| store:", pg.evaluate("localStorage.getItem('waypoint.progress.v1')"))
    b.close()

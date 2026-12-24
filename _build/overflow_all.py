from pathlib import Path
from playwright.sync_api import sync_playwright
EXE=str(Path.home()/".cache/ms-playwright/chromium_headless_shell-1234/chrome-linux/headless_shell")
DIST=Path(__file__).resolve().parents[1]/"dist"
pages=[""]+[f.relative_to(DIST).parent.as_posix()+"/" for f in sorted(DIST.glob("courses/**/index.html"))]+["credits/","contribute/"]
bad=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=EXE); pg=b.new_page(viewport={"width":390,"height":844})
    for u in pages:
        pg.goto("http://127.0.0.1:8770/robotics/"+u, wait_until="domcontentloaded"); pg.wait_for_timeout(150)
        w=pg.evaluate("document.documentElement.scrollWidth")
        if w>391:
            who=pg.evaluate("""[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>392 && !e.closest('.table-wrap, .katex-display, pre, textarea, .ed-scroll')).filter(e=>![...e.children].some(c=>c.getBoundingClientRect().right>392)).slice(0,3).map(e=>e.tagName+'.'+e.className+':'+e.textContent.slice(0,40))""")
            bad.append((u,w,who))
    b.close()
print(len(pages),"pages,",len(bad),"overflow"); [print(x) for x in bad[:20]]

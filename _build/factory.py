"""Waypoint learning factory: turn content/courses/<course>/ (YAML + Jupyter notebooks) into a static site in dist/.

Content format (see CONTRIBUTING.md):
  content/courses/<course>/course.yml          title, summary, credits, ordered module folder names
  content/courses/<course>/modules/<NN-slug>/module.yml
      either  notebook: notebook.ipynb + split: {level: 1|2, match: <regex>}   (one notebook, split into lessons)
      or      lessons: [{slug, title, notebook, quiz, ...}]                     (one notebook per lesson)
      runtime: {kind: pyodide|static, packages: [...], micropip: [...], vendor: [...]}
  content/courses/<course>/vendor/<Project>/...  third-party code the notebooks import, with its licence
"""
import base64
import collections
import hashlib
import html
import json
import os
import random
import re
import shutil
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content" / "courses"
DIST = ROOT / "dist"


def site_config():
    cfg_file = ROOT / "site.yml"
    return (yaml.safe_load(cfg_file.read_text()) or {}) if cfg_file.exists() else {}


def analytics_tag():
    """Cloudflare Web Analytics beacon, only when site.yml or WAYPOINT_CF_TOKEN sets a token."""
    cfg_file = ROOT / "site.yml"
    cfg = yaml.safe_load(cfg_file.read_text()) or {} if cfg_file.exists() else {}
    token = os.environ.get("WAYPOINT_CF_TOKEN") or ((cfg.get("analytics") or {}).get("cloudflare_token") or "")
    token = str(token).strip()
    if not token:
        return ""
    if not re.fullmatch(r"[0-9a-f]{32}", token):
        raise SystemExit("site.yml analytics.cloudflare_token must be the 32-character hex token Cloudflare shows")
    beacon = json.dumps({"token": token}).replace('"', "&quot;")
    return f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon="{beacon}"></script>'


ANALYTICS = analytics_tag()
HUES = ["blue", "orange", "teal", "violet", "amber", "pink"]
VENDOR_MOUNT = "/opt/PythonRobotics"
# Notebooks import PythonRobotics from ../PythonRobotics; the browser mounts it here.
PATH_REWRITES = [
    ("../PythonRobotics", VENDOR_MOUNT),
]
LOCAL_ONLY_RE = re.compile(r"\b(cvxpy|torch|subprocess|docker)\b|\bros\(|^\s*!", re.M)

MARK = """<svg width="20" height="20" viewBox="0 0 26 26" aria-hidden="true"><circle cx="5" cy="20" r="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M7.5 18 C 12 15, 12 9, 18.5 7.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-dasharray="2.2 2.4" stroke-linecap="round"/><circle cx="21" cy="6" r="3.6" fill="#2e5bff"/></svg>"""
CODE_ICON = '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M6 4.5 1.8 9 6 13.5M12 4.5 16.2 9 12 13.5M10.4 3 7.6 15" fill="none" stroke="#3fb950" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
COPY_ICON = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="5" y="5" width="8.5" height="8.5" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M10.5 3H4a1.5 1.5 0 0 0-1.5 1.5V11" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>'
RESET_ICON = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 4.5V8h3.5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/><path d="M3.3 7.8A5 5 0 1 1 4.6 11.6" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>'
ARROW = '<svg class="arr" width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M2 7h9M7.5 3.5 11 7l-3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'


from urllib.parse import quote

AI_LINKS = [("Ask Claude", "https://claude.ai/new?q="), ("Ask ChatGPT", "https://chatgpt.com/?q=")]
PROMPT_LIMIT = 3500   # characters of prompt text for the copy button
ENCODED_LIMIT = 4000  # characters of the percent-encoded prompt in a link; long links get cut off


ORDINAL_RE = re.compile(r"\b(first|second|third|fourth|last|other)\s+(choice|option|answer)\b", re.I)


def check_quiz(path, questions):
    """Choices are shuffled on the page, so a `why` must name choices by text, never by position."""
    for i, q in enumerate(questions, 1):
        if not 0 <= q["answer"] < len(q["choices"]):
            raise SystemExit(f"{path} question {i}: answer index out of range")
        if ORDINAL_RE.search(q.get("why", "")):
            raise SystemExit(f"{path} question {i}: `why` names a choice by position: {ORDINAL_RE.search(q['why']).group(0)!r}")


def plain(md_text):
    t = re.sub(r"```.*?```", "", md_text, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"^\s*\|?[-:| ]+\|?\s*$", "", t, flags=re.M)
    t = re.sub(r"\*\*|__", "", t)
    t = re.sub(r"[`#>]", "", t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n{2,}", "\n", t).strip()


def tutor_prompt(course, m, L=None, limit=PROMPT_LIMIT):
    head = [f"I am learning the {course['title']} course, module {m['num']} {m['title']}."]
    if L is not None:
        head.append(f"Lesson {m['num']}.{L['index'] + 1:02d}: {L['title']}.")
        if L.get("goal"):
            head.append(f"Goal: {L['goal']}")
        body = "\n".join(plain(c["text"]) for c in L["cells"] if c["type"] == "md")
        code = next((c["code"] for c in L["cells"] if c["type"] == "code" and not c.get("setup")), "")
        code = "\n".join(x for x in code.splitlines() if "sys.path" not in x).strip()
    else:
        head.append(m["summary"])
        body = "Lessons:\n" + "\n".join(f"{m['num']}.{k + 1:02d} {x['title']}" for k, x in enumerate(m["lessons"]))
        code = ""
    ask = (f"Be my tutor for this material. I am a programmer with no {course['title']} background. "
           "Explain from first principles, define every term and symbol the first time you use it, "
           "and use tiny numeric examples before formulas. Ask me what I want to understand first.")
    src = (course.get("credits") or [{}])[0]
    based = f"\n\nThe course builds on {src['name']} ({src['url']})." if src.get("name") and src.get("url") else ""
    tail = f"\n\n{ask}{based}"
    room = limit - len(" ".join(head)) - len(tail) - 60
    if code:
        code = code[: max(0, min(900, room // 3))]
        room -= len(code)
    text = " ".join(head) + "\n\nLesson text (excerpt):\n" + body[: max(0, room)]
    if code:
        text += "\n\nFirst code cell (excerpt):\n" + code
    return text + tail


def ask_links(course, m, L=None):
    prompt = tutor_prompt(course, m, L)
    short, limit = prompt, PROMPT_LIMIT
    q = quote(short, safe="")
    while len(q) > ENCODED_LIMIT and limit > 800:
        limit -= 250
        short = tutor_prompt(course, m, L, limit)
        q = quote(short, safe="")
    links = "".join(f'<a class="btn btn-secondary btn-sm ask-ai" href="{base}{q}" target="_blank" rel="noopener noreferrer">{label}</a>'
                    for label, base in AI_LINKS)
    # Gemini has no documented way to prefill a prompt, so the button also copies it for pasting.
    links += (f'<a class="btn btn-secondary btn-sm ask-ai ask-copy" href="https://gemini.google.com/app?q={q}" target="_blank" '
              f'rel="noopener noreferrer" data-prompt="{esc(prompt)}">Ask Gemini</a>')
    return links


def hue(i):
    return HUES[i % len(HUES)]


def esc(s):
    return html.escape(s, quote=True)


def scrub(text):
    for a, b in PATH_REWRITES:
        text = text.replace(a, b)
    return re.sub(r"(/local)?/home/[A-Za-z0-9_.-]+/[^\s\"'\]\\]*", "<local path>", text)


def slugify(text):
    text = re.sub(r"<.*?>|`", "", text).replace("*", " star")
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "section"


MATH_RE = re.compile(r"(\$\$.+?\$\$|\$[^$\n]+?\$)", re.S)


def md(text, ids=None):
    keep = []

    def stash(m):
        keep.append(m.group(0))
        return f"\x00MATH{len(keep) - 1}\x00"

    protected = MATH_RE.sub(stash, text)
    parts = re.split(r"(`[^`]*`|```.*?```)", protected, flags=re.S)
    parts = [x if x.startswith("`") else re.sub(r"(?<=[^\s*])\*(?=[^\s*])", r"\\*", x) for x in parts]
    # Bare web addresses become links, so they can wrap and be clicked.
    parts = [x if x.startswith("`") else re.sub(r"(?<![<(\"'=\]])\bhttps?://[^\s<>)\]]+?(?=[.,;:]?(?:\s|$|\)))", lambda m: f"<{m.group(0)}>", x) for x in parts]
    out = markdown.markdown("".join(parts), extensions=["tables", "fenced_code", "md_in_html"])
    for i, frag in enumerate(keep):
        out = out.replace(f"\x00MATH{i}\x00", html.escape(frag, quote=False))
    out = out.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    if ids is not None:
        def tag(m):
            level, inner = m.group(1), m.group(2)
            base = slugify(inner)
            slug, n = base, 2
            while slug in ids:
                slug, n = f"{base}-{n}", n + 1
            ids.add(slug)
            return f'<h{level} id="{slug}">{inner}</h{level}>'
        out = re.sub(r"<h([1-3])>(.*?)</h\1>", tag, out)
    return out


def inline(text):
    h = md(text)
    return h[3:-4] if h.startswith("<p>") and h.endswith("</p>") else h


def short_title(t):
    """Sidebar label: drop 'Sample 3:' style prefixes and trailing explanations in brackets."""
    t = re.sub(r"^(Part \w+|Sample \d+|B\d|\d+[a-z]?)[.:]\s*", "", t)
    t = re.split(r"\s+\(|\s+:\s+", t)[0]
    return t.strip()


def heading_text(line):
    return re.sub(r"^#+\s*", "", line).strip()


# ---------------- loading ----------------
def nb_cells(nb_path):
    nb = json.loads(nb_path.read_text())
    cells = []
    for c in nb["cells"]:
        src = scrub("".join(c["source"]))
        meta = c.get("metadata", {}).get("waypoint", {})
        if c["cell_type"] == "markdown":
            cells.append({"type": "md", "text": src})
        elif c["cell_type"] == "code":
            src = "\n".join(l for l in src.splitlines() if not re.match(r"^\s*%", l)).strip("\n")
            text, images = [], []
            for o in c.get("outputs", []):
                if o.get("output_type") == "stream" and o.get("name") == "stdout":
                    text.append(scrub("".join(o["text"])))
                elif o.get("output_type") in ("execute_result", "display_data"):
                    data = o.get("data", {})
                    if "image/png" in data:
                        images.append(data["image/png"])
                    elif "text/plain" in data:
                        text.append(scrub("".join(data["text/plain"])) + "\n")
            cells.append({"type": "code", "code": src, "text": "".join(text), "images": images,
                          "figures": meta.get("figures", []), "setup": bool(meta.get("setup"))})
    return cells


def split_lessons(cells, rule, module_title):
    level, match = rule.get("level", 1), rule.get("match")
    pat = re.compile(r"^" + "#" * level + r" (.+)$")

    def is_split(line):
        m = pat.match(line)
        return bool(m) and (match is None or re.search(match, m.group(1)))

    chunks, cur = [], {"title": None, "cells": []}
    first_h1_seen = False
    for c in cells:
        if c["type"] != "md":
            cur["cells"].append(c)
            continue
        buf = []
        for line in c["text"].splitlines():
            starts = is_split(line)
            if level == 1 and starts and not first_h1_seen:
                first_h1_seen = True       # the notebook title, not a lesson break
                starts = False
                continue
            if starts:
                if buf:
                    cur["cells"].append({"type": "md", "text": "\n".join(buf)})
                    buf = []
                chunks.append(cur)
                cur = {"title": heading_text(line), "cells": []}
                continue
            buf.append(line)
        if buf and "\n".join(buf).strip():
            cur["cells"].append({"type": "md", "text": "\n".join(buf)})
    chunks.append(cur)
    lessons = []
    for ch in chunks:
        if not ch["cells"]:
            continue
        title = ch["title"] or "Overview"
        if level == 2 or ch["title"] is None:
            # A level-1 title left at the top of the first chunk is the notebook title: drop it.
            if ch["cells"] and ch["cells"][0]["type"] == "md":
                ch["cells"][0]["text"] = re.sub(r"^# .*\n?", "", ch["cells"][0]["text"], count=1)
        lessons.append({"title": title, "cells": ch["cells"]})
    return lessons


def _drop_statements(src, pat):
    """Remove the top-level statements whose text matches pat (keeps the rest of a setup cell runnable)."""
    import ast
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return src
    lines = src.splitlines()
    drop = set()
    for node in tree.body:
        seg = "\n".join(lines[node.lineno - 1:node.end_lineno])
        if pat.search(seg):
            drop.update(range(node.lineno - 1, node.end_lineno))
    if not drop:
        return src
    return "\n".join(l for i, l in enumerate(lines) if i not in drop)


def local_only_marks(lessons, vendor_dir, kind, strip=()):
    """Mark code cells that cannot run in the browser, and cells that use names they define.

    strip: packages to drop from the notebook's first (setup) cell in the browser. That cell then shows its
    saved output, a filtered copy runs first, and names it defines stay usable."""
    risky_mods = set()
    if vendor_dir.exists():
        for f in vendor_dir.rglob("*.py"):
            if re.search(r"^\s*(import|from)\s+(cvxpy|torch)\b", f.read_text(errors="ignore"), re.M):
                risky_mods.add(f.stem)
    extra = re.compile(r"\b(" + "|".join(map(re.escape, strip)) + r")\b") if strip else None
    names = set()
    first = True
    for les in lessons:
        for c in les["cells"]:
            if c["type"] != "code":
                continue
            src = c["code"]
            if first and kind != "static":
                first = False
                words = list(strip) + ["cvxpy", "torch"] + sorted(risky_mods)
                pat = re.compile(r"\b(" + "|".join(map(re.escape, words)) + r")\b")
                kept = _drop_statements(src, pat)
                if kept != src:
                    c["browser_setup"] = kept
                    c["local_only"] = True
                    continue
            first = False
            bad = (kind == "static" or bool(LOCAL_ONLY_RE.search(src)) or bool(extra and extra.search(src))
                   or any(re.search(rf"\b{re.escape(m)}\b", src) for m in risky_mods))
            if not bad and names:
                bad = any(re.search(rf"\b{re.escape(n)}\b", src) for n in names)
            if bad and kind != "static":
                names.update(n for n in _names(src)[0] if len(n) > 2)
            c["local_only"] = bad


def minutes_for(cells):
    words = sum(len(c["text"].split()) for c in cells if c["type"] == "md")
    code = sum(1 for c in cells if c["type"] == "code")
    return max(5, round(words / 180 + code * 1.5))


def clean_cells(L):
    """Drop what the lesson page already shows: the notebook's own title, goal and course line, and a markdown
    'Try it' section when module.yml supplies the Try it list."""
    cells = L["cells"]
    first = next((c for c in cells if c["type"] == "md" and c["text"].strip()), None)
    if first is not None and re.match(r"\s*# ", first["text"]):
        paras = re.split(r"\n\s*\n", first["text"].strip())
        keep = [paras[0].split("\n", 1)[1].strip() if "\n" in paras[0] else ""]
        for p in paras[1:]:
            if L.get("goal") and p.lstrip().startswith("**Goal:**"):
                continue
            if re.match(r"\s*Part of the Waypoint course\b", p):
                continue
            keep.append(p)
        first["text"] = "\n\n".join(p for p in keep if p)
    if L.get("try_it"):
        for c in cells:
            if c["type"] == "md":
                c["text"] = re.sub(r"^## Try it[ \t]*\n.*?(?=^#{1,2} |\Z)", "", c["text"], flags=re.M | re.S)
    L["cells"] = [c for c in cells if c["type"] != "md" or c["text"].strip()]


def load_course(cdir):
    course = yaml.safe_load((cdir / "course.yml").read_text())
    course["slug"] = cdir.name
    mods = []
    for i, folder in enumerate(course["modules"]):
        mdir = cdir / "modules" / folder
        meta = yaml.safe_load((mdir / "module.yml").read_text())
        num = folder.split("-", 1)[0]
        mod = {"slug": folder.split("-", 1)[1], "num": num, "index": i, "folder": folder, "dir": mdir, **meta}
        runtime = meta.get("runtime", {"kind": "static"})
        mod["runtime"] = runtime
        lessons = []
        if "lessons" in meta:
            for L in meta["lessons"]:
                cells = nb_cells(mdir / L["notebook"])
                quiz = yaml.safe_load((mdir / L["quiz"]).read_text())["questions"] if L.get("quiz") else []
                check_quiz(mdir / L["quiz"], quiz) if quiz else None
                lessons.append({**L, "cells": cells, "quiz": quiz, "notebook_path": mdir / L["notebook"]})
        else:
            for L in split_lessons(nb_cells(mdir / meta["notebook"]), meta.get("split", {"level": 1}), meta["title"]):
                # Notebook numbering ("3.", "Part 2.") disagrees with the site's lesson numbers.
                L["title"] = re.sub(r"^(Part \w+|\d+[a-z]?)[.:]\s+", "", L["title"])
                L["quiz"] = []
                L["notebook_path"] = mdir / meta["notebook"]
                lessons.append(L)
        seen = set()
        for k, L in enumerate(lessons):
            short = re.split(r"\s+:\s+|\s+\(|:\s", re.sub(r"^(\d+[a-z]?\.|Part \w+[.:]|Sample \d+[.:]|B\d\.)\s*", "", L["title"]))[0]
            base = L.get("slug") or slugify(short)[:40].strip("-")
            slug, n = base, 2
            while slug in seen:
                slug, n = f"{base}-{n}", n + 1
            seen.add(slug)
            L["slug"], L["index"] = slug, k
            L["title"] = re.sub(r"`", "", L["title"])
            clean_cells(L)
            L.setdefault("minutes", minutes_for(L["cells"]))
        local_only_marks(lessons, cdir / "vendor" / "PythonRobotics", runtime.get("kind"), runtime.get("unsupported", []))
        mod["lessons"] = lessons
        mods.append(mod)
    return course, mods


# ---------------- shell ----------------
def page(site, title, depth, desc, crumbs, body, current_mod=None, current_lesson=None, katex=False, runner=False, toc=None, course=None, mods=None):
    up = "../" * depth
    kx = ""
    if katex:
        kx = (f'<link rel="stylesheet" href="{up}assets/katex/katex.min.css">'
              f'<script defer src="{up}assets/katex/katex.min.js"></script>'
              f'<script defer src="{up}assets/katex/auto-render.min.js"></script>')
    rn = (f'<script defer src="{up}assets/hljs/highlight.min.js"></script><script defer src="{up}assets/hljs/python.min.js"></script>'
          f'<script defer src="{up}assets/editor.js"></script><script defer src="{up}assets/runner.js"></script>') if runner else ""
    crumb_html = "".join(
        '<span class="crumb-sep" aria-hidden="true">/</span>' + (f'<a href="{h}">{esc(t)}</a>' if h else f'<span aria-current="page">{esc(t)}</span>')
        for t, h in crumbs)
    side = ""
    if course:
        cpath = f"{up}courses/{course['slug']}/"
        rows = []
        for m in mods:
            is_cur = current_mod is not None and m["folder"] == current_mod["folder"]
            sub = ""
            if is_cur and len(m["lessons"]) > 1:
                sub = '<ol class="side-lessons">' + "".join(
                    f'<li class="{"current" if current_lesson is L else ""}" data-lesson="{course["slug"]}/{m["folder"]}/{L["slug"]}"><a href="{cpath}{m["folder"]}/{L["slug"]}/"{" aria-current=page" if current_lesson is L else ""}>'
                    f'<span class="num">{m["num"]}.{k + 1:02d}</span><span title="{esc(L["title"])}">{esc(short_title(L["title"]))}</span><span class="tick" aria-hidden="true"></span></a></li>'
                    for k, L in enumerate(m["lessons"])) + "</ol>"
            href = f'{cpath}{m["folder"]}/'
            rows.append(f'<li class="hue-{hue(m["index"])}{" current" if is_cur else ""}" data-progress-module="{course["slug"]}/{m["folder"]}" data-total="{len(m["lessons"])}">'
                        f'<a href="{href}"{" aria-current=page" if is_cur and current_lesson is None else ""}><span class="num">{m["num"]}</span><span class="side-title">{esc(m["title"])}</span><span class="dot" aria-hidden="true"></span></a>{sub}</li>')
        cred = "; ".join(f'{esc(c["name"])} by {esc(c["authors"])}, {esc(c["license"])} License' for c in course.get("credits", []))
        side = f"""<p class="label">Course</p>
    <a class="side-course{" current" if current_mod is None and not crumbs[-1][1] and crumbs[-1][0] == course["title"] else ""}" href="{cpath}"><span>{esc(course['title'])}</span><span class="side-count" data-progress-course="{course['slug']}" data-total="{sum(len(x['lessons']) for x in mods)}" data-default="{len(mods)} modules">{len(mods)} modules</span></a>
    <ol class="side-mods">{''.join(rows)}</ol>
    <p class="label">Reference</p>
    <a class="side-link" href="{up}credits/">Credits and licenses</a>
    <a class="side-link" href="{up}contribute/">Write a module</a>
    <p class="side-note">Builds on {cred}.</p>"""
    else:
        side = f"""<p class="label">Courses</p>
    {''.join(f'<a class="side-course" href="{up}courses/{c["slug"]}/"><span>{esc(c["title"])}</span><span class="side-count">{len(ms)} modules</span></a>' for c, ms in site)}
    <p class="label">Reference</p>
    <a class="side-link" href="{up}credits/">Credits and licenses</a>
    <a class="side-link" href="{up}contribute/">Write a module</a>"""
    toc_html = ""
    if toc:
        toc_html = '<nav class="toc" aria-label="On this page"><p class="label">On this page</p><ol>' + "".join(
            f'<li><a href="#{a}">{esc(t)}</a></li>' for t, a in toc) + "</ol></nav>"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>(function(){{var t;try{{t=localStorage.getItem("waypoint.theme")}}catch(e){{}}if(t!=="dark"&&t!=="light")t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.setAttribute("data-theme",t)}})();</script>
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="noai, noimageai">
<link rel="preload" href="{up}assets/fonts/OverusedGrotesk-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/app.css">
{kx}
<script defer src="{up}assets/site.js"></script>
{rn}
{ANALYTICS}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="topbar">
  <a class="brand" href="{up}index.html">{MARK}<span>Waypoint</span></a>
  <nav class="crumbs" aria-label="Breadcrumb">{crumb_html}</nav>
  <button class="theme-toggle" type="button" aria-label="Dark mode" aria-pressed="false" title="Dark or light mode"><svg class="i-moon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg><svg class="i-sun" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>
  <button class="side-toggle" type="button" aria-expanded="false" aria-controls="sidebar">Menu</button>
</header>
<div class="shell">
  <aside class="sidebar" id="sidebar" aria-label="Navigation">
    {side}
  </aside>
  <main id="main" class="main">
    <div class="main-inner{" with-toc" if toc else ""}">
      <div class="content">{body}</div>
      {toc_html}
    </div>
  </main>
</div>
</body>
</html>
"""


def tags(*items):
    return '<span class="tags">' + "".join(f"<span>{esc(str(x))}</span>" for x in items if x) + "</span>"


def code_count(L):
    return sum(1 for c in L["cells"] if c["type"] == "code" and not c.get("setup"))


# ---------------- pages ----------------
def catalog_page(site):
    cards = "".join(
        f'<a class="mod-card hue-{hue(i)}" href="courses/{c["slug"]}/" data-progress-course="{c["slug"]}" data-total="{sum(len(m["lessons"]) for m in ms)}"><span class="num">{i + 1:02d}</span><span class="mod-card-text">'
        f'<span class="mod-card-title">{esc(c["title"])}</span><span class="mod-card-sum">{esc(c["summary"])}</span>'
        f'{tags(f"{len(ms)} modules", f"{sum(len(m["lessons"]) for m in ms)} lessons", c.get("level"))}<span class="progress"><span class="bar"><i></i></span><span class="ptext"></span></span></span>{ARROW}</a>'
        for i, (c, ms) in enumerate(site))
    body = f"""<section class="card intro">
      <h1 class="title-mono">Courses</h1>
      <p>Learn by reading one idea, running its code on the page, and checking yourself. Every course is a folder of notebooks, so anyone can add a module.</p>
    </section>
    <section class="card"><p class="label">Courses</p><div class="mod-grid two">{cards}</div></section>"""
    return page(site, "Waypoint", 0, "Courses built from notebooks you run on the page.", [("Courses", None)], body)


def course_page(site, course, mods):
    grid = "".join(
        f'<a class="mod-card hue-{hue(m["index"])}" href="{m["folder"]}/" data-progress-module="{course["slug"]}/{m["folder"]}" data-total="{len(m["lessons"])}">'
        f'<span class="num">{m["num"]}</span><span class="mod-card-text"><span class="mod-card-title">{esc(m["title"])}</span>'
        f'{tags(f"{len(m["lessons"])} lessons")}<span class="progress"><span class="bar"><i></i></span><span class="ptext"></span></span></span>{ARROW}</a>'
        for m in mods)
    full = []
    for m in mods:
        rows = "".join(
            f'<li data-lesson="{course["slug"]}/{m["folder"]}/{L["slug"]}"><a href="{m["folder"]}/{L["slug"]}/"><span class="num">{m["num"]}.{k + 1:02d}</span>{ARROW}<span>{esc(L["title"])}</span>'
            f'{tags(f"{len(L["quiz"])} questions") if L["quiz"] else ""}<span class="tick" aria-hidden="true"></span></a></li>'
            for k, L in enumerate(m["lessons"]))
        full.append(f"""<section class="card mod-block hue-{hue(m['index'])}" data-progress-module="{course['slug']}/{m['folder']}" data-total="{len(m['lessons'])}">
          <a class="mod-head" href="{m['folder']}/"><span class="num boxed">{m['num']}</span><span><span class="mod-head-title">{esc(m['title'])}</span><span class="mod-head-sum">{esc(m['summary'])}</span></span><span class="progress"><span class="bar"><i></i></span><span class="ptext">{len(m['lessons'])} lessons</span></span></a>
          <ol class="lesson-rows">{rows}</ol>
        </section>""")
    total_l = sum(len(m["lessons"]) for m in mods)
    body = f"""<section class="card intro">
      <h1 class="title-mono">{esc(course['title'])}</h1>
      <p>{esc(course['summary'])}</p>
      <p class="facts"><span>{len(mods)} modules</span><span>{total_l} lessons</span><span>{esc(course.get('level', ''))}</span></p>
      <div class="course-progress" data-progress-course="{course['slug']}" data-total="{total_l}">
        <span class="progress big"><span class="bar"><i></i></span><span class="ptext">0 of {total_l} lessons done</span></span>
        <button type="button" class="text-button progress-reset">Reset my progress</button>
      </div>
    </section>
    <section class="card"><p class="label">Curriculum structure</p><div class="mod-grid">{grid}</div></section>
    <p class="divider-label"><span>Full curriculum</span></p>
    {''.join(full)}"""
    return page(site, f"{course['title']} | Waypoint", 2, course["summary"], [(course["title"], None)], body, course=course, mods=mods)


def module_page(site, course, mods, m):
    rows = "".join(
        f'<li data-lesson="{course["slug"]}/{m["folder"]}/{L["slug"]}"><a href="{L["slug"]}/"><span class="num">{m["num"]}.{k + 1:02d}</span>{ARROW}<span>{esc(L["title"])}</span>'
        f'{tags(f"{L["minutes"]} min")}<span class="tick" aria-hidden="true"></span></a></li>'
        for k, L in enumerate(m["lessons"]))
    nb = m.get("notebook")
    dl = f'<a class="btn btn-secondary btn-sm" href="notebook.ipynb" download>Download notebook</a>' if nb else ""
    body = f"""<section class="card intro hue-{hue(m['index'])}">
      <p class="label"><span class="num boxed">{m['num']}</span> Module {m['num']} of {mods[-1]['num']}</p>
      <h1 class="lesson-title">{esc(m['title'])}</h1>
      <p class="lesson-goal">{esc(m['summary'])}</p>
      <div class="course-progress" data-progress-module="{course['slug']}/{m['folder']}" data-total="{len(m['lessons'])}">
        <span class="progress big"><span class="bar"><i></i></span><span class="ptext">0 of {len(m['lessons'])} lessons done</span></span>
      </div>
      <div class="module-actions"><a class="btn btn-primary btn-sm" href="{m['lessons'][0]['slug']}/">Start lesson {m['num']}.01</a>{dl}{ask_links(course, m)}</div>
    </section>
    <section class="card mod-block hue-{hue(m['index'])}"><ol class="lesson-rows single">{rows}</ol></section>"""
    return page(site, f"{m['num']} {m['title']} | {course['title']} | Waypoint", 3, m["summary"],
                [(course["title"], "../"), (f"{m['num']} {m['title']}", None)], body, current_mod=m, course=course, mods=mods)


def cell_html(c, n, img_dir_rel, img_names, scratch=False):
    out = ""
    if c.get("text", "").strip():
        out += f'<pre class="out-text">{esc(c["text"].rstrip())}</pre>'
    figs = c.get("figures", [])
    for k, name in enumerate(img_names):
        alt = figs[k]["alt"] if k < len(figs) else "Plot drawn by this cell"
        out += f'<img src="{img_dir_rel}{name}" alt="{esc(alt)}" loading="lazy">'
    if not out:
        out = '<p class="out-empty">Output appears here when you run the cell.</p>'
    caps = "".join(f'<p class="cell-caption">{esc(f["caption"])}</p>' for f in figs)
    alts = "\u241e".join(esc(f["alt"]) for f in figs)
    label = "Your turn" if scratch else f"Cell {n}"
    code = c["code"].rstrip()
    wide = max((len(x) for x in code.splitlines()), default=0) > 58 or scratch
    local = c.get("local_only")
    gutter = "".join(f"<span>{k}</span>" for k in range(1, code.count(chr(10)) + 2))
    run_btn = ('<span class="ed-local" title="This cell needs a package that does not run in the browser">Runs locally</span>' if local
               else '<button type="button" class="btn btn-run btn-xs cell-run">Run</button>')
    return f"""<div class="cell{' cell-scratch' if scratch else ''}{' stacked' if wide else ''}{' local-only' if local else ''}" data-alts="{alts}">
          <div class="cell-code editor">
            <div class="ed-title">{CODE_ICON}<span>Code</span><span class="ed-name">{label}</span></div>
            <div class="ed-toolbar">
              <span class="ed-lang">Python3</span><span class="ed-state" aria-live="polite">Original</span>
              <span class="ed-tools">
                <button type="button" class="ed-icon cell-copy" title="Copy code" aria-label="Copy code">{COPY_ICON}</button>
                <button type="button" class="ed-icon cell-reset" title="Put back the original code" aria-label="Put back the original code">{RESET_ICON}</button>
                {run_btn}
              </span>
            </div>
            <div class="ed-body">
              <div class="ed-gutter" aria-hidden="true">{gutter}</div>
              <div class="ed-scroll"><div class="ed-area">
                <pre class="ed-hl" aria-hidden="true"><code>{esc(code)}</code></pre>
                <textarea spellcheck="false" autocapitalize="off" autocomplete="off" wrap="off" aria-label="{label}, Python code. Shift and Enter runs it. Press Escape, then Tab, to leave the editor.">{esc(code)}</textarea>
              </div></div>
            </div>
          </div>
          <div class="cell-output" aria-live="polite">
            <p class="out-label">{'Saved output' if local else 'Output'}</p>
            <div class="out-body">{out}</div>
            {caps}
          </div>
        </div>"""


def _names(src):
    """Names a cell defines and names it uses, from its syntax tree."""
    import ast
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set(), set()
    defined, used = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                defined.add((a.asname or a.name).split(".")[0])
        elif isinstance(node, ast.Name):
            (defined if isinstance(node.ctx, ast.Store) else used).add(node.id)
    return defined, used


def prelude_for(m, L):
    """Earlier cells this lesson needs: each earlier cell that defines a name the lesson uses, followed back."""
    if not m.get("notebook"):
        return []        # one notebook per lesson: lessons do not share state
    earlier = []
    for E in m["lessons"]:
        if E is L:
            break
        earlier += [c for c in E["cells"] if c["type"] == "code" and (not c.get("local_only") or c.get("browser_setup"))]
    if earlier and earlier[0].get("browser_setup"):
        earlier[0] = {**earlier[0], "code": earlier[0]["browser_setup"]}
    if not earlier:
        return []
    need = set()
    own = set()
    for c in L["cells"]:
        if c["type"] == "code":
            d, u = _names(c["code"])
            need |= u - own
            own |= d
    picked = []
    for c in reversed(earlier[1:]):
        d, u = _names(c["code"])
        if d & need:
            picked.append(c["code"])
            need = (need - d) | u
    return [earlier[0]["code"]] + list(reversed(picked))


PINNED_RE = re.compile(r"^(all|both|none|neither)\b.*\b(above|them|these|those|options)\b", re.I)


def shuffle_quiz(key, questions):
    """Return (question, answer index) per question with the choices in a seeded order, so file order does not
    leak the answer. Each right answer takes the slot used least so far in the quiz (ties broken by seed),
    never the slot of the question before or after it."""
    def rng_for(tag):
        return random.Random(int(hashlib.sha1(f"{key}/{tag}".encode()).hexdigest()[:12], 16))

    pinned = {qi for qi, q in enumerate(questions) if any(PINNED_RE.match(str(c).strip()) for c in q["choices"])}
    slot_of = {qi: questions[qi]["answer"] for qi in pinned}
    counts = collections.Counter(slot_of.values())
    rng = rng_for("targets")
    prev = None
    for qi, q in enumerate(questions):
        if qi in pinned:
            prev = slot_of[qi]
            continue
        avoid = {prev, slot_of.get(qi + 1)}
        allowed = [k for k in range(len(q["choices"])) if k not in avoid] or list(range(len(q["choices"])))
        low = min(counts[k] for k in allowed)
        slot = rng.choice([k for k in allowed if counts[k] == low])
        slot_of[qi] = prev = slot
        counts[slot] += 1
    out = []
    for qi, q in enumerate(questions):
        if qi in pinned:
            out.append((q, q["answer"]))
            continue
        slot, right = slot_of[qi], q["answer"]
        choices = list(q["choices"])
        others = [c for i, c in enumerate(choices) if i != right]
        rng_for(f"q{qi}").shuffle(others)
        out.append(({**q, "choices": others[:slot] + [choices[right]] + others[slot:]}, slot))
    return out


def lesson_page(site, course, mods, m, L, img_out):
    k = L["index"]
    ids = set()
    parts, n, hidden = [], 0, []
    img_out.mkdir(parents=True, exist_ok=True)
    for c in L["cells"]:
        if c["type"] == "md":
            text, log = c["text"], None
            lm = re.search(r"^#{2,3} My log[ \t]*\n(.*?)(?=^#{1,3} |\Z)", text, flags=re.M | re.S)
            if lm and "|" not in lm.group(1):
                lm = None
            if lm:
                text, log = text[:lm.start()] + text[lm.end():], lm.group(1)
            if text.strip():
                parts.append(f'<div class="prose">{md(text, ids)}</div>')
            if log is not None:
                rows = [r.strip().strip("|").split("|")[0].strip() for r in log.splitlines() if r.strip().startswith("|")]
                rows = [r for r in rows if r and r != "Question" and not set(r) <= set("-: ")]
                key = f'{course["slug"]}/{m["folder"]}/{L["slug"]}'
                fields = "".join(
                    f'<label class="log-field"><span>{esc(r)}</span><textarea rows="2" data-key="{esc(key)}/{k}"></textarea></label>'
                    for k, r in enumerate(rows))
                parts.append(f'<section class="my-log"><h3 id="my-log">My log</h3><p class="log-note">Saved in this browser only.</p>{fields}</section>')
            continue
        if c.get("setup"):
            hidden.append(c["code"])
            continue
        names = []
        for b64 in c.get("images", []):
            raw = base64.b64decode(b64)
            name = hashlib.sha1(raw).hexdigest()[:12] + ".png"
            (img_out / name).write_bytes(raw)
            names.append(name)
        n += 1
        parts.append(cell_html(c, n, "img/", names))
    toc = [(html.unescape(re.sub(r"<.*?>", "", inner)), hid) for hid, inner in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', "".join(parts))]
    if not toc:
        toc = [(html.unescape(re.sub(r"<.*?>", "", inner)), hid) for hid, inner in re.findall(r'<h3 id="([^"]+)">(.*?)</h3>', "".join(parts))]
    toc = [t for t in toc if t[1] != "my-log" and not t[0].startswith("My log")]
    seen_toc = set()
    toc = [t for t in toc if not (t[0] in seen_toc or seen_toc.add(t[0]))]
    rt = m["runtime"]
    try_html = ""
    if L.get("try_it"):
        scratch = cell_html({"code": "# Your turn. Cells above run first, so their variables exist here.\n"
                                     "# Try an idea from the list, then press Run (or Shift and Enter).\n", "text": ""}, 0, "", [], scratch=True)
        try_html = f'<section class="try" id="try" aria-labelledby="try-h"><h2 id="try-h">Try it</h2><ol>{"".join(f"<li>{md(x)}</li>" for x in L["try_it"])}</ol>{scratch}</section>'
        if "Try it" not in {t[0] for t in toc}:
            toc.append(("Try it", "try"))
    quiz_html = ""
    if L["quiz"]:
        qs = []
        shuffled = shuffle_quiz(f'{course["slug"]}/{m["folder"]}/{L["slug"]}', L["quiz"])
        for qi, (q, answer) in enumerate(shuffled):
            choices = "".join(
                f'<label class="choice"><input type="radio" name="q{qi}" value="{ci}"><span class="ctext">{inline(ch)}</span></label>'
                for ci, ch in enumerate(q["choices"]))
            qs.append(f"""<fieldset class="q" data-answer="{answer}">
          <legend><span class="qn">{qi + 1}</span><span class="qtext">{inline(q['q'])}</span></legend>
          <div class="choices">{choices}</div>
          <div class="q-actions"><button type="button" class="btn btn-primary btn-sm q-check" disabled>Check answer</button><button type="button" class="text-button q-retry" title="Clear this question. Your score keeps your first answer." hidden>Try again</button><p class="q-feedback" role="status"></p></div>
          <div class="q-why" hidden>{md(q['why'])}</div>
        </fieldset>""")
        quiz_html = f'<section class="quiz" id="quiz" aria-labelledby="quiz-h" data-module="{course["slug"]}/{m["folder"]}/{L["slug"]}"><div class="quiz-head"><h2 id="quiz-h">Check yourself</h2><p class="quiz-score" aria-live="polite"></p></div>{"".join(qs)}</section>'
        toc.append(("Check yourself", "quiz"))
    used = f'<p class="used-later">{inline(L["used_later"])}</p>' if L.get("used_later") else ""

    config = {"kind": rt.get("kind"), "packages": rt.get("packages", []), "micropip": rt.get("micropip", []),
              "vendor": f"../../_runtime/{m['folder']}.json" if rt.get("vendor") else None,
              "mount": VENDOR_MOUNT, "setup": "\n\n".join(hidden + [c["browser_setup"] for c in L["cells"] if c.get("browser_setup")]),
              "prelude": prelude_for(m, L)}
    prev_l = m["lessons"][k - 1] if k > 0 else None
    next_l = m["lessons"][k + 1] if k + 1 < len(m["lessons"]) else None
    nxt_mod = mods[m["index"] + 1] if m["index"] + 1 < len(mods) else None
    pager = '<nav class="pager" aria-label="Lesson navigation">'
    pager += (f'<a class="pager-prev" href="../{prev_l["slug"]}/"><span class="label">Previous</span><span>{m["num"]}.{k:02d} {esc(prev_l["title"])}</span></a>' if prev_l else '<span></span>')
    if next_l:
        pager += f'<a class="pager-next" href="../{next_l["slug"]}/"><span class="label">Next</span><span>{m["num"]}.{k + 2:02d} {esc(next_l["title"])}</span></a>'
    elif nxt_mod:
        pager += f'<a class="pager-next" href="../../{nxt_mod["folder"]}/"><span class="label">Next module</span><span>{nxt_mod["num"]} {esc(nxt_mod["title"])}</span></a>'
    else:
        pager += '<a class="pager-next" href="../../"><span class="label">Done</span><span>Back to the course</span></a>'
    pager += "</nav>"
    runnable = rt.get("kind") == "pyodide" and any(c["type"] == "code" and not c.get("local_only") and not c.get("setup") for c in L["cells"])
    status = ('<p class="py-status" data-state="idle" aria-live="polite">Python loads on first run.</p>' if runnable
              else f'<p class="py-status" data-state="off">{esc(rt.get("reason", "Shows saved output."))}</p>')
    actions = ('<button type="button" class="text-button py-reset">Restart Python</button>'
               '<button type="button" class="btn btn-primary btn-sm run-all">Run all</button>') if runnable else ""
    goal = L.get("goal") or ""
    body = f"""<div class="card lesson hue-{hue(m['index'])}">
      <header class="lesson-head">
        <p class="label"><span class="num boxed">{m['num']}.{k + 1:02d}</span> {esc(m['title'])}, lesson {k + 1} of {len(m['lessons'])}</p>
        <h1 class="lesson-title">{esc(L['title'])}</h1>
        {f'<p class="lesson-goal">{esc(goal)}</p>' if goal else ''}
        <div class="module-bar">
          {tags(f"{L['minutes']} min", f"{len(L['quiz'])} questions" if L['quiz'] else None)}
          {status}
          <span class="bar-actions">{actions}<a class="btn btn-secondary btn-sm" href="notebook.ipynb" download>{"Module notebook" if m.get("notebook") else "Notebook"}</a>{ask_links(course, m, L)}<button type="button" class="btn btn-secondary btn-sm mark-done" data-lesson="{course['slug']}/{m['folder']}/{L['slug']}" aria-pressed="false">Mark as done</button></span>
        </div>
      </header>
      <script type="application/json" id="py-config">{json.dumps(config).replace("</", "<\\/")}</script>
      {''.join(parts)}
      {try_html}
      {quiz_html}
      {used}
      <div class="lesson-done"><p>Finished this lesson?</p><button type="button" class="btn btn-primary btn-sm mark-done" data-lesson="{course['slug']}/{m['folder']}/{L['slug']}" aria-pressed="false">Mark as done</button></div>
    </div>
    {pager}"""
    return page(site, f"{m['num']}.{k + 1:02d} {L['title']} | {course['title']} | Waypoint", 4, goal or m["summary"],
                [(course["title"], "../../"), (f"{m['num']} {m['title']}", "../"), (L["title"], None)], body,
                current_mod=m, current_lesson=L, katex=True, runner=runnable, toc=toc, course=course, mods=mods)


def credits_page(site):
    rows, lic = [], []
    for c, _ in site:
        for cr in c.get("credits", []):
            text = (CONTENT / c["slug"] / cr["license_file"]).read_text()
            lic.append(f'<h2>{esc(cr["name"])}</h2><p><a href="{esc(cr["url"])}">{esc(cr["name"])}</a> by {esc(cr["authors"])}, {esc(cr["license"])} License. Used in the {esc(c["title"])} course: {esc(cr["used_for"])} Vendored files are unchanged, apart from machine paths in the notebooks.</p><pre class="license"><code>{esc(text)}</code></pre>')
    body = f"""<section class="card prose-card">
      <h1 class="lesson-title">Credits and licenses</h1>
      <div class="prose">
        <p>Lessons, quizzes and figures are written for Waypoint and shared under CC BY 4.0. Waypoint's own code is MIT. Code and samples from other projects keep their own licences, listed here and in <a href="../LICENSE-THIRD-PARTY.txt">LICENSE-THIRD-PARTY.txt</a>. Waypoint is not affiliated with or endorsed by these projects.</p>
        {''.join(lic)}
        <h2>Fonts and tools</h2>
        <div class="table-wrap"><table>
          <thead><tr><th>Part</th><th>Use</th><th>License</th></tr></thead>
          <tbody>
            <tr><td>Overused Grotesk, by Bao Nguyen (RandomMaerks)</td><td>Body text</td><td>SIL Open Font License 1.1 (<a href="../assets/fonts/OFL-OverusedGrotesk.txt">license</a>)</td></tr>
            <tr><td>Newsreader, by Production Type</td><td>Titles and headings</td><td>SIL Open Font License 1.1 (<a href="../assets/fonts/OFL-Newsreader.txt">license</a>)</td></tr>
            <tr><td>IBM Plex Mono, by IBM</td><td>Labels and numbers</td><td>SIL Open Font License 1.1 (<a href="../assets/fonts/OFL-IBMPlexMono.txt">license</a>)</td></tr>
            <tr><td>JetBrains Mono, by JetBrains</td><td>The code editor</td><td>SIL Open Font License 1.1 (<a href="../assets/fonts/OFL-JetBrainsMono.txt">license</a>)</td></tr>
            <tr><td>Host Grotesk, by the Host Grotesk Project Authors</td><td>Labels inside some saved figures</td><td>SIL Open Font License 1.1 (<a href="../assets/fonts/OFL-HostGrotesk.txt">license</a>)</td></tr>
            <tr><td>KaTeX</td><td>Formulas</td><td>MIT (<a href="../assets/katex/LICENSE">LICENSE</a>)</td></tr>
            <tr><td>highlight.js</td><td>Python syntax colours</td><td>BSD 3-Clause (<a href="../assets/hljs/LICENSE">LICENSE</a>)</td></tr>
            <tr><td>Pyodide</td><td>Runs Python in the page, loaded from cdn.jsdelivr.net</td><td>Mozilla Public License 2.0</td></tr>
          </tbody>
        </table></div>
      </div>
    </section>"""
    return page(site, "Credits and licenses | Waypoint", 1, "Sources and licenses used by Waypoint.", [("Credits", None)], body)


def contribute_page(site):
    text = (ROOT / "CONTRIBUTING.md").read_text()
    body = f'<section class="card prose-card"><div class="prose">{md(text, set())}</div></section>'
    return page(site, "Write a module | Waypoint", 1, "How to add a course or a module to Waypoint.", [("Write a module", None)], body, katex=False)


def vendor_bundle(cdir, tops):
    files = {}
    base = cdir / "vendor" / "PythonRobotics"
    for top in tops:
        for f in (base / top).rglob("*"):
            if f.is_file():
                rel = str(f.relative_to(base))
                if f.suffix == ".npy":
                    files[rel] = {"b64": base64.b64encode(f.read_bytes()).decode()}
                else:
                    files[rel] = {"text": f.read_text(errors="ignore")}
    return files


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def scrub_local(text):
    return re.sub(r"(/local)?/home/[A-Za-z0-9_.-]+/[^\s\"'\]\\]*", "<local path>", text)


STDLIB = set(getattr(__import__("sys"), "stdlib_module_names", ())) | {
    "abc", "ast", "bisect", "collections", "copy", "csv", "dataclasses", "datetime", "enum", "functools", "hashlib",
    "heapq", "io", "itertools", "json", "math", "os", "pathlib", "pickle", "queue", "random", "re", "sqlite3", "string",
    "struct", "subprocess", "sys", "threading", "time", "typing", "uuid", "warnings", "zlib", "__future__", "concurrent",
    "contextlib", "decimal", "fractions", "glob", "logging", "operator", "statistics", "textwrap", "unittest", "heapq"}
PIP_NAMES = {"sklearn": "scikit-learn", "cv2": "opencv-python", "yaml": "pyyaml", "PIL": "pillow"}
ROS_NAMES = {"rclpy", "launch", "launch_ros", "launch_testing", "sensor_msgs", "nav_msgs", "tf2_ros"}
IMPORT_RE = re.compile(r"^\s*(?:import|from)\s+([A-Za-z_][\w]*)", re.M)


def run_locally_note(nb, m, course_dir):
    """First cell of a downloaded notebook: the packages its code needs, and the PythonRobotics clone only when used."""
    code = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    local_names = {"utils", "show_animation"}
    vendor = course_dir / "vendor" / "PythonRobotics"
    if vendor.exists():
        local_names |= {p.name for p in vendor.iterdir() if p.is_dir()} | {p.stem for p in vendor.rglob("*.py")}
    found = {n for n in IMPORT_RE.findall(code) if n not in STDLIB and n not in local_names}
    rt = m["runtime"]
    pkgs = set(rt.get("packages", [])) | set(rt.get("micropip", [])) | {PIP_NAMES.get(n, n) for n in found}
    pkgs -= STDLIB
    ros = {p for p in pkgs if p in ROS_NAMES or p.startswith(("ament", "rcl", "std_msgs", "geometry_msgs"))}
    names = ", ".join([f"`{p}`" for p in sorted(pkgs - ros)] + (["ROS 2"] if ros else []))
    note = "**Run this notebook on your computer.** You need Python 3" + (f" with {names}." if names else ".")
    if "docker" in code.lower() or rt.get("kind") == "static":
        note += " Some cells start other programs (for example Docker) and only run on your own machine."
    if "PythonRobotics" in code:
        note += (" Clone [PythonRobotics](https://github.com/AtsushiSakai/PythonRobotics) next to this notebook's "
                 "folder, or change the `../PythonRobotics` path in the setup cell to where you cloned it.")
    return note


def scrub_notebook(src, dst, m=None, course_dir=None):
    nb = json.loads(src.read_text())
    for c in nb["cells"]:
        c["source"] = scrub_local("".join(c["source"]))
        for o in c.get("outputs", []):
            if "text" in o:
                o["text"] = scrub_local("".join(o["text"]))
    nb.setdefault("metadata", {})["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    note = run_locally_note(nb, m, course_dir)
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": note})
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(scrub_local(json.dumps(nb, indent=1, ensure_ascii=False)))


def main():
    site = []
    for cdir in sorted(p for p in CONTENT.iterdir() if (p / "course.yml").exists()):
        site.append(load_course(cdir))
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(ROOT / "assets", DIST / "assets")
    shutil.copy(ROOT / "_build" / "third_party" / "LICENSE-THIRD-PARTY.txt", DIST / "LICENSE-THIRD-PARTY.txt")
    base_url = site_config().get("base_url")
    for name in ("robots.txt", "_headers"):
        shutil.copy(ROOT / "_build" / "static" / name, DIST / name)
    write(DIST / "index.html", catalog_page(site))
    write(DIST / "credits" / "index.html", credits_page(site))
    write(DIST / "contribute" / "index.html", contribute_page(site))
    report = []
    for course, mods in site:
        cdir = CONTENT / course["slug"]
        out = DIST / "courses" / course["slug"]
        write(out / "index.html", course_page(site, course, mods))
        for m in mods:
            mout = out / m["folder"]
            write(mout / "index.html", module_page(site, course, mods, m))
            if m["runtime"].get("vendor"):
                write(out / "_runtime" / f"{m['folder']}.json", json.dumps(vendor_bundle(cdir, m["runtime"]["vendor"])))
            if m.get("notebook"):
                scrub_notebook(m["dir"] / m["notebook"], mout / "notebook.ipynb", m, cdir)
            for L in m["lessons"]:
                lout = mout / L["slug"]
                write(lout / "index.html", lesson_page(site, course, mods, m, L, lout / "img"))
                scrub_notebook(L["notebook_path"], lout / "notebook.ipynb", m, cdir)
                local = sum(1 for c in L["cells"] if c["type"] == "code" and c.get("local_only"))
                report.append(f"{m['num']}.{L['index'] + 1:02d} {L['slug']:40} cells={code_count(L):3} local={local:3} prelude={len(prelude_for(m, L)):3}")
    (ROOT / "_build" / "lessons.txt").write_text("\n".join(report) + "\n")
    if base_url:
        root = str(base_url).rstrip("/")
        rels = sorted(p.parent.relative_to(DIST).as_posix() for p in DIST.rglob("index.html"))
        urls = ["/" if r == "." else f"/{r}/" for r in rels]
        body = "".join(f"  <url><loc>{html.escape(root + u)}</loc></url>\n" for u in urls)
        write(DIST / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "</urlset>\n")
    print("built", sum(1 for _ in DIST.rglob("*.html")), "html files,", len(report), "lessons")


if __name__ == "__main__":
    main()

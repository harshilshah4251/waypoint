"""Check a course for copied text, banned names, look-alike titles and images of unknown origin.

Usage:
  check_copying.py <course-folder> [--sources DIR]... [--guard FILE] [--words N] [--json OUT]

--sources  A folder of source texts (.md, .txt, .html, .py, .ipynb). Each top-level
           entry (file or folder) is one source, named after it. Keep copyrighted
           texts outside the repo.
--guard    A YAML file, kept outside git (see .copyguard/README.md), with:
             banned_phrases: [names and terms that must not appear]
             inspiration_titles: [titles from courses used as a topic checklist]
             credited_sources: [source names whose license allows reuse and that course.yml credits]
             images_ok: [image paths, relative to the course folder, whose origin is known]
--words    Shortest shared word run that counts as copied (default 10).

Exit status is 1 when any FAIL is found.
"""
import argparse
import difflib
import html
import json
import re
import sys
from pathlib import Path

import yaml

WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
IMG_REF = re.compile(r"!\[[^\]]*\]\(([^)\s]+)|<img[^>]+src=[\"']([^\"']+)", re.I)
IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}
TEXT_EXT = {".md", ".txt", ".html", ".htm", ".py", ".rst", ".ipynb"}
TAG = re.compile(r"<[^>]+>")


def words(text):
    return WORD.findall(html.unescape(TAG.sub(" ", text)).lower())


def notebook_text(path):
    nb = json.loads(path.read_text())
    return "\n".join("".join(c.get("source", "")) for c in nb.get("cells", []))


def file_text(path):
    if path.suffix == ".ipynb":
        return notebook_text(path)
    return path.read_text(errors="ignore")


def yaml_strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from yaml_strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from yaml_strings(v)


def course_files(course):
    """Yield (relative path, text) for every course file a reader sees."""
    for p in sorted(course.rglob("*")):
        if "vendor" in p.relative_to(course).parts or not p.is_file():
            continue
        rel = str(p.relative_to(course))
        if p.suffix == ".ipynb":
            yield rel, notebook_text(p)
        elif p.suffix in {".yml", ".yaml"}:
            yield rel, "\n".join(yaml_strings(yaml.safe_load(p.read_text()) or {}))
        elif p.suffix in {".md", ".txt"}:
            yield rel, p.read_text()


def load_sources(dirs, n):
    """Map each n-word run to the set of sources that contain it."""
    index = {}
    for d in dirs:
        for entry in sorted(Path(d).iterdir()):
            files = [entry] if entry.is_file() else sorted(entry.rglob("*"))
            name = entry.stem if entry.is_file() else entry.name
            for f in files:
                if f.is_file() and f.suffix.lower() in TEXT_EXT:
                    w = words(file_text(f))
                    for i in range(len(w) - n + 1):
                        index.setdefault(" ".join(w[i:i + n]), set()).add(name)
    return index


def shared_runs(w, index, n):
    """Return (start, end, sources) for each maximal run of words shared with a source."""
    hits = [index.get(" ".join(w[i:i + n])) for i in range(len(w) - n + 1)]
    runs, i = [], 0
    while i < len(hits):
        if not hits[i]:
            i += 1
            continue
        j, names = i, set(hits[i])
        while j + 1 < len(hits) and hits[j + 1]:
            j += 1
            names |= hits[j]
        runs.append((i, j + n, names))
        i = j + 1
    return runs


def titles(course):
    """Yield (where, title) for the course, module and lesson titles."""
    for p in sorted(course.rglob("*.yml")):
        if "vendor" in p.parts:
            continue
        data = yaml.safe_load(p.read_text()) or {}
        if isinstance(data, dict) and data.get("title"):
            yield str(p.relative_to(course)), data["title"]
        for lesson in data.get("lessons", []) if isinstance(data, dict) else []:
            if isinstance(lesson, dict) and lesson.get("title"):
                yield str(p.relative_to(course)), lesson["title"]
            if isinstance(lesson, dict) and lesson.get("slug"):
                # Slugs show in URLs, so they are checked like titles (letter prefix dropped).
                yield str(p.relative_to(course)), re.sub(r"^[a-z]-", "", lesson["slug"]).replace("-", " ")


def norm_title(t):
    return " ".join(words(t))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course")
    ap.add_argument("--sources", action="append", default=[])
    ap.add_argument("--guard")
    ap.add_argument("--words", type=int, default=10)
    ap.add_argument("--json")
    a = ap.parse_args()

    course = Path(a.course)
    guard = yaml.safe_load(Path(a.guard).read_text()) if a.guard else {}
    credited = set(guard.get("credited_sources") or [])
    findings = []

    def add(level, kind, where, detail):
        findings.append({"level": level, "kind": kind, "where": where, "detail": detail})

    files = list(course_files(course))

    for phrase in guard.get("banned_phrases") or []:
        pat = re.compile(r"\b" + r"\s+".join(map(re.escape, phrase.split())) + r"\b", re.I)
        for rel, text in files:
            for m in pat.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                add("FAIL", "banned phrase", f"{rel}:{line}", phrase)

    inspo = [(t, norm_title(t)) for t in guard.get("inspiration_titles") or []]
    for where, title in titles(course):
        ours = norm_title(title)
        for theirs, theirs_n in inspo:
            ratio = difflib.SequenceMatcher(None, ours, theirs_n).ratio()
            if ratio >= 0.75 or (theirs_n and theirs_n in ours):
                add("FAIL", "title like inspiration", where, f"'{title}' ~ '{theirs}' ({ratio:.2f})")

    if a.sources:
        index = load_sources(a.sources, a.words)
        for rel, text in files:
            w = words(text)
            for start, end, names in shared_runs(w, index, a.words):
                level = "INFO" if names <= credited else "FAIL"
                add(level, "shared text", rel,
                    f"{end - start} words from {', '.join(sorted(names))}: \"{' '.join(w[start:end])[:160]}\"")

    ok_images = set(guard.get("images_ok") or [])
    for p in sorted(course.rglob("*")):
        rel = str(p.relative_to(course))
        if p.suffix.lower() in IMG_EXT and "vendor" not in p.relative_to(course).parts and rel not in ok_images:
            add("FAIL", "image file", rel, "origin not recorded in images_ok")
    for rel, text in files:
        for m in IMG_REF.finditer(text):
            add("FAIL", "image reference", rel, m.group(1) or m.group(2))
    for nb in course.rglob("*.ipynb"):
        if "vendor" in nb.parts:
            continue
        for i, cell in enumerate(json.loads(nb.read_text()).get("cells", [])):
            if cell.get("attachments"):
                add("FAIL", "image attachment", f"{nb.relative_to(course)} cell {i}", ", ".join(cell["attachments"]))

    for f in findings:
        print(f"{f['level']:4}  {f['kind']:22}  {f['where']}  {f['detail']}")
    fails = sum(f["level"] == "FAIL" for f in findings)
    infos = len(findings) - fails
    print(f"\n{len(files)} files checked, {fails} FAIL, {infos} INFO (shared text from credited sources)")
    if a.json:
        Path(a.json).write_text(json.dumps(findings, indent=2))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

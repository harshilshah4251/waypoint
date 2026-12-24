"""Replace machine-specific paths in course notebooks with portable ones."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = r"(?:/local)?/home/[A-Za-z0-9_.-]+"
RULES = [
    (re.compile(HOME + r"/[^\s\"'\\\]]*?/PythonRobotics"), "../PythonRobotics"),
    (re.compile(HOME + r"/[^\s\"'\\\]]*?/course/"), ""),
    (re.compile(HOME + r"/[^\s\"'\\\]]*"), "<local path>"),
]

changed = 0
for nb in (ROOT / "content" / "courses").rglob("*.ipynb"):
    if "vendor" in nb.parts:
        continue
    text = nb.read_text()
    new = text
    for pattern, rep in RULES:
        new = pattern.sub(rep, new)
    if new != text:
        nb.write_text(new)
        changed += 1
        print("scrubbed", nb.relative_to(ROOT))
print("files changed:", changed)

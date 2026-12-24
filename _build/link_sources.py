"""Turn `../PythonRobotics/<path>` mentions in markdown cells into GitHub links."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GITHUB = "https://github.com/AtsushiSakai/PythonRobotics"
CLONE = Path(sys.argv[1]) if len(sys.argv) > 1 else None
REF = re.compile(r"`\.\./PythonRobotics/([^`\s]+)`")

missing, count = [], 0


def link(m):
    global count
    path = m.group(1)
    if ".venv" in path:
        return m.group(0)
    kind = "tree" if path.endswith("/") else "blob"
    if CLONE and not (CLONE / path).exists():
        missing.append(path)
    count += 1
    return f"[{path.rstrip('/')}]({GITHUB}/{kind}/master/{path.rstrip('/')})"


for nb in (ROOT / "content" / "courses").rglob("*.ipynb"):
    if "vendor" in nb.parts:
        continue
    data = json.loads(nb.read_text())
    dirty = False
    for cell in data["cells"]:
        if cell["cell_type"] != "markdown":
            continue
        src = "".join(cell["source"])
        new = REF.sub(link, src)
        new = re.sub(r"\bFile: (\[)", r"Source on GitHub: \1", new)
        new = re.sub(r"\b(Source folder|Repo folder): (\[)", r"Source on GitHub: \2", new)
        if new != src:
            cell["source"] = new.splitlines(keepends=True)
            dirty = True
    if dirty:
        nb.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
print("links:", count, "missing:", missing)

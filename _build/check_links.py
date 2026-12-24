"""Check every external link in course notebooks. Usage: check_links.py <course-folder>..."""
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL = re.compile(r"\]\((https?://[^)\s]+)\)|<(https?://[^>\s]+)>")


def links(root):
    found = {}
    for nb in Path(root).rglob("*.ipynb"):
        for cell in json.loads(nb.read_text())["cells"]:
            if cell["cell_type"] != "markdown":
                continue
            for m in URL.finditer("".join(cell["source"])):
                found.setdefault(m.group(1) or m.group(2), []).append(str(nb))
    return found


def status(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 waypoint-link-check"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # DNS, timeout, TLS
        return type(e).__name__


all_links = {}
for root in sys.argv[1:]:
    for url, where in links(root).items():
        all_links.setdefault(url, []).extend(where)
with ThreadPoolExecutor(12) as pool:
    results = dict(zip(all_links, pool.map(status, all_links)))
bad = {u: s for u, s in results.items() if s != 200}
print(f"{len(results)} links, {len(bad)} not 200")
for u, s in sorted(bad.items(), key=lambda x: str(x[1])):
    print(s, u, "|", Path(all_links[u][0]).parent.parent.name + "/" + Path(all_links[u][0]).name)

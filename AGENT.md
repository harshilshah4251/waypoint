# AGENT.md

Guide for AI coding agents working on Waypoint. Read this, `README.md`, `CONTRIBUTING.md` and `STYLE.md` before you change anything.

## What this is

A static site generator for courses. Each course is Jupyter notebooks plus YAML. The output in `dist/` is plain HTML. Code cells run in the reader's browser with Pyodide. Courses without code are fine: a text module uses `runtime: {kind: static}` and teaches with prose, figures, worked examples and quizzes.

## Layout

| Path | What it is |
|---|---|
| `content/courses/<course>/course.yml` | Course title, module folder list, credits |
| `content/courses/<course>/modules/<NN>-<slug>/module.yml` | One notebook plus a split rule, or a list of lessons with notebooks and quizzes |
| `content/courses/<course>/vendor/<Project>/` | Third-party code the notebooks import, with its LICENSE |
| `_build/factory.py` | The generator. Writes `dist/` |
| `_build/test_all.py` | Runs every code cell of every lesson in headless Chromium |
| `_build/overflow_all.py` | Checks every page for sideways scroll at 390 px |
| `_build/test_progress.py` | Checks the progress tracker |
| `_build/scrub_paths.py` | Replaces machine paths in notebooks with portable ones |
| `assets/` | `app.css`, `site.js`, `runner.js` (Pyodide), `editor.js`, fonts, KaTeX, highlight.js |

## Commands

```
python3 -m venv .venv && . .venv/bin/activate
pip install markdown pyyaml playwright
python _build/factory.py
python _build/test_all.py        # expect 0 errors
python _build/overflow_all.py    # expect 0 pages with sideways scroll
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Always bind the preview server to 127.0.0.1.

## Content rules

- Teach from first principles. Define every term and every math symbol where it first appears.
- A cell that needs a package Pyodide cannot load (torch, cvxpy, gymnasium, ROS 2, subprocess) is shown with its saved output and a "Runs locally" label. List such packages under `runtime.unsupported` in `module.yml`.
- Plots: colored, at most 600 px wide.
- Quizzes: 3 or 4 choices, one right answer, a short `why`.

## License rules

- Site code is MIT. Course text is CC BY 4.0. See `LICENSE-CONTENT.md`.
- Use outside material only when its license allows reuse and change: MIT, BSD, Apache-2.0, CC0, CC BY. Name the source, its license and that you changed it in `course.yml` credits.
- Do not use NC (non-commercial), ND (no derivatives) or unlicensed material. Do not copy GPL code into the site.
- Vendored code keeps its LICENSE file next to it, and an entry in `_build/third_party/LICENSE-THIRD-PARTY.txt`.

## Privacy rules

- No machine paths, user names, emails, tokens or employer names in any committed file or saved notebook output. Run `python _build/scrub_paths.py` and grep for `/home/` before you commit.
- Never commit `dist/`, virtual envs, logs or screenshots.

## Before you report done

1. Build passes.
2. `test_all.py` shows 0 errors and `overflow_all.py` shows 0 pages.
3. Screenshot changed pages at 1280 px and 390 px. Zoom into text parts and check nothing is clipped or broken.
4. Credits page lists every new source.

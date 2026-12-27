# Waypoint

A learning factory: courses made of Jupyter notebooks, published as a static site where every code cell can be edited and run in the browser.

```
Course   ->  Modules (one folder each)  ->  Lessons (notebook sections or one notebook each)
Robotics     00 Foundations ... 12 ML        00.01 State and 2D coordinates ...
```

## Build

```
python3 -m venv .venv && . .venv/bin/activate
pip install markdown pyyaml
python _build/factory.py        # writes dist/
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open http://127.0.0.1:8000/. Python in the lessons runs in the reader's browser with Pyodide, loaded from cdn.jsdelivr.net (checked with a pinned SRI hash). Running Python needs network access to that CDN; offline readers see the saved outputs only.

## Add content

See [CONTRIBUTING.md](CONTRIBUTING.md). In short: a course is `content/courses/<course>/course.yml`, a module is a folder with `module.yml` and a notebook, and third-party code the notebooks import lives under `vendor/` with its licence.

## Layout

| Path | What it is |
|---|---|
| `content/courses/` | Courses, modules, notebooks, quizzes, vendored code |
| `_build/factory.py` | The site generator |
| `_build/test_all.py` | Opens every lesson in a headless browser, runs all cells, reports errors |
| `_build/overflow_all.py` | Checks every page for sideways scrolling at 390 px |
| `assets/` | CSS, editor, runner, fonts and their licences |
| `STYLE.md` | The UI style the site follows |

## Credits

The Robotics course builds on [PythonRobotics](https://github.com/AtsushiSakai/PythonRobotics) by Atsushi Sakai and contributors (MIT License). Its files are vendored unchanged under `content/courses/robotics/vendor/PythonRobotics/` with the licence.

The System Design course adapts parts of [The System Design Primer](https://github.com/donnemartin/system-design-primer) by Donne Martin (CC BY 4.0).

Fonts, KaTeX, highlight.js and Pyodide keep their own licences, listed on the site's credits page and in `_build/third_party/LICENSE-THIRD-PARTY.txt`.

## Run the notebooks locally

The Robotics notebooks import PythonRobotics from `../PythonRobotics`. Clone [PythonRobotics](https://github.com/AtsushiSakai/PythonRobotics) and change that path in the setup cell if yours is elsewhere.

## License

Site code is MIT ([LICENSE](LICENSE)). Course text is CC BY 4.0 ([LICENSE-CONTENT.md](LICENSE-CONTENT.md)). Vendored code, fonts and libraries keep their own licenses.

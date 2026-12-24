# Write a module

Waypoint turns folders of Jupyter notebooks into course pages. Each page shows the lesson text, an editor for every code cell, and the saved output. Readers can edit any cell and run it in the browser, ask Claude or ChatGPT about a lesson, and track which lessons they finished (saved in their own browser).

## How content is laid out

```
content/courses/<course>/
  course.yml                 title, summary, level, credits, and the module folders in order
  modules/<NN>-<slug>/
    module.yml               title, summary, how to split into lessons, and the runtime
    notebook.ipynb           one notebook, split into lessons by its headings
    lessons/*.ipynb          or one notebook per lesson
    quizzes/*.yml            optional quiz for a lesson
  vendor/<Project>/          code your notebooks import, with its LICENSE file
```

A course has modules. A module has lessons. The number in the folder name, for example `03-localization`, sets the order and the label (`03`, then `03.01`, `03.02` for its lessons).

## Add a module

1. Make a folder `content/courses/<course>/modules/<NN>-<slug>/`.
2. Put your notebook in it as `notebook.ipynb`. Run it top to bottom first, so it holds outputs. The site shows those outputs until a reader presses Run.
3. Write `module.yml`:

```yaml
title: Localization
summary: Answer "where am I?" with dead reckoning, GPS and Kalman filters.
notebook: notebook.ipynb
split:
  level: 1                 # each level-1 heading (# ...) after the title starts a lesson
  # match: "^(Part|Sample)" # optional regex: only headings that match start a lesson
runtime:
  kind: pyodide            # runs in the browser; use "static" to show saved output only
  packages: [numpy, matplotlib, scipy]
  vendor: [Localization, utils]   # folders under vendor/ that the notebook imports
```

4. Add the folder name to the `modules` list in `course.yml`.
5. Build the site and open the module:

```
python _build/factory.py
```

## One notebook per lesson, with a quiz

Instead of `notebook` and `split`, list the lessons:

```yaml
lessons:
  - slug: a-state
    title: State and 2D coordinates
    notebook: lessons/a-state.ipynb
    quiz: quizzes/a-state.yml
    goal: Describe a robot with three numbers and draw its heading.
    try_it:
      - "Predict first: change `yaw` to `0.5 + 2 * np.pi`. Does the arrow move?"
```

A quiz file holds multiple-choice questions. `answer` is the index of the right choice, from 0:

```yaml
questions:
  - q: What is 180 degrees in radians?
    choices: ["180", "6.28", "3.14", "1.57"]
    answer: 2
    why: A half circle is pi rad.
```

## What runs in the browser

The browser runs Python with Pyodide. Most of NumPy, SciPy, Matplotlib and scikit-learn work. Pure Python packages from PyPI can be listed under `micropip`.

Some packages do not run in the browser, for example PyTorch, cvxpy, Gymnasium, ROS 2 or anything that calls `subprocess` or Docker. A cell that uses one is marked **Runs locally**. List extra ones under `runtime.unsupported` in `module.yml`. It shows its saved output, and the reader can download the notebook to run it on their own computer.

Cell metadata can add detail. In the notebook, a code cell's metadata can hold:

```json
{"waypoint": {"setup": true}}
{"waypoint": {"figures": [{"alt": "What the plot shows", "caption": "Figure 1. ..."}]}}
```

`setup: true` hides a cell that only sets up imports and plot style. It still runs first. `figures` gives alt text and a caption for each plot the cell draws. Please add them: alt text is what a screen reader says.

## Writing style

- Teach from first principles. Define every word the first time it appears, and spell out every acronym.
- Show a picture in words and tiny numbers before a formula. Explain every symbol beside the formula.
- One idea per lesson section. Short sentences. Tables for steps and comparisons.
- End a lesson with something to try: change one number, predict, run, compare.

## Credits and licences

If your notebooks import or copy code from another project, put that code under `vendor/<Project>/` with its licence file, and add an entry to `credits` in `course.yml`. The credits page lists every entry. Check that the licence allows reuse before you add it.

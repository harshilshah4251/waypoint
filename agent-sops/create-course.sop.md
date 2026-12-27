# Create Course

## Overview

Build a Waypoint course from a research pack made by `research-course-topic.sop.md`: one content writer per module in parallel, each writing notebooks with quizzes (and runnable models in code modules), then a build and a full browser test. The course is not done until `eval-course.sop.md` passes.

## Parameters

- **research_dir** (required): Absolute path of the research pack folder (holds `outline.yml`, `sources.md`, `README.md`).
- **site_root** (optional, default: the repo root, the folder that holds AGENT.md): Path of the Waypoint repo.
- **course_slug** (optional, default: slug of the outline title): Folder name under `content/courses/`.
- **scratch_dir** (optional, default: "$KIROCREW_SCRATCH/<course_slug>/"): Folder for briefs, logs and screenshots.

**Constraints for parameter acquisition:**
- If all required parameters are already provided, You MUST proceed to the Steps
- If any required parameters are missing, You MUST ask for them before proceeding
- When asking for parameters, You MUST request all parameters in a single prompt
- When asking for parameters, You MUST use the exact parameter names as defined

## Steps

### 1. Load and check the pack
Read the research pack and confirm it is usable.

**Constraints:**
- You MUST read `outline.yml`, `sources.md` and `README.md` in `research_dir`
- You MUST stop if the README fit verdict is not "yes" or any lesson has no ALLOWED or FACTS-ONLY source, because building from an unchecked plan wastes the writers' work
- You MUST read `<site_root>/AGENT.md`, `<site_root>/CONTRIBUTING.md`, `<site_root>/STYLE.md` and one finished module as a format example

### 2. Scaffold the course
Create the course folder and license files.

**Constraints:**
- You MUST create `<site_root>/content/courses/<course_slug>/course.yml` with title, summary, level, credits and the module list from `outline.yml`, and give each `text` module `runtime: {kind: static}` so no Python runtime loads
- You MUST add one `credits` entry per ALLOWED source whose text or code is adapted, with name, url, authors, license, license_file and used_for, and say that changes were made
- You MUST copy each adapted source's license file into `content/courses/<course_slug>/vendor/<source>/`
- You MUST NOT add credits for FACTS-ONLY sources as if they were licensed, because that implies permission that was not given; cite them in lesson source lists instead

### 3. Write a module brief
Write one brief all writers share.

**Constraints:**
- You MUST write `<scratch_dir>/BRIEF.md` with: the reader, the source rules from `sources.md` (allowed, facts-only, banned, no images), the module format (module.yml fields, lesson slugs `a-`, `b-`, notebook and quiz paths), the lesson shape (plain teaching with every term defined, a tiny concrete example first, at least one runnable model in a `code` module or one worked example, figure or exercise in a `text` module (no code cells added just to have code), an "In a design discussion" or "Where this is used" part, a "Sources and further reading" list), plot rules (colored palette from STYLE.md, figsize about 6 by 3.5, axis labels with units), quiz rules (4 to 6 questions, 3 or 4 choices, `why` names choices by text and never by position, right and wrong choices of similar length), the execute command, the hygiene grep, and the stop condition
- You MUST add the copy rules to the brief: write every sentence, example, quiz and figure fresh; never paste a source's wording (no shared run of 10 or more words except from a credited ALLOWED source, which the lesson then credits); never copy or trace an image; never use a name from `banned_phrases`; and do not open BANNED sites
- You MUST state each writer's folder ownership in the brief and forbid edits outside it, because parallel writers overwrite each other
- You MUST NOT let writers run the site build, git commit or git push, because the build rewrites `dist/` for everyone

### 4. Dispatch writers
Run one writer per module at the same time.

**Constraints:**
- You MUST call `resource_status` before dispatch and use fewer writers if it reports tight or critical
- You MUST dispatch all writers in one `spawn_run` call with a `tasks` list, one task per module, each naming its folder, its lessons from `outline.yml`, its sources, and the brief path
- You MUST end the turn after dispatch and wait for completion events
- You MUST read every writer's report; for a failed or partial writer You MUST continue that writer with `spawn_continue`, not re-spawn, because it keeps its context

### 5. Build and test
Build the site and run every check.

**Constraints:**
- You MUST run `_build/.venv-lite/bin/python _build/factory.py` and stop on any error
- You MUST run `python3 _build/test_all.py` and get "0 with problems"
- You MUST run `python3 _build/overflow_all.py` and get "0 overflow"
- You MUST run `python3 _build/check_links.py content/courses/<course_slug>/modules` and fix or remove every link that does not return 200, except DOI links that block bots
- You MUST run `_build/.venv-lite/bin/python _build/check_copying.py content/courses/<course_slug> --sources $KIROCREW_SCRATCH/<topic-slug>/sources --guard .copyguard/<topic-slug>.yml` and get "0 FAIL"; You MUST rewrite each FAIL in fresh words (or rename the title or slug), never just reword a few words of it
- You MUST check that every INFO run (shared text from a credited source) sits in a lesson whose source list credits that source
- You MUST add every image file in the course to `images_ok` only after you confirm a cell in this course draws it
- You MUST grep the course folder for `/home/`, user names, emails and key-like strings, and fix every hit
- You MUST take screenshots of the course page, one lesson, one quiz and one figure at 1280 px and 390 px, in light and dark, and look at them zoomed in

### 6. Hand off to eval
Start the evaluation loop.

**Constraints:**
- You MUST run `eval-course.sop.md` with `course_slug` and `scratch_dir`
- You MUST NOT commit or push before the eval reports no open must-fix items, because unreviewed content would go public

## Examples

Input: `research_dir: ./research/algorithms/`. Output: `content/courses/algorithms/` with 9 modules, a passing build, and an eval run started.

## Troubleshooting

- A lesson fails only in the browser with `Cannot cast array data from dtype('int64') to dtype('int32')`: Pyodide numpy is 32-bit; `assets/runner.js` patches `np.bincount`; for other calls cast with `.astype(np.intp)`.
- A module splits into fewer lessons after heading edits: check the `split.match` regex in its `module.yml`.

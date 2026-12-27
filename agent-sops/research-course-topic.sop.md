# Research Course Topic

## Overview

Research a candidate course topic for Waypoint and produce a research pack: whether the topic fits, which sources may legally be used, a module and lesson outline, and the primary sources each lesson will rely on. Use this before creating any new course. The pack is the only input the course-creation SOP accepts, so no course is built from unchecked sources.

## Parameters

- **topic** (required): Plain-text topic name, for example "Algorithms" or "LLMs from scratch".
- **site_root** (optional, default: the repo root, the folder that holds AGENT.md): Path of the Waypoint repo.
- **reader** (optional, default: "A CS student who knows Python and data structures but not this topic"): Who the course is for.
- **inspiration_urls** (optional): List of URLs of existing courses to use only as a topic checklist.
- **out_dir** (optional, default: "<site_root>/research/<topic-slug>/"): Folder for the research pack.

**Constraints for parameter acquisition:**
- If all required parameters are already provided, You MUST proceed to the Steps
- If any required parameters are missing, You MUST ask for them before proceeding
- When asking for parameters, You MUST request all parameters in a single prompt
- When asking for parameters, You MUST use the exact parameter names as defined

## Steps

### 1. Check fit
Decide whether the topic fits Waypoint and which course kind it is. A `code` course teaches through runnable Python in the browser (Pyodide). A `text` course teaches through writing, figures, worked examples and quizzes, with no code, for topics that are not about programming (for example a history, design or soft-skill topic). A course may also mix both kinds per module.

**Constraints:**
- You MUST read `<site_root>/AGENT.md`, `<site_root>/CONTRIBUTING.md` and `<site_root>/LICENSE-CONTENT.md` first
- You MUST record the course kind (`code`, `text` or `mixed`) and, for `mixed`, the kind per module
- You MUST NOT add code to a `text` course or module just to have code, because code that does not teach the idea wastes the reader's time
- For `code` and `mixed` courses, You MUST list which packages the lessons need and check each loads in Pyodide (numpy, matplotlib, scipy, sqlite3 are known to work; torch, gymnasium, cvxpy and anything needing threads, sockets or a GPU do not); a module whose code cannot run in the browser MUST be marked `static` (saved outputs, "Runs locally" label)
- You MUST report "not a fit" only when the topic cannot be taught well with text, figures and quizzes either, or when no allowed sources exist
- You MUST check `<site_root>/content/courses/` and report overlap with existing courses

### 2. Find and license-check sources
Find candidate sources and keep only those whose license allows reuse and change.

**Constraints:**
- You MUST search awesome lists, official docs, RFCs, original papers, and well-known open course repos
- You MUST read each source's LICENSE file or license page yourself and record the exact license name and the URL where you read it
- You MUST read the terms of use of every website you open for this topic, including `inspiration_urls`, before reading its content, and record the terms URL, because terms can forbid uses that copyright allows
- You MUST mark a site BANNED, and MUST NOT read or use it at all, not even as a topic checklist, if its terms forbid using it to build a similar or competing product
- You MUST classify each source: ALLOWED (MIT, BSD, Apache-2.0, CC0, CC BY, public facts from official docs, RFCs and papers), FACTS-ONLY (copyrighted, but its facts may be checked against it), or BANNED
- You MUST mark as BANNED any NC (non-commercial), ND (no derivatives), GPL text, unlicensed repo, paid course, book, or blog, because the site is MIT and CC BY and may be used commercially
- You MUST NOT copy any image from any source because image rights often differ from the text license
- You MUST treat `inspiration_urls` as topic checklists only and MUST NOT copy their text, structure names or lesson titles, because outlines and titles can still be distinctive work
- You MUST write `<out_dir>/sources.md` as a table: name, URL, license, license URL, terms URL, class, what it can be used for
- You MUST save the text of every ALLOWED and FACTS-ONLY source you will rely on, one file or folder per source, under `$KIROCREW_SCRATCH/<topic-slug>/sources/`, and MUST NOT commit it, because copyrighted text must not go public; `_build/check_copying.py` compares the course against it
- You MUST write the guard file `<site_root>/.copyguard/<topic-slug>.yml` (git-ignored) with `banned_phrases` (names, product names and distinctive terms of every inspiration source), `inspiration_titles` (their module and lesson titles), `credited_sources` (ALLOWED sources that will be credited) and `images_ok` (empty)

### 3. Outline the course
Write the module and lesson outline.

**Constraints:**
- You MUST order modules from first principles to advanced, with a "Start here" module first
- You MUST give each module 3 to 8 lessons and each lesson one goal sentence
- You MUST name, per lesson, its main teaching device: for code lessons the runnable model (a simulation, calculator or small implementation); for text lessons the worked example, diagram, case or exercise
- You MUST name, per lesson, 2 to 5 primary sources from `sources.md` marked ALLOWED or FACTS-ONLY
- You MUST list key concepts per module and check them against at least two independent topic lists, then record any concept left out and why
- You MUST write the titles and slugs in your own words, and none may match or closely match an `inspiration_titles` entry, because `check_copying.py` fails on a similarity of 0.75 or more
- You MUST NOT take the module order, grouping, named method or step names, or list of worked examples from a single inspiration source; build them from at least two independent ALLOWED sources and record which ones, because a copied selection and order can be protected
- You MUST write `<out_dir>/outline.yml` with: course title, summary, reader, kind, modules (folder, title, summary, kind, lessons with slug, title, goal, device, sources)

### 4. Validate the pack
Check the pack is complete before handing it on.

**Constraints:**
- You MUST load `outline.yml` with a YAML parser and fix any error
- You MUST open every source URL and record its HTTP status; You MUST replace or remove any link that does not return 200, except publisher DOI links that block bots, which You MUST mark "blocks bots, DOI checked"
- You MUST confirm every lesson cites at least one ALLOWED or FACTS-ONLY source
- You MUST confirm every source row has a terms URL and no BANNED source is cited anywhere in `outline.yml`
- You MUST write `<out_dir>/README.md` with: fit verdict, overlap, source counts per class, module and lesson counts, open questions for the owner

## Examples

Input: `topic: "Algorithms"`. Output: `research/algorithms/` with `sources.md` (TheAlgorithms/Python MIT ALLOWED, CLRS FACTS-ONLY, a GPL tutorial BANNED), `outline.yml` (9 modules, 52 lessons), `README.md` (fit: yes; overlap: the consistent hashing lesson in System Design).

## Troubleshooting

- A repo shows license "NOASSERTION" on GitHub: read its LICENSE file and README. If there is no clear license, mark it BANNED.
- Docs pages block automated fetches: open them in the browser tool. If a page still cannot be read, do not cite it.

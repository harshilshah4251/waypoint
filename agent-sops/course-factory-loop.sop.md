# Course Factory Loop

## Overview

Run the full Waypoint content loop for one topic: research the topic, create the course, evaluate and fix it, then report. Run it by hand for one topic, or from a scheduled job that takes the next topic from a backlog file. Each stage is its own SOP so it can be rerun alone.

## Parameters

- **topic** (optional): Topic to build. If absent, take the first unchecked line of `backlog_file`.
- **site_root** (optional, default: the repo root, the folder that holds AGENT.md): Path of the Waypoint repo.
- **backlog_file** (optional, default: "<site_root>/research/backlog.md"): Markdown checklist of topics, one per line (`- [ ] Algorithms`).
- **publish** (optional, default: false): When true, push the result to a feature branch and open a pull request.

**Constraints for parameter acquisition:**
- If all required parameters are already provided, You MUST proceed to the Steps
- If any required parameters are missing, You MUST ask for them before proceeding
- When asking for parameters, You MUST request all parameters in a single prompt
- When asking for parameters, You MUST use the exact parameter names as defined

## Steps

### 1. Pick the topic
Choose what to build.

**Constraints:**
- If `topic` is given, You MUST use it
- Otherwise You MUST read `backlog_file` and use the first `- [ ]` line; if none is left, You MUST report "backlog empty" and stop
- You MUST mark the line `- [~]` (in progress) so a second run does not pick it

### 2. Research
Run `research-course-topic.sop.md` with `topic` and `site_root`.

**Constraints:**
- You MUST stop the loop and mark the backlog line `- [x] (not a fit: <reason>)` if the fit verdict is not "yes"
- You MUST stop and report to the owner if the README lists open questions only the owner can answer

### 3. Create
Run `create-course.sop.md` with the research pack.

**Constraints:**
- You MUST wait for every writer before continuing

### 4. Evaluate
Run `eval-course.sop.md` with the new course slug and `include_site: true`.

**Constraints:**
- You MUST NOT go to step 5 while `must` items are open, because broken content must not be published

### 5. Publish and report
Record the result.

**Constraints:**
- If `publish` is true, You MUST commit as one squashed commit with the personal git identity, push to a feature branch named `course/<slug>`, and open a pull request; You MUST NOT push to `main`, because the owner merges
- You MUST mark the backlog line `- [x]` with the course slug and date
- You MUST send the owner a short report: course, module and lesson counts, eval result, owner decisions, pull request link

## Examples

Backlog `- [ ] Algorithms`. The loop researches (fit: yes), builds 9 modules, eval closes 41 items in 2 rounds, pushes `course/algorithms`, opens a pull request, marks `- [x] algorithms 2026-12-27`.

## Troubleshooting

- A run stopped halfway: the backlog line is `- [~]`. Rerun the stage SOP that did not finish with the same paths.

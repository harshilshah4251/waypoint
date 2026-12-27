# Eval Course

## Overview

Evaluate a Waypoint course with independent reviewers, fix what they find with separate fixers, and re-review, for at most 3 rounds. Reviewers never fix and fixers never review, so no agent grades its own work. Use after `create-course.sop.md`, after big content changes, or on a schedule.

## Parameters

- **course_slugs** (required): List of course folder names under `content/courses/` to evaluate, or "all".
- **site_root** (optional, default: the repo root, the folder that holds AGENT.md): Path of the Waypoint repo.
- **include_site** (optional, default: true): Also review site features and layout (`assets/`, `_build/`).
- **max_rounds** (optional, default: 3): Review and fix rounds before stopping.
- **scratch_dir** (optional, default: "$KIROCREW_SCRATCH/eval/"): Folder for briefs, reports and screenshots.

**Constraints for parameter acquisition:**
- If all required parameters are already provided, You MUST proceed to the Steps
- If any required parameters are missing, You MUST ask for them before proceeding
- When asking for parameters, You MUST request all parameters in a single prompt
- When asking for parameters, You MUST use the exact parameter names as defined

## Steps

### 1. Prepare
Build the site and write the review brief.

**Constraints:**
- You MUST make sure the source texts for each course are in `$KIROCREW_SCRATCH/<topic-slug>/sources/`, and download again any ALLOWED or FACTS-ONLY source from `sources.md` that is missing, because scratch does not outlive its session
- You MUST stop and ask the owner if `.copyguard/<topic-slug>.yml` is missing, because without it banned names and look-alike titles go unchecked
- You MUST build with `_build/.venv-lite/bin/python _build/factory.py` and confirm the local server at http://127.0.0.1:8770 serves `dist/`
- You MUST write `<scratch_dir>/REVIEW_BRIEF.md` with: site paths, the reader, the check list (correctness of facts, math and numbers; quiz answers and `why` text; answer position and length tells; undefined terms; missing key concepts; leftover paths, names, TODOs and secrets; licensing and credits; copying (run `check_copying.py` with the course's sources and guard file and list every FAIL; compare module order, grouping, method names and worked-example list with each inspiration source; check each source's terms URL in `sources.md` and flag any site whose terms forbid this use); every feature at 1280 and 390 px in light and dark), the output table format (`ID | Severity | Where | Problem | Evidence | Suggested fix`), and severities `must`, `should`, `low`
- You MUST rate any copied text, image, banned name, look-alike title or slug, or use of a site whose terms forbid it as `must`, because it can make the whole course unpublishable
- You MUST state that reviewers are read-only and every finding needs a file and line or a URL and screenshot, because findings without evidence cannot be checked

### 2. Review
Run one reviewer per area at the same time.

**Constraints:**
- You MUST dispatch reviewers in one `spawn_run` call: one per course in `course_slugs`, plus one for the site when `include_site` is true
- You MUST set `include_memory` to false for reviewers, because the review must not see the author's reasoning
- You MUST end the turn and wait for every reviewer before the next step
- You MUST record each reviewer's run id, because later rounds continue the same reviewer

### 3. Fix
Run one fixer per area with strict file ownership.

**Constraints:**
- You MUST write `<scratch_dir>/FIX_BRIEF.md` giving each fixer one owned path (one course folder each, and `assets/` plus `_build/` for the site fixer) and requiring hand-offs for any change outside it
- You MUST give each fixer all `must` and `should` items for its area, and `low` items that are small and safe
- You MUST allow only the site fixer to run the build, because parallel builds overwrite `dist/`
- You MUST require each fixer to re-execute every notebook it edits and to write `fix<round>-<AREA>.md` with status per item
- You MUST apply the fixers' hand-offs yourself after they finish, then rebuild and run `test_all.py`, `overflow_all.py`, `check_links.py` and `check_copying.py`, because fixes can add copied wording
- You MUST check that heading edits did not change lesson counts, because `split.match` rules depend on headings

### 4. Re-review
Ask the same reviewers to check the fixes.

**Constraints:**
- You MUST continue each round-1 reviewer with `spawn_continue` and ask for a status per old item (fixed, partly, not fixed) plus any new problem the fixes caused
- If no `must` items and no `should` items remain, You MUST go to step 5
- Otherwise You MUST repeat steps 3 and 4 until `max_rounds` is reached
- If `must` items remain after the last round, You MUST stop and report that the design of those parts is wrong, because more patching will not fix it

### 5. Report and record
Summarize the result for the owner.

**Constraints:**
- You MUST report per area: items found, fixed, open, and owner decisions needed
- You MUST append a dated row to `<site_root>/research/eval-log.md` with course, round count, must/should/low found and open
- You MUST run `check_copying.py` once more on the final tree and quote its last line in the report
- You MUST NOT push or merge without the owner's word, because a push publishes the course

## Examples

Input: `course_slugs: all`. Round 1 found 63 items (8 must). Round 2 left 0 must and 5 should. Round 3 closed them. Report lists 2 owner decisions.

## Troubleshooting

- A reviewer reports items in another area: route them to that area's fixer in the next round.
- A fixer cannot re-execute a notebook because it imports a vendored library by a relative path: run nbconvert on a copy with `PYTHONPATH` set to the vendor folder and copy back only the changed cells' outputs.

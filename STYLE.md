# Waypoint UI style

The UI rules every Waypoint page follows.
Inspired by the layout of fanout.sh.
CSS: assets/app.css. Generator: _build/factory.py. Editor: assets/editor.js. Runner: assets/runner.js.

## Layout
- App shell, not a marketing page. No hero numbers, no testimonials, no FAQ, no giant footer wordmark.
- Sticky top bar 56 px: small logo (20 px mark + name), a thin divider, then a breadcrumb. Menu button only on narrow screens.
- Left sidebar 264 px, sticky, full height: mono section labels, a numbered list (01, 02 ...) with a small coloured status dot per item, a short credit note at the bottom.
- Main area on a light grey ground (#f6f6f5). Content sits in white cards: 1px #e6e6e4 border, 10 px corners, shadow 0 1px 2px rgba(20,19,20,.04).
- Wide content (up to about 1180 px, or 1440 px with an outline). A sticky "On this page" outline on the right above 1280 px, with the active section marked.
- Overview pages: a short intro card, a 3-column grid of numbered cards (number, serif title, mono tags, arrow), a mono divider label ("Full curriculum") with hairlines on both sides, then one card per item with numbered rows (01.01, 01.02) in two columns.
- Narrow (<900 px): sidebar becomes a full-height overlay behind a Menu button. Grids go to one column. Check that nothing scrolls sideways.

## Type (all OFL, self-hosted woff2, licences shipped)
- Body: Overused Grotesk 400/500/600, 15 to 16 px, line height 1.6 to 1.7.
- Titles and section headings: Newsreader 400/500 (serif), 34 px page title, 24 px section heads, 17 to 18 px card titles.
- Labels, numbers, tags: IBM Plex Mono 11 to 12 px, uppercase, letter-spacing .06 to .08em, colour #606060.
- Code: JetBrains Mono 13 px, line height 1.65.

## Colour
- Text #201f20, secondary #494949, muted #606060, hairline #e6e6e4.
- One action blue #2e5bff for primary buttons and focus.
- A palette for illustrations and per-item identity: blue #2e5bff, orange #f76707, teal #0ca678, violet #7048e8, amber #f59f00, pink #e64980, each with a light tint (for example #eef2ff, #fff1e6). Each module or item gets one hue: its number box, status dot, section heading bar and hover tint.
- Plots use the same palette (blue main line, orange and teal others, pink goal or highlight) with dark text and a light grey grid. Name colour constants by colour (BLUE, ORANGE), never INK or GREY. Captions name the real colours.

## Controls
- Pill buttons: primary blue with white text, secondary white with a 1px #cfcfcd border. Small sizes 32 and 28 px.
- Mono tag chips: 11 px uppercase, light grey fill, 4 px corners.
- Quiz: card per question, number box, choices in a 2-column grid, green right and red wrong states with a short reason.

## Code editor (runnable cells)
- Dark panel like LeetCode or VS Code: title bar #333 with a green </> icon and "Code", toolbar #262626 with "Python3", an Original or Edited status dot, Copy and Reset icons, and a green Run button (#1f7a33, white text).
- Line-number gutter #8a8a8a. A transparent textarea over a highlight.js copy, synced on input. VS Code Dark+ token colours: keyword #569cd6, function #dcdcaa, built-in #4ec9b0, string #ce9178, number #b5cea8, comment #6a9955 (no faux italic), params #9cdcfe.
- Output below the code on a white panel: mono "Output" label, text output, plots full width, caption.
- Python runs in the page with Pyodide. Running a cell first runs earlier cells that have not run. Shift+Enter runs. Tab inserts 4 spaces, Esc then Tab leaves.

## Checks before reporting
- Screenshots at 1440 and 390 px, plus zoomed crops of quiz text, tables, code chips and the editor. Look at each one.
- Contrast measured for every pair, including the dark editor colours (all at least 4.5:1).
- Run every interactive part in a headless browser (each cell, quiz checks, menu).
- Credit any reused code or content on every page and in a licence file.

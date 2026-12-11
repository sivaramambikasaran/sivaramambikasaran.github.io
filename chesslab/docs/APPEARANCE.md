# ChessLab appearance contract

All existing and future ChessLab pages use the shared appearance system. Do not duplicate palettes or introduce independent appearance storage keys. Keep unrelated academic pages unchanged.

## Integration

Load relative links appropriate to the page location. For a page one directory below ChessLab:

```html
<link rel="stylesheet" href="../appearance/theme.css?v=2">
<script src="../appearance/theme.js?v=2"></script>
```

Include shared CSS after page-specific CSS and the synchronous script in the head. The script reads validated preferences before rendering and mounts one Appearance trigger and builds the dialog only on demand. Use .light/.dark within #board (or .cover-board for course thumbnails), .selected, .last-move, .target, and existing coordinate classes. Use theme variables --bg, --panel, --deep, --ink, --muted, --accent, --edge, --focus rather than fixed page colours. Set piece URLs via `ChessLabAppearance.piece("wN", "../v02/pieces/wN.svg")`, with appropriate relative default path. Apply the same artwork to promotions, diagrams, drills and replay. Do not replace board nodes simply to change appearance. Preserve board geometry, accessibility and responsive layouts. Maintain semantic correctness/error/destructive action colours.

## Preferences

Storage key `chesslab-appearance-v1`, normalized object {board,site,contrast,pieces}. Default {board:green, site:green, contrast:medium, pieces:cburnett}. Palette IDs green, blue, wood, orange, magenta; contrast high, medium, low; pieces cburnett, merida, chessnut, mpchess, rhosgfx. Site and board independent, contrast shared. Local-only, same origin/browser; no account sync. Invalid/missing preferences use defaults; blocked storage uses session state. All piece assets locally hosted, exact upstream source and individual licenses linked from appearance/credits.html. Do not substitute restricted personal-use art.

## Verification

Run `python chesslab/appearance/test_appearance.py` with Playwright Chromium installed. Update route coverage for future pages. Audit all palette/contrast combinations, all piece SVGs, actual rendered board colours, persistence, cross-tab sync/reset, training-storage immutability, promotion presentation, layout and mobile overflow. Preserve existing opening geometry and endgame release guards. See PR #17 and the shared appearance audit workflow. Full accessibility certification, Safari and Firefox are separate tests.

## Workspace design

Use the shared Courses / Openings / Drill navigation, a board-first layout, and concise cards grounded in actual saved data. On wide desktops expose the opening navigation rail; on mobile retain a compact header and the full set of disclosures. Do not invent repertoire names or training statistics. Old purple preferences migrate to magenta; other saved choices stay unchanged. No frameworks, remote fonts, new dependencies or eager optional packs. Do not open Stockfish unless the existing analysis mode or explicit action requires it. Measure cold rendering and request sizes separately from remote data latency. Appearance previews are created only when requested.

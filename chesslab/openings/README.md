# Opening Repertoire Studio — development pilot

Author-approved: at every legal position recommend the union of three distinct strongest Stockfish MultiPV moves and three most frequent Lichess Masters moves (by W+D+L), never substitute popularity for soundness. Keep source ranks independent, cross-evaluate database-only moves at the requested depth, expose missing data and allow any legal custom move. White-centric scores with explicit engine identity, depth and SAN PV; searchmoves for custom choices. Both colors may add branches; repertoire ownership is independent of side-to-move. Start at the Three Knights root or standard initial position. Graph key: first four FEN fields with legal en passant; full path retained for analysis and adjudication. Local-only JSON graph with validated import, export, deletion and no endgame storage changes.

## Local development

From this directory: npm install --ignore-scripts, npm run prepareAssets, npm test. Serve the parent chesslab directory over HTTP (python -m http.server from chesslab). Navigate to /openings/. The worker assets are generated locally and excluded from Git. Browser CI uses real Stockfish and a deterministic mocked Masters API, followed by a separate best-effort live API probe. Engine version: stockfish npm 19.0.1, lite single-threaded (smaller net, not full-strength build); chess.js 1.4.0. Depth 18 default, adjustable. No network traffic for engine computation after assets load; FEN only for Masters, optional bearer token in memory. Respect API rate limits and do not fabricate results.

Not production-ready: need lockfile and dependency integrity review, exact corresponding GPLv3 source distribution and notices before publicly hosting engine assets, independently validated all-PV/position legality beyond pilot fixture, broader browser QA, live Masters access confirmation, cross-evaluation refinements and robust failure tests, PGN import/export, graph-wide navigation, training, deployment identity and catalogue link. No live deployment or merge before acceptance.

## Experimental beta release

Author approved hosting an experimental beta. Release assets are regenerated from the successful pilot lockfile and compared with tested assets and upstream binaries. Matching GPL source archive and NNUE net are served next to the engine. Publication requires the beta packaging audit and independent live verification; comprehensive research-quality verification, PGN, graph-wide navigation and training remain pending.

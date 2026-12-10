# Opening Repertoire Studio — governing pilot specification

Author-approved 10 December 2026. This is a separate ChessLab module, not a new pawn-ending course; do not alter the 473 verified endgame roots or their progress keys. Independently designed, inspired by general repertoire-building concepts, not copied from Lotus Chess.

## Recommendation contract

For any legal position p, E3(p) = first min(3, legal move count) distinct root moves from unrestricted Stockfish MultiPV at a declared completed depth. M3(p) = up to three legal Masters moves ranked by total white wins + draws + black wins; deterministic UCI tie break. R(p)=E3(p) union M3(p), preserve both source ranks. Never invent source data, use missing rather than zero; a zero-sample response differs from a request failure. Engine cross-evaluation uses restricted root search for database-only moves and user-requested custom evaluation; preserve unrestricted rankings and report depth and build. Score orientation White-centric. Engine is approximate; finite-depth scores are not proof of soundness. Display SAN principal variations verified for legality, and master W/D/L counts, frequency denominator, and sample size. Users can select ANY legal move on either turn. Do not auto-select or overwrite their repertoire. Provide both White and Black repertoire ownership.

## Pilot architecture

Root: 1.e4 e5 2.Nf3 Nc6 3.Nc3, C46; exact FEN r1bqkbnr/pppp1ppp/2n5/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R b KQkq - 3 3. Support arbitrary legal continuations and start position. Graph node key first four canonical FEN fields, including legally available en passant, castling and side-to-move; retain full navigation history for engine commands and draw adjudication. Separate local storage key, validated JSON import/export, edge add/remove, promotion choice, board click and SAN/UCI custom move. Future PGN support and graph-wide traversal, coverage and training.

Pinned chess.js 1.4.0 (BSD-2-Clause), stockfish npm 19.0.1 (GPLv3), lite single-thread WASM (smaller net; no cross-origin isolation). Local worker started per search and terminated on navigation/cancellation/timeout; validate completed MultiPV and PV legality. Default depth 18, configurable. Lichess Masters https://explorer.lichess.ovh/masters, FEN only, full returned legal-move statistics, rate limit cooldown, cache, explicit failure and optional ephemeral API token only sent to Lichess. No account linking, no secrets in source or persisted graph. Production must confirm actual API policy/CORS and protect credentials. No unreviewed third-party runtime assets distributed: prepare local test assets; before public release pin lockfile/integrity, exact corresponding GPL source and build instructions/notices and BSD notices. No claim full-strength engine; future optional deeper full-network or native analysis. 

## Gates and roadmap

1. Isolated pilot source and Node synthetic union/graph/rules tests; Python-chess independent root and browser real engine with mocked Masters.
2. Verify actual Masters endpoint availability, handling auth/429/no samples, complete cross-evaluation, stale result cancellation, custom legality, draw/castling/promotion and transpositions with independent corpus checks; accessibility and browser/device QA.
3. Pin lockfile, review dependency integrity and licenses; prepare deployable assets and independent byte identity. Only merge and add catalogue link after pilot acceptance. Live verify both new module and existing endgame modules.
4. Add PGN import/export, graph traversal/editing, coverage/gap detection; then recall, spaced repetition, Woodpecker and examination. Future personal game import with consent. Human learning effectiveness requires real data, not synthetic labels.

Implementation branch chesslab/opening-studio-pilot, commit c6ab21baf8eeb66cf4bad77f576ee630788e05f3; audit 48545565135. See [PROJECT-CONTINUITY.md](PROJECT-CONTINUITY.md) for current acceptance state. 

## First pilot CI result

all pilot gates passed (job 149148653545): pinned assets, 4/4 Node tests, Python-chess independent Three Knights root, actual local Stockfish Chromium MultiPV and mocked Masters union, illegal/custom move handling, reload persistence and mobile layout. Separate actual browser Masters probe after 3...Nf6 succeeded without a token: 18255 games, top moves f1b5 (Bb5), d2d4 (d4), g2g3 (g3); point-in-time data, not fixed fixtures. Artifact 16405926913 contains lockfile and local test assets. This is not exhaustive independent PV verification or production acceptance.

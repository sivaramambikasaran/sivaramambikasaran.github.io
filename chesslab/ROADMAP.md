# Project roadmap

## Opening Repertoire Studio — pilot implementation checkpoint, 10 December 2026

Author-approved [opening studio specification](docs/OPENING-REPERTOIRE.md) (under chesslab/docs). Implementation is isolated in branch [chesslab/opening-studio-pilot](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/tree/chesslab/opening-studio-pilot), commit c6ab21baf8eeb66cf4bad77f576ee630788e05f3. Pilot CI [48545565135](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48545565135): all pilot gates passed (job 149148653545): pinned assets, 4/4 Node tests, Python-chess independent Three Knights root, actual local Stockfish Chromium MultiPV and mocked Masters union, illegal/custom move handling, reload persistence and mobile layout. Separate actual browser Masters probe after 3...Nf6 succeeded without a token: 18255 games, top moves f1b5 (Bb5), d2d4 (d4), g2g3 (g3); point-in-time data, not fixed fixtures. Artifact 16405926913 contains lockfile and local test assets. This is not exhaustive independent PV verification or production acceptance. Not merged or deployed. Do not link publicly until all release gates pass.

The 473-exercise endgame release remains accepted and live. Opening recommendations: union of three unrestricted Stockfish MultiPV moves and three most frequently played Lichess Masters moves, deduplicated by legal UCI; any legal user choice allowed; cross-evaluate Masters-only moves. Three Knights is pilot root, not hardcoded restriction. Separate White/Black graph and storage; browser-only Stockfish 19 lite single-threaded WASM and chess.js 1.4.0. Missing/failed provider data explicitly labelled. Before publication: broaden real API access/error testing, independent rules/variations, browser and error paths, lock dependencies, GPLv3 corresponding-source and BSD notices, package asset deployment and live identity. PGN and training are subsequent work. Human difficulty calibration remains open.

## Accepted 473-exercise release — 10 December 2026

Published and independently verified live at commit [f389e0e](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/commit/f389e0e62b9d4c26822770261b3b4682fe34c732). Active inventory: KPK 218 (139 wins, 79 draws); KPKP 255 (144 wins, 111 draws); total 473 (283 wins, 190 draws). All 33 additions admitted (24 Expert, 9 Master); existing ordered roots and full records retained, local storage keys unchanged. Difficulty labels remain computational heuristics, not human-calibrated ratings.

- [Migration audit 48536275436](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48536275436), job 149116343555: all 473 reference games, independent Syzygy, legal alternatives/SAN, PGNs, Policy 7, completion/examination, full Chromium play, mobile layout, progress persistence, catalogue and release guard passed. Sealed artifact 16403891129; patch SHA-256 a7849d8a73f983fbc03a74027770d7cef335dfefc90591a395b8433ad20b254f. Initial publish job 149134759579 failed only because Actions token cannot change workflow files; live job skipped.
- [Recovery 48543890697](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48543890697) independently checked the patch digest, original source, byte-identical non-workflow diff, and counts; recovered branch commit 354975d990869045f11d7460d1d472c064cd5ba0. Authorized connector applied only the exact audited workflow matrix change (SHA-256 b613bd56f60e329246b99a4a91a97984e717765d4c33bbbfe71dc888cfa6eee1) and fast-forwarded master to the publication commit. No audit bypass, no force push, no token permission escalation.
- [Pages deployment 48544115116](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48544115116) build/deploy passed; [independent live run 48544118263](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48544118263) passed catalogue 5, KPK 36 and KPKP 53 exact file checks (scope overlaps possible). KPKP has 7990 reference plies, 91575 cache entries in seven shards, 135 critical-race filter matches; KPK has 4382 reference plies. PGN splits 9 and 11 respectively. Ordinary post-publication workflows triggered automatically; their separate results must be checked rather than inferred from the migration audit.
- Expanded Policy 7 benchmarks: KPK 218 roots, 821/1059 complete contests, 238 fallbacks, 240 changed replies, pressure 145641→164904 and critical decisions 732→909. KPKP 255 roots, 245/1080 complete contests, 835 fallbacks, 45 changed replies, pressure 40893→43974. Educational completion: 138 KPK + 184 KPKP = 322/473 checkpoints; total 12372→7394 halfmoves, 4978 saved. Full lines remain available.

Next: opening repertoire studio (Three Knights pilot, top-three Stockfish MultiPV union top-three Lichess Masters moves, any legal custom move) is author-approved but implementation not yet started. Human calibration, accessibility/cross-browser and other previously identified quality work remain open. Earlier checkpoints below are historical, not current inventory or release status.

## Historical checkpoint before inventory publication — 10 December 2026

Examination P0 accepted: original KPK failure was a test-fixture conflict with the intentional Woodpecker timer pause. Regression commit d5209007f7ce56b9cd1eee77b4dda332826cd31c separately verifies the allowed elapsed/running changes on entry, byte-for-byte practice storage isolation throughout examination/replay/exit, and resume preserving results. KPK run [48531065509](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48531065509) passed verify, browser/mobile, publish and live; publication 59808aadec93f0b8e3e0d36aa9ac23ae1034f90f. Catalogue 48531065538 and all live scopes 48531065498 passed. KPKP examination browser/release 48524933161 / 48524933096 passed earlier, including local Syzygy mock novel branches.

Candidate pipeline b246b1829bdcbdea30cf01f7b851add80dd291ea, [run 48532364238](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48532364238), is read-only for published inventory. KPK examined 6000 roots; 4481 below heuristic level, 356 rejected by bounded alternative-path screen, 1163 passed, diverse pilot shortlist 18: 6 Expert wins, 6 Expert draws, 6 Master draws. All 18 passed independent Syzygy legality/SAN/outcomes (550 plies, 3590 reference alternatives, 2140 branch alternatives), PGN parser and JS difficulty/Policy 7 parity; artifact 16400160562. Screen requires at least 4/7 distinct critical pawn-phase choices on all explored correct learner paths against deterministic Policy 7 within 16 learner decisions; budget exhaustion rejects rather than certifies. This is bounded computational evidence, not a human difficulty proof. KPKP candidate discovery and audit completed successfully in the same run, job 149102753004: examined 300 roots, 245 rejected by reference difficulty, 17 by alternative-path screening, 1 by budget exhaustion, 37 passed screening; shortlisted 15 (6 Expert wins, 6 Expert draws, 1 Master win, 2 Master draws). Independent audit passed 515 reference plies, 5655 reference alternatives, 5166 raw cache positions and 15 PGNs; JS difficulty and Policy 7 reference parity passed all 15. Artifact 16400051993. Combined shortlist: 33 verified candidates (24 Expert, 9 Master; 13 winning, 20 drawing), 1065 reference plies and 9245 reference alternatives across both courses. Both jobs passed; bounded screen is not exhaustive arbitrary-history or human difficulty certification. Candidate artifacts remain staged; active inventory is unchanged at 440.

Human calibration protocol [CALIBRATION.md](docs/CALIBRATION.md), offline analyzer, header-only CSV and synthetic tests committed at 636c8e816fa51a1197e12fa684f8b7970c823acc. [Run 48533233195](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48533233195) passed; empty input reports no-human-data. No actual human outcomes or expert judgments collected; do not claim calibrated levels. Active inventory remains 200 KPK + 240 KPKP (440). Next: explicit append-only inventory migration using both verified candidate artifacts, retain original roots/order/progress, adapt deterministic generator/counts/PGN allowlist/catalogue, independently audit full expanded courses and browser/live release. No new courses. Conduct opt-in human pilot and held-out validation before label revisions.

Earlier entries below are historical and superseded where inconsistent with this checkpoint.

**Current priorities (10 December 2026):** Author approved prioritising harder existing courses before any new course. See [DIFFICULTY.md](docs/DIFFICULTY.md) for the expansion gate, version-1 reference-path precision metric, provisional five-level thresholds, challenge filters, measured counts, and ordered remaining Policy 7, Examination, harder-content and calibration work. Phase 1 reclassifies all 440 existing roots in the trainers without changing corpus IDs, legacy PGN metadata, opponent policy or saved progress. CI/browser/live validation of this change is pending. KPKP independent release 48502868409 completed successfully (including live), superseding the earlier artifact failure. Defer KPPK and all other new courses until this gate passes. Long-term target remains 2,000 original pawn-endgame exercises.

## Product thesis

> **The computer must not merely preserve the theoretical outcome; it must make achieving that outcome as challenging as reasonably possible for the learner.**

[PHILOSOPHY.md](docs/PHILOSOPHY.md) applies across all planned academies, modes and source categories. Each new course requires objective-correctness and practical-resistance acceptance gates; human difficulty is separately evaluated and not inferred from engine score or move count.

Play → Analyse → Identify → Learn → Practise → Repeat → Master. The core product connects independently developed conceptual curricula with positions from a player's own games. Exact chess verification and pedagogical quality are distinct requirements.

## Architecture (proposed)

Course catalogue implemented as a registry-driven landing page: academy → course → trainer/chapters, with original and verified public-domain classic source categories. Current two original courses are available; planned courses remain visibly unavailable. Future courses must register stable IDs, progress adapter, source metadata, course art, and verified content before publication. See [docs/COURSES.md](docs/COURSES.md).
1. Content lab: procedural generation, open-data mining, legality and provenance checks, engine/tablebase verification, annotation review, deduplication.
2. Curriculum: concept IDs, prerequisite graph, original lessons, counterexamples, varied practice, mastery tests on unseen positions.
3. Training: interactive chessboard, solution trees, hints, engine sparring, spaced repetition and timed Woodpecker cycles.
4. Personal coach: opt-in Lichess/Chess.com imports, error extraction and concept hypotheses, confidence estimates, personalised exercise selection and game-transfer metrics.
5. Storage/service: start static; later use Python API, PostgreSQL, background worker pool and a responsive web UI. Defer a graph database until the workload demonstrates a need.

## Independent releases

Each course owns its audit, generated-output publication, release identity and deployment verification. Shared dependencies and catalogue integration are explicit. See [RELEASES.md](docs/RELEASES.md); unrelated repository commits no longer require regenerating an unchanged course.

## Content contract
Position ID and FEN, side and objective, all accepted moves, solution tree, outcome convention, verification method/version/configuration, provenance and licence, concept tags with evidence, prerequisite concepts, difficulty estimate and calibration data, hint and explanation, review status and date. Distinguish exact tablebase values from approximate engine scores. Do not label a position as teaching a particular concept without evidence or review. Preserve valid alternative solutions.

## Release milestones
| Version | Target | Acceptance gate |
|---|---|---|
| 0.1 | 48 original KPK decisions, static interface, repeat cycles, export | Exhaustive internal WDL consistency; browser smoke test |
| 0.2 | 200 curated pawn endgames, full solution trees and sparring, original lessons | Independent Syzygy cross-check, concept-review and legal-PGN validation; progress and timing tests |
| 0.3 | Pawn endgames: KPKP (200), KPPK (100), larger pawn endings | Multi-piece verification, multiple accepted solutions, expert review |
| 0.4 | Import own games, extract mistakes and suggest curriculum topics | Import compliance, privacy, accuracy and recommendation evaluation |
| 0.5 | Tactics and calculation, open-data mining, calibrated difficulty | Dataset provenance, engine settings, unseen test splits and expert review |
| 1.0 | Adaptive academy, timed repetition, accounts, public launch | Security, deployment, data protection, accessibility, cross-browser testing, learning outcome pilot |

## Initial research hypotheses
- Concept-based counterexamples produce better transfer to unseen positions than repetition of fixed diagrams alone.
- Combining own-game errors with independently generated concept-specific exercises improves subsequent performance on similar positions.
- Difficulty can be calibrated with item-response models using first-attempt correctness and elapsed time, rather than equating engine depth with difficulty.

Evaluate with held-out game and position families; avoid train/test leakage through mirror positions. Separate rating improvement from conceptual transfer and control for time spent practicing. Do not infer causation from observational data alone.

## Content/IP policy
No copying protected books' text, collections, ordering, annotations or curated exercise selections. Separately permit attributed editions of verified public-domain classics under the source and edition policy in [docs/COURSES.md](docs/COURSES.md). Use original explanations and independently generated positions or sources with verified permissions. Record licences and source URLs for external inputs. Review third-party code licensing, data API terms, privacy, project name and AI-content ownership before public release. Working name ChessLab is unverified and provisional. Hosted under the existing personal GitHub Pages repository. v0.2 is an experimental beta; stable promotion requires independent checks and expert review.


## Policy 7 checkpoint

Policy 7 staged for both KPK and KPKP; see [POLICY-7.md](docs/POLICY-7.md). Two future learner decisions, minimax over all exact correct alternatives, budgets 256 local KPK / 64 KPKP, preserve previous WDL/tactical/defended/progress tier, common-budget fallback, no extra online difficulty probes. Direct KPK paired benchmark: all 200 outcomes correct; 667 complete tied searches of 862, 195 fallbacks, 180 changed replies, same-state pressure 115661→129450, critical decisions 597→726 (28 roots improved, 9 worsened, 163 unchanged). KPKP synthetic tests passed; corpus-wide Python/JS parity, six-shard regeneration, complete browser/live verification and publication pending. Corrected the shared 375px filter overflow in source; previous KPK and KPKP browser audits failed mobile QA, so do not claim corrected browser results yet. Existing live policy remains active until verified course artifacts are published. No new roots or progress changes.


## Objective-specific completion

Educational completion now distinguishes a verified pedagogical checkpoint from formal game adjudication; see [COMPLETION.md](docs/COMPLETION.md). Every current root/branch and demonstration uses the same conservative no-pawn, nonchecked, exact-outcome and choice-rich conversion/draw rules, with optional full play and unchanged grade. Direct evaluation: 308/440 published Policy 7 roots qualify; reference half-moves 11307→6461. KPKP-4bc420130d75 qualifies after 2...g1=Q (14/23 drawing moves). Full PGNs and full-game verification preserved; new CI/browser/live checks pending. Prior Policy 7 releases 48511054750 and 48511054792 passed audit/publish/live. Examination and new difficult positions still pending.


## Current priority — examination then harder existing content

Examination mode implemented for both courses; see [EXAMINATION.md](docs/EXAMINATION.md). Accept all legal moves; hide feedback, hints, lessons and replay while playing; require formal training result, preserve actual best Black outcome, then report first error and all outcome-changing moves, with direct tablebase review. Separate local attempt history and no practice regrading. Direct KPK regression passed all 200 correct and 200 first-error games (133 draws, 67 losses); shared ledger tests passed. KPKP independent novel-branch browser checks and both course release/live checks pending. Complete these gates before generating additional verified Expert/Master roots; preserve existing IDs and perform explicit inventory migration. No new courses or exercises added.

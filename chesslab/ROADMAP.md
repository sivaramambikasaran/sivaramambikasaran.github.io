# Project roadmap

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

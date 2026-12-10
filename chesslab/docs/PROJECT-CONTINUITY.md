# ChessLab — project handover and continuity

**Last checked:** 10 December 2026 (IST). **Audited code baseline:** `0d834a037ebf739a845ab6536bec99db8e4b852e`. **Published corpus commit:** `481b5eff9674bc917a58af4841c93793073df310` on master. This document is the entry point for a new developer or ChatGPT conversation; GitHub and verified artifacts, not chat history, are authoritative. Status below is a dated snapshot, not a live guarantee.

## 1. Start here in every new chat

1. Open [repository](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io) and locate `chesslab/`. Default branch: master. This is also a personal academic website; keep changes scoped to ChessLab and its dedicated workflows.
2. Read this file in full, then [PHILOSOPHY.md](PHILOSOPHY.md), [COURSES.md](COURSES.md), [RELEASES.md](RELEASES.md), [DIFFICULTY.md](DIFFICULTY.md), [POLICY-7.md](POLICY-7.md), [COMPLETION.md](COMPLETION.md), [EXAMINATION.md](EXAMINATION.md), [PROJECT_STATUS.md](../PROJECT_STATUS.md), [README.md](../README.md), [ROADMAP.md](../ROADMAP.md), [VERIFICATION.md](../VERIFICATION.md) and [KPKP README](../kpkp/README.md). Older entries are historical; the latest dated evidence and actual source supersede them.
3. Inspect master HEAD, manifest, relevant source and GitHub Actions jobs/steps/artifacts. Report what is implemented, tested, staged, published and deployed separately. Never infer successful release from a green unit test or generation job.
4. Work on current master (or a feature branch based on it), not an old handover branch. Use the independent release process in [RELEASES.md](RELEASES.md). The historical whole-master guard is replaced by course dependency fingerprints; unrelated docs/site/course changes need not block an audited release. Changes to actual shared dependencies still require re-audit.
5. Continue from the first unfinished task in Section 4; preserve all previously verified functionality, identifiers and progress. At each milestone, update continuity, status and verification records in GitHub; include commit, run/artifact IDs, exact test scope, failures and next actions. Do not claim work was performed unless there is evidence.

## 2. Product vision and non-negotiables

> **The computer must not merely preserve the theoretical outcome; it must make achieving that outcome as challenging as reasonably possible for the learner.**

Author-approved, mandatory for every course and all interactive content, including original and verified public-domain material. [PHILOSOPHY.md](PHILOSOPHY.md) is the governing specification: objective correctness first, meaningful practical resistance among equivalent moves, independent verification and no gratuitous material loss. Apply to all future academies, not just KPKP.

ChessLab is an original, computationally rigorous training platform. The long-term loop is Play → Analyse → Identify → Learn → Practise → Repeat → Master. The pawn-endgame academy establishes the verified curriculum before connecting to opt-in Lichess/Chess.com game imports, mistake mining, personalised Woodpecker sets, and unseen-position mastery assessment.

- Independently generate original courses; separately allow accurately attributed editions of verified public-domain classic chess books. Never transcribe protected text, curated collections, annotations or ordering. Verify work/edition and jurisdiction, record provenance and third-party licences. See [COURSES.md](COURSES.md). Keep personal game records and credentials out of the public repository.
- Always play White, White to move at the start and White at the bottom. Normalise canonical Black-to-move KPK roots by colour exchange and rank reflection (square XOR 56); preserve stable IDs. The legacy prototype is historical.
- Accept all moves preserving the assigned theoretical objective. Require demonstration of the intended technique, not just a correct opening move; use verified educational completion or a formal terminal result, per [COMPLETION.md](COMPLETION.md). A skip or reveal is not an unassisted solve. Preserve review records, local-storage compatibility, and separate module progress.
- Use resourceful, challenging Black opposition within exact theoretical constraints. Do not confuse WDL/DTZ with practical difficulty. Teach concepts with original explanations, motivations, examples, counterexamples and graded practice. Concept tags and difficulty heuristics require independent pedagogical review.
- Prefer local/cached tablebase facts; use exact online Lichess lookups for uncached supported positions and pause on errors instead of guessing. Do not send personal details or full game history. Never silently downgrade correctness to a heuristic engine move.
- Explicit promotion UI with Q/R/B/N, cancellation, mouse/touch and keyboard; no auto-queen. Maintain legal move, FEN, SAN and board consistency.
- Keep existing release data intact until its replacement passes every gate. Quality over quantity. Review licensing, accessibility, privacy, security, and naming before public stable release.

## 3. What has been done

| Module | Current corpus | Evidence / implementation |
|---|---:|---|
| v0.1 archive | 48 | Single-decision original KPK prototype, retained in legacy.html; not additional active curriculum |
| Module I KPK | 200 | Full endgame play, independent all-state KPK/KQK/KRK Syzygy checks, PGN/SAN validation, browser regression, local spaced review and timed cycles |
| Module II KPKP | 240 | Six themes × 40; 137 wins and 103 draws; published reference and runtime policy 5; deployment verification pending |
| Total active | 440 | Beta, not a claim of independent expert review or exhaustive history-perfect play |

KPK v0.2 uses original retrograde tables, 200 full demonstrations (133 mate, 67 draw), and all accepted alternatives. Previous verification runs 48331879120, 48338275866 and 48340151690 passed their documented scopes. KPK stronger-opposition simulation terminated all 200 roots (1659 Black replies, 726 changed). KPKP baseline 200 roots generated in run 48339197897, stronger policy-2 references in 48468951893; 40 critical roots added in 48470612525. Critical race evidence includes both queens within the stated horizon or a specific wrong White move enabling Black promotion. Published policy-5 manifest: 240 roots, 7367 reference plies, 126 critical-labelled positions, replyPolicy=5, runtimeReplyPolicy=5, 57794 cache entries across six shards. Do not confuse the 126 filter matches with the 40 dedicated critical-theme roots. The previous policy-2 manifest had 6119 plies and 55 critical filter matches.

### Opponent evolution

Policy 2: WDL first, distance/progress and scarcity of correct White replies. Policy 3: viable counter-promotion and king support during actual races rather than dummy king moves or DTZ maximisation alone. Policy 4: conservative material retention after White's legal response, preventing immediately hanging promotions. Policy 5: bounded Black-perspective minimax before the one-ply retention/race/distance tie-breaks. Root WDL constraint is mandatory; deeper tactical scores are heuristic.

For each eligible Black move evaluate its successor by legal-move minimax, maximising for Black and minimising for White; leaf evaluation is signed material (P=100, N=320, B=330, R=500, Q=900 centipawns), with mate/draw terminal scores. Search three plies after candidate in four-piece positions, two in three-piece positions, then up to two quiescence plies (captures, promotions and check evasions; stand pat only outside check). Alpha-beta, exact-only transposition caching, 12000-node per-candidate cap, common completed-depth fallback. Preserve all WDL-equivalent correct learner replies. Tactical search recognises recaptures, defended pieces and meaningful exchanges/sacrifices but is not a full WDL or repetition-history proof. Beyond four pieces recalibrate depth/budget and verify policy; do not assume this restricted rules engine generalises automatically.

**Regression example:** FEN `3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1`. After 1.e7 b3 2.e8=Q b2 3.Qe1, prefer a material-preserving king move over b1=Q/R/B/N immediately captured by White, if the WDL outcome is equal. Do not hardcode moves or prohibit necessary sacrifices. Keep defended-promotion/recapture fixture and independent Python minimax oracle. Run 48488131941 passed the independent tactical audit.

### Clock and repetition consolidation

Raw WDL/DTZ cache keyed by legal board position (including side, legal en passant), not halfmove counter or complete history. Adjudicate actual history separately, reset clock on pawn moves/captures, checkmate before draws, account for Syzygy rounded DTZ around the 100-halfmove boundary via additional legal search. Progress-aware sorting prevents a test player merely cycling through WDL-preserving moves. Current practice convention auto-adjudicates third occurrence or 100 halfmoves; this is **not** the complete optional FIDE draw-claim procedure, nor proof of arbitrary history-perfect play. Future Examination mode needs explicit claim handling and automatic terminal rules consistent with its chosen ruleset. Keep limitations visible.

## 4. Immediate next tasks — release consolidation (P0)

**Latest evidence, 10 December 2026:** [Release run 48490398187](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48490398187) completed all six regeneration jobs, candidate assembly, independent clock/tablebase/PGN/JS rules verification, offline browser integration and publication successfully. Master contains [publication commit 481b5eff](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/commit/481b5eff9674bc917a58af4841c93793073df310), policy-5 manifest and release-report.json. The report records all 240 roots passed, 166 reference lines changed, 7367 plies, 57794 cache entries (sum over shards, not deduplicated across shards), zero unresolved roots and a 21-ply reference for the previously failing KPKP-d27a24481549. General verification [48490398222](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48490398222) succeeded. The separate generation run 48490398180 was last observed in browser testing; refresh if relevant. No Pages run was returned for the publication commit by the push-run lookup; actual live deployment is not certified.

Completed:
- [x] Regenerate all 240 references under policy 5, preserving root IDs/FEN/objectives.
- [x] Independently verify candidate clocks, tablebase, PGNs, JS rules and tactical tests through release gate.
- [x] Complete offline browser integration gate, resolving the previous full-suite blocker at the release level.
- [x] Publish audited policy-5 corpus and six raw cache shards to master. Confirmed manifest and release report.
- [x] Record the handover with current source and CI evidence.

Remaining (in order):
- [ ] **Verify live deployment first.** Confirm GitHub Pages build and actual served manifest (replyPolicy=5, runtimeReplyPolicy=5, 240 roots, 7367 plies), PGNs, cache shards and browser assets. GitHub Actions token pushes may not trigger Pages; use an authorised deployment path if needed. Compare published data with served data and audited release artifact, record run/artifact IDs and identity/digests. Do not conflate master publication with live delivery.
- [ ] Inspect final browser logs for exact per-root outcomes and regression KPKP-d27a24481549 (FEN `8/8/2P5/8/5p2/K4k2/8/8 w - - 0 1`, White win, unique first move c6c7). Earlier run 48488132027 failed. Release browser gate passed; retain a specific live smoke test and complete history/FEN trace for future failures. Confirm mate priority, legal en passant keys, clock resets and history-dependent draw fixtures; expand coverage if new counterexamples arise.
- [ ] Measure cache coverage, online requests per exercise, cache misses and latency; sample meaningful off-reference lines, including underpromotion, both-queen and repetition/clock boundaries. Add high-value cached branches if needed; confirm online failure pauses safely. The 57794 entries are not a measured cache-hit rate or proof of offline coverage of every possible learner history.
- [ ] Update PROJECT_STATUS.md, VERIFICATION.md and this handover with actual deployment, measured cache metrics and residual issues. Independent expert review, difficulty calibration and broader accessibility/cross-browser validation remain open.

**Do not start the next curriculum module before consolidation and deployment checks pass.** Never bypass the course dependency guard, import unaudited shards, suppress assertions or hardcode successful lines. If a failure is found, retain the last verified corpus, provide logs and precise reproducer, and rerun affected gates.

## 5. Next development after P0

P1: Design/implement Learn, Practise, and Examination as separate modes, preserving current Woodpecker/due-review functionality. Learn: conceptual explanations, annotated examples/counterexamples, interactive demonstrations. Practise: complete endgame against challenging opposition, optional hints, immediate feedback. Examination: no hints or immediate evaluation; allow legal mistakes and continue to actual terminal outcome, analysis after completion; explicit draw-claim policy, consistent grading and progress isolation. Test mode transitions, persistence and feedback leaks. Current modes in UI are Practice, Due review and Woodpecker cycle; the three pedagogical modes are proposed, not implemented as a complete feature.

P2: King + two pawns vs king (KPPK), 100 original exercises: connected passed 15, isolated passed 15, doubled 15, widely separated 15, sacrifice/deflection 15, reserve tempi/zugzwang 15, stalemate and rook-pawn exceptions 10. Use genuine conceptual evidence, avoid trivial material wins and mirrored duplicates, independent four-piece tablebase verification, full play, PGN, cache and browser gates. Confirm rules engine supports all resulting material transitions. Preserve KPK/KPKP data and IDs.

### Proposed 2,000-exercise pawn curriculum

| Module | Existing | Target |
|---|---:|---:|
| KPK | 200 | 200 |
| KPKP | 240 | 240 |
| KPPK | 0 | 100 |
| KPPKP | 0 | 250 |
| KPPKPP | 0 | 300 |
| KPPPKP | 0 | 150 |
| KPPPKPP | 0 | 300 |
| KPPPPKP | 0 | 100 |
| Complex practical pawn endings | 0 | 360 |
| Total | 440 | 2000 |

Later: game imports (consent, API terms, privacy), mistake detection, curriculum concept mapping, adaptive repetition, calibrated difficulty, unseen transfer tests, accessibility/mobile and expert review. Five-to-seven-piece tablebase support and beyond-tablebase verification must be designed explicitly; no claim of exactness beyond supported resources.

## 6. Repository and reproducibility map

- `chesslab/index.html`: responsive course catalogue; `catalogue.js`, `catalogue.css`, `course-index.json` and `build_course_index.py` support it. `legacy.html`, `src/`: archived v0.1; generator must never replace active redirect.
- `chesslab/v02/`: KPK full-play beta, `generate.cjs`, `verify.py`, `test_browser.py`, local SVG pieces and attribution.
- `chesslab/kpkp/`: `index.html`, `app.js`, `rules.js`, `challenge.js`, `tactical.js`, `adjudication.js`; manifest.json, data/*.json, training*.pgn.
- KPKP generation: `generate.py`, `critical.py`, `human.py`; consolidation: `adjudication.py`, `release_rebuild.py`, `assemble_release.py`, `verify_release.py`; regressions: `test_draw_rules.py`, `test_adjudication.cjs`, `test_rules.cjs`, `test_challenge.cjs`, `test_tactical.cjs`, `test_browser.py`.
- Workflows: `.github/workflows/chesslab.yml`, `chesslab-kpkp.yml`, `chesslab-kpkp-release.yml` (under .github/workflows). Read their current versions for canonical commands, dependencies and gates.
- Release environment: Ubuntu 24.04, Python 3.12, Node 22, python-chess==1.999, Playwright==1.51.0, local 3/4-piece Syzygy WDL and DTZ. See release workflow for table downloads, six-theme staging commands and publish guard. Run `python chesslab/kpkp/verify_release.py /path/to/syzygy` against assembled candidate, plus draw/JS tests and `python chesslab/kpkp/test_browser.py /path/to/syzygy`. Run generators in a clean isolated checkout; never regenerate into the published working tree before audit.
- Live: [KPK](https://sivaramambikasaran.com/chesslab/v02/), [KPKP](https://sivaramambikasaran.com/chesslab/kpkp/). Verify actual deployed URLs and versions rather than relying on links alone.

## 7. Copy-paste prompt for a new chat

> Take over my ChessLab chess training project from https://github.com/sivaramambikasaran/sivaramambikasaran.github.io. Read chesslab/docs/PROJECT-CONTINUITY.md and chesslab/docs/PHILOSOPHY.md in full, then all governing documents listed there. Inspect current source, GitHub Actions, manifest and artifacts before making changes. Continue the first unfinished priority task, preserve verified data and IDs, independently validate results, and commit the work and updated handover/status/verification records. Do not repeat completed work or claim pending tasks passed. Keep unrelated personal website content untouched.


## Subsequent UI fix — 10 December 2026

User reported that Next solution move advanced the board but left the move/outcome table stale. Both KPK and KPKP demonstration paths now refresh the table at every half-move, show the actual side-to-move alternatives with absolute outcome labels, and clear the table at a terminal state. KPKP uses audited reference rows only on their matching history, without new online requests. Browser regressions added for win/draw examples and terminal/reset states. Check latest CI and live deployment before declaring the UI fix verified; corpus and stable IDs unchanged. This does not change the P0 release/deployment priorities above.


## Course catalogue — 10 December 2026

The main `/chesslab/` landing page is now a catalogue rather than a redirect. Preserve `/v02/`, `/kpkp/`, legacy URLs and existing local-storage keys/IDs. The two current original courses are available; KPPK and KPPKP are visibly planned, not playable. The registry separates academy, course, source type, status, count, artwork, progress key and trainer URL. `course-index.json` lists actual stable IDs, generated by `python chesslab/build_course_index.py`; regenerate when roots change and verify in CI. Progress is latest recorded unassisted success, attempted IDs, scheduled review and new IDs, not lifetime mastery. Continue opens first not-currently-successful root (fallback due/first); review due/new uses existing due filter and prioritises scheduled reviews on entry. No exact in-progress board resume or account sync. Landing reads storage only. See [COURSES.md](COURSES.md) for future original/public-domain courses and provenance rules. New catalogue browser test is part of general verification; verify CI and deployment independently. P0 release/deployment priorities remain; catalogue implemented before expansion at author's request.


## Catalogue QA correction

Initial catalogue CI 48495583009 and 48495533990 failed the KPK review-due deep-link check after preceding catalogue checks passed. Fixed Array.filter callback passing index into due(a, now) by using a unary wrapper. Preserve the test, including due-before-new ordering and future-due exclusion. Recheck corrected run and live smoke workflow before declaring catalogue release verified.


## New immediate blocker — defended pawn policy 6

Prioritize the newly reported 8.Qb3 hanging-promotion regression before curriculum expansion. User's exact FEN is 8/3K4/8/8/8/1Q6/1p1k4/8 b - - 11 8. On equal tactical scores, a legal recapture of equal or greater material means the White capture is not free. Policy 6 adds a defended-retention count ahead of raw retention and promotion pressure, after exact root WDL and tactical minimax; no move is hardcoded. Direct JS result selects Kc1, with Qxb2+ Kxb2 a draw. Rebuild all 240 roots with policy 6, independently verify WDL and new metrics and run both previous and new browser fixtures; publish only via existing guarded release, then confirm live deployment. Keep policy 5 active until successful audited publication. Check latest runs and manifest; verify_live.py accepts matched policy versions >=5. This supersedes the older P0 checklist only where policy version changed.


## Independent course releases — 10 December 2026

Policy 6 release run 48498165392 completed all six regeneration jobs, independent clock/tablebase/PGN/rules/tactical audit, offline browser integration and publication. Published commit b7c578074c21d252a421b5f01c62aa1a33a83d5a; 240 roots, 7479 reference plies, 58461 cache entries, 8 changed lines, zero unresolved roots; reference and runtime policy 6. Philosophy PR #6 merged at 474a77de0a18602f1168bd388dad0c774d1d1449. Catalogue correction general run 48496788382 and its live check 48496788307 passed; policy-6 source commit live run 48498165395 passed against that checkout, not proof of the subsequent policy-6 corpus deployment.

Author requested independently verifiable/releasable units. Read [RELEASES.md](RELEASES.md) for the new KPK/KPKP separate audit/publish/live workflows, artifact seals, stable-root checks, dependency-scoped guard, non-force race-safe retry, and catalogue-only integration. New infrastructure CI/publication/deployment evidence remains to be confirmed; report these separately. Course releases protect generated outputs, not separate Pages hosting. Next: verify new guard tests, each independent release receipt and live identity; retain cache/branch measurement and mode/curriculum priorities.


## Played-line review — 10 December 2026

Added Review my line beside Show line in both KPK and KPKP trainers. Capture the actual accepted White moves and Black replies with their exact position/clock history, including off-reference branches; replay Start/Previous/Next/End and return to the original exercise or solution demonstration. Display legal alternatives and absolute outcomes with side-to-move best-move highlighting after each half-move, clearing at terminal positions. KPK uses the existing local table convention; KPKP reuses validated history-specific outcomes obtained during play, never guesses or queries during replay. If a lookup was unavailable, say so and allow return to retry. Review is read-only apart from marking an unfinished unrecorded attempt assisted; completed results and persistence are untouched. Preserve the actual line when showing the solution, clear on reset/new exercise; no new persistent move-history schema. Rejected incorrect attempts do not enter the played line. Future courses should provide equivalent replay; examination must restrict tablebase review until completion.

Browser regression and live deployment are pending at implementation checkpoint. Independent KPK release 48501445898 passed audit/publication/live checks; catalogue 48501446043 and all three live scopes 48501445884 passed. KPKP independent release 48501445879 failed at contact shard artifact upload (other five regeneration jobs succeeded; audit/publish/live skipped). Preserve audited policy 6; rerun affected KPKP pipeline and verify independent receipt. No change to chess rules, opposition, corpus or progress keys in this UI change.


## Current expansion gate — harder existing courses

Author approved prioritising harder existing courses before any new course. See [DIFFICULTY.md](DIFFICULTY.md) for the expansion gate, version-1 reference-path precision metric, provisional five-level thresholds, challenge filters, measured counts, and ordered remaining Policy 7, Examination, harder-content and calibration work. Phase 1 reclassifies all 440 existing roots in the trainers without changing corpus IDs, legacy PGN metadata, opponent policy or saved progress. CI/browser/live validation of this change is pending. KPKP independent release 48502868409 completed successfully (including live), superseding the earlier artifact failure.
This is the latest priority and supersedes earlier P1/P2 ordering. Resume from the first unfinished phase in DIFFICULTY.md. Do not generate a new course until it passes.


## Policy 7 implementation checkpoint — 10 December 2026

Policy 7 staged for both KPK and KPKP; see [POLICY-7.md](POLICY-7.md). Two future learner decisions, minimax over all exact correct alternatives, budgets 256 local KPK / 64 KPKP, preserve previous WDL/tactical/defended/progress tier, common-budget fallback, no extra online difficulty probes. Direct KPK paired benchmark: all 200 outcomes correct; 667 complete tied searches of 862, 195 fallbacks, 180 changed replies, same-state pressure 115661→129450, critical decisions 597→726 (28 roots improved, 9 worsened, 163 unchanged). KPKP synthetic tests passed; corpus-wide Python/JS parity, six-shard regeneration, complete browser/live verification and publication pending. Corrected the shared 375px filter overflow in source; previous KPK and KPKP browser audits failed mobile QA, so do not claim corrected browser results yet. Existing live policy remains active until verified course artifacts are published. No new roots or progress changes.
Next: inspect all independent release jobs, actual active version markers, paired benchmark and live identity, resolve failures without bypassing gates; continue Examination and harder-content work after acceptance.


## Educational completion checkpoint — 10 December 2026

Educational completion now distinguishes a verified pedagogical checkpoint from formal game adjudication; see [COMPLETION.md](COMPLETION.md). Every current root/branch and demonstration uses the same conservative no-pawn, nonchecked, exact-outcome and choice-rich conversion/draw rules, with optional full play and unchanged grade. Direct evaluation: 308/440 published Policy 7 roots qualify; reference half-moves 11307→6461. KPKP-4bc420130d75 qualifies after 2...g1=Q (14/23 drawing moves). Full PGNs and full-game verification preserved; new CI/browser/live checks pending. Prior Policy 7 releases 48511054750 and 48511054792 passed audit/publish/live. Examination and new difficult positions still pending.


## Examination checkpoint — 10 December 2026

Examination mode implemented for both courses; see [EXAMINATION.md](EXAMINATION.md). Accept all legal moves; hide feedback, hints, lessons and replay while playing; require formal training result, preserve actual best Black outcome, then report first error and all outcome-changing moves, with direct tablebase review. Separate local attempt history and no practice regrading. Direct KPK regression passed all 200 correct and 200 first-error games (133 draws, 67 losses); shared ledger tests passed. KPKP independent novel-branch browser checks and both course release/live checks pending. Complete these gates before generating additional verified Expert/Master roots; preserve existing IDs and perform explicit inventory migration. No new courses or exercises added.

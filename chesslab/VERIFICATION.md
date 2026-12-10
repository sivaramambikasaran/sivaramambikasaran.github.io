# Verification record — v0.1

## Opening Repertoire Studio — pilot implementation checkpoint, 10 December 2026

Author-approved [opening studio specification](docs/OPENING-REPERTOIRE.md) (under chesslab/docs). Implementation is isolated in branch [chesslab/opening-studio-pilot](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/tree/chesslab/opening-studio-pilot), commit c6ab21baf8eeb66cf4bad77f576ee630788e05f3. Pilot CI [48545565135](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48545565135): pinned dependency installation, local engine asset preparation and Node unit tests passed; independent Python reference position, Chromium actual engine/mock Masters, and live Masters probe still pending at this checkpoint. Not merged or deployed. Do not link publicly until all release gates pass.

The 473-exercise endgame release remains accepted and live. Opening recommendations: union of three unrestricted Stockfish MultiPV moves and three most frequently played Lichess Masters moves, deduplicated by legal UCI; any legal user choice allowed; cross-evaluate Masters-only moves. Three Knights is pilot root, not hardcoded restriction. Separate White/Black graph and storage; browser-only Stockfish 19 lite single-threaded WASM and chess.js 1.4.0. Missing/failed provider data explicitly labelled. Before publication: verify real API access, independent rules/variations, browser and error paths, lock dependencies, GPLv3 corresponding-source and BSD notices, package asset deployment and live identity. PGN and training are subsequent work. Human difficulty calibration remains open.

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

C++17 exhaustive solver: PASS. Enumerated 393,216 indexed states; 331,352 met the local legality conditions. Of those 222,564 are White wins and 108,788 draws. All legal successor indices and Bellman win/draw consistency were checked exhaustively. Winning minimax distances were also checked against all successor distances. These checks use the same underlying move generator; they are not independent validation against an external reference. Fifty-move rule omitted.

Content generation: PASS. 48 distinct board configurations, 12 in each selected theme (king manoeuvre, pawn timing, drawing defence, tempo sensitivity). Each has at least three legal moves and exactly one outcome-preserving move under the solver. Tempo group requires opposite-side-to-move validity and a changed WDL outcome. Other groups may also contain tempo-sensitive examples. Selection is deterministic and does not yet include expert difficulty calibration or conceptual labels such as opposition. No immediate promotion in any exercise.

Browser integration: PASS in Chromium using Playwright and an in-memory HTML document. Exercised all 48 positions: incorrect attempt, correct attempt, feedback, legal alternative listing, next exercise and aggregate cycle accuracy/progress. Tested filter, board flip, hint, solution, cycle reset. No JS page exceptions. The sandbox blocked file and localhost navigation, so persistent local-storage behavior across reloads, normal-origin clipboard, mobile and other browsers were not verified. Reviewed desktop screenshot.

PGN: exported 48 single-move games with starting FEN and alternative moves. Not validated with an independent PGN parser or live Lichess import. No claims of deployment, independent tablebase cross-validation, full engine sparring, or expert review.

## v0.2 beta
Internal exhaustive Bellman/minimax checks: PASS for KPK (331352 states; 222564 wins), KQK (368452; 345404 wins), KRK (399112; 376868 wins). Original C++ KPK aggregates reproduced. 200 positions and all 200 complete demonstration lines generated, 133 checkmates and 67 drawing outcomes. No external verification inferred from these internal checks.

GitHub Actions run 48331591129 reproduced the committed tables and corpus byte for byte. Browser dependency installation failed because ubuntu-latest resolved to Ubuntu 26.04, unsupported by the pinned Playwright version. Independent Syzygy and browser tests were skipped in that run. Pin Ubuntu 24.04 and run the independent chess audit before installing browser dependencies. Pages deployment run 48331589040 succeeded. Expert pedagogical and accessibility review remain pending.

## Full-variation update
Run 48331879120 passed all-state independent Syzygy and all exercise, SAN, demonstration and PGN parser checks. Browser run reached the move-history assertion after playing all 200 positions and testing review persistence; the history was inside a collapsed details element. The updated UI exposes move history by default and CI explicitly tests that a correct nonterminal opening move does not record completion, the main entry point redirects to full play, and Next unlocks only at a terminal ending. Rerun results pending.

## KPKP generation
GitHub Actions 48339197897 completed successfully with local Syzygy WDL/DTZ and python-chess. Generated 200 unique White-to-move positions, 123 wins / 77 draws, 4595 reference plies, all legal alternatives at each reference state and terminal demonstrations. Candidate classes are geometric/first-move/tempo criteria, not claims of specific named theoretical patterns. Independent published-file/JS/browser tests added, results pending. Live off-reference API, rule-50 boundary and pedagogical review remain separate QA gates.

## Stronger opponent policy
Previous KPK/KPKP full verification succeeded (48340151690, 48340151746). Direct KPK simulation: all 200 terminated under stronger policy, 1,659 Black replies, 726 changed; selection compared with all optimal moves. KPKP policy unit checks passed for WDL precedence, delaying forced loss, avoiding immediate draws, scarce correct replies and avoiding repeated positions. KPKP reference rebuild and end-to-end regression remain separate gates.


## Policy-5 release checkpoint — 10 December 2026

[Run 48490398187](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48490398187), audited code commit 0d834a037ebf739a845ab6536bec99db8e4b852e: six regeneration jobs, candidate assembly, independent clock/tablebase/PGN/JS rules verification, offline browser integration and publication all passed. Published commit 481b5eff9674bc917a58af4841c93793073df310 contains policy-5 manifest and release-report.json: 240/240 roots, 7367 reference plies, 166 changed lines, 57794 cache entries across six shards, zero unresolved roots. General verification run 48490398222 succeeded. Actual Pages deployment, artifact-to-served identity, specific live regression smoke test, cache-hit measurements and expert review remain open. Reference-only offline coverage is not exhaustive off-reference history correctness. See [handover](docs/PROJECT-CONTINUITY.md).


## Solution playback regression — 10 December 2026

Added browser checks for initial and every subsequent solution-table row, both sides to move, winning and drawing demonstrations, terminal clearing and reset. KPKP checks current verified reference data and asserts no external requests in strong-cache mode. These are UI consistency checks against local audited chess data, not new tablebase-generation proofs. CI results and live deployment must be confirmed separately.


## Course catalogue QA — 10 December 2026

New test_catalogue.py checks generated ID index against both published corpora, fresh and seeded existing local storage, obsolete ID exclusion, latest-result progress, due/new counts, deep links to actual roots/queues, planned course non-navigation, source/search filters, local artwork, mobile overflow, corrupt storage and absence of external tablebase requests. Landing reads but does not write progress. The prior redirect assertion is replaced by direct trainer entry and catalogue integration. Browser screenshots are CI artifacts; execution/deployment not yet verified at implementation checkpoint. Prior solution-table general verification run 48494020150 passed.


## Catalogue review-link correction — 10 December 2026

Runs 48495583009 and 48495533990 failed at the KPK review-due deep-link assertion after the preceding catalogue progress and Continue checks passed. Root cause: passing due(a, now=Date.now()) directly to Array.filter supplied the array index as now. Corrected with an explicit unary callback, bumped the script version, and strengthened the queue-order and future-due exclusion assertions. The original failed assertions remain. A live deployment check is added separately; verification of the corrected commit is pending at this checkpoint.


## Policy-6 defended retention regression

Direct execution of JS Rules/Tactical/Challenge on exact 8.Qb3 history selected Kc1 on tied WDL assumption; all seven tactical scores -900, defended retention 1 for Kc1 and 0 for all other moves. Legal Qxb2+ Kxb2 results in insufficient material. The published analogous Kc7 reference independently records all Black outcomes as loss. New test_defence.py independently probes the exact user history with Syzygy and checks ranking; node tests check both fixtures and WDL precedence; browser test exercises actual opposition path with external lookups blocked. Full release and deployment pending; do not conflate direct heuristic regression with verified exact-history WDL or full publication.


## Platform-wide opposition acceptance standard — 10 December 2026

Author approved the governing principle in [PHILOSOPHY.md](docs/PHILOSOPHY.md): The computer must not merely preserve the theoretical outcome; it must make achieving that outcome as challenging as reasonably possible for the learner. Every course must independently verify objective preservation and assess practical resistance separately, including counterplay, recaptures, meaningful sacrifices and unnecessary material loss. Document engine/tablebase limits, full-line replay and reference/live parity. No claim that current courses already meet a globally optimal human-difficulty criterion; the policy-6 release is separately gated.


## Independent release architecture — 10 December 2026

Policy 6 release run 48498165392 completed all six regeneration jobs, independent clock/tablebase/PGN/rules/tactical audit, offline browser integration and publication. Published commit b7c578074c21d252a421b5f01c62aa1a33a83d5a; 240 roots, 7479 reference plies, 58461 cache entries, 8 changed lines, zero unresolved roots; reference and runtime policy 6. Philosophy PR #6 merged at 474a77de0a18602f1168bd388dad0c774d1d1449. Catalogue correction general run 48496788382 and its live check 48496788307 passed; policy-6 source commit live run 48498165395 passed against that checkout, not proof of the subsequent policy-6 corpus deployment.

Added real-Git regression suite test_course_release.py; checks scoped dependency additions/deletions, shared files, concurrent unrelated commits, same-course stale publication, root identity and artifact integrity. KPK and KPKP release jobs seal independently audited output bundles, verify current relevant tree identity, publish only allowlisted paths with a fast-forward push and bounded retry, and independently check live deployment. Catalogue integration is separate. New workflow execution and postpublication identity results pending; see [RELEASES.md](docs/RELEASES.md).


## Actual played-line review regression

Added KPK win/draw and KPKP actual off-reference Qe1 branch replay tests, matching every displayed FEN, SAN/history, board pieces, legal move outcomes and best-move classes to the current local table or history-specific analyzed outcomes. Verify forward/backward/first/last, terminal clearing, read-only board, completed result/storage unchanged, unfinished review assistance, restoration of live state and demonstration, reset, and blocked external tablebase requests. JS source syntax checked; full browser CI and live verification pending. Independent KPK release 48501445898 succeeded, catalogue 48501446043 and live matrix 48501445884 succeeded; KPKP release 48501445879 interrupted by contact shard upload, audit skipped.


## Difficulty version 1

Author approved prioritising harder existing courses before any new course. See [DIFFICULTY.md](docs/DIFFICULTY.md) for the expansion gate, version-1 reference-path precision metric, provisional five-level thresholds, challenge filters, measured counts, and ordered remaining Policy 7, Examination, harder-content and calibration work. Phase 1 reclassifies all 440 existing roots in the trainers without changing corpus IDs, legacy PGN metadata, opponent policy or saved progress. CI/browser/live validation of this change is pending. KPKP independent release 48502868409 completed successfully (including live), superseding the earlier artifact failure.
Direct JS evaluation on all 200 KPK and 240 KPKP roots: levels F/I/A/E/M = 108/42/38/11/1 and 40/68/91/35/6. Only Move 54/119; Precision Marathon 15/41; necessary underpromotion 0/0. This is reference-path heuristic evidence, not human calibration. Regression tests added and workflow dependency/live scopes updated.


## Policy 7 verification checkpoint

Policy 7 staged for both KPK and KPKP; see [POLICY-7.md](docs/POLICY-7.md). Two future learner decisions, minimax over all exact correct alternatives, budgets 256 local KPK / 64 KPKP, preserve previous WDL/tactical/defended/progress tier, common-budget fallback, no extra online difficulty probes. Direct KPK paired benchmark: all 200 outcomes correct; 667 complete tied searches of 862, 195 fallbacks, 180 changed replies, same-state pressure 115661→129450, critical decisions 597→726 (28 roots improved, 9 worsened, 163 unchanged). KPKP synthetic tests passed; corpus-wide Python/JS parity, six-shard regeneration, complete browser/live verification and publication pending. Corrected the shared 375px filter overflow in source; previous KPK and KPKP browser audits failed mobile QA, so do not claim corrected browser results yet. Existing live policy remains active until verified course artifacts are published. No new roots or progress changes.
CI requires exact WDL, all 440 full endings, independent Python/JS precision score parity for KPKP, reference/live move agreement, legal PGNs, retained prior safeguards and responsive filter checks; see policy document for limitations and evidence.


## Educational completion upgrade

Educational completion now distinguishes a verified pedagogical checkpoint from formal game adjudication; see [COMPLETION.md](docs/COMPLETION.md). Every current root/branch and demonstration uses the same conservative no-pawn, nonchecked, exact-outcome and choice-rich conversion/draw rules, with optional full play and unchanged grade. Direct evaluation: 308/440 published Policy 7 roots qualify; reference half-moves 11307→6461. KPKP-4bc420130d75 qualifies after 2...g1=Q (14/23 drawing moves). Full PGNs and full-game verification preserved; new CI/browser/live checks pending. Prior Policy 7 releases 48511054750 and 48511054792 passed audit/publish/live. Examination and new difficult positions still pending.
New browser tests cover all roots in both modes, original full references, checkpoint alternatives and continuation without regrading. Thresholds are heuristic, not a human difficulty proof.


## Examination checkpoint

Examination mode implemented for both courses; see [EXAMINATION.md](docs/EXAMINATION.md). Accept all legal moves; hide feedback, hints, lessons and replay while playing; require formal training result, preserve actual best Black outcome, then report first error and all outcome-changing moves, with direct tablebase review. Separate local attempt history and no practice regrading. Direct KPK regression passed all 200 correct and 200 first-error games (133 draws, 67 losses); shared ledger tests passed. KPKP independent novel-branch browser checks and both course release/live checks pending. Complete these gates before generating additional verified Expert/Master roots; preserve existing IDs and perform explicit inventory migration. No new courses or exercises added.

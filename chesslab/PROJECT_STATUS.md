# ChessLab v0.2 beta — 9 December 2026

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

The main /chesslab/ URL now opens /chesslab/v02/, the full-variation beta. The old single-move prototype is archived at /chesslab/legacy.html.

- 200 KPK positions; 50 each in king manoeuvres, pawn timing, drawing defence and tempo sensitivity; original 48 retained.
- Exact internal retrograde tables for KPK, KQK and KRK; 331,352 + 368,452 + 399,112 valid states. Exhaustive Bellman/distance checks passed in the generation environment. KPK totals independently reproduced by existing C++ implementation. Independent Syzygy WDL and validity verification passed for all three tables in run 48331879120, including exercise alternatives, SAN, full PVs and PGN parser checks.
- 133 winning demonstration lines end in mate; 67 drawing lines end by capture, stalemate or threefold repetition. User can choose any outcome-preserving move after the initial critical move. Table distances: KPK to winning promotion/mate, KQK/KRK to mate.
- Four original concept lessons plus promotion and study notes. Difficulty is heuristic: 100 foundation, 59 intermediate, 41 advanced. Geometry tags are not proof of a concept.
- Local spaced review (1/3/7/14/30/60/120 days; missed items 10 min), fixed-set timed cycles with pause/resume and target 75% of prior completed cycle; no account or synchronisation.
- Automated independent checks and browser QA: see CI workflow and current results. Independent expert/pedagogical review and actual user difficulty calibration remain pending.
- Exact table values ignore fifty-move/repetition claims; trainer automatically claims at threefold/100 halfmoves for practice. KPK distance optimises promotion, not global distance to mate.
- No content licence selected. All new content original; third-party tools used for verification only.

Do not promote beta to stable until external tablebase, legal-line, browser and human review gates are satisfied.

## Piece artwork update
Both trainers now render classical Cburnett SVG pieces instead of platform-dependent Unicode glyphs. v0.2 includes all 12 local SVG assets and visual promotion choices; v0.1 embeds its three required assets to remain offline-capable. BSD 3-Clause attribution is retained. Added browser asset-load checks; deployment and visual review tracked in Actions.

## Full-variation training update
Every exercise requires playing the assigned side until checkmate or the drawing conclusion. The computer replies automatically, all WDL-preserving moves are accepted, and Next exercise remains disabled until the ending or demonstration is finished. Explicit Skip records a failed attempt. Move history is visible by default, with move numbers, turn status and count. The v0.1 generator now writes legacy.html to avoid overwriting the main entry point. The browser regression test covers the redirect and ensures a correct first move cannot register a solved exercise. New browser/Pages run results pending.

## Always-White training
All 200 active exercises begin with White to move and the learner plays White. The 67 original Black-to-move defensive positions are colour-swapped and rank-reflected; the internal canonical table indices and saved review IDs remain unchanged. Displayed FEN, SAN, coordinates, pieces and exported PGNs use the normalized position. White starts at the bottom by default; manual board flip remains available. Independent tests check the normalized PGNs and actual browser move mapping. Deployment and regression test results pending.

## KPKP module (v0.3 development)
Generate 200 independently sampled king-and-pawn versus king-and-pawn positions (40 each in five candidate classes: races, contact, blockade, king activity, tempo). All start White to move; require unique outcome-preserving first move and full demonstration. Generation uses independent local Syzygy WDL and DTZ via python-chess in GitHub Actions. No corpus is marked verified until the generation and validation complete. KPK remains intact.

### KPKP generation and publication
Run 48339197897 succeeded: 200 original positions, 40 in each of five classes; 123 wins and 77 draws; 13 foundation, 151 intermediate and 36 advanced. 4595 reference half-moves, each with independently probed Syzygy outcomes for all legal alternatives. Corpus, full PGNs and browser trainer published under /chesslab/kpkp/; linked from KPK. The reference lines are playable offline once loaded. Alternative branches may need Lichess API availability. New separate independent corpus / JS rules / browser regression checks initiated; do not describe them as passed until verified. Existing always-White KPK verification run 48338275866 succeeded.

## Challenging Black replies — 10 December 2026
Previous KPK and KPKP published verification runs 48340151690 and 48340151746 succeeded. New KPK challenge policy implemented and executed across all 200 roots: 1659 computer replies, 726 differed from the previous selection; all 200 reached a terminal state. KPKP stronger reference-line rebuild uses identical roots, exact WDL first, DTZ in decisive positions and White correct-reply scarcity in draws. Generation and publication are tracked separately.

KPKP runtime challenge ranking is implemented for both cached and live branches. Older caches without pressure metrics now require exact live lookup for tied Black replies; failure pauses training. New reference cache rebuild is running in Actions 48468784114; no claim that the refreshed lines are published until they are imported and audited. Added five direct policy tests and bounded live successor lookahead; the most difficult practical line is heuristic, not uniquely defined by tablebase WDL.

## KPKP promotion usability
The promotion controls have been moved from below the board into a native modal with four classical piece choices, keyboard shortcuts Q/R/B/N, Escape/cancel and mobile viewport layout. The pawn is not moved until the player chooses a piece, and normal tablebase validation still applies. Added actual board-click, dialog visibility, cancellation and queen-selection regression tests; new browser run pending.

## Critical pawn races — 10 December 2026
Original race audit: 21/40 Black promotions and 17/40 both sides promoted (any piece). Published stronger KPKP references from successful run 48468951893 for all 200 unchanged roots (5,178 plies, 197 reference lines changed); direct JS comparison passed 55723 legal moves and 2501 Black rankings. 15 original race exercises now have explicit both-queen evidence within 12 plies and are selectable via Critical pawn races. The additional 40-position dedicated corpus (20 both queen, 20 immediate Black queen after a wrong White move) is generated by critical.py, workflow 48470612525; pending publication and validation. Existing progress IDs unchanged.

## Critical race corpus publication
Published 40 new exact-tablebase exercises from successful generation run 48470612525: 20 both queen, 20 wrong White move permits Black queen; 14 wins, 26 draws. Total 240 KPKP / 440 ChessLab; 55 critical-labelled positions. Direct JS checks passed 14872 legal alternatives and terminal outcomes for all 40. All roots preserved. New full-corpus CI pending.

Human-specific browser ranking is implemented behind manifest replyPolicy=3 so the currently verified v2 reference cache remains intact until the complete replacement corpus is audited. The new runtime and Python generator use the same promotion priority and king-support metric. No hardcoded fixture moves in runtime. Workflow 48475446922 is rebuilding all roots.

Active runtime policy 3 is enabled with verified policy-2 reference data. In the transition, Black's WDL-optimal viable pawn advances are preferred using local rules and existing WDL metadata; novel branches use exact online tablebase lookup, with explicit failure handling. Full reference regeneration 48475446922 remains running; offline-only regression is restored once reference policy reaches 3. Direct local screenshot geometry checks prefer b3 and b2 over king moves; independent exact fixture audit and full browser regression pending.

## Material-preserving opposition (runtime policy 4)
User reported 1.e7 b3 2.e8=Q b2 3.Qe1 b1=Q 4.Qxb1. New ranking preserves exact WDL, then maximizes Black non-king material surviving any immediate legal White reply, then active race pressure, surviving material value, and prior distance/pressure tie-breaks. This one-ply conservative heuristic is not an exact human difficulty measure and does not prohibit necessary sacrifices. Both cached/live paths updated; exact fixture and browser tests added. Policy-2 references retained pending policy-4 rebuild. Prior policy-3 rebuild succeeded (48475446922), but runtime-3 full browser run 48475992293 failed on an incomplete exercise; regression remains open.

## Tactical minimax — runtime policy 5
Bounded Black-perspective legal-move alpha-beta search: 3 plies after candidate (2 for three-piece endings), plus up to 2 quiescence plies for captures, promotions and check evasions. Same completed depth for all candidates, 12,000-node per-candidate budget, deterministic depth fallback. Root WDL remains mandatory; tactical net material (including terminal mate/draw) precedes immediate retention, active promotion and distance criteria. Legal captures and recaptures distinguish defended pieces from free pieces; tactical material gain may justify a sacrifice. Search is a heuristic, not an exact deeper WDL search. Both live/cached Black paths updated; older policy-2 reference lines remain pending regeneration. Prior policy-4 independent fixture passed (48477752210: Ka2 WDL loss, all four promotions loss, retention 1 vs 0); that run later failed on a draw exercise near the fifty-move boundary, and browser regression 48477752207 failed on KPKP-d27a24481549. Neither is marked resolved.

Independent python-chess minimax oracle added for seven fixtures, plus actual Syzygy-filtered screenshot regression. Offline policy-5 staging uses the identical JS search via a persistent Node process, writes separate staged data and reports unresolved roots rather than replacing the verified policy-2 corpus. Full regeneration is manual workflow_dispatch only; independent tactical audit runs on relevant pushes. Neither staged rebuild nor live end-to-end QA is claimed complete.

## KPKP consolidation
Run 48488131941 passed the independent tactical minimax oracle; 48488132027 passed published corpus/PGN and Node tests but failed browser on KPKP-d27a24481549 (White win, c6c7). Root cause candidate: live moves sorted only by WDL, so test White may cycle instead of converting. Added DTZ/progress-aware sorting, path-specific legacy-cache guard, raw WDL/DTZ cache keyed by legal position, actual clock/repetition checks, exact recursion at DTZ rounding boundary and detailed failure trace. Training retains automatic 100-halfmove/third-occurrence draw convention, not the full optional FIDE claim protocol. Full release regeneration and gates are tracked separately.

Consolidation release workflow: six parallel theme jobs, independently replay all 240 roots, create raw branch-cache shards and complete master/split PGNs, verify staged data, and run full browser suite with external tablebase calls blocked. Publish job is gated on all successful checks and unchanged master SHA. No new corpus marked published before the workflow succeeds. GitHub Actions token commits may require a separate Pages build trigger; verify deployment explicitly.


## Handover checkpoint — 10 December 2026

Read [the project handover](docs/PROJECT-CONTINUITY.md) first. Release run [48490398187](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48490398187) passed all six regeneration jobs, assembly, independent clock/tablebase/PGN/JS verification, offline browser integration and publication. Master commit 481b5eff9674bc917a58af4841c93793073df310 contains policy-5 reference and runtime manifest and release-report.json: 240 roots, 137 wins/103 draws, 7367 reference plies, 166 changed lines, 57794 cache entries across six shards and zero unresolved roots. Critical filter count 126. The previously failing KPKP-d27a24481549 has a 21-ply regenerated reference; full release browser gate passed. Specific live smoke testing and log inspection remain. General verification 48490398222 passed.

Next: verify actual live Pages deployment and audited artifact identity, measure cache effectiveness and sample off-reference branches, then implement Learn/Practise/Examination and start 100 original KPPK exercises. The proposed curriculum totals 2,000 active pawn exercises; 440 currently exist. Expert review and exhaustive arbitrary-history correctness are not certified. See handover for complete checklist.


## Solution playback table refresh — 10 December 2026

Fixed user-reported stale move/outcome table after Next solution move in v02 (KPK); KPKP now also displays verified alternatives at the initial demonstration position and refreshes on every ply. KPKP uses the exact current reference history and converts side-to-move WDL to absolute White/Black result; best moves are highlighted for the current side. Both modules clear alternatives at terminal positions/reset. Updated script cache versions. Added full-line browser regressions for winning and defensive/drawing examples in both modules, comparing each displayed SAN/outcome/highlight against the corresponding local table or verified reference row. CI and live deployment verification pending at implementation checkpoint. No corpus, opponent ranking, or saved progress schema changes.


## Course catalogue — 10 December 2026

The former redirect at `/chesslab/` is replaced by a responsive branded course catalogue. Two available original courses (200 KPK and 240 KPKP); two planned courses (100 KPPK and 250 KPPKP). Course cards use original board compositions/verified roots and existing attributed piece artwork. Search and content-source filters support future original and public-domain classic courses. Local progress reads the existing storage keys and actual corpus IDs without writing; Continue and Review due/new deep links select existing roots/queues, with trainer navigation back to catalogue. No corpus, saved schema, opponent policy or direct course URLs changed. Added reproducible ID index and browser tests; CI/live deployment verification pending. See docs/COURSES.md. Prior solution-table fix general verification run 48494020150 passed; KPKP run 48494020168 was last observed in progress.


## Catalogue QA correction — 10 December 2026

Initial catalogue CI runs 48495583009 and 48495533990 exposed a KPK review-due link bug: Array.filter supplied an index as the optional timestamp parameter. Corrected the callback and cache-busted the trainer script; added explicit ordering and future-due exclusion checks. Earlier solution-table fix passed KPKP run 48494020168 as well as general run 48494020150. Corrected catalogue CI/live verification remains pending until actual evidence is available.


## Defended-pawn opposition (staged policy 6) — 10 December 2026

User supplied full variation ending 8.Qb3 with Black to move at FEN 8/3K4/8/8/8/1Q6/1p1k4/8 b - - 11 8. Policy 5 selects a hanging promotion on equal tactical scores because immediate retention counts even a queen sacrifice as a pawn capture. Analogous published reference with White Kc7 has all Black WDL=-1 and all tactical scores -900. Direct JavaScript test of exact user position: Kc1 and all promotions score -900, new defended-retention metric 1 vs 0; Kc1 ranks first on equal WDL. After Kc1, Qxb2+ Kxb2 draws by insufficient material. Added recapture-aware secondary metric, independent Python/JS implementations, Syzygy fixture, live-path browser regression and audited 240-root rebuild. Exact WDL remains first, then tactical minimax, then defended retention; this is not a full exchange proof. Existing policy 5 remains active until the complete policy-6 release passes all gates. No hardcoded moves. Check CI and published manifest before claiming active or deployed.


## Governing philosophy — 10 December 2026

Author approved: **The computer must not merely preserve the theoretical outcome; it must make achieving that outcome as challenging as reasonably possible for the learner.** Applies to all present and future content, original and public-domain, with exact or documented approximate objective correctness taking precedence. Canonical specification: [docs/PHILOSOPHY.md](docs/PHILOSOPHY.md). Future development and release checks must follow it. Documentation change only; does not certify pending policy-6 tests or change the current corpus.


## Independent release architecture — 10 December 2026

Policy 6 release run 48498165392 completed all six regeneration jobs, independent clock/tablebase/PGN/rules/tactical audit, offline browser integration and publication. Published commit b7c578074c21d252a421b5f01c62aa1a33a83d5a; 240 roots, 7479 reference plies, 58461 cache entries, 8 changed lines, zero unresolved roots; reference and runtime policy 6. Philosophy PR #6 merged at 474a77de0a18602f1168bd388dad0c774d1d1449. Catalogue correction general run 48496788382 and its live check 48496788307 passed; policy-6 source commit live run 48498165395 passed against that checkout, not proof of the subsequent policy-6 corpus deployment.

Implemented separately scoped KPK and KPKP audit/publication/live workflows, catalogue integration workflow, shared dependency fingerprints, sealed output bundles, per-course release-identity receipts, non-force concurrent publication retry and real-Git regression tests. Existing corpus and local progress keys unchanged by infrastructure changes. New infrastructure verification pending; see [RELEASES.md](docs/RELEASES.md).

## Played-line review — 10 December 2026

Added Review my line beside Show line in both KPK and KPKP trainers. Capture the actual accepted White moves and Black replies with their exact position/clock history, including off-reference branches; replay Start/Previous/Next/End and return to the original exercise or solution demonstration. Display legal alternatives and absolute outcomes with side-to-move best-move highlighting after each half-move, clearing at terminal positions. KPK uses the existing local table convention; KPKP reuses validated history-specific outcomes obtained during play, never guesses or queries during replay. If a lookup was unavailable, say so and allow return to retry. Review is read-only apart from marking an unfinished unrecorded attempt assisted; completed results and persistence are untouched. Preserve the actual line when showing the solution, clear on reset/new exercise; no new persistent move-history schema. Rejected incorrect attempts do not enter the played line. Future courses should provide equivalent replay; examination must restrict tablebase review until completion.

KPK independent release 48501445898 passed all jobs, catalogue 48501446043 and live matrix 48501445884 passed. KPKP independent release 48501445879 failed at contact artifact upload, not generation; final audit/publication skipped. New playback QA pending.


## Difficulty upgrade — 10 December 2026

Author approved prioritising harder existing courses before any new course. See [DIFFICULTY.md](docs/DIFFICULTY.md) for the expansion gate, version-1 reference-path precision metric, provisional five-level thresholds, challenge filters, measured counts, and ordered remaining Policy 7, Examination, harder-content and calibration work. Phase 1 reclassifies all 440 existing roots in the trainers without changing corpus IDs, legacy PGN metadata, opponent policy or saved progress. CI/browser/live validation of this change is pending. KPKP independent release 48502868409 completed successfully (including live), superseding the earlier artifact failure.


## Policy 7 implementation checkpoint

Policy 7 staged for both KPK and KPKP; see [POLICY-7.md](docs/POLICY-7.md). Two future learner decisions, minimax over all exact correct alternatives, budgets 256 local KPK / 64 KPKP, preserve previous WDL/tactical/defended/progress tier, common-budget fallback, no extra online difficulty probes. Direct KPK paired benchmark: all 200 outcomes correct; 667 complete tied searches of 862, 195 fallbacks, 180 changed replies, same-state pressure 115661→129450, critical decisions 597→726 (28 roots improved, 9 worsened, 163 unchanged). KPKP synthetic tests passed; corpus-wide Python/JS parity, six-shard regeneration, complete browser/live verification and publication pending. Corrected the shared 375px filter overflow in source; previous KPK and KPKP browser audits failed mobile QA, so do not claim corrected browser results yet. Existing live policy remains active until verified course artifacts are published. No new roots or progress changes.


## Educational completion upgrade

Educational completion now distinguishes a verified pedagogical checkpoint from formal game adjudication; see [COMPLETION.md](docs/COMPLETION.md). Every current root/branch and demonstration uses the same conservative no-pawn, nonchecked, exact-outcome and choice-rich conversion/draw rules, with optional full play and unchanged grade. Direct evaluation: 308/440 published Policy 7 roots qualify; reference half-moves 11307→6461. KPKP-4bc420130d75 qualifies after 2...g1=Q (14/23 drawing moves). Full PGNs and full-game verification preserved; new CI/browser/live checks pending. Prior Policy 7 releases 48511054750 and 48511054792 passed audit/publish/live. Examination and new difficult positions still pending.


## Examination checkpoint

Examination mode implemented for both courses; see [EXAMINATION.md](docs/EXAMINATION.md). Accept all legal moves; hide feedback, hints, lessons and replay while playing; require formal training result, preserve actual best Black outcome, then report first error and all outcome-changing moves, with direct tablebase review. Separate local attempt history and no practice regrading. Direct KPK regression passed all 200 correct and 200 first-error games (133 draws, 67 losses); shared ledger tests passed. KPKP independent novel-branch browser checks and both course release/live checks pending. Complete these gates before generating additional verified Expert/Master roots; preserve existing IDs and perform explicit inventory migration. No new courses or exercises added.

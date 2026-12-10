# ChessLab — project handover and continuity

**Last checked:** 10 December 2026 (IST). **Examination merge:** `a4c0d29f8d45cf173f0963580350ed26aafb6af1`. **Latest accepted inventory publication:** `f389e0e62b9d4c26822770261b3b4682fe34c732` (473 roots; independent audit and live passed). This document is the entry point for a new developer or ChatGPT conversation; GitHub and verified artifacts, not chat history, are authoritative. Status below is a dated snapshot, not a live guarantee.

## 1. Start here in every new chat

1. Open [repository](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io) and locate `chesslab/`. Default branch: master. This is also a personal academic website; keep changes scoped to ChessLab and its dedicated workflows.
2. Read this file in full, then [PHILOSOPHY.md](PHILOSOPHY.md), [COURSES.md](COURSES.md), [RELEASES.md](RELEASES.md), [DIFFICULTY.md](DIFFICULTY.md), [POLICY-7.md](POLICY-7.md), [COMPLETION.md](COMPLETION.md), [EXAMINATION.md](EXAMINATION.md), [CALIBRATION.md](CALIBRATION.md), [PROJECT_STATUS.md](../PROJECT_STATUS.md), [README.md](../README.md), [ROADMAP.md](../ROADMAP.md), [VERIFICATION.md](../VERIFICATION.md) and [KPKP README](../kpkp/README.md). Older entries are historical; the latest dated evidence and actual source supersede them.
3. Inspect master HEAD, manifest, relevant source and GitHub Actions jobs/steps/artifacts. Report what is implemented, tested, staged, published and deployed separately. Never infer successful release from a green unit test or generation job.
4. Work on current master (or a feature branch based on it), not an old handover branch. Use the independent release process in [RELEASES.md](RELEASES.md). The historical whole-master guard is replaced by course dependency fingerprints; unrelated docs/site/course changes need not block an audited release. Changes to actual shared dependencies still require re-audit.
5. Continue from the first unfinished task in Section 4; preserve all previously verified functionality, identifiers and progress. At each milestone, update continuity, status and verification records in GitHub; include commit, run/artifact IDs, exact test scope, failures and next actions. Do not claim work was performed unless there is evidence.

## 2. Product vision and non-negotiables

> **The computer must not merely preserve the theoretical outcome; it must make achieving that outcome as challenging as reasonably possible for the learner.**

Author-approved, mandatory for every course and all interactive content, including original and verified public-domain material. [PHILOSOPHY.md](PHILOSOPHY.md) is the governing specification: objective correctness first, meaningful practical resistance among equivalent moves, independent verification and no gratuitous material loss. Apply to all future academies, not just KPKP.

ChessLab is an original, computationally rigorous training platform. The long-term loop is Play → Analyse → Identify → Learn → Practise → Repeat → Master. The pawn-endgame academy establishes the verified curriculum before connecting to opt-in Lichess/Chess.com game imports, mistake mining, personalised Woodpecker sets, and unseen-position mastery assessment.

- Independently generate original courses; separately allow accurately attributed editions of verified public-domain classic chess books. Never transcribe protected text, curated collections, annotations or ordering. Verify work/edition and jurisdiction, record provenance and third-party licences. See [COURSES.md](COURSES.md). Keep personal game records and credentials out of the public repository.
- Always play White, White to move at the start and White at the bottom. Normalise canonical Black-to-move KPK roots by colour exchange and rank reflection (square XOR 56); preserve stable IDs. The legacy prototype is historical.
- In Practice, accept all moves preserving the assigned theoretical objective; in Examination accept every legal move and assess after formal adjudication. Require demonstration of the intended technique, not just a correct opening move; use verified educational completion or a formal terminal result, per [COMPLETION.md](COMPLETION.md). A skip or reveal is not an unassisted solve. Preserve review records, local-storage compatibility, and separate module progress.
- Use resourceful, challenging Black opposition within exact theoretical constraints. Do not confuse WDL/DTZ with practical difficulty. Teach concepts with original explanations, motivations, examples, counterexamples and graded practice. Concept tags and difficulty heuristics require independent pedagogical review.
- Prefer local/cached tablebase facts; use exact online Lichess lookups for uncached supported positions and pause on errors instead of guessing. Do not send personal details or full game history. Never silently downgrade correctness to a heuristic engine move.
- Explicit promotion UI with Q/R/B/N, cancellation, mouse/touch and keyboard; no auto-queen. Maintain legal move, FEN, SAN and board consistency.
- Keep existing release data intact until its replacement passes every gate. Quality over quantity. Review licensing, accessibility, privacy, security, and naming before public stable release.

## 3. Current authoritative snapshot — 10 December 2026

| Module | Active roots | Current status |
|---|---:|---|
| KPK | 218 (139 wins, 79 draws) | Policy 7 and Examination independently verified, published and live |
| KPKP | 255 (144 wins, 111 draws) | Policy 7 reference and runtime; latest independent release, browser and live gates passed |
| Total | 473 | Beta; 33 verified Expert/Master additions published and live |
| Legacy | 48 | Archived prototype, not additional active roots |

The current KPKP manifest directly confirms replyPolicy=7, runtimeReplyPolicy=7, 7990 reference plies, 91575 cache entries across seven shards and 135 critical-race filter matches (not the number of dedicated critical roots). Legacy manifest difficulty counts are not the new five-level heuristic. Cache count is not a measured hit rate. Prior Policy 7 release runs 48511054750 and 48511054792 passed audit/publish/live according to the recorded release checkpoint.

### Opposition and educational completion

Policy 6 adds defended-retention ahead of raw retention after exact WDL and tactical minimax. Policy 7 adds sustained practical difficulty within the strongest equal safety/progress tier. For L legal moves and G objective-preserving moves, immediate demand is zero if L<=1, otherwise floor(100*(L-G)/L)+100 if G=1 (no bonus otherwise). Minimise over all correct learner alternatives and maximise over eligible computer choices across two future learner decisions. Budgets: 256 KPK / 64 KPKP nodes per tied group; discard all partial scores on incomplete evaluation and fall back to prior policy. No extra online probes solely for difficulty; exclude repeat positions and post-pawn routine play. See [POLICY-7.md](POLICY-7.md) for exact tier, scope and limitations. KPK paired benchmark: 200/200 terminal success, 180 changed replies, 667 complete contests, 195 fallbacks; critical decisions 597→726 (+21.61%), same-state pressure 115661→129450 (+11.92%); 28 roots improved, 9 worsened, 163 unchanged. Candidate F/I/A/E/M distribution 41/49/54/38/18 vs 108/42/38/11/1. These are heuristics, not human-calibrated ratings. Recorded KPKP Policy 7 release benchmark (see COMPLETION.md): 24 changed lines, 200 completed contests of 939, 739 budget fallbacks, 36 changed replies, same-state pressure 30961→33447, critical count 733→735.

Author-approved complementary principle: maximise the educational value of every required move; avoid premature completion and pointless continuation. [COMPLETION.md](COMPLETION.md): no pawns, learner not checked, exact objective preserved; balanced pawnless major-piece draw with >=8 drawing moves and >=60% drawing choices, or uncomplicated Q/R versus bare king win with >=5 winning moves and >=80% winning choices. Continue if precision remains necessary; formal results always end play. Rules are course-specific: never apply pawn-course checkpoints to a course teaching the resulting ending. Optional full play remains available in Practice. Expanded corpus evaluation: 322/473 qualify (138 KPK, 184 KPKP), 12372→7394 half-moves (4978 fewer, about 40.23%). KPKP-4bc420130d75 after 1.a7 g2 2.a8=Q g1=Q has 14/23 drawing moves; stop in Practice, not Examination. Full references and PGNs remain intact.

### Examination

[EXAMINATION.md](EXAMINATION.md), merged [PR #12](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/pull/12), accepts all legal moves, hides hints, solutions, lessons, difficulty evidence, tablebase and replay until completion. Black dynamically pursues the best actual outcome after mistakes, including winning conversion. Require formal training result, not educational checkpoint; automatic third occurrence / 100 halfmoves and mate priority are the existing training convention, not full optional FIDE claim rules. Postgame report includes goal, actual result, elapsed time, objective success, error-free success, all outcome-changing errors and first-error replay with correct alternatives. Do not count preserving an already lost position as another error. Exam history separate from practice, review and Woodpecker records; last 200 attempts per course, local self-assessment, no proctoring or unfinished-game reload persistence. Direct KPK 400-game regression passed (200 correct, 133 deliberate win-to-draw and 67 draw-to-loss first moves); all first errors identified. This is computational evidence, not browser acceptance.

## 4. Current acceptance and immediate next tasks — 10 December 2026

### Opening Repertoire Studio — pilot implementation checkpoint, 10 December 2026

Author-approved [opening studio specification](OPENING-REPERTOIRE.md) (under chesslab/docs). Implementation is isolated in branch [chesslab/opening-studio-pilot](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/tree/chesslab/opening-studio-pilot), commit c6ab21baf8eeb66cf4bad77f576ee630788e05f3. Pilot CI [48545565135](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48545565135): all pilot gates passed (job 149148653545): pinned assets, 4/4 Node tests, Python-chess independent Three Knights root, actual local Stockfish Chromium MultiPV and mocked Masters union, illegal/custom move handling, reload persistence and mobile layout. Separate actual browser Masters probe after 3...Nf6 succeeded without a token: 18255 games, top moves f1b5 (Bb5), d2d4 (d4), g2g3 (g3); point-in-time data, not fixed fixtures. Artifact 16405926913 contains lockfile and local test assets. This is not exhaustive independent PV verification or production acceptance. Not merged or deployed. Do not link publicly until all release gates pass.

The 473-exercise endgame release remains accepted and live. Opening recommendations: union of three unrestricted Stockfish MultiPV moves and three most frequently played Lichess Masters moves, deduplicated by legal UCI; any legal user choice allowed; cross-evaluate Masters-only moves. Three Knights is pilot root, not hardcoded restriction. Separate White/Black graph and storage; browser-only Stockfish 19 lite single-threaded WASM and chess.js 1.4.0. Missing/failed provider data explicitly labelled. Before publication: broaden real API access/error testing, independent rules/variations, browser and error paths, lock dependencies, GPLv3 corresponding-source and BSD notices, package asset deployment and live identity. PGN and training are subsequent work. Human difficulty calibration remains open.

### Accepted 473-exercise release — 10 December 2026

Published and independently verified live at commit [f389e0e](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/commit/f389e0e62b9d4c26822770261b3b4682fe34c732). Active inventory: KPK 218 (139 wins, 79 draws); KPKP 255 (144 wins, 111 draws); total 473 (283 wins, 190 draws). All 33 additions admitted (24 Expert, 9 Master); existing ordered roots and full records retained, local storage keys unchanged. Difficulty labels remain computational heuristics, not human-calibrated ratings.

- [Migration audit 48536275436](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48536275436), job 149116343555: all 473 reference games, independent Syzygy, legal alternatives/SAN, PGNs, Policy 7, completion/examination, full Chromium play, mobile layout, progress persistence, catalogue and release guard passed. Sealed artifact 16403891129; patch SHA-256 a7849d8a73f983fbc03a74027770d7cef335dfefc90591a395b8433ad20b254f. Initial publish job 149134759579 failed only because Actions token cannot change workflow files; live job skipped.
- [Recovery 48543890697](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48543890697) independently checked the patch digest, original source, byte-identical non-workflow diff, and counts; recovered branch commit 354975d990869045f11d7460d1d472c064cd5ba0. Authorized connector applied only the exact audited workflow matrix change (SHA-256 b613bd56f60e329246b99a4a91a97984e717765d4c33bbbfe71dc888cfa6eee1) and fast-forwarded master to the publication commit. No audit bypass, no force push, no token permission escalation.
- [Pages deployment 48544115116](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48544115116) build/deploy passed; [independent live run 48544118263](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48544118263) passed catalogue 5, KPK 36 and KPKP 53 exact file checks (scope overlaps possible). KPKP has 7990 reference plies, 91575 cache entries in seven shards, 135 critical-race filter matches; KPK has 4382 reference plies. PGN splits 9 and 11 respectively. Ordinary post-publication workflows triggered automatically; their separate results must be checked rather than inferred from the migration audit.
- Expanded Policy 7 benchmarks: KPK 218 roots, 821/1059 complete contests, 238 fallbacks, 240 changed replies, pressure 145641→164904 and critical decisions 732→909. KPKP 255 roots, 245/1080 complete contests, 835 fallbacks, 45 changed replies, pressure 40893→43974. Educational completion: 138 KPK + 184 KPKP = 322/473 checkpoints; total 12372→7394 halfmoves, 4978 saved. Full lines remain available.

Next: opening repertoire studio (Three Knights pilot, top-three Stockfish MultiPV union top-three Lichess Masters moves, any legal custom move) is author-approved but implementation not yet started. Human calibration, accessibility/cross-browser and other previously identified quality work remain open. Earlier checkpoints below are historical, not current inventory or release status.

Examination P0 accepted: original KPK failure was a test-fixture conflict with the intentional Woodpecker timer pause. Regression commit d5209007f7ce56b9cd1eee77b4dda332826cd31c separately verifies the allowed elapsed/running changes on entry, byte-for-byte practice storage isolation throughout examination/replay/exit, and resume preserving results. KPK run [48531065509](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48531065509) passed verify, browser/mobile, publish and live; publication 59808aadec93f0b8e3e0d36aa9ac23ae1034f90f. Catalogue 48531065538 and all live scopes 48531065498 passed. KPKP examination browser/release 48524933161 / 48524933096 passed earlier, including local Syzygy mock novel branches.

Candidate pipeline b246b1829bdcbdea30cf01f7b851add80dd291ea, [run 48532364238](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48532364238), is read-only for published inventory. KPK examined 6000 roots; 4481 below heuristic level, 356 rejected by bounded alternative-path screen, 1163 passed, diverse pilot shortlist 18: 6 Expert wins, 6 Expert draws, 6 Master draws. All 18 passed independent Syzygy legality/SAN/outcomes (550 plies, 3590 reference alternatives, 2140 branch alternatives), PGN parser and JS difficulty/Policy 7 parity; artifact 16400160562. Screen requires at least 4/7 distinct critical pawn-phase choices on all explored correct learner paths against deterministic Policy 7 within 16 learner decisions; budget exhaustion rejects rather than certifies. This is bounded computational evidence, not a human difficulty proof. KPKP candidate discovery and audit completed successfully in the same run, job 149102753004: examined 300 roots, 245 rejected by reference difficulty, 17 by alternative-path screening, 1 by budget exhaustion, 37 passed screening; shortlisted 15 (6 Expert wins, 6 Expert draws, 1 Master win, 2 Master draws). Independent audit passed 515 reference plies, 5655 reference alternatives, 5166 raw cache positions and 15 PGNs; JS difficulty and Policy 7 reference parity passed all 15. Artifact 16400051993. Combined shortlist: 33 verified candidates (24 Expert, 9 Master; 13 winning, 20 drawing), 1065 reference plies and 9245 reference alternatives across both courses. Both jobs passed; bounded screen is not exhaustive arbitrary-history or human difficulty certification. Candidate artifacts were subsequently integrated and published as documented above.

Human calibration protocol [CALIBRATION.md](CALIBRATION.md), offline analyzer, header-only CSV and synthetic tests committed at 636c8e816fa51a1197e12fa684f8b7970c823acc. [Run 48533233195](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48533233195) passed; empty input reports no-human-data. No actual human outcomes or expert judgments collected; do not claim calibrated levels. Active inventory is 218 KPK + 255 KPKP (473); explicit append-only migration and expanded audit/live gates have passed. Conduct opt-in human pilot and held-out validation before label revisions.

- [x] KPK examination progress isolation, corrected browser/mobile regression, audited publication and live identity.
- [x] KPKP novel-branch browser, independent release and live identity.
- [x] KPK Expert/Master discovery, audit, integration and publication.
- [x] KPKP Expert/Master discovery, audit, integration and publication.
- [x] Explicit inventory migration, full expanded-course verification and live release; existing IDs and records retained.
- [x] Human calibration methodology and offline tooling, synthetic tests.
- [ ] Actual voluntary human first-exposure dataset, expert review, independent held-out validation and calibrated labels.

## 5. Priorities after P0

P1: 33-candidate expansion accepted and live. Continue the isolated author-approved Opening Repertoire Studio pilot as a separate module, using the Three Knights pilot and top-three engine/masters union; preserve endgame functionality. P2: actual human difficulty calibration, accessibility, cross-browser, cache/latency measurements, conceptual lessons and mastery assessment. P3: new KPPK/KPPKP courses remain deferred until existing-course quality gates pass. Historical 2,000-root plan is a proposal, not a fixed quota.

## 6. Repository and reproducibility map

- `chesslab/index.html`: responsive course catalogue; `catalogue.js`, `catalogue.css`, `course-index.json` and `build_course_index.py` support it. `legacy.html`, `src/`: archived v0.1; generator must never replace active catalogue.
- `chesslab/v02/`: KPK full-play beta, `generate.cjs`, `verify.py`, `test_browser.py`, local SVG pieces and attribution.
- `chesslab/kpkp/`: `index.html`, `app.js`, `rules.js`, `challenge.js`, `tactical.js`, `adjudication.js`; manifest.json, data/*.json, training*.pgn.
- KPKP generation: `generate.py`, `critical.py`, `human.py`; consolidation: `adjudication.py`, `release_rebuild.py`, `assemble_release.py`, `verify_release.py`; regressions: `test_draw_rules.py`, `test_adjudication.cjs`, `test_rules.cjs`, `test_challenge.cjs`, `test_tactical.cjs`, `test_browser.py`.
- Research: `chesslab/research/candidate_kpk.cjs`, `candidate_kpkp.py`, `candidate_verify.py`, `candidate_js_audit.cjs`; read-only candidate audit workflow and calibration tooling (see CALIBRATION.md). Research artifacts are not active course data.
- Workflows: `.github/workflows/chesslab.yml`, `chesslab-kpkp.yml`, `chesslab-kpkp-release.yml` (under .github/workflows). Read their current versions for canonical commands, dependencies and gates.
- Release environment: Ubuntu 24.04, Python 3.12, Node 22, python-chess==1.999, Playwright==1.51.0, local 3/4-piece Syzygy WDL and DTZ. See release workflow for table downloads, seven-shard staging commands and publish guard. Run `python chesslab/kpkp/verify_release.py /path/to/syzygy` against assembled candidate, plus draw/JS tests and `python chesslab/kpkp/test_browser.py /path/to/syzygy`. Run generators in a clean isolated checkout; never regenerate into the published working tree before audit.
- Live: [KPK](https://sivaramambikasaran.com/chesslab/v02/), [KPKP](https://sivaramambikasaran.com/chesslab/kpkp/). Verify actual deployed URLs and versions rather than relying on links alone.

## 7. Copy-paste prompt for a new chat

> Take over my ChessLab chess training project from https://github.com/sivaramambikasaran/sivaramambikasaran.github.io. Read chesslab/docs/PROJECT-CONTINUITY.md and chesslab/docs/PHILOSOPHY.md in full, then all governing documents listed there. Inspect current source, GitHub Actions, manifest and artifacts before making changes. Continue the first unfinished priority task, preserve verified data and IDs, independently validate results, and commit the work and updated handover/status/verification records. Do not repeat completed work or claim pending tasks passed. Keep unrelated personal website content untouched.



## 8. Historical checkpoints (superseded where inconsistent with Sections 3–5)

The following preserves earlier evidence and implementation history. Pending statements and older priority instructions below are historical, not current tasks.

### Earlier Policy 5 baseline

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


### Subsequent UI fix — 10 December 2026

User reported that Next solution move advanced the board but left the move/outcome table stale. Both KPK and KPKP demonstration paths now refresh the table at every half-move, show the actual side-to-move alternatives with absolute outcome labels, and clear the table at a terminal state. KPKP uses audited reference rows only on their matching history, without new online requests. Browser regressions added for win/draw examples and terminal/reset states. Check latest CI and live deployment before declaring the UI fix verified; corpus and stable IDs unchanged. This does not change the P0 release/deployment priorities above.


### Course catalogue — 10 December 2026

The main `/chesslab/` landing page is now a catalogue rather than a redirect. Preserve `/v02/`, `/kpkp/`, legacy URLs and existing local-storage keys/IDs. The two current original courses are available; KPPK and KPPKP are visibly planned, not playable. The registry separates academy, course, source type, status, count, artwork, progress key and trainer URL. `course-index.json` lists actual stable IDs, generated by `python chesslab/build_course_index.py`; regenerate when roots change and verify in CI. Progress is latest recorded unassisted success, attempted IDs, scheduled review and new IDs, not lifetime mastery. Continue opens first not-currently-successful root (fallback due/first); review due/new uses existing due filter and prioritises scheduled reviews on entry. No exact in-progress board resume or account sync. Landing reads storage only. See [COURSES.md](COURSES.md) for future original/public-domain courses and provenance rules. New catalogue browser test is part of general verification; verify CI and deployment independently. P0 release/deployment priorities remain; catalogue implemented before expansion at author's request.


### Catalogue QA correction

Initial catalogue CI 48495583009 and 48495533990 failed the KPK review-due deep-link check after preceding catalogue checks passed. Fixed Array.filter callback passing index into due(a, now) by using a unary wrapper. Preserve the test, including due-before-new ordering and future-due exclusion. Recheck corrected run and live smoke workflow before declaring catalogue release verified.


### New immediate blocker — defended pawn policy 6

Prioritize the newly reported 8.Qb3 hanging-promotion regression before curriculum expansion. User's exact FEN is 8/3K4/8/8/8/1Q6/1p1k4/8 b - - 11 8. On equal tactical scores, a legal recapture of equal or greater material means the White capture is not free. Policy 6 adds a defended-retention count ahead of raw retention and promotion pressure, after exact root WDL and tactical minimax; no move is hardcoded. Direct JS result selects Kc1, with Qxb2+ Kxb2 a draw. Rebuild all 240 roots with policy 6, independently verify WDL and new metrics and run both previous and new browser fixtures; publish only via existing guarded release, then confirm live deployment. Keep policy 5 active until successful audited publication. Check latest runs and manifest; verify_live.py accepts matched policy versions >=5. This supersedes the older P0 checklist only where policy version changed.


### Independent course releases — 10 December 2026

Policy 6 release run 48498165392 completed all six regeneration jobs, independent clock/tablebase/PGN/rules/tactical audit, offline browser integration and publication. Published commit b7c578074c21d252a421b5f01c62aa1a33a83d5a; 240 roots, 7479 reference plies, 58461 cache entries, 8 changed lines, zero unresolved roots; reference and runtime policy 6. Philosophy PR #6 merged at 474a77de0a18602f1168bd388dad0c774d1d1449. Catalogue correction general run 48496788382 and its live check 48496788307 passed; policy-6 source commit live run 48498165395 passed against that checkout, not proof of the subsequent policy-6 corpus deployment.

Author requested independently verifiable/releasable units. Read [RELEASES.md](RELEASES.md) for the new KPK/KPKP separate audit/publish/live workflows, artifact seals, stable-root checks, dependency-scoped guard, non-force race-safe retry, and catalogue-only integration. New infrastructure CI/publication/deployment evidence remains to be confirmed; report these separately. Course releases protect generated outputs, not separate Pages hosting. Next: verify new guard tests, each independent release receipt and live identity; retain cache/branch measurement and mode/curriculum priorities.


### Played-line review — 10 December 2026

Added Review my line beside Show line in both KPK and KPKP trainers. Capture the actual accepted White moves and Black replies with their exact position/clock history, including off-reference branches; replay Start/Previous/Next/End and return to the original exercise or solution demonstration. Display legal alternatives and absolute outcomes with side-to-move best-move highlighting after each half-move, clearing at terminal positions. KPK uses the existing local table convention; KPKP reuses validated history-specific outcomes obtained during play, never guesses or queries during replay. If a lookup was unavailable, say so and allow return to retry. Review is read-only apart from marking an unfinished unrecorded attempt assisted; completed results and persistence are untouched. Preserve the actual line when showing the solution, clear on reset/new exercise; no new persistent move-history schema. Rejected incorrect attempts do not enter the played line. Future courses should provide equivalent replay; examination must restrict tablebase review until completion.

Browser regression and live deployment are pending at implementation checkpoint. Independent KPK release 48501445898 passed audit/publication/live checks; catalogue 48501446043 and all three live scopes 48501445884 passed. KPKP independent release 48501445879 failed at contact shard artifact upload (other five regeneration jobs succeeded; audit/publish/live skipped). Preserve audited policy 6; rerun affected KPKP pipeline and verify independent receipt. No change to chess rules, opposition, corpus or progress keys in this UI change.


### Current expansion gate — harder existing courses

Author approved prioritising harder existing courses before any new course. See [DIFFICULTY.md](DIFFICULTY.md) for the expansion gate, version-1 reference-path precision metric, provisional five-level thresholds, challenge filters, measured counts, and ordered remaining Policy 7, Examination, harder-content and calibration work. Phase 1 reclassifies all 440 existing roots in the trainers without changing corpus IDs, legacy PGN metadata, opponent policy or saved progress. CI/browser/live validation of this change is pending. KPKP independent release 48502868409 completed successfully (including live), superseding the earlier artifact failure.
This is the latest priority and supersedes earlier P1/P2 ordering. Resume from the first unfinished phase in DIFFICULTY.md. Do not generate a new course until it passes.


### Policy 7 implementation checkpoint — 10 December 2026

Policy 7 staged for both KPK and KPKP; see [POLICY-7.md](POLICY-7.md). Two future learner decisions, minimax over all exact correct alternatives, budgets 256 local KPK / 64 KPKP, preserve previous WDL/tactical/defended/progress tier, common-budget fallback, no extra online difficulty probes. Direct KPK paired benchmark: all 200 outcomes correct; 667 complete tied searches of 862, 195 fallbacks, 180 changed replies, same-state pressure 115661→129450, critical decisions 597→726 (28 roots improved, 9 worsened, 163 unchanged). KPKP synthetic tests passed; corpus-wide Python/JS parity, six-shard regeneration, complete browser/live verification and publication pending. Corrected the shared 375px filter overflow in source; previous KPK and KPKP browser audits failed mobile QA, so do not claim corrected browser results yet. Existing live policy remains active until verified course artifacts are published. No new roots or progress changes.
Next: inspect all independent release jobs, actual active version markers, paired benchmark and live identity, resolve failures without bypassing gates; continue Examination and harder-content work after acceptance.


### Educational completion checkpoint — 10 December 2026

Educational completion now distinguishes a verified pedagogical checkpoint from formal game adjudication; see [COMPLETION.md](COMPLETION.md). Every current root/branch and demonstration uses the same conservative no-pawn, nonchecked, exact-outcome and choice-rich conversion/draw rules, with optional full play and unchanged grade. Direct evaluation: 308/440 published Policy 7 roots qualify; reference half-moves 11307→6461. KPKP-4bc420130d75 qualifies after 2...g1=Q (14/23 drawing moves). Full PGNs and full-game verification preserved; new CI/browser/live checks pending. Prior Policy 7 releases 48511054750 and 48511054792 passed audit/publish/live. Examination and new difficult positions still pending.


### Examination checkpoint — 10 December 2026

Examination mode implemented for both courses; see [EXAMINATION.md](EXAMINATION.md). Accept all legal moves; hide feedback, hints, lessons and replay while playing; require formal training result, preserve actual best Black outcome, then report first error and all outcome-changing moves, with direct tablebase review. Separate local attempt history and no practice regrading. Direct KPK regression passed all 200 correct and 200 first-error games (133 draws, 67 losses); shared ledger tests passed. KPKP independent novel-branch browser checks and both course release/live checks pending. Complete these gates before generating additional verified Expert/Master roots; preserve existing IDs and perform explicit inventory migration. No new courses or exercises added.

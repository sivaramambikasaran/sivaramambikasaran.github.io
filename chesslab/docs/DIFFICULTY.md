# Difficulty and challenge upgrade — expansion gate

Author approval, 10 December 2026: prioritise making the existing courses more challenging before adding more courses. This is the current development priority, superseding earlier instructions to immediately begin KPPK. Do not increase inventory merely to inflate difficulty; preserve all current IDs, URLs and progress.

## Phase 1 — reference-path precision estimate (version 1)

The shared `difficulty.js` computes profiles at course load from the existing verified reference paths: KPK legal moves evaluated by its local tables, with canonical colours mapped to the actual learner; KPKP stored history-specific WDL alternatives. Only distinct learner-to-move positions while at least one pawn remains are counted. Exclude forced legal moves and routine post-pawn mating play. Repeat board/turn/rights/EP positions do not add credit and interrupt a consecutive run. A critical decision has more than one legal move and exactly one outcome-preserving move. The longest only-move sequence counts consecutive critical learner decisions, interrupted by forced legal, noncritical or repeated decisions.

For each distinct eligible choice with L legal moves and G outcome-preserving moves, accumulate S = sum(min(3, log2(L/G))). Let C be critical count, R longest sequence, P critical decisions whose unique correct move is a pawn move, U positions at which all correct moves are nonqueen promotions. Score = 2C + R + 0.5S + P + 2U, rounded to one decimal. Promotion-choice count is separate. All weights and thresholds are provisional heuristics, not Elo estimates or proof of human difficulty. Scores reflect the stored reference line, not every possible learner line or a minimax difficulty guarantee. KPK's stored reference generator and live challenge policy may differ; do not claim the estimate describes all live games. Exact WDL remains the correctness criterion.

Levels in decreasing order: Master if C>=7 and score>=34; Expert if C>=4 and score>=22; Advanced if score>=13; Intermediate if score>=7; otherwise Foundation. No forced quotas. The live difficulty filter and category label use these computed profiles; legacy difficulty fields in corpus JSON and PGNs remain untouched for reproducibility. Course manifest legacy difficulty counts are not the new classification. Future releases may regenerate those metadata explicitly after validating reproducibility; no silent reinterpretation.

Measured directly by executing the new JS metric over all 440 current roots (policy 6):
| Course | Foundation | Intermediate | Advanced | Expert | Master |
|---|---:|---:|---:|---:|---:|
| KPK | 108 | 42 | 38 | 11 | 1 |
| KPKP | 40 | 68 | 91 | 35 | 6 |

Collections are overlapping filters: Only Move Challenge (C>=3): KPK 54, KPKP 119; Precision Marathon (C>=5 and R>=2): KPK 15, KPKP 41; Promotion Decisions (at least one legal promotion on a reference learner turn): 133 and 195; Defensive Survival (draw objective); Master Challenge (Master level); KPKP Promotion Wars (verified both-queen / black-promotion-threat / stop-promotion evidence). Necessary Underpromotion requires all correct moves at a learner decision to be nonqueen promotions; zero current reference examples, so the filter is disabled when empty. Do not equate optional underpromotion with necessary underpromotion or label all tempo positions zugzwang.

The shared module and its regression tests are explicit dependencies of both course releases. Browser tests check all profiles and filter membership. `node chesslab/test_difficulty.cjs kpk` or `... kpkp` checks synthetic cases, repeat exclusion, promotion semantics, corpus-wide profiles and deterministic results; KPKP independently recounts distinct critical positions. Live verifier checks the shared JS asset. Phase 1 implementation staged; CI/browser/live evidence must be checked separately.

## Remaining ordered work before course expansion

1. Finish phase-1 automated audit, browser and exact live deployment checks; inspect responsive filter layout. Review representative profiles with a strong player. Do not represent provisional levels as calibrated human difficulty.
2. Policy 7: build bounded multi-decision practical-difficulty optimisation for both current courses. Preserve exact WDL first, policy-6 defended-retention and tactical safeguards, progress/termination and clocks; estimate worst-case learner precision demand over outcome-preserving continuations with explicit budgets. Compare against current policy on held-out roots, genuine counterplay, only-move sequences, terminal success and latency. Avoid repetition gaming, meaningless long lines, and sacrifices without compensation; no hardcoded moves. Audit independent implementations, reference/live agreement and full endings; activate only after all gates.
3. Distinct Learn / Practise / Examination modes. Examination accepts all legal moves, including objective-changing errors; no hints, immediate correction, tablebase disclosure or played-line/solution reveal before completion. Computer pursues its actual best available outcome after mistakes (including wins), not the original learner objective. Existing KPK restricted rule model requires careful validation of actual colour/goal and transitions after errors; KPKP actual history adjudication and explicit draw-claim convention required. Post-game review identifies first objective loss, all subsequent changes and alternatives. Isolate examination results, preserve review history and cycle semantics. Test feedback leaks and completion.
4. Generate additional original hard positions within the two existing courses (inventory migration with stable existing IDs and index update), prioritising multiple critical decisions, counterintuitive moves, necessary underpromotion, promotion races, zugzwang evidence and difficult defence. Independently verify all legal moves and entire endings. No arbitrary target count or quota until evidence supports quality.
5. Add counterintuitive and zugzwang collections only when concrete evidence exists; calibrate levels using actual learner first-attempt results, elapsed decision time, repeated exposure and expert review. Data remain local/opt-in; never infer Elo from heuristics.
6. Complete independent releases, live identity, latency/cache and cross-browser QA; only then begin KPPK or other new courses. Maintain the platform-wide challenging-opposition philosophy.

## Prior release evidence

Played-line review: KPK run 48502868302 passed verification, publish and live; KPKP run 48502868312 passed published-corpus and browser checks; catalogue 48502868405 and live matrix 48502868444 passed. Subsequent independent KPKP run 48502868409 completed all six regeneration, audit, publish and live jobs successfully; published commit 4b8cb7530d71508fc692acbb304d0d68d48cae0a. Earlier artifact-upload failure is superseded. New difficulty upgrade is a separate release, not yet certified by these earlier checks.


## Policy 7 implementation checkpoint

Policy 7 staged for both KPK and KPKP; see [POLICY-7.md](POLICY-7.md). Two future learner decisions, minimax over all exact correct alternatives, budgets 256 local KPK / 64 KPKP, preserve previous WDL/tactical/defended/progress tier, common-budget fallback, no extra online difficulty probes. Direct KPK paired benchmark: all 200 outcomes correct; 667 complete tied searches of 862, 195 fallbacks, 180 changed replies, same-state pressure 115661→129450, critical decisions 597→726 (28 roots improved, 9 worsened, 163 unchanged). KPKP synthetic tests passed; corpus-wide Python/JS parity, six-shard regeneration, complete browser/live verification and publication pending. Corrected the shared 375px filter overflow in source; previous KPK and KPKP browser audits failed mobile QA, so do not claim corrected browser results yet. Existing live policy remains active until verified course artifacts are published. No new roots or progress changes.


## Examination implementation checkpoint

Examination mode implemented for both courses; see [EXAMINATION.md](EXAMINATION.md). Accept all legal moves; hide feedback, hints, lessons and replay while playing; require formal training result, preserve actual best Black outcome, then report first error and all outcome-changing moves, with direct tablebase review. Separate local attempt history and no practice regrading. Direct KPK regression passed all 200 correct and 200 first-error games (133 draws, 67 losses); shared ledger tests passed. KPKP independent novel-branch browser checks and both course release/live checks pending. Complete these gates before generating additional verified Expert/Master roots; preserve existing IDs and perform explicit inventory migration. No new courses or exercises added.

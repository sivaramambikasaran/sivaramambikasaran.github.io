# Project continuity

ChessLab is an original, computationally rigorous chess education project. The current home is the chesslab/ directory of sivaramambikasaran/sivaramambikasaran.github.io, served through the personal site's existing GitHub Pages setup. Keep changes scoped to this directory; preserve academic website content.

## Non-negotiables
- Do not transcribe or reconstruct copyrighted chess books or puzzle collections.
- Use independent generation, appropriately licensed data and traceable provenance.
- Verify legal moves and all accepted solutions; distinguish exact tablebase results from heuristic engine scores.
- Test explanations independently of move correctness. Accept objectively equivalent correct moves.
- Teach concepts conversationally, with motivation, examples, counterexamples, graded practice, repetition and mastery assessment.
- Track unresolved validation honestly; never mark a build or verification complete without evidence.
- Preserve private user data; no credentials or private game records in this public repository.

## Workflow
Read README.md, ROADMAP.md, VERIFICATION.md and PROJECT_STATUS.md. Reproduce with python3 src/generate.py and run src/test_browser.py with Playwright and Chromium. Update status and verification documentation whenever content or algorithms change. Verify GitHub Pages deployment after commits. Next milestone: v0.2, independent tablebase cross-checks and 200 graded pawn endgames with conceptual lessons and multi-move solutions.

## Structure
The HTML file is generated from src/template.html and positions.json. Do not hand-edit generated exercises without updating the reproducible pipeline. Keep code and content provenance explicit.

## v0.2 beta workflow
The new code resides in v02/. Run node generate.cjs from v02/ to regenerate the tables and positions. Run verify.py with independently downloaded Syzygy WDL tables, and test_browser.py with Playwright. CI .github/workflows/chesslab.yml is the independent release gate. Do not conflate its status with GitHub Pages deployment. Existing v0.1 is retained until the beta is validated. The root workflow file is the only authorised repository-wide change for ChessLab testing.

## Default training entry point
/chesslab/ redirects to /chesslab/v02/ for full-variation practice. The v0.1 single-move prototype is preserved at legacy.html. Never regenerate v0.1 into the main entry point. Correct first moves do not complete exercises; only terminal play can count as a solve. Explicit skipping/revealing is not an unassisted solve.

## Always-White convention
All active learner-facing exercises and PGN exports must start with White to move, including defensive exercises. For canonical Black-to-move KPK positions, exchange piece colours and reflect ranks (square XOR 56). Keep the canonical solver and stable exercise IDs unchanged. White is at the bottom by default. User-facing move notation, FEN, objective and board input must agree with this transformation. The legacy v0.1 archive is historical, not the active trainer.

## KPKP module
New module at chesslab/kpkp/ with deterministic python-chess/Syzygy generation, original conceptual lessons, browser rules and full-variation practice. Manifest and five theme JSON files contain the 200 published records. Full reference states cached; alternative branches use public Lichess tablebase lookup and fail closed if unavailable. Maintain the always-White convention, local SVG pieces, terminal-only completion, stable IDs, independent legality and PGN checks. Existing KPK remains at v02/. The module-specific workflow is .github/workflows/chesslab-kpkp.yml.

## Computer opposition policy
Always play the most testing tablebase-optimal move as Black: preserve the best WDL, use distance-to-mate/promotion (KPK) or next zeroing move (KPKP) to prolong forced losses, avoid gratuitous immediate draws, and prefer fewer correct learner replies. Use deterministic UCI only as final tie-break. KPKP precomputes full pressure metrics for reference states; novel states use exact WDL/DTZ plus a bounded lookahead of up to four tied replies. Do not silently fall back to arbitrary moves if a lookup fails. Never label heuristic practical difficulty as a mathematical maximum. Keep original root IDs and spaced-review records.

## Promotion UI
Use an explicit, immediately visible promotion chooser for all legal promotions. Do not auto-queen: underpromotion is part of the curriculum. Support mouse/touch and Q/R/B/N keys, with cancellation preserving the current position. KPKP now uses a native modal; retain actual-click mobile regression coverage.

## Critical position selection
Do not infer a useful race merely from separated passed pawns. Require concrete tablebase-verified tactical evidence: both sides queen promptly on a reference line, or a wrong White decision permits a specific outcome-worsening Black promotion. Critical labels must be supported by stored evidence. Keep unique roots and preserve outcome-optimal opposition, full variation play and stable IDs. Distinguish a verified counterfactual from a heuristic human-difficulty claim.

## Human-critical opposition
During a genuine advanced-pawn race (including White queen versus an advancing Black pawn), exact WDL is the primary constraint; viable counter-promotion advances outrank DTZ delays. Do not equate DTZ maximisation with human difficulty. Track mixed Black king/pawn play as evidence, not an arbitrary constraint that could degrade defence. Regression fixture: 3K4/8/4P3/8/1p6/k7/8/8 w - - 0 1, expected 1.e7 b3 2.e8=Q b2 if WDL verified. A near-promotion pawn with a clear path is a geometric threat, not necessarily a forced promotion. Preserve all correct learner moves and full ending play.

## Material survival (policy 4)
Never award nominal promotion material without accounting for immediate legal White captures. Among WDL-equivalent Black moves, prefer maximizing the minimum surviving non-king piece count over all legal White replies, then viable promotion pressure, then surviving material value, DTZ and prior pressure metrics. Material floor is a conservative one-ply heuristic, not a prohibition on sacrifices when WDL requires them. Regression: after 1.e7 b3 2.e8=Q b2 3.Qe1, prefer a material-preserving king move over hanging b1=Q when WDL permits. Apply consistently to cached and live branches; verify full lines independently.

## Tactical minimax (policy 5)
Within exact WDL-equivalent Black candidates, rank bounded legal-move minimax before one-ply retention. Search 3 plies after candidate in four-piece positions (2 in three-piece positions), then up to 2 quiescence plies for captures, promotions and check evasions; alpha-beta, exact-only cache, common-depth fallback under node budget. Evaluate signed net material from Black's perspective and terminal mate/draw; practical scores are heuristic, not proof. A defended sacrifice or exchange can outrank raw piece retention when tactical compensation is present. Never override root WDL. Keep screenshot regression and defended-promotion recapture fixture. Offline reference policy version must be audited separately.

## Consolidation release gate
The policy-5 release is rebuilt by six independent theme jobs, with original roots and IDs preserved. Raw cache facts are keyed by legal position (not the halfmove or fullmove counters); clock and repetition are adjudicated on the actual path. At DTZ rounding boundary, recurse through legal moves rather than treating DTZ as exact. Training auto-adjudicates at 100 halfmoves / third occurrence with mate priority; not the full optional-claim FIDE rule. Never certify arbitrary history-perfect play from a position-only WDL. Release publication is conditional on independent tablebase, PGN parser, JS rules, tactical and offline browser checks and unchanged source head. Do not publish partial shards. Keep full diagnostic history on regression failure.

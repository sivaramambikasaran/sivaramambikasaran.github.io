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

# ChessLab — original chess training platform

**Developer handover / new chat:** start with [Project continuity and handover](docs/PROJECT-CONTINUITY.md), then [current project status](PROJECT_STATUS.md). The historical v0.1 material below is not the current active release or verification procedure.

**Governing training philosophy:** The computer must not merely preserve the theoretical outcome; it must make achieving that outcome as challenging as reasonably possible for the learner. See [PHILOSOPHY.md](docs/PHILOSOPHY.md). Applies to all courses, original and public-domain.

**Current entry point:** `index.html` is the course catalogue; `v02/` (200 KPK) and `kpkp/` (240 KPKP) remain directly accessible. The historical v0.1 prototype described below is now `legacy.html`; the v0.1 generator writes that file. Run a local HTTP server to use the current app. See [independent course releases](docs/RELEASES.md) and [course architecture](docs/COURSES.md) for new original or public-domain courses, progress semantics and catalogue verification.

Working title, v0.1. A first vertical slice: independently generate endgame exercises, solve them exactly under an explicit rule model, and deliver interactive training with repetition cycles. No book or puzzle collection was transcribed.

## Run
Open `legacy.html` in a modern browser for the archived v0.1 trainer. It is self-contained, requires no network, and saves cycle results in browser local storage where supported. Alternatively, from this directory run `python3 -m http.server 8000` and open `http://localhost:8000/`. This is a local demo, not a deployed service. If file-origin storage is unavailable, use the local server.

Select a piece and then a destination. An incorrect move leaves the initial board unchanged; the correct move ends the exercise. The solution button displays every legal alternative and its exact win/draw outcome. The hint identifies the moving piece, not a conceptual explanation. Cycle accuracy records the first attempt in the current cycle; hints and revealed solutions count as not solved unassisted. Cycle progress counts attempted positions, not mastery. A new cycle restarts progress without deleting old records. These cycles are manually initiated, not a full timed Woodpecker or spaced-repetition system.

## Contents
- `legacy.html`: archived portable v0.1 training application.
- `positions.json`: 48 generated positions, FEN, legal moves, exact outcome per move, theme, and winning distance to promotion/mate where applicable.
- `training.pgn`: all 48 exercises; `training-1.pgn` and `training-2.pgn`: 24 positions each for smaller imports. PGNs contain a single critical move with alternatives, not complete endgame variations. Import into a private Lichess study as desired; interactive lesson configuration may require setting chapter mode manually. Actual Lichess import was not tested.
- `src/kpk.cpp`: stand-alone retrograde solver, no third-party chess library or engine.
- `src/generate.py`: deterministic selection, PGN/JSON export and HTML build.
- `src/template.html`: source UI.
- `src/test_browser.py`: Chromium integration test (requires Python Playwright and Chromium; uses in-memory document due to test-environment navigation restrictions).
- `ROADMAP.md`: proposed scope, model and release gates.
- `VERIFICATION.md`: results and boundaries of checks.

## Reproduce
Requires Python 3.9+ and a C++17 compiler (`g++` by default). Run `python3 src/generate.py`. To test the interface, install Playwright in your own environment, set `CHROMIUM` to the path to your Chromium binary, and run `python3 src/test_browser.py`. The test requires no external website. The default binary path is Linux-specific. The generator uses fixed seed 20261209. No network or copyrighted input is required.

## Rule model
White has one pawn on ranks 2–7 plus a king; Black has a king. The solver enumerates positions with separated kings, distinct piece squares, and no impossible check to the nonmoving king. A black pawn capture draws. Safe promotion to queen or rook wins in the absence of immediate capture or stalemate; bishop/knight promotion draws. King and pawn transitions use explicit chess rules. Retrograde propagation computes the least fixed point of the White-win attractor; remaining states draw. The fifty-move and repetition claim rules are not modelled. The distance is minimax half-moves to a winning promotion or mate, not full distance to checkmate. No assertion of full historical reachability from the standard initial position is made. The initial 48 positions exclude immediate promotions. The solver has not been independently compared against Syzygy or Stockfish; such comparison is a release gate.


**Current priority:** [Difficulty and challenge upgrade](docs/DIFFICULTY.md) before adding new courses.


**Educational completion:** [Completion policy](docs/COMPLETION.md) — finish the intended technique at a verified checkpoint or formal result, with optional full play.


**Examination:** [assessment contract](docs/EXAMINATION.md) — no feedback until the formal result, separate local assessment history.

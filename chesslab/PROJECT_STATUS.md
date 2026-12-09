# ChessLab v0.2 beta — 9 December 2026

The existing /chesslab/ trainer remains available; /chesslab/v02/ is the new beta.

- 200 KPK positions; 50 each in king manoeuvres, pawn timing, drawing defence and tempo sensitivity; original 48 retained.
- Exact internal retrograde tables for KPK, KQK and KRK; 331,352 + 368,452 + 399,112 valid states. Exhaustive Bellman/distance checks passed in the generation environment. KPK totals independently reproduced by existing C++ implementation, not yet by Syzygy.
- 133 winning demonstration lines end in mate; 67 drawing lines end by capture, stalemate or threefold repetition. User can choose any outcome-preserving move after the initial critical move. Table distances: KPK to winning promotion/mate, KQK/KRK to mate.
- Four original concept lessons plus promotion and study notes. Difficulty is heuristic: 100 foundation, 59 intermediate, 41 advanced. Geometry tags are not proof of a concept.
- Local spaced review (1/3/7/14/30/60/120 days; missed items 10 min), fixed-set timed cycles with pause/resume and target 75% of prior completed cycle; no account or synchronisation.
- Automated independent checks and browser QA: see CI workflow and current results. Independent expert/pedagogical review and actual user difficulty calibration remain pending.
- Exact table values ignore fifty-move/repetition claims; trainer automatically claims at threefold/100 halfmoves for practice. KPK distance optimises promotion, not global distance to mate.
- No content licence selected. All new content original; third-party tools used for verification only.

Do not promote beta to stable until external tablebase, legal-line, browser and human review gates are satisfied.

## Piece artwork update
Both trainers now render classical Cburnett SVG pieces instead of platform-dependent Unicode glyphs. v0.2 includes all 12 local SVG assets and visual promotion choices; v0.1 embeds its three required assets to remain offline-capable. BSD 3-Clause attribution is retained. Added browser asset-load checks; deployment and visual review tracked in Actions.

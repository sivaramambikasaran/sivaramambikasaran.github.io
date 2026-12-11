# Chapter III development candidate — multi-move training foundation

Baseline: f3a3af6020dee4055dbfd9cc623b4bc9fe428a36 (published Chapters I–II).
This branch is not a released course. Historical source conversion has not begun.

Implemented in this pilot: reusable bounded session accepting any legal move; sequential root/restricted Stockfish assessment and a legal engine reply; atomic decisions on successful analysis; cancellation; practice feedback and examination withholding; actual terminal result versus bounded horizon; replayable per-decision FEN, UCI and SAN. Engine is lazy, using existing local worker. No changes to existing course catalogue or local storage.

Defaults are provisional: four learner decisions, depth 14, existing 50 cp tolerance and mate rules. A horizon is NOT a win. A series of accepted moves is NOT a proof of strategic success. Opposition uses Stockfish's preferred move, not Policy 7 or a calibrated human difficulty model. Engine searches use FEN rather than full game history; chess.js tracks the played history for terminal rules, including automatic draw convention. Exact tablebase positions remain the responsibility of the separate exact trainer.

Acceptance gates: unit tests, actual browser worker and interaction tests, history-sensitive engine review, latency and cancellation benchmarks, independent source transcription and PGN replay, evaluation reproducibility, educational completion criteria, persistent attempt history, mobile/desktop appearance, catalogue release and public identity. Do not merge or publish this pilot before these gates are cleared.

## Development update
Seven historical examples staged and corrected from original scans. Candidate goal types: actual mate (43–44), material recovery (45–46,48–49; gain threshold two units except 48–49 one unit), sustained mating pressure (47). Goal requires all decisions accepted plus independent endpoint evaluation, not merely a historical move. Engine evaluation and material thresholds are provisional, not independently accepted. Bounded two-decision pressure search is experimental offline-only; no change to production opposition. New browser benchmark produces engine references and fresh/cache/policy timings as an artifact, with independent Python-chess replay. Do not treat generated artifact as released content. Full strategic objective calibration, live cache integration, browser acceptance, and publication remain pending.

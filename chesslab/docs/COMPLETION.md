# Educational completion — finish the technique, not routine play

Author request, 10 December 2026. The educational objective determines when an exercise is complete. Do not require mechanically playing to checkmate or the fifty-move rule after the relevant technique has been demonstrated. Conversely, do not end a position merely because its tablebase result is known, a pawn promoted, or both players promoted. The objective and residual difficulty matter.

## Shared version-1 checkpoint contract

`chesslab/completion.js` applies uniformly to every root and actual learner branch in KPK and KPKP, and to solution demonstrations. A checkpoint is evaluated on a nonterminal actual White-to-move position, after at least two half-moves, with no pawns left and White not in check. All legal moves must have verified outcomes; their maximum must match the exercise objective. KPK uses local exact tables under its existing rule convention; KPKP uses complete history-specific verified alternatives from the ordinary lookup or audited reference row. No additional network requests and no change to opposition, chess rules, clock or repetition convention.

- **Winning conversion:** exactly White king plus queen or rook against bare Black king, at least five winning moves and at least 80% of legal moves winning.
- **Balanced draw:** king plus queen versus king plus queen, or king plus rook versus king plus rook, at least eight drawing moves and at least 60% of legal moves drawing.
- Otherwise continue. In particular retain all pawn play, checked positions, scarce-choice defences, unequal-material draws, and more complicated material configurations; do not declare an arbitrary move-count cutoff. Actual terminal results take precedence.

These deliberately conservative thresholds are pedagogical heuristics, not a proof that every remaining move is easy. The learner still needs to choose correctly to reach the checkpoint. The user can choose Always play to a formal game result, or Continue full ending at a checkpoint in ordinary practice or a demonstration. A checkpoint explicitly states the tablebase objective and good/total count, never declares a formal draw or checkmate. Next exercise unlocks; grading occurs once, with the original assistance/mistake rules, and continuation cannot regrade the recorded attempt. Replay retains the legal alternatives at the checkpoint (unlike a terminal board). Preserve full reference lines, all PGNs and their independent full-game audit. The shortened demonstration is a prefix of the verified full line.

Woodpecker cycles fix their completion mode at creation; historical cycles without the field default to full endings. Compare timing targets only for identical root sets and identical completion modes. Optional continuation is not offered within an active timed cycle. The full-ending preference is per browser session, not a new progress key. Future Examination mode should require a formal result and conceal tablebase information until completion unless a separately defined, explicitly disclosed assessment objective demands otherwise.

## Corpus-wide direct evaluation

Using published Policy 7 reference lines, exact local tables and stored alternatives:
| Course | Roots | Qualifying checkpoints | Full half-moves | Educational half-moves |
|---|---:|---:|---:|---:|
| KPK | 200 | 132 conversion | 3832 | 2424 |
| KPKP | 240 | 135 conversion + 41 balanced draw | 7475 | 4037 |
| Total | 440 | 308 | 11307 | 6461 |

4846 fewer half-moves (~42.86%) along these reference lines, not a measured user time saving. Actual off-reference paths may stop elsewhere or continue to terminal. The reported race KPKP-4bc420130d75 (8/8/P6K/1k6/8/6p1/8/8 w - - 0 1) reaches the draw checkpoint after 1.a7 g2 2.a8=Q g1=Q: 14 of 23 legal White moves preserve the draw. The stored full reference is 63 plies; default completion is 4 plies. No hardcoded exception in the implementation.

## Future courses and verification

Declare the intended learning objective and completion predicate separately from theoretical WDL, reference generation and formal adjudication. A pawn course may stop at a verified uncomplicated conversion; a queen/rook mating-technique course must demonstrate the mating technique. A queen-ending defence course should not inherit the pawn-course balanced-draw cutoff blindly. For opening, tactics or calculation courses, use verified completion of the specific instructional objective and preserve optional continuation where useful. No automatic conclusion based solely on material symmetry or game length.

The shared rule is a dependency of both releases. Unit/corpus tests check each reference path, exact example and exclusions; full-mode browser tests retain the original all-root full game checks. New browser tests exercise all 440 roots in educational mode, checkpoint replay, resume without regrading, and the exact example's demonstration. Live verifier checks the new shared asset. Direct corpus evaluation completed; new CI/browser/live checks pending at implementation checkpoint.

Prior Policy 7 releases succeeded: KPK 48511054750 (publication 635c65d2b2e563df694dea57c78d9e68b08c5da6); KPKP 48511054792 (publication 075622d092873ee92a79fecd7e8c423ad5c4c1b2). Both passed audit/publication/live. KPKP 240 roots, 7475 full plies, 86409 cache entries (shard sum), 24 changed lines, 200 completed precision contests of 939, 739 budget fallbacks, 36 changed replies, same-state pressure 30961→33447, critical count 733→735. Keep full Policy 7 opposition and preserve the existing expansion gate; Examination and additional challenging roots remain pending.

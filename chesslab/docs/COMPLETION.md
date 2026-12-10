# Educational completion — finish the technique, not routine play

## Accepted 473-exercise release — 10 December 2026

Published and independently verified live at commit [f389e0e](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/commit/f389e0e62b9d4c26822770261b3b4682fe34c732). Active inventory: KPK 218 (139 wins, 79 draws); KPKP 255 (144 wins, 111 draws); total 473 (283 wins, 190 draws). All 33 additions admitted (24 Expert, 9 Master); existing ordered roots and full records retained, local storage keys unchanged. Difficulty labels remain computational heuristics, not human-calibrated ratings.

- [Migration audit 48536275436](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48536275436), job 149116343555: all 473 reference games, independent Syzygy, legal alternatives/SAN, PGNs, Policy 7, completion/examination, full Chromium play, mobile layout, progress persistence, catalogue and release guard passed. Sealed artifact 16403891129; patch SHA-256 a7849d8a73f983fbc03a74027770d7cef335dfefc90591a395b8433ad20b254f. Initial publish job 149134759579 failed only because Actions token cannot change workflow files; live job skipped.
- [Recovery 48543890697](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48543890697) independently checked the patch digest, original source, byte-identical non-workflow diff, and counts; recovered branch commit 354975d990869045f11d7460d1d472c064cd5ba0. Authorized connector applied only the exact audited workflow matrix change (SHA-256 b613bd56f60e329246b99a4a91a97984e717765d4c33bbbfe71dc888cfa6eee1) and fast-forwarded master to the publication commit. No audit bypass, no force push, no token permission escalation.
- [Pages deployment 48544115116](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48544115116) build/deploy passed; [independent live run 48544118263](https://github.com/sivaramambikasaran/sivaramambikasaran.github.io/actions/runs/48544118263) passed catalogue 5, KPK 36 and KPKP 53 exact file checks (scope overlaps possible). KPKP has 7990 reference plies, 91575 cache entries in seven shards, 135 critical-race filter matches; KPK has 4382 reference plies. PGN splits 9 and 11 respectively. Ordinary post-publication workflows triggered automatically; their separate results must be checked rather than inferred from the migration audit.
- Expanded Policy 7 benchmarks: KPK 218 roots, 821/1059 complete contests, 238 fallbacks, 240 changed replies, pressure 145641→164904 and critical decisions 732→909. KPKP 255 roots, 245/1080 complete contests, 835 fallbacks, 45 changed replies, pressure 40893→43974. Educational completion: 138 KPK + 184 KPKP = 322/473 checkpoints; total 12372→7394 halfmoves, 4978 saved. Full lines remain available.

Next: opening repertoire studio (Three Knights pilot, top-three Stockfish MultiPV union top-three Lichess Masters moves, any legal custom move) is author-approved but implementation not yet started. Human calibration, accessibility/cross-browser and other previously identified quality work remain open. Earlier checkpoints below are historical, not current inventory or release status.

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

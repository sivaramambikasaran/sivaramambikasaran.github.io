# ChessLab — Governing training philosophy

> **The computer must not merely preserve the theoretical outcome; it must make achieving that outcome as challenging as reasonably possible for the learner.**

Author-approved, 10 December 2026. This is a mandatory, platform-wide design and acceptance principle, not a preference limited to pawn endgames. It governs every existing and future ChessLab course, lesson, exercise, reference variation, analysis, and interactive training mode, whether originally generated or adapted from verified public-domain material.

## Correctness is the constraint; practical resistance is the objective

- First preserve the strongest objectively available result for the computer-controlled side. Use exact tablebase results where applicable, with the actual rule/history convention. Outside exact coverage, use independently checked engine analysis with documented uncertainty, search budget and evaluation tolerance. Never call approximate scores proofs.
- Among objectively equivalent (or explicitly justified practically equivalent) replies, choose the one that creates the most meaningful difficulty for the learner within a reasonable computational budget. Never intentionally discard an available win or draw in order to manufacture difficulty.
- Prefer genuine defensive resources, counterplay, defended pieces, forcing threats, tactical complications, meaningful exchanges and sacrifices, traps, and positions requiring precision. Avoid freely hanging material, pointless promotions, gratuitous exchanges or passive waiting when stronger practical resistance is available at the same objective value.
- Assess captures in context: legal recaptures, defended pieces, tactical compensation, king safety, and the resulting position matter more than nominal material. Do not mechanically prohibit sacrifices, simplify all endings, maximise distance alone, or equate engine evaluation or the number of moves with human difficulty.
- Recognise distinct forms of resistance across openings, tactics, calculation, strategy, middlegames, and endgames. Forcing a precise reply, posing an instructive threat, denying an easy plan, or choosing an active defence may be more educational than prolonging a forced loss.
- Practical difficulty is a heuristic, not a guaranteed mathematical maximum. Calibrate with evidence, expert review, learner performance and counterexamples. Never deliberately introduce an objectively inferior reply simply to make a lesson easier or harder.

## Application to courses and modes

- Original and public-domain courses share the same interactive opposition standard. Retain historical lines and attributions as historical evidence, not as mandatory computer replies; identify independently verified corrections and alternative defences separately. A classic author's illustrative line must not constrain interactive play when a better defence exists.
- Learn: explain the main idea and meaningful defensive alternatives, distinguish illustrative examples from adversarial training, and show why tempting moves fail.
- Practise: accept all objectively valid learner moves for the exercise goal; continue against resourceful opposition until the intended technique is demonstrated at a verified educational checkpoint or a formal terminal outcome. Never prolong routine play solely to reach a game result; never prematurely stop a technique that still requires precision. Spaced repetition and timed cycles retain the same opposition standard.
- Examination: no hints or immediate corrective feedback; realistic, resourceful opposition; permit legal errors under the examination rules and report them after completion. Do not lower the opposition standard to guarantee success.
- Personalised training: select exercises that address weaknesses and calibrate the curriculum difficulty, rather than intentionally weakening the opponent. Preserve valid alternative learner solutions and stable progress IDs.

## Algorithm and acceptance requirements

Each course must specify its correctness oracle or engine configuration, legal-move and history model, objective and admissible reply set, practical-resistance ranking, search budget, deterministic fallback/tie-break, and known limitations. Keep exact verification distinct from heuristic quality. Offline reference generation, live replies, cache replay, exported solutions and demonstrations must agree with the applicable documented policy; historical demonstrations may explicitly illustrate a different line, without presenting it as the strongest defence.

A release must include adversarial regression tests covering defended captures and recaptures, unnecessary material loss versus active defence, meaningful sacrifices, forcing moves, alternatives, and course-specific counterplay. Verify objective preservation independently, replay complete representative lines and all generated references within their stated scope, and assess practical opposition separately. Require evidence for any claim of improved resistance; do not hardcode user-reported positions or suppress failing tests. Review representative lines with a strong player when feasible and track unresolved pedagogical calibration.

## Canonical example

After 1.e7 b3 2.e8=Q b2 3.Qe1 Ka2 4.Qa5+ Kb1 5.Kd7 Kc2 6.Qa2 Kc1 7.Qc4+ Kd2 8.Qb3, Black should prefer ...Kc1 to a freely hanging promotion when the theoretical outcome and tactical scores are equal. After ...Kc1, Qxb2+ Kxb2 draws. This is a general principle about defended resources, not a hardcoded move or a claim that the pending policy-6 release has completed. See the continuity and verification documents for current evidence.


Implementation of the two-decision bounded practical-resistance metric is specified in [POLICY-7.md](POLICY-7.md). This is a secondary score only; correctness, tactical safeguards and meaningful progress remain primary, and incomplete evaluation cannot be treated as a confirmed improvement.


All courses must define their educational completion criterion separately from formal adjudication, per [COMPLETION.md](COMPLETION.md). Preserve optional full play and full references when useful; Examination requires its own explicitly specified assessment rule.

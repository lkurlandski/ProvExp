# Status

Updated 2026-12-10. At most 500 words. Rewrite it each session; do not append a log (git has the history).

## Where things stand

**Manuscript.** Sections 2-7 and Appendices A-E are drafted, and every number is from the scale-up. Sections 3-5 are in
good shape with the user. Section 6 is under review: its lead and 6.1 were revised with the user's own edits on
2026-12-10, and the detectors' table moved to 6.4. The user has not read 6.2-6.4 closely. The introduction, discussion,
abstract, ethics and open science are empty, and come last.

**Experiments.** Everything the paper reports has been run. Nothing is running.

**Theory.** Bounds on size are worked out (`docs/evidence/theory-analysis.md`, part H) and not in the manuscript.

**Cleanup (2026-12-10).** Manuscript comments and docs cleaned up. Waiting on the user: the drafts in
`docs/cleanup-draft/` of a shorter `CLAUDE.md`, the memories, and the writing guide.

## Next

Writing: the user's comments on section 6 (`docs/resume-prompt-writing.md`).

## Waiting on the user

- The next experiment: lowering the price of the guarantee, or the next round of reruns
  (`docs/resume-prompt-experiments.md`).
- Which theory enters the manuscript (`docs/resume-prompt-theory.md`), and a close read of Lemma 1 and the readout rule
  (3.3, Appendix C).
- A second domain (ideas: `docs/domain-selection-brainstorming.md`).

## Open items in the manuscript

- Section 4: how to present training on the sums (TODO in `_d2_detectors.tex`).
- Section 2's closing sentence and the contributions wait for the introduction.
- Severi et al.'s hashed features (6.2) is the weakest fit, a cut candidate. Other proposed cuts:
  `docs/reviews/evaluation-cuts.md`.
- 5.1's overlay paragraph is a candidate for Appendix D (user).
- Small fixes from the simulated review, R4, R5, R15, R21 (`docs/reviews/2026-11-12-triage.md`). The user rejected part
  of R4 and R5, so check before applying any.
- An experimental comparison with Tsingenopoulos et al. is the user's call.

## Open items elsewhere

- Session 127's outputs (`5-attacks/toolkit/main/expert-set`, `6-results/tables`) are not on tigris yet.
- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is checked, not proven.
- 6.2 says the hand table covers all fourteen operations; session 106 noted two as missing (the entry write, header
  growth), with no record of them being added. Check before submission.

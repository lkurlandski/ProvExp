# Status

Updated 2026-12-14. At most 500 words. Rewrite it each session; do not append a log (git has the
history).

## Where things stand

**Manuscript.** Sections 2-7 and Appendices A-E are drafted, and every number is from the scale-up.
Sections 3-5 are in good shape with the user. The paper is becoming a defense paper (decision 15),
so section 6 will be redesigned (decision 16) and its review is on hold.
The introduction, discussion, abstract,
ethics and open science are empty, and come last.

**Experiments.** The evaluation plan's batch (`docs/evaluation-plan.md`, 18 jobs) was submitted to
tigris on 2026-12-13. Every job finished by 2026-12-14 (no failures). Certified detection on the
test set is done: 159,003 of 199,892 test malware (79.5%; 89.8% of those Derived-Sums detects).
`6-results/scaleup_tables.py` reads every new output and writes the plan's main table, complete at
5,000 candidates per file (`docs/resume-prompt-writing.md`).

**Theory.** Bounds on size are worked out (`docs/evidence/theory-analysis.md`, part H) and not in
the manuscript.

**Cleanup (2026-12-10).** Done: `CLAUDE.md`, the memories, the docs and the manuscript's comments.
Earlier versions are at tag `pre-cleanup`.

**Literature review (2026-12-11).** Done: `docs/literature-defenses.md`.

## Next

Rewrite section 6 as the evaluation of a defense, starting from an outline for the user
(`docs/resume-prompt-writing.md`, on the workstation). In parallel, settle the doubled budget and
rebuild the final tables (`docs/resume-prompt-pivot.md`).

## Waiting on the user

- Whether every row is attacked at 10,000 candidates: the plan's rule triggered (retraining loses
  24 more files there).
- Whether the 0.1% FPR cells are reported (if so, Either needs its own 0.1% thresholds).
- Which theory enters the manuscript (`docs/resume-prompt-theory.md`), and a close read of Lemma 1
  and the readout rule (3.3, Appendix C).
- A second domain (ideas: `docs/domain-selection-brainstorming.md`).

## Open items in the manuscript

- Section 4: how to present training on the sums (TODO in `_d2_detectors.tex`).
- Section 2's closing sentence and the contributions wait for the introduction.
- 5.1's overlay paragraph is a candidate for Appendix D (user).
- Small fixes from the simulated review, R4, R5, R15, R21 (`docs/reviews/2026-11-12-triage.md`). The
  user rejected part of R4 and R5, so check before applying any.
- An experimental comparison with Tsingenopoulos et al. is the user's call.

## Open items elsewhere

- Session 127's outputs (`5-attacks/toolkit/main/expert-set`, `6-results/tables`) are not on tigris
  yet.
- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is
  checked, not proven.
- 6.2 says the hand table covers all fourteen operations; session 106 noted two as missing (the
  entry write, header growth), with no record of them being added. Check before submission.

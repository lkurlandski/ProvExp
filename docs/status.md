# Status

Updated 2026-12-14. At most 500 words. Rewrite it each session; do not append a log (git has the
history).

## Where things stand

**Manuscript.** Sections 2-7 and Appendices A-E are drafted, and every number is from the scale-up.
Section 6 is rewritten as the evaluation of a defense (decision 17) around Table 3: six detectors
(unconstrained, adversarial retraining, smoothing, Derived-Sums, Derived-Additions, Either flags),
with attack columns by threat model. The user found it strong, and every number in it is final. The
hand analysis and the defenses that learn from edits are in Appendix E. The introduction,
discussion, abstract, ethics and open science are empty, and come last.

**Experiments.** The first round's batch (`docs/evaluation-plan.md`) is finished and its tables are
rebuilt.
No certified file was evaded. Kept under every attack: Derived-Sums 817 of 817, Either flags 771
of 948, adversarial retraining 387 of 954, smoothing 46 of 868.

The user keeps the 5,000-candidate table (decision 17 (d)).

**Next round.** Being planned with the user (`docs/resume-prompt-pivot.md`). In order:
1. PE first.
2. A dedicated analysis of the price (8.8 points at 1% FPR, 20.8 at 0.1%).
3. The population hole (decision 19), at a decision: the fill model (appends on incomplete files)
   is sound, but its population is not closed. Option (c), the guarantee for the net change from
   the original, would certify 87.4% of the test malware (today 80.2%). Analysis:
   `docs/evidence/closure-options.md`; resume prompt: `docs/resume-prompt-limits.md`.
4. Table 3's expansion, gated on the price work.
5. A literature count of sandbox use.

**Theory.** Bounds on size are worked out (`docs/evidence/theory-analysis.md`, part H) and not in
the manuscript.

## Next

The population hole: review `docs/evidence/closure-options.md` with the user, who decides between
option (c) and doing nothing (`docs/resume-prompt-limits.md`).

## Waiting on the user

- The next round's plan (above).
- Option (c) or nothing for the population hole (`docs/evidence/closure-options.md`).
- Whether the 0.1% FPR cells stay in Table 3 (if so, Either may need its own 0.1% thresholds).
- Which theory enters the manuscript (`docs/resume-prompt-theory.md`), and a close read of Lemma 1
  and the readout rule (3.3, Appendix C).

## Open items in the manuscript

- Appendix E's moved text needs its own pass.
- Section 4: how to present training on the sums (TODO in `_d2_detectors.tex`), and its last
  sentence about section 6.
- Section 2's closing sentence and the contributions wait for the introduction.
- 5.1's overlay paragraph is a candidate for Appendix D (user).
- Small fixes from the simulated review: R4, R5, R15 and R21 (`docs/reviews/2026-11-12-triage.md`).
  The user rejected parts of R4 and R5, so check before applying any.
- An experimental comparison with Tsingenopoulos et al. is the user's call.

## Open items elsewhere

- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is
  checked, not proven.
- Appendix E.2 says the hand table covers all fourteen operations. Session 106 noted two as missing
  (the entry write, header growth), with no record of them being added. Check before submission.

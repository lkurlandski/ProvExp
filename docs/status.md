# Status

Updated 2026-12-17. At most 500 words. Rewrite it each session; git has the history.

## Where things stand

**Manuscript.** Sections 2-7 and Appendices A-E are drafted, and every number is from the scale-up.
Section 6 is rewritten as the evaluation of a defense (decision 17) around Table 3: six detectors
(unconstrained, adversarial retraining, smoothing, Derived-Sums, Derived-Additions, Either flags),
with attack columns by threat model. Its numbers are final for the
detector before (c). The hand analysis and the defenses that learn from edits are in Appendix E.
The introduction, discussion, abstract, ethics and open science are empty, and come last.

**Experiments.** The first round is finished (`docs/evaluation-plan.md`). No certified file was
evaded. Kept under every attack: Derived-Sums 817 of 817, Either flags 771 of 948, adversarial
retraining 387 of 954, smoothing 46 of 868.

**Next round.** Paused. The user stopped the population work on 2026-12-17 (decision 23), because
recent sessions went deep into low-impact questions. Two results are not in the paper:
- Longer training cuts the detection cost from 8.8 to 4.7 points at 1% FPR, and from 20.8 to 13.2
  at 0.1%.
- Covering incomplete files certifies 87.2% of the test malware instead of 80.1%, with a weaker
  argument. It goes in the paper as a separate group (decision 24), once those files are attacked.

**Theory.** Bounds on size are worked out (`docs/evidence/theory-analysis.md`, part H) and not in
the manuscript.

## Next

Step back: assess the whole project and its limitations with the user, and choose at most three
targets. No experiments before. Start: `docs/resume-prompt-limits.md`. Nothing is running.

## Waiting on the user

- The paper's certified counts with the new rules: 160,027 test malware (160,219 in the text), and
  714 of the audit set for Derived-Sums (715 in Table 3).
- Whether to adopt the longer training. It changes the detectors behind Table 3.
- Whether the 0.1% FPR cells stay in Table 3 (if so, Either may need its own 0.1% thresholds).
- Which theory enters the manuscript (`docs/resume-prompt-theory.md`), and a close read of Lemma 1
  and the readout rule (3.3, Appendix C).

## Open items in the manuscript

- 5.4 calls the incomplete files "whole files, not damaged copies", which we cannot support
  (correction on hold).
- Appendix E's moved text needs its own pass.
- Section 4: how to present training on the sums (TODO in `_d2_detectors.tex`), and its last
  sentence about section 6.
- Section 2's closing sentence and the contributions wait for the introduction.
- 5.1's overlay paragraph is a candidate for Appendix D (user).
- Fixes R4, R5, R15 and R21 (`docs/reviews/2026-11-12-triage.md`). The user rejected parts of R4
  and R5: check first.
- Comparing with Tsingenopoulos et al. is the user's call.

## Open items elsewhere

- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is
  checked, not proven.
- Appendix E.2 says the hand table covers all fourteen operations. Session 106 noted two as missing
  (the entry write, header growth), with no record of them being added. Check before submission.

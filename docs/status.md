# Status

Updated 2026-12-17. At most 500 words. Rewrite it each session; do not append a log (git has the
history).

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

**Next round.** Being planned with the user (`docs/resume-prompt-pivot.md`). In order:
1. PE first.
2. The price: 8.8 points at 1% FPR and 20.8 at 0.1% in the paper. The sweep of longer training
   finished: 4.7 and 13.2.
3. The population hole (decision 19): option (c) certifies 87.3% of the test malware (before:
   80.2%) and detects 88.5% (88.6%).
4. Table 3's expansion, gated on the price work.
5. A literature count of sandbox use.

**Theory.** Bounds on size are worked out (`docs/evidence/theory-analysis.md`, part H) and not in
the manuscript.

## Next

Element 1 of `docs/limitations-analysis.md`: option B is adopted and three more layout rules are
written (decisions 20 and 21). The reruns that confirm them are listed in
`docs/resume-prompt-limits.md`. Nothing is running.

## Waiting on the user

- The paper's certified count: 160,027 with the new rules (160,219 in the text), and Table 3's 817,
  which becomes 816.
- Whether to adopt the sweep's settings. It changes the detectors behind Table 3.
- Which header writes join the threat model (element 1).
- Whether the 0.1% FPR cells stay in Table 3 (if so, Either may need its own 0.1% thresholds).
- Which theory enters the manuscript (`docs/resume-prompt-theory.md`), and a close read of Lemma 1
  and the readout rule (3.3, Appendix C).

## Open items in the manuscript

- 5.4 calls the incomplete files "whole files, not damaged copies", which we cannot support
  (element 4).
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

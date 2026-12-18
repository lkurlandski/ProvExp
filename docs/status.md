# Status

Updated 2026-12-18. At most 500 words. Rewrite it each session; git has the history.

## Where things stand

**Manuscript.** Sections 2-7 and Appendices A-E are drafted, and every number is from the scale-up.
Section 6 evaluates a defense (decision 17) around Table 3: six detectors, with attack columns by
threat model. The introduction, discussion, abstract, ethics and open science are empty, and come
last.

**Experiments.** The first round is finished (`docs/evaluation-plan.md`). No certified file was
evaded. Kept under every attack: Derived-Sums 817 of 817, Either flags 771 of 948, adversarial
retraining 387 of 954, smoothing 46 of 868.

**Which files the guarantee covers: being closed.** The paper will present two groups (decision 24):
complete files, about 80% of the test malware, for any number of edits; and incomplete files, about
7% more, on weaker evidence. One detector serves both. Only runs on tigris are left (decision 25).

**Theory.** Bounds on size are worked out (`docs/evidence/theory-analysis.md`, part H) and not in
the manuscript.

## Next

`docs/resume-prompt-limits.md`: after tigris's maintenance, run the attack on the incomplete files
(written and smoke-tested) and the two checks, all approved. The text is drafted. Nothing is
running.

`docs/resume-prompt-defenses.md`: PAD is implemented and trained on the full split (test TPR 94.7%
at 1% FPR) and reads as Table 3's class-1b row (registry `pad`). Its adaptive attack is done (full
threat model 98.6% evaded, additions-only 71.6%, cert_entry and debug_entry escapes ~98.5%). Left:
the image_size escape (stopped before running, user), then the toolkit attack and MAB-Malware, then
Tian et al. Within 2 GPUs and 16 CPUs; nothing pushed.

The paper's other limitations are for later sessions. An assessment and proposals, none decided, are
in `docs/resume-prompt-pivot.md`.

## Waiting on the user

- When to retrain the detectors with the improved settings (decision 26; the cost falls from 8.8 to
  4.7 points at 1% FPR) and rerun Table 3: a session of its own.
- Whether the 0.1% FPR cells stay in Table 3 (if so, Either may need its own 0.1% thresholds).
- Which theory enters the manuscript (`docs/resume-prompt-theory.md`), and a close read of Lemma 1
  and the readout rule (3.3, Appendix C).

## Open items in the manuscript

- When polishing, the user reviews the population text for too much detail. Candidates to cut: the
  1,024-byte sentence (5.4), the evidence on incomplete files (6.3), the layout rules (D.3).
- With the Table 3 rerun: 6.1's "fourteen operations", and the Beyond column, whose attacks that
  first raise the image size are now inside the threat model. 6.3's placeholders: run
  `5-attacks/incomplete` on the retrained detector.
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

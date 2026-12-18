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

**Which files the guarantee covers: closed (decision 27).** The paper presents two groups: complete
files, about 80% of the test malware, for any number of edits; and incomplete files, about 7% more,
on weaker evidence. One detector serves both.

**Theory.** Bounds on size are worked out (`docs/evidence/theory-analysis.md`, part H) and not in
the manuscript.

## Next

`docs/resume-prompt-defenses.md`, on tigris: collect density boosting's attacks (jobs 1454257 to
1454260) and ERDALT's last five (1454396 to 1454398), all submitted. PAD is finished and on the workstation: the adaptive
attack evades 98.6% of files, the toolkit 35.2%, MAB-Malware 11.8%.

Other limitations come later. Proposals, none decided:
`docs/resume-prompt-pivot.md`.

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
  `5-attacks/incomplete` on the retrained detector (`DETECTOR=...`), with
  `1-audit/population/all/files.parquet` replaced by the one under `artifacts/recount-2026-12-18/`:
  both machines' copies predate decision 27's rule.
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

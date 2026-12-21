# Status

Updated 2026-12-21. At most 500 words.

## Where things stand

**Manuscript.** Sections 2-7 and Appendices A-E are drafted, and every number is from the scale-up.
Section 6 evaluates a defense (decision 17) around Table 3: nine detectors, attack columns by
threat model. The introduction, discussion, abstract, ethics and open science are empty, and come
last.

**Experiments.** The first round is finished (`docs/evaluation-plan.md`). No certified file was
evaded in it. The fourth review found one that can be, and the parser fix (decision 34) closes
that; the stores and detectors predate the fix. Its format-exploit runs used a faulty
attack (`docs/upstream-issues.md` §16, now patched).

**Which files the guarantee covers: closed (decision 27).** Complete files (about 80% of the test
malware) and incomplete ones (about 7% more, weaker evidence); one detector serves both. Which
group holds the files with a dropped table is open (below).

**Theory.** Size bounds: `docs/evidence/theory-analysis.md`, part H; not in
the manuscript.

## Next

The price of the guarantee (decision 29): `docs/resume-prompt-experiments.md`. Trees keep 64 leaves.
- On tigris: seed runs and cost breakdown (jobs 1464139, 1464140); leave that checkout alone.
  Decision 31 changes the body sums, so the breakdown is obsolete for Table 3.
- **First: `docs/resume-prompt-issues.md`.** The user's answer on the dropped tables, the stores and
  the paper under the parser fix, then a fifth review.
- Then the hierarchy of edits, in its own session, and the rest of that work.
- Then the Table 3 rerun's plan (A3). Nothing to tigris before.

Undecided: `docs/resume-prompt-pivot.md`.

## Waiting on the user

- Whether files with a dropped table count as complete or incomplete (decision 34).
- Which theory enters the manuscript (`docs/resume-prompt-theory.md`), and a close read of Lemma 1
  and the readout rule (3.3, Appendix C).

## Open items in the manuscript

- Whether Table 3 keeps its 0.1% FPR cells.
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
- Comparing with Tsingenopoulos et al.: user's call.

## Open items elsewhere

- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is
  checked, not proven.
- Appendix E.2 says the hand table covers all fourteen operations. Session 106 noted two as missing
  (the entry write, header growth), with no record of them being added. Check before submission.

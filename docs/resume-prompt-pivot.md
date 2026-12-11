# Resume: the defense paper's evaluation

**Task:** write a one-page plan of the new evaluation, `docs/evaluation-plan.md`, and have the user
approve it. Then smoke-test adversarial retraining. The literature review is done: its note is
`docs/literature-defenses.md` (three tables and a section per paper).

## Order of work (agreed 2026-12-11)

1. **The plan:** the claim, the empty main table, each attack and its budget, how each rival is
   trained, and what result would count against us. Approved before any code. It is a starting
   point: the user expects to adjust the evaluation as results come in.
2. **Smoke-test retraining** on a small slice, for the code and the run time only. The result
   depends on training-set size, so a pilot cannot say who wins.
3. **Run retraining at full scale.** It decides the section's message.
4. **The same for smoothing.** Draft the setup subsection meanwhile: it needs no results.
5. **Write the results** once both are in.

## Agreed with the user (2026-12-11)

- **We call the defense certified,** and report the certified number (715 of the audit set's 1,000
  for Derived-Sums: detected and in the population) beside the 817 still detected after attacks.
- **The claim stresses that the constraints are derived automatically.** "Any number of edits" is
  true but not new: make it, and give the derivation at least equal weight. Wording proposed:
  "We derive a detector's robustness constraints automatically from its feature extractor's code.
  The resulting detector is certified against any number of edits of the kinds we model, a
  guarantee earlier monotone detectors get from hand-written constraints." Its limit: we
  instrument the extractor and describe each operation by hand; the directions are automatic.
- **File selection stays.** The same 1,000 malware for every detector; attacks run only on those it
  detects, and results count out of 1,000. This is robust accuracy (RobustBench): a file missed
  unedited is already lost. Cortellazzi et al. and MAB-Malware attack detected files too.
- **More and better-known defenses,** chosen by domain, venue, citations, authors and date. Start
  with two: adversarial retraining (Tong et al., USENIX Security 2019), then smoothing (RS-Del,
  NeurIPS 2023, through Bostani et al.'s 2026 port to EMBER 2024). Next: Tian et al. (NDSS 2025;
  code listed at github.com/IanWE/Density-Boosts-Robustness-Code, not opened). Later: Erdemir et
  al., Chen et al. 2021 (cost-aware trees), Wang et al. (normalization, the basis for stripping).
- **Gimenez et al. are not an authority.** Never cite their practice as a reason for ours.

## The main table, as proposed

The user accepted the plan in general but has not discussed the columns one by one.

| Detector | TPR at 1% / 0.1% FPR | Caught, no attack | After additions | After all 14 operations | After other edits | Certified |
|---|---|---|---|---|---|---|
| Unconstrained | 97.4 / 91.5 | 953 | ? | 20* | ? | 0 |
| Adversarial retraining | ? | ? | ? | ? | ? | 0 |
| Smoothing | ? | ? | ? | ? | ? | 0 for our edits |
| Derived-Sums | 88.6 / 70.6 | 817 | 817 | 817* | ? | 715 |
| Either flags | 96.6 / 89.9 | ? | ? | ? | ? | ? |

\* Today's attacks, including MAB-Malware's few edits outside our threat model ("other edits").

- **Attacks.** Each defense gets its own adaptive attack at the same query budget. Doubling the
  budget checks that the attack has converged (Carlini et al. 2019).
- **Counts against us:** retraining, trained on every operation, keeps more than 817 files. We
  would then have only the proof.
- **"Either flags"** (unconstrained or Derived-Sums) must be attacked, and reported with what its
  monotone half alone guarantees, as Incer et al. do.

## Know before starting

- **Today's iterated retraining is an unfair baseline.** Its rounds leave out the entry write
  (`ent`), and 899 of the adaptive attack's 930 evasions of it use that edit. Tong et al.'s version
  should train on every operation and run more rounds.
- **Smoothing is slow.** Bostani et al. report 6-22 hours for 500 files. Attack the unsmoothed
  detector and score the results on the smoothed one, and say that this attack is weaker.
- **The audit set is harder than the test set:** Derived-Sums detects 81.7% against 88.6%,
  unconstrained 95.3% against 97.4%. The cap of ten files per family is the likely reason, not
  checked. Certified detection on the whole test set needs no attack, so report it as well.
- **MAB-Malware's bandit learns across files,** so a detector that catches more files meets a
  better-trained attacker. Expected to be small; not tested.

Where and how to run, and the known loose ends: `docs/resume-prompt-experiments.md`.

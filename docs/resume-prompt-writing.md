# Resume: writing

**Task:** rewrite section 6 (`manuscript/_f_evaluation.tex`, ~4,800 words now) as the evaluation of
a defense (decisions 15 and 16), around the main table of `docs/evaluation-plan.md`. Start by
proposing an outline of the new section to the user: what each subsection shows and which of
today's text survives, moves to an appendix, or goes. Draft only after they agree. Read
`docs/writing-guide.md` before editing prose.

**The claim** (evaluation plan): we derive a detector's robustness constraints automatically from
its feature extractor's code; the resulting detector is certified against any number of edits of
the kinds we model, a guarantee earlier monotone detectors get from hand-written constraints. The
novelty is the derivation, not monotone detectors (decision 15).

## The main table (at the 5,000-candidate budget)

Still detected out of the audit set's 1,000 malware at a 1% false-positive rate (0.1% in brackets);
each attack column includes the ones before it. Source: a scratch rebuild of
`pipeline/6-results/scaleup_tables.py` (`main_table.csv`), 2026-12-14.

| Detector | TPR 1% / 0.1% | No attack | Additions | All 14 ops | Other edits too | Certified |
|---|---|---:|---:|---:|---:|---:|
| Unconstrained | 97.4 / 91.5 | 953 (867) | 349 (224) | 20 (1) | 19 (1) | 0 |
| Adversarial retraining | 97.3 / 91.2 | 954 (867) | 840 (553) | 387 (82) | 382 (79) | 0 |
| Smoothing | 91.6 / 82.5 | 868 (744) | 475 (282) | 46 (7) | 45 (7) | 0 for our edits |
| Derived-Sums | 88.6 / 70.6 | 817 (567) | 817 | 817 | 817 | 715 |
| Derived-Additions | 95.0 / 85.5 | 917 (778) | 917 | 16 (5) | 16 (5) | 801, additions only |
| Either flags | 96.6 / 89.9 | 948 (848) | 834 (532) | 771 (453) | 771 (453) | 674 |

- **Retraining** (10 rounds of Tong et al.) keeps 387 after all 14 operations: far more than
  the unconstrained detector, far fewer than Derived-Sums' 817, and with no guarantee. Over the
  rounds, the search evaded 962, 903, 718, 590, 530, 469, 443, 379, 329, 309 of ~965
  training malware; test AUC stayed .9984.
- **Certified on the test set:** 159,003 of 199,892 test malware (79.5%; 89.8% of the 177,159
  Derived-Sums detects). Outside the population: 16,789 incomplete, 1,367 unusual layout.
- **Soundness:** no certified file was evaded, and no score of a file in the population fell,
  under any attack, including M_add on both monotone detectors and the doubled budget (10,000
  candidates) on Derived-Sums (0 evaded at either budget).
- **Either flags** keeps exactly its Derived-Sums half's files: all 177 it loses have a
  Derived-Sums score below that half's threshold.
- **Smoothing** loses almost everything: the adaptive search evaded 820 of 867 files (median 420
  candidates).
- The plan's three ways to be wrong ("What would count against us") have not happened: retraining
  holds far fewer than 817, no certified file was evaded, Either keeps 771.
- **Doubled budget:** at 10,000 candidates retraining loses 24 more files (581 evaded, against 557
  in the same run at 5,000); Derived-Sums loses none. That is over the plan's threshold of 10, so
  the plan says every row gets the larger budget: pending the user's decision (below).

## Before the numbers are final

- **Doubled-budget rule triggered** (user's call): rerun the adaptive attack at 10,000 candidates
  on every row (jobs on tigris, `docs/resume-prompt-pivot.md`), or report retraining at both
  budgets. Until then the table's cells are at 5,000; write them as `\synthetic{...}` if they may
  change. Derived-Sums' cells cannot change (0 evaded at 10,000).
- Rebuild `6-results/tables` and record every number's source in `docs/number-sources.md` (the
  pivot prompt's "After the batch").
- **Either at 0.1%** (user's call): the tables tighten Either's 1% threshold instead of using its
  own 0.1% thresholds (TPR 90.5% against its 89.9%). Matters only if the 0.1% cells are reported.

## Settled

- The detectors are Derived-Sums (the main one), Derived-Features and Derived-Additions, never "the
  derived detector". The defense is called certified (decision 16a).
- The audit set's selection stays: the same 1,000 malware for every detector, results out of 1,000
  (16c). The body reports one operating point, 1% FPR.
- The other detectors of today's Table 4 (PV, ERDALT, the hand table and others) move to an
  appendix, with no new attacks (evaluation plan).
- Appendix E says iterated retraining adds only evasive outputs; the code added every valid output
  (962 rows, 725 evasive, in round 1). Fix it with the rewrite.

## Afterwards

Section 4's TODO on training on the sums (`_d2_detectors.tex`); then the introduction, discussion
and abstract, which come last.

**How the user likes to work:** keep the current sentences where they still serve and change what
each comment names, then show old and new. Read the rendered text before showing it. Check with
`make` and `make check` in `manuscript/` (no TeX on tigris: write on the workstation).

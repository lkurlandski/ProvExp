# Resume: the defense paper's evaluation

**Task:** see the batch of `docs/evaluation-plan.md` through on tigris: watch the jobs, fix what
breaks, analyze partial results as shards finish, then rebuild the tables. Writing waits for a
later session (user, session 130): experiments, fixes and preliminary analysis only.

## The batch (submitted 2026-12-13, session 130)

`pipeline/submit-evaluation.sh`, 18 jobs chained with `afterok`; IDs in
`logs/submit-evaluation-20261213-114347.txt`. Watch with
`sacct -M tigris -S 2026-12-13T11:40 -X -o JobID%20,JobName%24,State,Elapsed -n`.

| Job | ID | Notes |
|---|---|---|
| certified | 1412937 | **done** (see below); the first try (1412794) was cancelled, see fixes |
| retraining | 1412795 | limit lowered to 3-18:00:00 to start before maintenance; ~46 h expected |
| smoothing | 1412799 | ~1.5 h; its 8 attack jobs follow |
| either | 1412802 | done in 25 s |
| attacks on retraining-10 | 1412796-98, 1412807, 1412811 | wait for retraining |
| attacks on smoothing | 1412800-01, 1412808 | wait for smoothing |
| attacks on either | 1412803-05, 1412809 | running |
| additions, doubled | 1412806, 1412810 | running (M_add on three detectors; QUERIES=10000) |

**Maintenance:** tigris is down 2026-12-17 08:00-20:00 (all nodes; also 2027-01-05). If
retraining has not finished by then it is killed: resubmit it (it resumes at the unfinished
round) with the submit script's arguments and a limit that ends before the next window, and
resubmit its five dependents after it (`SKIP` in the submit script skips the rest; jobs still
queued are reused by name).

## Fixes made during the run

- `population_clauses.py` looked each name up by a binary search that reread shard tables
  (~9 h for 177,159 names); it now reads each table once (07e862b; the audit set's output is
  identical).
- The certified job peaked at 100.5 GiB of 100G; the script now asks 128G.
- `6-results/scaleup_tables.py` (868893d) reads every new output: tagged toolkit escapes,
  `adaptive/M_add/` and `adaptive/queries-10000/` (column `setting`), smoothing's scores from its
  `ts_predictions.parquet` (`load_detector` refuses a smoothed detector). New outputs:
  `main_table.csv` (each column of the plan's table, cumulative, `ran` = attacks counted),
  `report.json`'s `doubled_budget` (`only_10000`: the plan doubles every row's budget if > 10)
  and `certified_test_set`. Rebuilt on today's outputs, the 466 old rows are unchanged and the
  table matches the plan's known cells (953/20/19; 817 throughout; 917/16).

## Results so far

- **Certified on the test set:** Derived-Sums detects 177,159 of 199,892 test malware at 1% FPR;
  159,003 are in the population: 79.5% of the test malware, 89.8% of the detected (audit set:
  715/1,000, 715/817). Outside: 16,789 incomplete, 1,367 unusual layout.

- **Smoothing** (1412799): done in 68 min, 52 CPU-h, peak 96.5 GiB of 96G (header now 128G).
  TPR 91.6% / 82.5% at 1% / 0.1% FPR (AUC .9945); detects 868 of the audit malware at 1%.
- **Main table at 16:00** (scratch rebuild; still detected at 1% FPR; 0.1% in brackets):

  | Detector | No attack | Additions | All 14 ops | Other edits |
  |---|---:|---:|---:|---:|
  | Unconstrained | 953 (867) | 349 (224) | 20 (1) | 19 (1) |
  | Smoothing | 868 (744) | 475 (282) | 46 (7) | 46 (7)* |
  | Derived-Sums | 817 (567) | 817 | 817 | 817 |
  | Derived-Additions | 917 (778) | 917 | 16 (5) | 16 (5) |
  | Either flags | 948 (848) | 834 (532) | 771 (453) | 771 (453) |

  *MAB on smoothing (1412801) was still running (3 h in at 16:00; Either's took 2.4 h).
  Smoothing's additions cell discards 5 lost runs (under the ~10/1,000 threshold). Retraining's
  row waits for retraining. Smoothing falls to the adaptive search fast (820 of 867 evaded,
  median 420 candidates; 69 CPU-h, not the 200-1,500 planned).
- **Soundness, all M_add shards and the doubled budget:** neither monotone detector is evaded,
  and no score fell on a file in the population (Derived-Additions' 15 drops are all outside it;
  the log's "C4 SOUNDNESS VIOLATION" flag ignores the population).
- **Either's guarantee:** its 177 evaded files (every attack and setting) all have a
  monotone-sums score below its threshold inside Either (0.878; its own 1% one is 0.807).
- **Retraining at 16:00:** 3 rounds done in 3.5 h, round 4 started 15:55. The round's search
  evades 962/968 training malware against adversarial-training, 903/972 against retraining-1,
  718/965 against retraining-2 (held files cost the full budget, so later rounds slow down).
  Test AUC flat (.9984).
- **Doubled budget on Derived-Sums:** 0 evaded at 5,000 and at 10,000 candidates.
- Resources of every finished job are in `submit-evaluation.sh`'s resource lines.

## Analysis of partial results

Shards write their parquets only at the end (logs show progress counts, not per-file outcomes).
Rebuild into the scratchpad, not `6-results/tables`, until the batch is done:
`env/bin/python pipeline/6-results/scaleup_tables.py --root artifacts/scaleup --outdir <scratch>`
(~70 s). A partial cell is a lower bound on evasion; check `ran` before reading a cell.

## After the batch

Rebuild `6-results/tables`, fill the main table of the plan, record sources in
`docs/number-sources.md`, and write the sacct figures into each job's resource line in
`submit-evaluation.sh` (memory `right-size-while-fresh`).

## Known loose ends

- Either at 0.1% FPR: the tables threshold Either's combined score (built at 1%) higher, which
  tightens both members by the same logit; Either built at 0.1% gives each member an equal
  share of false positives (4-detectors/either/report.json: TPR 89.9%, the plan's figure; the
  tables' detection.csv says 90.5%). The main table is at 1%, so unaffected; decide whether the
  0.1% counts need Either's own thresholds.
- Smoothing evasions in the tables now use the detector's own 100 copies (`p_smoothed`,
  551a86d); before, 5 (M_full) and 8 (M_add) 10-copy evasions were counted that it rejects.

- tigris's checkout is separate from the workstation's. Session 130's commits are only on tigris
  and not pushed (GitHub was unreachable from the compute node): push from tigris's head node,
  then pull on the workstation, before changing code there.
- tigris lacks session 127's outputs (`5-attacks/toolkit/main/expert-set`, and its
  `6-results/tables`): copy them from the workstation before the final table rebuild.
- Appendix E says iterated retraining adds only evasive outputs; the code added every valid output
  (962 rows, 725 evasive, in round 1). Fix when the section is rewritten.
- Where and how to run: `docs/resume-prompt-experiments.md`.

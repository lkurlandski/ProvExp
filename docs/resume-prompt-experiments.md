# Resume: experiments

**Goal.** Reduce and explain what the guarantee costs in detection, then rerun Table 3 once
(decisions 26 and 29). The plan, with what we expect and what would count against us:
`docs/evaluation-plan.md`, section A2.

**Blocked on `docs/resume-prompt-issues.md` (decision 30, 2026-12-20).** Published attacks
overwrite the debug data, the certificate and the bytes between sections, which no operation of the
full threat model does. The user chose another threat model for them (decisions 30 and 33), after
fixes to our own operations and to the format exploit (decisions 31 and 32). All of it changes what
the rerun runs: the operations, the body sums, the tables, the toolkit's format exploit, a new
detector and a new column in Table 3. A second review of it comes first; what is open is listed in
`docs/evaluation-plan.md`, A3.

**Next task, once that is settled: finish planning the Table 3 rerun with the user**, before
anything moves to tigris. The draft is in `docs/evaluation-plan.md`, A3. Take none of it as settled
except what is marked as the user's decision:
1. Apply the outcome to A3: which detectors are retrained, on which table; which operations the
   adaptive attack and adversarial retraining use; which version of MAB-Malware runs.
2. Settle the Beyond column. No proposal stands: whether it is needed depends on the outcome. The
   attacks repeated after a single header write no longer leave the guarantee (A3).
3. Check A3's remaining steps and costs against the code and the past runs' outputs. Done so far:
   the total agrees with the step costs; `tr.parquet` holds 10,000 malware (and 10,000 benign), so
   20 rounds need 10,000 more. Step 3's 700-900 CPU-hours is a pilot estimate, not a measurement.
4. Settle with the user, one question at a time, what is left in A3: how the paper presents the
   edits of incomplete files (appends and added sections, checked), fourteen against fifteen
   operations, and the feature stores of Either flags.

Explain each item from the start: what it is, why it matters, an example. Test a claim before
recommending anything that rests on it.

**Do not edit, pull or switch branches in tigris's checkout until jobs 1464139 and 1464140 are
done.** Each array task imports the code when it starts, so a change would reach the tasks still
waiting. Then pull, to get the loader.

## On tigris: read the seed runs and the breakdown

The user keeps 64 leaves per tree (2026-12-20; the numbers are in the plan). Submitted that day and
still queued when this was written, so no log has been checked yet:
- job 1464139 (`seeds`, tasks 11-19): Unconstrained seeds 1-4, Derived-Additions seeds 0-4;
- job 1464140 (`breakdown`, tasks 0-38): 13 variants, three seeds each.

1. `sacct -M tigris -j 1464139,1464140 -o JobID,State,Elapsed,TotalCPU,MaxRSS`, then correct both
   scripts' time, cores and memory. Logs: `artifacts/scaleup/4-detectors/{seeds,breakdown}/logs/`.
   Check that no constrained run fell back to LightGBM's basic method.
2. `STEP=table bash pipeline/4-detectors/price-list/breakdown.sh`, once both jobs are done. The
   mean and spread of the seed runs are its reference rows; Derived-Additions is not in it.
   The breakdown uses the table from before the issues session. If that table changed, its variants
   must be derived and trained again; Unconstrained's and Derived-Additions' seeds stay valid unless
   the features or the additions changed.
3. Show the user the breakdown and what it changes in section 6.4: its 3.8 points for import
   addition, and the reason given, hold only on the old table. Writing waits for a writing session.

## The Table 3 rerun

It also replaces every result of the faulty format exploit (`docs/upstream-issues.md` §16, patched
2026-12-21): Table 3's toolkit numbers, the leave-one-out table (`_j3_attacks.tex`), and the
material of PV, ERDALT and adversarial retraining, which must be generated again. The body sums changed too
(decision 31), so every detector on them is retrained, on a sums store updated by
`pipeline/2-features/recut-body`. The adaptive attack inserts its gap before the first section only:
decide whether its menu gains the later sections.

The draft, which needs the review above and then the user's approval: `docs/evaluation-plan.md`, A3.
Run it on tigris once both jobs are done: it has more cores, the new models are there, and toolkit
results compare only within one machine. PAD's adaptive results are on the workstation only. Unless
the table changes, Derived-Sums is `seeds/fill-exports-image-seed0`, the model that the attack on
incomplete files already ran on (decision 27).

**Not before the rerun (user, 2026-12-20):** whether the 0.1% FPR columns stay (a writing session
decides), and whether to add more defenses (decided after the rerun).

**Not to do:** finer constraints to lower the cost (decision 18; the user: hacky or a dead end).

## The shared loader (done)

`src/provexp/models/loader.py` loads every detector. It changes no result: scores of ten detectors,
small slices of the three attacks, and `scaleup_tables.py`'s tables are identical before and after.
`trial_audit.py`'s replay, which also uses it, was not run.

## Running things

- The user pushes. GitHub is unreachable from compute nodes; the workstation's checkout is separate
  from tigris's, and only the workstation has TeX and `papers/`.
- `source pipeline/common.sh` sets the hash seed and one thread per process. The head node is for
  light work only. With an interactive job: `srun -M tigris --jobid=<id> --overlap --cpu-bind=none
  -n1 -c<cores> bash -c "cd $PWD && ..."`.
- Read a job's log within minutes of its start. Tell the user before every `scancel` or
  resubmission, and check the queue once, not repeatedly.
- No number enters the paper that was not read from an output.

## Known loose ends

- `pipeline/setup/identity_check.sh` compares with the pilot's baseline, which later changes break.
- The adaptive search logs ~7,500 harmless pefile warnings per run (`parse_debug_directory failed`).
- 129 of 127,184 toolkit runs carry an error (0.1%).
- Still serial: extraction in `toolkit.py` and `mab.py`, `6-results`, `expert_adaptive.py`.

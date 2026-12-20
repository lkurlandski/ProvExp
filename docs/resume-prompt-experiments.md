# Resume: experiments

**Goal.** Reduce and explain what the guarantee costs in detection, then rerun Table 3 once
(decisions 26 and 29). The plan, with what we expect and what would count against us:
`docs/evaluation-plan.md`, section A2.

**Next task: finish planning the Table 3 rerun with the user**, before anything moves to tigris. The
draft is in `docs/evaluation-plan.md`, A3. The user was not satisfied with how it was made, so take
none of it as settled except what is marked as the user's decision:
1. Read A3, and check each step, cost and claim against the code and the past runs' outputs.
2. Document what MAB-Malware's actions do, next to our operations (the user: a fundamental issue).
   Start from its code, `third_party/mab_malware`, not from the paper's summary in 6.3. Known so
   far: `docs/number-sources.md`, the entry on the 26 files whose score it lowers. For each action
   say: what it writes, which of our operations that is, if any, and where the two differ.
3. Show how the edits of incomplete files relate to our fifteen operations.
4. List what else is open, and settle it with the user one question at a time.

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
3. Show the user the breakdown and what it changes in section 6.4: its 3.8 points for import
   addition, and the reason given, hold only on the old table. Writing waits for a writing session.

## The Table 3 rerun

The draft, which needs the review above and then the user's approval: `docs/evaluation-plan.md`, A3.
Run it on tigris once both jobs are done: it has more cores, the new models are
there, and toolkit results compare only within one machine. PAD's adaptive results are on the
workstation only. With 64 leaves, Derived-Sums is `seeds/fill-exports-image-seed0`, the model that
the attack on incomplete files already ran on (decision 27).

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

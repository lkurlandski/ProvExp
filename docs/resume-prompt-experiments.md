# Resume: experiments

**Goal.** Reduce and explain what the guarantee costs in detection, then rerun Table 3 once
(decisions 26 and 29). The plan, with what we expect and what would count against us:
`docs/evaluation-plan.md`, section A2. Everything below runs on tigris.

## Start here: read the seed runs and the breakdown

The user keeps 64 leaves per tree (2026-12-20; the numbers are in the plan). Submitted that day:
job 1464139 (`seeds`, tasks 11-19: Unconstrained seeds 1-4, Derived-Additions seeds 0-4) and job
1464140 (`breakdown`, tasks 0-38: 13 variants, three seeds).

1. `sacct -M tigris -j 1464139,1464140 -o JobID,State,Elapsed,TotalCPU,MaxRSS`, then correct both
   scripts' time, cores and memory. Logs: `artifacts/scaleup/4-detectors/{seeds,breakdown}/logs/`.
   Check that no constrained run fell back to LightGBM's basic method.
2. `STEP=table bash pipeline/4-detectors/price-list/breakdown.sh`, once both jobs are done. The
   mean and spread of the seed runs are its reference rows; Derived-Additions is not in it.
3. Show the user the breakdown and what it changes in section 6.4: its 3.8 points for import
   addition, and the reason given, hold only on the old table. Writing waits for a writing session.

## After that: the Table 3 rerun

Work out its cost and get the user's approval first. It includes:
- The LightGBM detectors at the chosen setting, seed 0, and Either flags built from them. With 64
  leaves, Derived-Sums is `seeds/fill-exports-image-seed0`, the model that the attack on incomplete
  files already ran on (decision 27).
- Adversarial retraining from the new unconstrained detector, with more than ten rounds (it was
  still improving), smoothing, and PAD, density boosting and ERDALT
  (`docs/resume-prompt-defenses.md`).
- First, with the user's approval, one shared loader for all defenses (same file, "Improving the
  code for existing defenses").

**Not to do:** finer constraints to lower the cost (decision 18; the user: hacky or a dead end).

## Checked in the last session

- The old breakdown's inputs and table come out identical with the changed `price_list.py`.
- Nine small runs (20,000 files per split, 300 trees) have the right constraints, seeds, method and
  leaves. None fell back to LightGBM's basic method.
- `mypy` on tigris reports one unused `type: ignore` in `src/provexp/attacks/mab.py:161`, in code
  last changed on 2026-12-11. Not fixed.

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

# Resume: experiments

**Goal.** Reduce and explain what the guarantee costs in detection, then rerun Table 3 once
(decisions 26 and 29). The plan, with what we expect and what would count against us:
`docs/evaluation-plan.md`, section A2.

There are two pieces of work, on two machines. Check `hostname` to see which one applies:
- **On the workstation (mkwics):** the shared loader, then the rerun's plan and cost.
- **On tigris:** reading the two jobs, and later the rerun itself.

**Do not edit, pull or switch branches in tigris's checkout until jobs 1464139 and 1464140 are
done.** Each array task imports the code when it starts, so a change would reach the tasks still
waiting. The workstation's checkout is separate, so work there cannot affect them.

## On the workstation: the shared loader, then the rerun's plan

1. Pull first (the user pushes from tigris). The user's limits there: 16 CPUs and 2 GPUs.
2. Propose the shared loader and get approval before changing code. What exists today:
   `docs/resume-prompt-defenses.md`, "Improving the code for existing defenses".
3. Show that results do not change: before editing, save every kind of detector's scores on a fixed
   set of files, and a small slice of each attack. Compare after, on the same machine. First check
   which models the workstation has; the new ones (`4-detectors/seeds/`) are on tigris only.
4. Work out the Table 3 rerun's steps, order and cost (below), and get the user's approval.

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

Recommended: run it on tigris, once the loader is merged and both jobs are done. It has more cores,
the new models are there, and toolkit results compare only within one machine, so every row's
toolkit attack must run on the same one. PAD's adaptive results are on the workstation only.

It needs the user's approval of the cost first. It includes:
- The LightGBM detectors at the chosen setting, seed 0, and Either flags built from them. With 64
  leaves, Derived-Sums is `seeds/fill-exports-image-seed0`, the model that the attack on incomplete
  files already ran on (decision 27).
- Adversarial retraining from the new unconstrained detector, with more than ten rounds (it was
  still improving), smoothing, and PAD, density boosting and ERDALT
  (`docs/resume-prompt-defenses.md`).

**Not before the rerun (user, 2026-12-20):** whether the 0.1% FPR columns stay (a writing session
decides), and whether to add more defenses (decided after the rerun).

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

# Resume: experiments

**Goal.** Reduce and explain what the guarantee costs in detection, then rerun Table 3 once
(decisions 26 and 29). The plan, with what we expect and what would count against us:
`docs/evaluation-plan.md`, section A2. Everything below runs on tigris.

## Start here: read the two 256-leaf runs

Job 1459884, tasks 20 and 21 (submitted 2026-12-19): Unconstrained and Derived-Sums, seed 0, with
256 leaves per tree instead of 64.

1. `sacct -M tigris -j 1459884 -o JobID,State,Elapsed,TotalCPU,MaxRSS`. Logs:
   `artifacts/scaleup/4-detectors/seeds/logs/train-*leaves256*.log`.
2. `STEP=leaves bash pipeline/4-detectors/seeds/run.sh` compares them with the 64-leaf models on
   validation and test (`seeds/leaves.json`).
3. Recommend 64 or 256 leaves to the user. They want no fixed cutoff: weigh both false-positive
   rates (validation decides, test is only reported), the spread over seeds, the training time, and
   whether the gap between the two detectors changes. They doubt that more leaves help when there
   are already more trees.

   For Derived-Sums with 64 leaves, five seeds, validation TPR: 92.49% at 1% FPR (sd 0.13) and
   77.56% at 0.1% (sd 0.40). Unconstrained, one run: 98.38% and 93.17%.

## Then, once the user has seen that result

4. **Seeds.** With 64 leaves: `sbatch -M tigris --array=11-19 pipeline/4-detectors/seeds/run.sh`
   (Unconstrained seeds 1-4, Derived-Additions seeds 0-4). Derived-Sums has its five, and
   Unconstrained's seed 0 is the sweep's model. With 256 leaves the script needs the other seeds
   added, Derived-Sums' included, and `breakdown.sh` needs the setting.
5. **Where the cost lies.** The variants' inputs are already derived (`4-detectors/breakdown/`).
   `sbatch -M tigris pipeline/4-detectors/price-list/breakdown.sh` trains 39 models (13 variants,
   three seeds). Then `STEP=table bash pipeline/4-detectors/price-list/breakdown.sh`.
6. Set both scripts' time, cores and memory from job 1459884's `sacct` first. They ask for 36 cores
   and 128 GB; the earlier runs used 72 cores but kept only about 26 busy.
7. Show the user the breakdown and what it changes in section 6.4: its 3.8 points for import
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

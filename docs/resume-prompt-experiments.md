# Resume: experiments

**Start from `docs/resume-prompt-pivot.md`**, which holds the agreed plan and supersedes the list
"To settle" below where they differ. This file keeps the background and how to run things.

**Task:** plan the experiments of the defense paper with the user (decision 15, 2026-12-10), as a
direct evaluation of robustness. Plan before running, coding or editing the manuscript. Nothing is
running.

## The pivot

- **Why.** Sections 6.2 and 6.3 (what hand analysis and observed edits miss) are too small a
  contribution. They shrink to support for the robustness results.
- **The novelty** is how the constraints are derived from the extractor. Monotone malware detectors
  are Incer et al.'s (2018), and so is flagging a file when a monotone or an ordinary detector does
  (their section 6). Credit both.
- **Wanted, but not first (user):** show the derivation work with several kinds of robust
  classifier.

## What we have

Of the audit set's 1,000 malware, detected before and after every attack, at a 1% false-positive
rate: unconstrained 953 and 20, trial (the best alternative) 876 and 143, Derived-Sums 817 and 817.
The rest is Table 4 of the paper.

**Either detector flags the file** (unconstrained or Derived-Sums). Thresholds come from the
validation files, with the false-positive budget split equally. *By Derived-Sums* is what that part
flags alone, so what its guarantee can protect, on files in the population.

| False-positive rate | Unconstrained | Derived-Sums | Either | By Derived-Sums |
|---|---:|---:|---:|---:|
| 1% | 97.4 | 88.6 | 96.6 | 84.6 |
| 0.1% | 91.5 | 70.6 | 89.9 | 64.8 |

Script: `artifacts/scaleup/diag/either_flags.py` (stored scores, seconds). Not attacked yet. On the
audit set at 1%, 948 files are detected before attacks, 771 of them by Derived-Sums. The cost does
not disappear: it moves from ordinary malware to malware under attack.

## To settle with the user, in this order

1. **The claim**, in a sentence, and what result would count against it.
2. **The main table**, mocked before any run: rows, metrics, operating points. Robustness as the
   share of all malware still detected after attack is one candidate.
3. **The defenses to compare with,** from the review's note. Three of the current six come
   from Gimenez et al. What would a reviewer expect, and what did those papers report?
4. **The attacks.** The adaptive attack already evades most detectors without the guarantee, so
   what would make a robustness result convincing? It has to be aimed at the combination too.
5. **Which robust classifiers can use the derivation.** Monotone neural networks and linear models
   can directly. Caution: by H.5 (`docs/evidence/theory-analysis.md`), when directions are all that
   is known, any certified score is matched by a monotone one, so robust trees or certified training
   can gain guaranteed detections only from bounds on size (part H, not in the paper).
6. **Scope:** code-level edits (decision 9), files outside the population, a second domain.
7. **What sections 4 and 6 become**, and what of 6.2 and 6.3 stays. Trial is the part most worth
   keeping.

## If parts of 6.2 and 6.3 stay, fix these

- 6.2 says the hand table predates the derivation and covers fourteen operations. Two, the entry
  write and header growth, were added later, with no record of the hand table covering them.
- 6.2's hand-table detector is our closest competitor (88.7%, evaded on 3 of 816), but 6.1 says we
  build none and Table 4 omits it.
- 6.3 says 164 of PV's features "can be lowered". The table shows only that they may be. One parser
  warning, which no attack moved, carries 11.6 of the 19.6 points of split gain quoted.

## Where to run

- **Local (gcis-mkwics-rl).** `FILE_STORE=$PWD/artifacts/scaleup/diag/s127/files.sqlite` holds the
  audit set's 1,000 malware and donor set 1, enough for any toolkit `main` job.
- **tigris** (`ssh -o BatchMode=yes lk3591@tigris.rc.rit.edu`, same repository path). Ask whether
  its maintenance is over. Its checkout is at d36e7e9, and it lacks session 127's outputs
  (`5-attacks/toolkit/main/expert-set`, `6-results/tables`): copy them before rebuilding tables
  there. `sbatch -A admalware -p tigris --constraint=gg`; the head node is for light work only. With
  an interactive job: `srun -M tigris --jobid=<id> --overlap --cpu-bind=none -n1 -c<cores> bash -c
  "cd $PWD && ..."`.

## Running things

- `source pipeline/common.sh` sets the hash seed and one thread per process. Diagnostics are files
  under `artifacts/scaleup/diag/`, never Python from stdin. Files are read from the file store, not
  the SimpleDB.
- Tell the user before every `scancel` or resubmission; check the queue once, not repeatedly. Kill
  by PID.
- No number enters the paper that was not read from an output.

## Known loose ends

- `pipeline/setup/identity_check.sh` compares with the pilot's baseline, which later changes break.
- The adaptive search logs ~7,500 harmless pefile warnings per run (`parse_debug_directory failed`).
- 129 of 127,184 toolkit runs carry an error (0.1%).
- Still serial: extraction in `toolkit.py` and `mab.py`, `6-results`, `expert_adaptive.py`.
- `diag/s114/`, `diag/s115/` and `diag/s115-tables-before/` are disposable.

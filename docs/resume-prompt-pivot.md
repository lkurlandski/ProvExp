# Resume: the defense paper's evaluation

**Task:** finish the batch of experiments for `docs/evaluation-plan.md` (approved 2026-12-11),
then ask the user to push and submit it to tigris. Two pieces are left to build:

1. **Certified detection on the whole test set.** Run the population check
   (`pipeline/1-audit/population`, `FILES` required) on the test malware Derived-Sums
   (`monotone-sums`) detects at 1% FPR, about 177,000 files, about 5 CPU-hours. Build the list from
   its `ts_predictions.parquet` and the threshold on `vl` (`provexp.detectors.model_threshold`).
   Smoke-test on a few hundred files here.
2. **One script that submits the batch in order** (`sbatch --dependency=afterok`, as
   `pipeline/submit.sh` does). The jobs and their order:
   - `4-detectors/iterated` with its defaults (retraining, ten rounds), then the attacks on
     `retraining-10`: adaptive (M_full), toolkit, MAB-Malware, the `image_size` escape;
   - `4-detectors/smoothing`, then adaptive (M_full, `--smooth_copies 10`) and MAB-Malware on
     `smoothing` (no toolkit: the cell stays empty, user's decision);
   - `4-detectors/either`, then adaptive, toolkit, MAB-Malware, `image_size` on `either`;
   - the additions column: `THREAT_MODEL=M_add` adaptive on unconstrained, retraining-10,
     smoothing, monotone-sums, additions-only, either;
   - the doubled budget: `QUERIES=10000` adaptive on retraining-10 and monotone-sums, in its own
     output folder (use `TAG` or a new knob; check how `6-results` reads tagged shards).

   Work out cores, memory and time for each job before writing it (CLAUDE.md), and print them.
   Then tell the user the batch is ready; do not push or submit without asking.

## How the user wants this run

- **Batch the cluster work** (memory `batch-cluster-runs`): implement and smoke-test locally,
  then one push and one submission. Locally: at most 16 CPUs and one GPU.
- A pilot cannot say who wins; smoke tests are for code and run time only.

## What exists (all smoke-tested, committed)

| Piece | Where | Smoke test (`artifacts/scaleup/diag/`) |
|---|---|---|
| Retraining (Tong et al.): all 14 operations, 10 rounds, each round's rows repeated 6 times | `pipeline/4-detectors/iterated/run.sh` (defaults; `NAME=iterated ROUNDS=2 REPEAT=1` and 13 operations reproduce the old detector) | `s128-retraining/`: 2 rounds of 20 files, rows saved and repeated |
| Smoothing (Bostani et al.): 100 copies, 99% of the last section's slack and the overlay deleted, mean probability; not retrained | `featuresets/ember2024/smoothing.py`, `pipeline/4-detectors/smoothing/` | `s128-smoothing/`: 1,699 files at 20 copies, 1.4 s per file |
| Attack on smoothing: adaptive search scores 10 copies of its own; an evasion counts if the detector's 100 agree | `attacks/adaptive.py` (`SmoothedEngine`) | 4 of 7 evaded; most evasions empty the region |
| MAB-Malware on smoothing: queries the detector's own copies, extracted over a pool | `attacks/mab.py` | 1 of 7; parallel equals serial |
| Either flags (Incer et al.): equal FPR shares | `models/either.py`, `pipeline/4-detectors/either/` | `s128-either/`: reproduces 96.6/89.9% and 948; evaded only on files its monotone half misses |
| Additions column | `THREAT_MODEL=M_add` in `pipeline/5-attacks/adaptive/run.sh` | none needed |

`load_detector` refuses a smoothed directory, so no feature-vector attack scores its base
unsmoothed.

## Cost (CPU-hours, upper bounds)

Retraining 400-1,000; attack on smoothing 200-1,500 (1,500 only if smoothing holds every file at
the full budget; approved); doubled budget ~400; additions ~300; smoothing's scoring ~60; the rest
under 200. About 1,500-3,500 in all, one to three node-days.

## After the batch

Rebuild the tables (`6-results/scaleup_tables.py` reads new detectors through the registry; the
M_add outputs, the doubled budget and smoothing's empty toolkit cell need handling), fill the main
table of the plan, and draft the setup subsection meanwhile (order of work in the plan).

## Known loose ends

- Appendix E says today's iterated retraining adds only evasive outputs; the code added every
  valid output (962 rows, 725 evasive, in round 1). Fix when the section is rewritten.
- tigris's checkout is at d36e7e9 and lacks session 127's outputs
  (`5-attacks/toolkit/main/expert-set`, `6-results/tables`); copy them before rebuilding tables.
- Where and how to run: `docs/resume-prompt-experiments.md`.

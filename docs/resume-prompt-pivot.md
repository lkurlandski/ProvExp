# Resume: the defense paper's evaluation

**Task:** submit the batch of `docs/evaluation-plan.md` (approved 2026-12-11) to tigris, with the
user. It is built, smoke-tested and rehearsed here; nothing is pushed or submitted.

1. Ask the user to push `main`, then on tigris: pull, check its maintenance is over, and check the
   file store holds the 10,000 training malware the ten rounds take (`files.json` says it was
   built from the full 20,000-file list).
2. `DRY=1 bash pipeline/submit-evaluation.sh` on the head node, then the real run (18 jobs, chained
   with `afterok`; the header lists each job's cores, memory and time and how they were set).

## The batch (`pipeline/submit-evaluation.sh`)

- **certified:** `1-audit/population` with `DETECTOR=monotone-sums` lists the 177,159 test
  malware Derived-Sums detects at 1% FPR (`detected.py`) and checks them under
  `1-audit/population/detected-monotone-sums/`. Smoke test: 453 of 500 in the population; ~5 CPU-h.
- **retraining** (4 days, 256G), **smoothing**, **either**, each followed by its attacks; the
  additions column (`THREAT_MODEL=M_add`); the doubled budget (`QUERIES=10000`, written under
  `adaptive/queries-10000/`).
- New runs are tagged: `adaptive/<escape>/shard-<k>-<TAG>/`, `toolkit/escape/<escape>-<TAG>/`
  (new `TAG` knob), `mab-malware/ours-<TAG>/`.
- The toolkit now loads Either flags (it read `model.txt` with LightGBM before).

**Rehearsal (session 129, `artifacts/scaleup/diag/s129-rehearsal/`):** the script itself, with a
stand-in `sbatch` running each job here on 3 malware (session 128's smoke models as retraining-10
and smoothing). Every job ran; `attack_outputs` reads every new output with nothing twice.
Memory 9-11 GiB at 8 workers. A search costs what its file costs: 30-140 s for most files held at
5,000 candidates, ~1,350 s for a slow one. An adaptive shard with no malware crashes in its report
(only when `NUM_MALWARE` < `SHARDS`; never at full scale).

## How the user wants this run

- **Batch the cluster work** (memory `batch-cluster-runs`): implement and smoke-test locally,
  then one push and one submission. Locally: at most 16 CPUs and one GPU.
- A pilot cannot say who wins; smoke tests are for code and run time only.

## Cost (CPU-hours, upper bounds)

Retraining 400-1,000; attack on smoothing 200-1,500 (1,500 only if smoothing holds every file at
the full budget; approved); doubled budget ~400; additions ~300; smoothing's scoring ~60; the rest
under 200. About 1,500-3,500 in all, one to three node-days.

## After the batch

Rebuild the tables. `6-results/scaleup_tables.py` reads the new detectors' plain and escaped
adaptive runs, toolkit main and MAB outputs already; it still needs
`toolkit/escape/<escape>-<TAG>/`, `adaptive/M_add/`, `adaptive/queries-10000/`, certified detection on the test set
(`1-audit/population/detected-monotone-sums/`), and smoothing's empty toolkit cell. Then fill the
main table of the plan, and draft the setup subsection meanwhile (order of work in the plan).

## Known loose ends

- Appendix E says today's iterated retraining adds only evasive outputs; the code added every
  valid output (962 rows, 725 evasive, in round 1). Fix when the section is rewritten.
- tigris's checkout is at d36e7e9 and lacks session 127's outputs
  (`5-attacks/toolkit/main/expert-set`, `6-results/tables`); copy them before rebuilding tables.
- Where and how to run: `docs/resume-prompt-experiments.md`.

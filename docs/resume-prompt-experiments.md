# Resume: submit the first stage of the Table 3 rerun on tigris

**The task.** Connect to tigris, make a separate clone for the rerun, point it at the new store and
table, and submit `own` (our five detectors, approved). Then prepare `rivals`. The code is checked
and pushed (2026-12-25). Tigris could not be reached that day, by the user either.

**The project.** ProvExp (`/home/lk3591/Documents/code/ProvExp`, on the workstation) is defensive
security research for a dissertation. From an instrumented feature extractor we compute how an
attacker's edits change the features, and from that build monotone malware detectors that no edit in
a stated threat model can evade. The instance is Windows PE malware with EMBER 2024's features.

## First: `own` on tigris (plan agreed with the user, 2026-12-25)

1. *Connect.* If it hangs after the login banner, ask the user (perhaps Duo, perhaps still down).
2. *Look at the queue once:* 1471086 (expert) and 1471088 (population), last seen pending on
   2026-12-24. If they have ended, read them (`docs/resume-prompt-tigris.md`). **If not, go on:** no
   step of the rerun reads either output (checked in the scripts; Table 3 computes its own
   population). Leave the main checkout there alone until they end, since they load its code when
   they start.
3. *Clone the repository into a directory of its own.* The rerun's jobs load the code when they
   start, over 5 to 8 days, so this checkout stays frozen until they end. Fixes go in only between
   stages. It needs `env` and `artifacts` as links, as `ProvExp-sequences` has them. Check that
   `import provexp` finds the clone's `src`, not the main checkout's.
4. *Point the rerun at the new store without replacing the old one:* `submit-table3.sh` links its
   inputs from `BASE`. The new `sums-exports` and directions are under
   `artifacts/stores-2026-12-23`, the lists and the file store under `artifacts/scaleup`. So use a
   `BASE` that holds links to both. Check that the table has the `op_cod_pre` column (the script
   refuses it otherwise). Replacing the old stores (decision 48) waits for the two jobs.
5. `DRY=1 bash pipeline/submit-table3.sh own`, read it, then submit without `DRY`. Two jobs, a few
   hours at most.
6. *Read the detectors before anything else.* Expected at 1% FPR, from the first measurement on the
   old store: 97.4 unconstrained; 95.0, 94.8, 88.5, 85.3 for Tiers I-IV; 96.5 combined. Longer
   training should raise them a little. Something far off is a bug until explained.

## Before `rivals`

- Copy `tr-rounds.parquet` and `tr-donors-2` to `-21` from the workstation, and rebuild the file
  store (`2-features/file-store`; it replaces the old one, so not while a job reads it).
- Run a small slice on tigris with the new store: one retraining round and smoothing, a few files
  each. On each file, the original's row plus its single edits must give the output's row. This is
  the main part that the check did not cover.
- Ask for approval: 1,600-2,050 CPU-hours and about 20 GPU-hours.

Before `attacks`: copy the disassembly exports (`artifacts/scaleup/setup/disasm`, 229 MB).

## Waits for the user

- *Training the rivals, and the attacks.* Only our five detectors are approved (decision 49).

## Read, in this order

1. `docs/status.md`.
2. `docs/evaluation-plan.md`, A3: rows, how each rival learns, what counts against us, costs, the
   donor comparison, and what the code check covered.
3. `docs/decisions.md`, 47 to 52.
4. `pipeline/submit-table3.sh`: its stages and what each asks for.

## State

- **Nothing of the rerun has started.**
- **The donor comparison is done.** The first round's retrained detector had learned its 100 donors:
  new ones evade 48 of 64 files, its own 36, and the difference is all in the entry write. That
  supports new donors every round. It does not say whether our lead over retraining rests on
  signature cloning; the control without cloning does.
- **The code is checked** on the workstation, with a stand-in for `sbatch`. Not covered: the
  cluster, GPU trainings, full size, the new stores.
- The donor lists `tr-donors-2` to `-21` exist on the workstation only. Its file store lacks 10,000
  of the 20,000 malware of `tr-rounds`, so the `rivals` and `retraining` stages stop there.

## Then, in order

1. `rivals`: retraining for Tier IV (50-60 h), ERDALT (about 17 h on one GPU), PAD, density
   boosting, smoothing. Read the evasions per round before `retraining` (Tiers I-III, the most
   expensive step).
2. `attacks` and `controls`, then `published`. Each stage is approved by the user.
3. Decide which of the 48 seed and breakdown models to train again on the new stores.

## How to work

- Bring reasoned answers, or say exactly what is unknown and how to find out. Say what is measured,
  what a paper states and what is judgment, and give the case against each recommendation.
- Do not apply one pattern to all defenses: check that a design fits the method, from its paper.
- Settled decisions are reopened only with evidence, and with the user.
- Checks of a few minutes are fine; ask before anything longer. At most 16 CPUs and one or two GPUs
  on the workstation.

## What the rerun replaces

Every number of Table 3, and everything trained or attacked on the old stores. PV, trial and the
leave-one-out table (appendix) still need the toolkit's outputs on training malware, made again.

## Running things

- Toolkit results compare only within one machine: GAMMA's donor order depends on it.
- GitHub is unreachable from compute nodes; the workstation's checkout is separate from tigris's,
  and only the workstation has TeX and `papers/`. Its four GPUs are shared with other users.
- `source pipeline/common.sh` sets the hash seed and one thread per process. The head node is for
  light work only. With an interactive job: `srun -M tigris --jobid=<id> --overlap --cpu-bind=none
  -n1 -c<cores> bash -c "cd $PWD && ..."`.
- The old store goes with `SUMS_STORE=sums TABLE=loose`; the new table has features it lacks.
- `LIMIT` does not make a training smoke test quick: the whole store is read first. Use a small
  copy of the store.
- Read a job's log within minutes of its start. Tell the user before every `scancel` or
  resubmission, and check the queue once, not repeatedly.
- No number enters the paper that was not read from an output.
- `provexp.models.loader` loads every detector. How to add one: `docs/literature-defenses.md`.

## Known loose ends

- `pipeline/setup/identity_check.sh` compares with the pilot's baseline, which later changes break.
  With a new `OUT_ROOT` it hangs at the catalogue step, which finds no file store.
- `mypy` reports one unused `type: ignore` in `src/provexp/attacks/mab.py:161`.
- Still serial: extraction in `toolkit.py` and `mab.py`, `6-results`, `expert_adaptive.py`.
- `trial_audit.py`'s replay was not run with the shared loader.
- The beam search would never end on a file with room for no candidate at all (Tiers I and II only).
  None of the listed files is that close to the size limit: the least room is 768 bytes.

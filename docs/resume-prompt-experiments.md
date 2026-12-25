# Resume: start the Table 3 rerun

**The task.** The rerun's code is checked and ready (2026-12-25). Next is the rerun itself, stage by
stage, once the new stores are in place on tigris. If the store jobs there have ended, the stores
come first (`docs/resume-prompt-tigris.md`).

**The project.** ProvExp (`/home/lk3591/Documents/code/ProvExp`, on the workstation) is defensive
security research for a dissertation. From an instrumented feature extractor we compute how an
attacker's edits change the features, and from that build monotone malware detectors that no edit in
a stated threat model can evade. The instance is Windows PE malware with EMBER 2024's features.

## Waits for the user

- *Training the rivals, and the attacks.* Only our five detectors are approved (decision 49).
- *Connecting to tigris:* on 2026-12-25 it hung after the login banner (perhaps Duo). Ask first.
- *Pushing `main`:* tigris needs the fixes of 2026-12-25 before any stage is submitted.

## Read, in this order

1. `docs/status.md`.
2. `docs/evaluation-plan.md`, A3: rows, how each rival learns, what counts against us, costs, the
   donor comparison, and what the code check covered.
3. `docs/decisions.md`, 47 to 52.
4. `pipeline/submit-table3.sh`: its stages and what each asks for.

## State

- **Nothing of the rerun has started.** The new stores wait for two jobs on tigris (1471086,
  1471088), last seen pending on 2026-12-24. **Change no code in tigris's checkout until they end.**
- **The donor comparison is done.** The first round's retrained detector had learned its 100 donors:
  new ones evade 48 of 64 files, its own 36, and the difference is all in the entry write. That
  supports new donors every round. It does not say whether our lead over retraining rests on
  signature cloning; the control without cloning does.
- **The code is checked** on the workstation, with a stand-in for `sbatch`. Not covered: the
  cluster, GPU trainings, full size, the new stores.
- The donor lists `tr-donors-2` to `-21` exist on the workstation only. Its file store lacks 10,000
  of the 20,000 malware of `tr-rounds`, so the `rivals` and `retraining` stages stop there.

## Then, in order

1. Stores in place on tigris, lists copied, file store rebuilt; the slice test there, with
   smoothing, and the check that a file's row plus its single edits gives the output's row.
2. `own`: our five detectors.
3. `rivals`: retraining for Tier IV, ERDALT (about 17 h on one GPU), PAD, density boosting,
   smoothing. Read the evasions per round before `retraining` (Tiers I-III, the most expensive
   step).
4. `attacks` and `controls`, then `published`. Each stage is approved by the user.
5. Decide which of the 48 seed and breakdown models to train again on the new stores.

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

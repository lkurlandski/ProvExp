# Resume: check the code of the Table 3 rerun, then run it

**The task.** The evaluation plan was reviewed on 2026-12-25 and its changes are built (decision
52). Before anything runs at scale, look for bugs in the attack and results code, and check each
rival's settings against what was decided (user, 2026-12-25: at our discretion). Not the parsers
(decision 38). If the store jobs on tigris have ended, the stores come first
(`docs/resume-prompt-tigris.md`).

Finish with the bugs found and fixed, and what is ready to run.

**The project.** ProvExp (`/home/lk3591/Documents/code/ProvExp`, on the workstation) is defensive
security research for a dissertation. From an instrumented feature extractor we compute how an
attacker's edits change the features, and from that build monotone malware detectors that no edit in
a stated threat model can evade. The instance is Windows PE malware with EMBER 2024's features.

## Waits for the user

- *One comparison on the workstation,* about an hour on 16 cores, nothing trained: `retraining-10`
  attacked with donor set 0 and with set 1, with and without the entry write. It tells how much the
  repeated donors and the certificate trick account for. Asked on 2026-12-25, not answered. A first
  attempt was stopped because it ran past a few minutes; it left no result. The estimate is rough:
  64 files at 1,000 candidates took over 10 minutes per arm.
- *Training the rivals, and the attacks.* Only our five detectors are approved (decision 49).
- *Connecting to tigris:* on 2026-12-25 it hung after the login banner (perhaps Duo). Ask first.

## Read, in this order

1. `docs/status.md`.
2. `docs/evaluation-plan.md`, A3: rows, how each rival learns, what counts against us, costs.
3. `docs/decisions.md`, 47 to 52.
4. `pipeline/submit-table3.sh` and the step scripts it calls: their defaults are what would run.
5. For a rival's settings: `docs/literature-defenses.md` and its paper in `papers/`.

## State

- **Nothing of the rerun has started.** The new stores wait for two jobs on tigris (1471086,
  1471088), last seen pending on 2026-12-24. **Change no code in tigris's checkout until they end.**
- **Built on 2026-12-25,** slice-tested on the old store on the workstation: adversarial retraining
  per tier (`retraining-t<tier>-<round>`) with new donors and a new seed every round; ERDALT and PAD
  from single edits (`steps/`); the attack without signature cloning; the search of our detectors'
  uncovered files; Table 3's reading of all of them.
- *Worth a look in the check:* no complete Table 3 has been made from the new run layout, only unit
  tests; a retraining round in which no search gives a valid file is handled in `adaptive.py` but
  was never run, nor was `train_classic.py` on its empty rows.
- The donor lists `tr-donors-2` to `-21` exist on the workstation only.
- `main` has commits that are not pushed. Push only when the user asks.

## Then, in order

1. Stores in place on tigris, lists copied, file store rebuilt; the slice test there, with
   smoothing.
2. `own`: our five detectors.
3. `rivals`: retraining for Tier IV, ERDALT, PAD, density boosting, smoothing. Read the evasions per
   round before `retraining` (Tiers I-III, the most expensive step).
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

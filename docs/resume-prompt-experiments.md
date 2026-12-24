# Resume: experiments (the Table 3 rerun)

**Goal.** Run the Table 3 rerun once (decisions 26 and 29). The plan, with measured costs and what
to build first: `docs/evaluation-plan.md`, A3 (rewritten 2026-12-24).

**Waits for:** the new stores and population list (`docs/resume-prompt-tigris.md`), and the full
Tier IV table (`docs/resume-prompt-hierarchy.md`).

## Then, in order

1. Train the five detectors (approved, decision 49), with the settings of `4-detectors/gbdt.sh`.
2. Get the inputs tigris lacks in place (A3, "Still to do on tigris"); the rest of A3 is built.
3. Get the user's approval for training the rivals, then, once those are read, for the attacks.
4. Go through "Changes to consider for the rerun" for what is still open.
5. Decide which of the 48 seed and breakdown models to train again on the new stores. They were
   trained before decisions 31 to 38 changed the body sums and the parse of some files.

Explain each item from the start: what it is, why it matters, an example. Test a claim before
recommending anything that rests on it.

## What the rerun replaces

Every number of Table 3, and everything trained or attacked on the old stores: the results of the
faulty format exploit (`docs/upstream-issues.md` §16, patched 2026-12-21), the leave-one-out table
(`_j3_attacks.tex`), and the material of PV, ERDALT and adversarial retraining. The attack on
incomplete files (`5-attacks/incomplete`) runs again on the retrained detector; it needs the new
`1-audit/population/all/files.parquet`.

## Settled

- 64 leaves per tree, up to 10,000 trees, feature fractions 1, and the intermediate method where
  there are constraints (A1, A2). 20 rounds of retraining. 5,000 candidates per file.
- No finer constraints to lower the cost (decision 18).
- After the rerun, not before: whether to add defenses (`docs/literature-defenses.md`), and whether
  the 0.1% FPR columns stay (a writing session).

## Running things

- Toolkit results compare only within one machine: GAMMA's donor order depends on it. PAD's adaptive
  results are on the workstation only.
- The user pushes. GitHub is unreachable from compute nodes; the workstation's checkout is separate
  from tigris's, and only the workstation has TeX and `papers/`.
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
- The adaptive search logs ~7,500 harmless pefile warnings per run (`parse_debug_directory failed`).
- 129 of 127,184 toolkit runs carry an error (0.1%).
- Still serial: extraction in `toolkit.py` and `mab.py`, `6-results`, `expert_adaptive.py`.
- `trial_audit.py`'s replay was not run with the shared loader.

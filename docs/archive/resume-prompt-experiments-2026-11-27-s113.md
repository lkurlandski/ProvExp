# Resume: check the resubmitted adaptive shards and `6-results`, clean up, then read the new round with the user

Written at the end of session 113 (experiments track, 2026-11-27, tigris head node, with an interactive job on
gh-b-001). Self-contained: only `CLAUDE.md` (loaded automatically) needs reading first. Work on tigris only (the
two-cluster race was dropped, session 112). Background, when needed: `docs/scaleup-protocol.md` (items (1)-(23)),
`docs/experiments-to-reconsider.md` (the register of aspects we may change), `SETUP.md`, `pipeline/submit.sh`. Other
tracks: `docs/resume-prompt-writing.md`, `docs/resume-prompt-theory.md`, `docs/resume-prompt.md`.

## 1. The project in brief

ProvExp studies *sum-then-readout* feature extractors (find the items, add up each one's contributions, compute each
feature from a few totals). From the instrumented extractor we compute what an attacker's edits do to the features:
exactly for one edit, as sound directions for a whole threat model, and from those, monotone detectors no edit in the
threat model can evade. PE malware on EMBER2024 is the instance; the paper (`manuscript/*.tex`, ACM CCS format) is
drafted on pilot-scale numbers, and the scale-up (PLAN.md step 3) replaces every number. Detectors: unconstrained,
monotone-features, monotone-sums (the two guaranteed ones), additions-only, adversarial-training, pv, trial,
iterated-2, and ERDALT (Gimenez et al.'s learned defense, a monotone neural network trained on a GPU; nine models: the
full one, `erdalt`, and eight leave-one-out folds `erdalt-loo-<attack>`). Attacks: Gimenez et al.'s eight
secml-malware attacks (the "toolkit"), our adaptive search, MAB-Malware (three settings: ours, expert, zainab).
Operations (`src/provexp/featuresets/ember2024/directions.py`, `OPS`), fourteen: additions `app sec imp`; insertions
`ext shf hgr`; overwrites `slk dos hdr chk ren rdb rsg ent`. The validity rule (`src/provexp/attacks/validity.py`): an
output counts only if pefile and LIEF both read it, neither lost a section (by virtual address), DLL or imported
function the original had, and it is at most 4,000,000 bytes.

## 2. Where things stood (end of session 113, 2026-11-27)

The full rerun (submitted 2026-11-23, `logs/submit-20261123-141442.txt`) is done except for two jobs:

- **Done and kept:** everything up to ERDALT (session 110); **all nine ERDALT models** (1260392_0 `erdalt`,
  1264791_[1-8] the folds; all on GH200s, 5.4-6.2 h each, MaxRSS ~96 GB; the maintenance killed nothing, no restarts;
  every `vl_predictions.parquet` present); **the toolkit** (1260395, 29 tasks); **MAB `zainab`** (1260397); **the
  adaptive search's 61 other tasks** (1260396_[20-80]: the three escapes and the expert set).
- **Toolkit task 20** (`loo/erdalt-gamma_sections`) ended OUT_OF_MEMORY (75.5 GB of 72 GB) *after* writing its results:
  476 of 477 runs, one `LostTask: given up by the watchdog` (the killed worker). Kept (well under the failure
  threshold); the header is now 96 GB (e4f4e4f). Across the toolkit, 129 of 127,184 runs carry an error (secml shape
  mismatches, `randint(1, -1)`, `NoneType ... optional_header`, 20 "gamma_api: no room for the import section, although
  the start file was checked"): list them when the round is read; the last one contradicts the room check and is worth
  a look.
- **The bug, fixed (d6f5d28):** adaptive shards 0-19 (`escape none`, the only ones that attack ERDALT) failed in under
  a minute: with `--score real` the search scores the sums layout (3,655 columns), and `padded_booster` loaded ERDALT
  (2,568 thrember columns) without the layout's names. `padded_booster(mdir, dim, feature_names)` now selects ERDALT's
  columns by name and raises at load when they are missing; `Engine.feature_names` / `RealEngine.feature_names` give
  the scored layout's names (main process, workers, `trial_audit.py`). Test in `tests/test_erdalt.py`; smoke-tested on
  the scale-up inputs (`artifacts/scaleup/diag/s113/smoke_adaptive.sh`: 3 files, erdalt and unconstrained, ran end to
  end).
- **Resubmitted by the user (2026-11-27):** **1306671_[0-19]** (adaptive shards 0-19; finished shards are skipped by
  their `adaptive.json`) and **1306672** (`6-results`, `afterok:1306671`, `--kill-on-invalid-dep=yes`: cancelled if a
  shard fails). At the scale-up a plain-search shard took up to ~75 min.
- `6-results` 1260399 was cancelled by the failed dependencies (not a problem: 1306672 replaces it).

The ERDALT claims directory `artifacts/scaleup/4-detectors/erdalt-claims/` still holds the seven folds' claims; it only
matters if ERDALT is ever resubmitted with `CLAIMS` set (then remove a model's claim first, or its task skips it).
`pipeline/submit.sh` submits ERDALT without claims.

## 3. What the next session does (stop and report at each step)

**Step 1. Check once** (do not watch the queue): `squeue -M tigris -u $USER -r`; `sacct -M tigris -j
1306671,1306672 --format=JobID%16,JobName%20,State,Elapsed,Timelimit,AllocCPUS,TotalCPU,ReqMem,MaxRSS,NodeList`; every
`artifacts/scaleup/5-attacks/adaptive/none/shard-<k>/adaptive.json` for k = 0-19; the tails of
`artifacts/scaleup/5-attacks/adaptive/logs/adaptive-none-<k>.log` for a failed shard; the `6-results` job log. Report
plainly. A failed shard: read its log, fix the cause at its source, tell the user, and resubmit that shard (`sbatch -M
tigris --array=<k> pipeline/5-attacks/adaptive/run.sh`) and `6-results` after it (`sbatch -M tigris
--kill-on-invalid-dep=yes --dependency=afterok:<id> pipeline/6-results/run.sh`).

**Step 2. Clean up** (ask before deleting; proposed to the user in session 113, not yet approved):
- The environment switch: real jobs ran cleanly through the dispatcher on tigris (ERDALT, toolkit, MAB), so `rm -rf
  env-aarch64-old` and remove the interim fallback in `pipeline/common.sh` (keep the `ENV_DIR` knob: `source
  "${ENV_DIR:-env}/bin/activate"`). Edit `common.sh` only when no job is pending or running (jobs source it from disk
  when they start); ruff, strict mypy on `src tests pipeline`; commit.
- Disposable: `artifacts/scaleup/diag/s111/` (race smoke tests, the A100 trial), `diag/s112/erdalt-claims-s111`,
  `diag/s113/` (this session's checks and smoke test).
- Right-size from sacct (CLAUDE.md, the resources rule; memory `right-size-while-fresh`): ERDALT's header (2 cores,
  128 GB, 9 h) against MaxRSS ~96 GB and 5.4-6.2 h (proposed ~112 GB, 7.5 h; `pipeline/submit.sh` L1= line and
  `learned/run.sh`); the adaptive shards 0-19 and `6-results` once they finish; MAB `zainab` (1260397: 3 h 19 min).

**Step 3. When `6-results` is done, read the new round with the user** (as planned in session 105), result by result,
plainly: the detection table, each attack's still-detected share per detector
(`artifacts/scaleup/6-results/tables/still_detected.csv`), the toolkit per attack and per escape, the leave-one-out
folds, the adaptive search (how often `hgr` was used: `header_growth`), MAB's three settings, the validity rejections
by cause (list the "pefile only" ones: extractor quirks to weigh with the user), the toolkit's per-run errors (above),
the bytes added (median; the 4 MB rule; register entry 1.6: would the over-size outputs have evaded?), coverage and
ERDALT's hole (and the GPU each model trained on: all GH200s on tigris; the node from sacct; the paper's appendix
states it). Hypothesis: the guaranteed detectors 0 in their population; gamma_api still the strongest toolkit attack
but weaker than under LIEF and not applicable to ~114 test malware; gamma_sections not applicable to ~25% of the test
malware and weaker than at the old budget (the material: 0.7% against 1.5%); the byte-level attacks unchanged. Then,
with the user's approval: PV's sample-size experiment (protocol item (17)); the numbers into the manuscript (writing
track).

## 4. Rules that apply (from the user; also in CLAUDE.md and the memory)

- On a head node: light work only; tests, builds and diagnostics through `sbatch` (`-A admalware -p tigris
  --constraint=gg`; the cluster has no default partition), or, when the user has an interactive job, inside it with
  `srun -M tigris --jobid=<id> --overlap -n1 -c<cores> bash -c "cd $PWD && ..."` (session 113: easier, no queue).
  Diagnostic Python in a file under `artifacts/scaleup/diag/` (the next session's: `diag/s114/`), never from stdin;
  worker pools under `if __name__ == "__main__":`; diagnostics need `FILE_STORE=artifacts/scaleup/2-features/files/
  files.sqlite` and `PYTHONHASHSEED=0`. Read files by name from the file store, never from the SimpleDB. Jobs longer
  than ~10 minutes go through `sbatch` after asking. Kill by PID, never `pkill -f`. Never edit a run script while
  `bash` runs it (a `sbatch` job runs SLURM's copy, but it sources `pipeline/common.sh` from disk).
- `sbatch --test-only` start estimates are unreliable; use `squeue --start` of a submitted job and `sprio`.
- Do not watch the queue: check once, report, hand back. Tell the user before every `scancel` or resubmission.
- Never submit production work to sporc's `debug` partition (user). For now, no two-cluster work (user, session 112).
- A plan (and the user's approval) before an experiment; a hypothesis before running; report failed checks as such;
  fix failures at their source; smoke-test a fix on the real inputs before resubmitting (session 113's first fix
  passed the unit test and still failed in the worker processes). The user decides protocol questions; Claude
  recommends, plainly.
- The user wants meaning, not raw numbers: say whether a result supports the research direction and what it changes.
- Methodology changes go on the next-round list (`docs/scaleup-protocol.md`, end) and the register
  (`docs/experiments-to-reconsider.md`), not into a rerun of their own.
- Commit to `main` in logical pieces (ruff, strict mypy on `src tests pipeline`); do not push. Another session may be
  working in the same checkout: check `git status` before committing, and never stage its files.
- At the end: `docs/status.md`, PLAN.md, `docs/scaleup-protocol.md` (a new item for any decision), and this prompt
  rewritten self-contained (archive this one under `docs/archive/` and list it in `docs/README.md`).

## 5. Noted for later

- The register `docs/experiments-to-reconsider.md` holds every methodology candidate (GAMMA's applicability, dropping
  the ineffective toolkit attacks, the adaptive search without cloning, MAB against the official model, the
  hand-table and shifts detectors, the validity and loader questions, seeds, PV's sample size, ...).
- `learned/run.sh`'s race knobs (`ORDER`, `CLAIMS`, `ERDALT_SCRIPT`) stay; if claims are ever used again, `claim()`
  should let a requeued task re-take its own claim (same array job and task id) instead of skipping its model.
- `scaleup_tables.py`'s not-applicable rows join a job's `room_check.parquet` names with every defense row of the
  attack, although a defense attacks only the files it detects; check this when `6-results` is read (register 4.3).
- The 2-minute audits (population, item-checks, deviations) report MaxRSS equal to their 200 GB request; most likely
  page cache. Left as is.
- `pipeline/5-attacks/toolkit/pv_attacks.py` is pilot-era with no applicability gate; gate or retire it if ever run.
- `pipeline/setup/identity_check.sh` compares with the pilot-final baseline, which sessions 102-105 break; re-baseline
  after the rerun if it is to stay useful.
- Open with the user: move `docs/erdalt-diagnosis-plan.md` under `docs/evidence/`.
- ERDALT's logits reach +-8,007 on validation (temperature 266.9); a sentence if calibrated probabilities are reported.
- Per-item loops that may still run serially: `toolkit.py` and `mab.py` (extraction before the pool), `6-results`
  scripts, `expert_adaptive.py`. Steps that still read the SimpleDB by name: `1-audit/deviations`,
  `population_clauses.py`, `escape_audit.py`, `trial_table.py`. `coverage.py` accepts an unused `--db`.
  `third_party/README.md` lacks 50f3e97's patches. `adaptive.add_section`/`add_imports` (LIEF writers) look unused.
- The smoke test printed pefile warnings "parse_debug_directory failed (AttributeError: 'NoneType' object has no
  attribute 'ExDllCharacteristics')"; probably known, check whether the extractor's handling is intended.
- Disposable, older: `diag/s105/smoke/`, `diag/s105/malconv-weights/` (keep while the MalConv control may be cited),
  and those listed in `docs/archive/resume-prompt-experiments-2026-11-23-s104.md`.
- Session 110's commits 557f0b5 and 022dceb say "session 106" in their messages; the experiments session was 110.

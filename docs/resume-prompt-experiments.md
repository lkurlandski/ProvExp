# Resume (experiments track): wait for the user's reassessment; then the price or the next round

Written at the end of session 115 (experiments track, 2026-12-04, tigris, interactive job 1351849 on gh-b-001;
replaces session 114's prompt, archived as `docs/archive/resume-prompt-experiments-2026-12-03-s114.md`).
Self-contained: only `CLAUDE.md` (loaded automatically) needs reading first. Work on tigris only. Background, when
needed: `docs/status.md` (*Current state*, *Waiting on the user*), `docs/experiments-to-reconsider.md` (the register;
sections 4-5), `docs/scaleup-protocol.md` (items (1)-(23) and the next-round list at its end), `pipeline/README.md`
(which step produces which paper result). Other tracks: `docs/resume-prompt-writing.md` (next, user),
`docs/resume-prompt-theory.md`, `docs/resume-prompt.md`.

## 1. The project in brief

ProvExp studies *sum-then-readout* feature extractors (find the items, add up each one's contributions, compute each
feature from a few totals). From the instrumented extractor we compute what an attacker's edits do to the features:
exactly for one edit, as sound directions for a whole threat model, and from those, monotone detectors no edit in the
threat model can evade. PE malware on EMBER2024 is the instance; the paper is `manuscript/*.tex` (ACM CCS format).
Detectors (registry names, `src/provexp/registry.py`): unconstrained, monotone-features and monotone-sums (the two
guaranteed ones), additions-only, adversarial-training, pv, erdalt (and eight `erdalt-loo-*` folds), trial, iterated-2,
expert-set; since session 114 also hand-overlay, pv-free, trial-toolkit. Attacks: the toolkit (Gimenez et al.'s eight
secml-malware attacks), our adaptive beam search, MAB-Malware (settings ours, expert, zainab). Fourteen operations:
additions `app sec imp`; insertions `ext shf hgr`; overwrites `slk dos hdr chk ren rdb rsg ent` (`ent`, the entry
write, can point the certificate or debug entry anywhere: signature cloning). The validity rule
(`src/provexp/attacks/validity.py`): an output counts only if pefile and LIEF both read it, neither lost a section (by
virtual address), DLL or imported function, and it is at most 4,000,000 bytes.

## 2. Where things stand (end of session 115)

**The experiments are wrapped up for now (user, session 115); the writing track comes next, then the user reassesses
the next steps.** Do not start experimental work until the user says which.

- **The scale-up round is complete, read, and in the manuscript** (session 114; outputs under `artifacts/scaleup/`,
  `6-results/tables/{detection,still_detected}.csv`, `report.json`). The guarantee holds: monotone-sums evaded on no
  file, monotone-features on one outside the population, 0 violating leaf pairs. The price is large: 8.8 points at 1%
  FPR and 20.8 at 0.1% (monotone-sums 88.6 / 70.6 against unconstrained 97.4 / 91.5), written as a limitation.
- **Session 115:** session 114's five open questions settled in the manuscript (Table 3's overlay/append row
  dropped, the entry write's row in Appendix D, 5.1's held-out check, trial's warnings, the margin at scale: 0.56
  logits, `scaleup_tables.py --max_drop`). **PV's sample size** measured (`pipeline/6-results/run.sh` part `pv-size`,
  `6-results/pv-size/`; register 4.2): PV keeps 1,702 features at Gimenez et al.'s ~1,033 outputs and 1,529 at our
  73,502, so our scale is not what weakens PV; its never-moved rule is (pv-free 59.8 -> 94.0). The retrain at several
  sizes (~30-40 min on 36 cores) was not run; only if a reviewer asks. Export check (`diag/s115/exports_*`): 22 of 26
  export-lowering outputs bring an export table into existence on files outside the population (a known parser
  fact), 4 lose it (register 5.8). **The ERDALT port appendix is deferred, low priority (user): do not raise it.**

## 3. What the next experiments session does

**Step 1. Ask the user which direction they chose** after the writing track. The candidates (`PLAN.md`, *Where we
are*):
- **Reducing the price of the guarantee** (register 5.4; a large piece of work, user). Where it lies
  (`4-detectors/price-list`, `diag/s114/b`): import addition 3.8 points, the entry write 3.3 (the debug entry 0.5),
  the checksum 2.7, header fields 1.4; six operations cost nothing. Start by asking why each costly operation's
  directions cost what they do, with a plan before any run.
- **The next round** (`docs/scaleup-protocol.md`, the list at the end), applied together in one rerun, held so that it
  also covers any price work: the adaptive search without `ent` (decided), the soundness flag that ignores the threat
  model, gamma_api's "no room" failures, lost exports in the validity rule (new, register 5.8), dropping ineffective
  toolkit attacks, MAB against the official model, the shifts detector (candidate).

Stop and report after each step. Plain, short reports: the user wants meaning and a recommendation, not a survey of
options or long detail ("This is a lot of detail for me to grok"); check that a step is worth doing now before
proposing it.

## 4. Rules that apply (from the user; also in CLAUDE.md and the memory)

- **Quick work runs without asking** (user, session 115): with an interactive job's cores (e.g. 36), run diagnostics,
  post-processing and smoke tests directly; ask only for work that takes more than a few minutes on those cores.
- On a head node: light work only. With an interactive job (ask the user for its id; `squeue -M tigris -u $USER`):
  `srun -M tigris --jobid=<id> --overlap --cpu-bind=none -n1 -c<cores> bash -c "cd $PWD && ..."` (`--cpu-bind=none`
  is needed, otherwise "CPU binding outside of job step allocation"). Run scripts under `srun` from the repo root, not
  through the `artifacts` symlink (`cd` into it lands in /scratch). Otherwise `sbatch` (`-A admalware -p tigris
  --constraint=gg`). An interactive job can end with the connection: background work in it dies (exit 143); check
  outputs after a reconnect.
- Diagnostic Python in a file under `artifacts/scaleup/diag/s116/`, never from stdin; worker pools under
  `if __name__ == "__main__":`; diagnostics need `FILE_STORE=$PWD/artifacts/scaleup/2-features/files/files.sqlite` and
  `PYTHONHASHSEED=0`. Read files by name from the file store, never the SimpleDB. Jobs over ~10 minutes: ask, then
  `sbatch` (or, with the user's approval, the interactive job in the background). Kill by PID, never `pkill -f`. Never
  edit a run script while `bash` runs it.
- Do not watch the queue: check once, report, hand back. Tell the user before every `scancel` or resubmission.
- A plan and the user's approval before an experiment; a hypothesis before running; report failed checks as such; fix
  failures at their source; smoke-test on the real inputs before handing over a submission.
- The user wants meaning, not raw numbers: say what a result means for the approach and what to change. Never put a
  number into the paper that was not read from an output (session 114: an unverified count was caught and removed).
- Methodology changes go on the next-round list and the register, not into a rerun of their own.
- Commit to `main` in logical pieces (ruff, strict mypy on `src tests pipeline`); do not push; check `git status`
  first, since another session may work in the checkout.
- At the end: `docs/status.md`, PLAN.md, the register and the protocol for any decision, and this prompt rewritten
  self-contained (archive this one under `docs/archive/` and list it in `docs/README.md`).

## 5. Noted for later

- Disposable: `artifacts/scaleup/diag/s114/` (session 114's diagnostics; `b/` holds the pv-free and free-debug runs,
  `pv-free`'s model is also in `4-detectors/pv-free` with a PROVENANCE note), `diag/s115/` (the export check, the
  pv-size smoke test) and `diag/s115-tables-before/` (the tables before the 0.56 margin; only that column differs).
- The adaptive search logs ~7,500 pefile warnings "parse_debug_directory failed (AttributeError: 'NoneType' object has
  no attribute 'ExDllCharacteristics')" per run on candidate files; harmless so far, but check whether the extractor's
  handling is intended.
- Toolkit: 129 of 127,184 runs carry an error (0.1%; below the failure threshold); 372 validity rejections.
- Per-item loops that may still run serially: `toolkit.py` and `mab.py` (extraction before the pool), `6-results`
  scripts, `expert_adaptive.py`. Steps that still read the SimpleDB by name: `1-audit/deviations`,
  `population_clauses.py`, `escape_audit.py`, `trial_table.py`'s pilot path.
- `pipeline/setup/identity_check.sh` compares with the pilot-final baseline, which sessions 102-105 break; re-baseline
  if it is to stay useful.
- ERDALT's logits reach +-8,007 on validation (temperature 266.9); a sentence if calibrated probabilities are reported.

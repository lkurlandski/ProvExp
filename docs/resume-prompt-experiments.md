# Resume (experiments track): the toolkit attacks on the expert set, at full scale

Written 2026-12-10 (session 126, a writing session; replaces session 115's prompt, archived as
`docs/archive/resume-prompt-experiments-2026-12-04-s115.md`). Self-contained: only `CLAUDE.md` (loaded automatically)
needs reading first. **Nothing below has been run.** Background, when needed: `pipeline/README.md` (which step produces
which result), `docs/scaleup-protocol.md`, `docs/evidence/direction-A-expert-set.md` (the expert set). The writing
track (`docs/resume-prompt-writing.md`) is under way in other sessions: check `git status` and the log first.

## 1. The project in brief

ProvExp studies *sum-then-readout* feature extractors (find the items, add up each one's contributions, compute each
feature from a few totals). From the instrumented extractor we compute what an attacker's edits do to the features,
and from that build monotone detectors no edit in the threat model can evade. PE malware on EMBER 2024 is the
instance; the paper is `manuscript/*.tex`. §6 attacks ten detectors with three kinds of attack: the *toolkit* (the
eight secml-malware attacks), *MAB-Malware*, and our *adaptive* search. All attacks use the same evaluation set of
1,000 malware, each detector on the malware it detects at a 1% false-positive rate.

## 2. The task and why

The *expert set* (registry name `expert-set`) is Gimenez et al.'s detector: a GBDT monotone increasing in 40 features
of their own extractor. It detects 161 of the 1,000. **The toolkit attacks were never run on it at the scale-up**,
only on 8 pilot malware (0 evaded), so Appendix E's per-attack table shows dashes in its row, and Table 3 compares it
with detectors that faced more attacks. The user saw this while reading §6's Setup ("Why does the expert set face a
different set of attacks?") and asked for the runs.

**Hypothesis (state it to the user before running):** few or no evasions, probably none. Only 11 of the 40 features
can be lowered by the full threat model, ten by renaming a section and one by rewriting the DOS stub to one exact
default; we know of no toolkit attack that renames sections (check `header_fields`' code), and those that touch the
DOS header are unlikely to write that default. Evasions are possible outside the population. Gimenez et al. also
report none. If it evades more than a handful, look at which attack and which feature before believing or writing it.

## 3. What is in place, and what to run

`pipeline/5-attacks/toolkit/run.sh` needs no change: `DETECTORS=expert-set` makes the registry hand `toolkit.py` the
expert store (`2-features/expert`), whose manifest selects the expert extractor for the attacks' queries. The output,
`artifacts/scaleup/5-attacks/toolkit/main/expert-set/`, does not exist yet (a job whose `table.json` exists is
skipped). `6-results` picks the folder up by itself. The run needs **tigris**: the file store
(`2-features/files/files.sqlite`) is not on the local server (gcis-mkwics-rl). Tigris: `lk3591@tigris.rc.rit.edu`,
repository `/home/lk3591/Documents/code/ProvExp`; reachable from the local server by `ssh -o BatchMode=yes`.

1. **Check (minutes):** on tigris, the checkout is clean and its `pipeline/` and `src/` are current. Local `main` was
   16 commits ahead of `origin` when this was written, so tigris may lack them, this prompt included; pushing is the
   user's call. The model (`4-detectors/expert-set`), the store and the file store are there.
2. **Smoke test** (interactive job, or a short `sbatch` with the user's OK): call `toolkit.py` directly with run.sh's
   arguments for the job, plus `--num_malware 40`, and **`--outdir artifacts/scaleup/diag/s127/toolkit-expert`** (never
   the real output folder, or the full job is skipped). It should detect about 6 of the 40, run all eight attacks
   without `WARN` or `LostTask` rows, and its `p_clean` should equal the store's scores. Read the seconds per run:
   pipeline timings are for EMBER's extractor, and the expert extractor's are unknown.
3. **Submit, with the user's approval:**

   ```bash
   PARTS=main DETECTORS=expert-set sbatch --array=0 --time=3:00:00 pipeline/5-attacks/toolkit/run.sh
   ```

   161 files x 8 attacks = at most 1,288 runs. PV's 3,232 took 47 min on 36 cores, so about 20-30 min; keep the
   header's 96G (a task peaked at 75.5 GB). The log: `artifacts/scaleup/5-attacks/toolkit/logs/main-expert-set.log`.
   Defaults match the other detectors: `literature` budget, donor set 1, seed 0 with a seed per file. Change none.
4. **Read the output** (`table.json`, `results.parquet`): 161 detected; evasions per attack; failed, invalid,
   over-budget and lost runs; the files each attack does not apply to (`room_check`, `dos_check`, `unreadable`).
5. **Rebuild the tables:** first keep a copy of `6-results/tables` (under `diag/s127/`), then
   `PARTS=tables pipeline/6-results/run.sh`. Only `expert-set` rows may differ from the copy.
6. **Check the "any attack" count.** `scaleup_tables.py` reads the expert set's MAB-Malware output but **not** its
   adaptive one (`5-attacks/adaptive/expert/expert_adaptive.json`, 14 evasions; `attack_outputs` reads only
   `adaptive.parquet`). So today's 137 of 161 ("24 left" in Table 3) is MAB-Malware alone. Compare the file names: if
   the adaptive search's 14 are not all among MAB-Malware's 137, Table 3 is wrong; fix `attack_outputs` to read it
   (with a test), and tell the user.

The adaptive search on the expert set stays as it is: the general one reads EMBER's items and cannot run on this
extractor, and the two edits it tries are the only ones that can lower any of the 40 features.

## 4. Into the manuscript (after the user has seen the result)

- **Appendix E, the per-attack table** (`manuscript/_j3_attacks.tex`, `tab:ember:per-attack`): the expert set's eight
  dashes become numbers; the comment under the table that says the toolkit was not run goes.
- **Table 3** (`manuscript/_f_evaluation.tex`, `tab:eval:detectors`): the expert set's *After* (24), if it changes.
- **6.2, *Gimenez et al.'s expert set*:** says only that Gimenez et al. report no toolkit evasions; ours can be added
  in a clause. Its comment "The toolkit was not run on the expert set at the scale-up" goes, and so does the OPEN note
  in the comment after §6's lead.
- The user is reviewing §6's prose: change only these places, show old/new text, and wait for approval. `make` and
  `make check` in `manuscript/` (`~/texlive`).
- Pull the new outputs to the local server by rsync (`5-attacks/toolkit/main/expert-set`, its log, `6-results/tables`).

## 5. Rules that apply (from the user; also in CLAUDE.md and the memory)

- A hypothesis before running; report failed checks as such; smoke-test on the real inputs before a submission. Jobs
  over ~10 minutes: ask, then `sbatch`. On a head node, light work only.
- An interactive job (ask the user for its id; `squeue -M tigris -u $USER`): `srun -M tigris --jobid=<id> --overlap
  --cpu-bind=none -n1 -c<cores> bash -c "cd $PWD && ..."`, from the repo root. Quick work there needs no asking.
- Diagnostics: files under `artifacts/scaleup/diag/s127/`, never Python from stdin; worker pools under `if __name__ ==
  "__main__":`; `FILE_STORE=$PWD/artifacts/scaleup/2-features/files/files.sqlite`, `PYTHONHASHSEED=0`, and one thread
  per process (`source pipeline/common.sh` sets all of these). Read files from the file store, never the SimpleDB.
- Do not watch the queue: check once, report, hand back. Tell the user before every `scancel` or resubmission. Never
  edit a run script while `bash` runs it. Kill by PID.
- Plain, short reports: what the result means, then the numbers. No number in the paper that was not read from an
  output. This task only: methodology changes go on the next-round list and the register.
- Commit to `main` in logical pieces (ruff and strict mypy on `src tests pipeline` for code); do not push.
- At the end: `docs/status.md`, `pipeline/README.md` if a mapping changes, and this prompt rewritten self-contained
  (archive this one under `docs/archive/`, list it in `docs/README.md`).

## 6. After this task

The experiments were wrapped up in session 115, and what comes next is the user's choice; do not start either: reducing
the price of the guarantee (`docs/experiments-to-reconsider.md`, 5.4), or the next round of reruns (the list at the
end of `docs/scaleup-protocol.md`). Both, and the notes on known loose ends, are in the archived session-115 prompt
(sections 3 and 5). The ERDALT port appendix is deferred; do not raise it.

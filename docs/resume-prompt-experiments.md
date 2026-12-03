# Resume: the user's open questions, then PV's sample-size experiment and the ERDALT port appendix

Written at the end of session 114 (experiments track, 2026-12-03, tigris, interactive jobs on gh-b-001).
Self-contained: only `CLAUDE.md` (loaded automatically) needs reading first. Work on tigris only. Background, when
needed: `docs/status.md` (*Current state*, *Waiting on the user*), `docs/experiments-to-reconsider.md` (the register;
section 5 is session 114's), `docs/scaleup-protocol.md` (items (1)-(23) and the next-round list at its end),
`pipeline/README.md` (which step produces which paper result). Other tracks: `docs/resume-prompt-writing.md`,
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

## 2. Where things stand (end of session 114)

**The scale-up round is complete, read, and in the manuscript.** Every job finished; outputs under
`artifacts/scaleup/` (`6-results/tables/{detection,still_detected}.csv`, `report.json`). Read with the user for red
flags only (the user's wish: discuss in detail only what is confusing, problematic, or makes the approach look weak):

- **The guarantee holds.** monotone-sums is evaded on no file; monotone-features on one, which is outside the
  population (incomplete: two directories past the end of the file). `4-detectors/monotone-check`: 0 violating leaf
  pairs for every GBDT. MAB-Malware lowered monotone-sums' score on 26 population files: its RD and RC actions zero
  data, and SP writes up to the next section's start (past SizeOfRawData, or from offset 0 when it is 0), all outside
  the threat model; never across the threshold.
- **The price is large: 8.8 points at 1% FPR, 20.8 at 0.1%** (monotone-sums 88.6 / 70.6 against unconstrained 97.4 /
  91.5). The user: likely unacceptable in practice; written as a limitation, to be reduced later. Where it lies
  (`4-detectors/price-list`, `diag/s114/b`): import addition 3.8, the entry write 3.3 (the debug entry 0.5 of it), the
  checksum 2.7, header fields 1.4; six operations change no direction and cost nothing.
- **Session 114's scale-ups** (jobs 1340981-1340984, `TAG=s114`): the hand-table detector `hand-overlay` (overlay size
  nondecreasing instead of dropped) is lowered on 56 of 816 and evaded on 3 by one added section, all in the
  population, while the derived detector is lowered on none (pilot: 10/29, none crossing). `pv-free` (PV with the
  features no toolkit attack moved left free) detects 94.0%, above every derived detector, but the adaptive search
  evades it on 871 of 904. Trial: every audited evasion (MAB 276/276, adaptive 100/100) is led by a feature trial
  left free, mostly web-address string counts; `trial-toolkit` (89.7%) closes that (MAB 1/846) and the adaptive search
  finds library buckets instead (529/846).
- **Decisions (user, session 114):** the entry write's legitimacy is argued in the paper now, and an adaptive run
  without `ent` goes on the next-round list; an appendix demonstrating that the ERDALT port is accurate is needed
  (register 5.7); the price is a limitation; an ensemble of hardened and unhardened detectors is far later.
- **Manuscript:** §4.4, §5.1-5.4, Tables 3 and 4, Appendices D and E carry the scale-up's numbers (commits c9c581c,
  d59d00c, 86df5fa). **Not compiled**: tigris has no TeX; the user compiles (`make`, `make check`) elsewhere.

## 3. What the next session does (stop and report at each step)

**Step 1. The user's open questions** (status.md, *Waiting on the user*; recommend plainly, the user decides):
1. Table 3's overlay/append row: at scale no append lowered the overlay (0 of 4,092;
   `1-audit/hand-table/overlay/report.json`). Drop the row (7 errors) or rephrase.
2. How the paper states the entry write's exactness: Appendix D's side-effect check declines all its edits and the
   operation declares no changes (`_j2_ember.tex`, the NOTE under the side-effects table).
3. Trial's 77 free parser-warning features (register 5.6).
4. §5.1's claim that the 100-file table equals the 2,000-file table.
5. The "largest drop" margin: §5.3's ERDALT sentence and `scaleup_tables.py --max_drop 1.57` use the pilot's hand
   detector; at scale its largest drop is 0.56 logits.

**Step 2. PV's sample-size experiment** (approved, deferred until after this round; register 4.2, protocol item (17)):
re-read its design, write a plan with a hypothesis and the cost, get approval, then script, smoke-test, and hand the
user the submission.

**Step 3. The ERDALT port appendix** (register 5.7). Start from `docs/erdalt-diagnosis-plan.md` (the setup comparison
and each rescaling, sessions 82-100) and the global rule in CLAUDE.md (tabulate their setup against ours from paper and
code). Propose to the user what demonstrates accuracy (e.g., their numbers reproduced on their setup, or the setup
table and the measured trade-off), before any run.

**Step 4. The next round** (`docs/scaleup-protocol.md`, the list at the end): applied together in one rerun when the user
decides, not one by one. On it: the adaptive search without `ent` (decided), the soundness flag that ignores the threat
model, gamma_api's "no room" failures, dropping ineffective toolkit attacks, MAB against the official model, the shifts
detector (candidate).

## 4. Rules that apply (from the user; also in CLAUDE.md and the memory)

- On a head node: light work only. With an interactive job (ask the user for its id; `squeue -M tigris -u $USER`):
  `srun -M tigris --jobid=<id> --overlap --cpu-bind=none -n1 -c<cores> bash -c "cd $PWD && ..."` (`--cpu-bind=none`
  is needed, otherwise "CPU binding outside of job step allocation"). Run scripts under `srun` from the repo root, not
  through the `artifacts` symlink (`cd` into it lands in /scratch). Otherwise `sbatch` (`-A admalware -p tigris
  --constraint=gg`). An interactive job can end with the connection: background work in it dies (exit 143); check
  outputs after a reconnect.
- Diagnostic Python in a file under `artifacts/scaleup/diag/s115/`, never from stdin; worker pools under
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
  `pv-free`'s model is also in `4-detectors/pv-free` with a PROVENANCE note).
- The adaptive search logs ~7,500 pefile warnings "parse_debug_directory failed (AttributeError: 'NoneType' object has
  no attribute 'ExDllCharacteristics')" per run on candidate files; harmless so far, but check whether the extractor's
  handling is intended.
- Toolkit: 129 of 127,184 runs carry an error (0.1%; below the failure threshold); 372 validity rejections.
- Per-item loops that may still run serially: `toolkit.py` and `mab.py` (extraction before the pool), `6-results`
  scripts, `expert_adaptive.py`. Steps that still read the SimpleDB by name: `1-audit/deviations`,
  `population_clauses.py`, `escape_audit.py`, `trial_table.py`'s pilot path.
- `pipeline/setup/identity_check.sh` compares with the pilot-final baseline, which sessions 102-105 break; re-baseline
  if it is to stay useful.
- Open with the user: move `docs/erdalt-diagnosis-plan.md` under `docs/evidence/`.
- ERDALT's logits reach +-8,007 on validation (temperature 266.9); a sentence if calibrated probabilities are reported.

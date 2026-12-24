# Pipeline

The scale-up's experiments, one numbered stage per folder, one step per subfolder. Each step has a
`run.sh` with a SLURM header: `sbatch pipeline/<stage>/<step>/run.sh` on a cluster, `bash` locally,
always from the repository root (setup: `SETUP.md`). Outputs go under `artifacts/scaleup/<stage>/`;
every step `echo`s what it runs and its log file.

| Stage | What it computes |
|---|---|
| `setup/` | the environment, the system check, the test fixtures, the identity check of a code move |
| `1-audit/` | the extractor's checks: instrumentation, catalogue (sound, closed, exact), population, escapes, hand table |
| `2-features/` | the file lists and the feature stores (EMBER's features, the re-encoding over sums, the expert set) |
| `3-directions/` | the direction tables: derived from the extractor (Theorem 1), and learned by trial |
| `4-detectors/` | the detectors: trained with or without monotone constraints, PV, ERDALT, adversarial training |
| `5-attacks/` | the attacks on them: the toolkit attacks, the adaptive search (with escapes), MAB-Malware |
| `6-results/` | the tables from the stored outputs |

Shared conventions (`common.sh`): the system is detected (`pipeline/systems/`); `NUM_WORKERS`
defaults to the system's cores per node (16 here); `OUT_ROOT` (default `artifacts/scaleup`) moves
all outputs; `PYTHONHASHSEED=0`. Detectors and attacks have plain names, defined once in
`src/provexp/registry.py` (`python -m provexp.registry defenses NAME...` prints the arguments). The
Python next to each `run.sh` is a thin command line over `src/provexp/`.

## Status of the steps

Every step has a `run.sh` with the scale-up's defaults (session 68): the evaluation set and donor
lists of `2-features/files`, the model set `scaleup` (`4-detectors/<name>`), thresholds on the
validation split, 5,000 extraction-scored candidates, one seed. The long steps are SLURM job arrays
(`--array` in their header; `bash` runs the tasks in turn) and skip what is already done, so
resubmitting resumes. The time and memory in the headers are estimates until the head-node session.
The pilot's commands are in `run/` (a historical record: re-run them at tag `pilot-final`).

**Submitting everything at once:** `bash pipeline/submit.sh` on the cluster's head node submits
every step below as SLURM jobs chained by dependencies (a job starts only when the jobs it reads
from finished without error; a failure cancels what depends on it). A gate after
`3-directions/derived` (`3-directions/gate`) stops every detector unless the derived tables' check
is clean (session 70's rule). After a fix, rerun it: finished work is skipped, a job still queued is
reused (`scancel` it first to rerun it), and `SKIP` leaves out steps or job names (finished steps
that recompute, such as `3-directions/derived`). `DRY=1` prints the chain. The job IDs go to
`logs/submit-<date>.txt`.

**The Table 3 rerun** has a script of its own, `pipeline/submit-table3.sh`, submitted by stage
(`own`, `rivals`, `attacks`, `published`); its output root is `artifacts/table3`.

The order (each step's inputs are the outputs above it):

1. `2-features/featurize` (the stores, full splits), `2-features/files` (done: the lists),
   `2-features/file-store` (the attacked files' bytes in one SQLite file, `FILE_STORE`; required:
   the scale-up reads its files only from it);
2. `3-directions/derived` (from the training list, checked against the evaluation set),
   `3-directions/gate`; `1-audit/*` (the catalogue check's edits feed the trial);
   `3-directions/trial`;
3. `4-detectors/train` (Table 5, the expert set, trial; on request `hand-overlay`, `pv-free`,
   `trial-toolkit`, session 114);
4. `4-detectors/adversarial-training` (the material, array; `REPAIR=` mends finished shards from a
   list of lost tasks), then `4-detectors/learned` (PV, ERDALT, adversarial training, the
   leave-one-out folds; GPUs), then `4-detectors/iterated`, then ERDALT and PAD, which learn from its rounds; `4-detectors/monotone-check` any time
   after `train` and `learned` (not in `submit.sh`:
   `sbatch pipeline/4-detectors/monotone-check/run.sh`);
5. `5-attacks/toolkit`, `5-attacks/adaptive` (arrays), `5-attacks/mab-malware`;
6. `6-results`.

| Step | Python | `run.sh` | Pilot record |
|---|---|---|---|
| `setup/` | `make_fixtures.py`, `check_reference.py`, `compare_outputs.py` | `build_env.sh`, `check.sh`, `identity_check.sh` | run 05 |
| `1-audit/item-checks` | `item_checks.py` | yes (`FILES` required) | runs 90-96, 118 |
| `1-audit/catalogue-checks` | `catalogue_checks.py` (with `--chained`) | yes | runs 103-107, 117, 141-142 |
| `1-audit/population` | `population_clauses.py`, `variety.py` (no `run.sh`; section 5.4's repetition) | yes (`FILES` required) | run 136 |
| `1-audit/escapes` | `escape_audit.py` | yes | run 137 |
| `1-audit/certified-check` | `certified_check.py` | yes (array) | 2026-12-16 (one edit of each kind, and append-then-insert pairs, on every certified file) |
| `1-audit/header-sweep` | `header_sweep.py` | yes (pilot only, not in the paper) | 2026-12-17 (stopped: `docs/graveyard.md`) |
| `1-audit/fill-structures` | `fill_structures.py` | yes | 2026-12-14 (the fill model's soundness check) |
| `1-audit/fill-sequences` | `sample.py`, `fill_sequences.py` | yes | 2026-12-16 (sequences of edits on incomplete files; `docs/evidence/closure-options/`) |
| `1-audit/deviations` | `deviations.py` | yes (`FILES` required) | session 65 (2,000 test files) |
| `1-audit/hand-table` | `structure_witness.py`, `overlay_witness.py`, `signature_witness.py`, `witness_counts.py` (`hand_table.py`: the old Table A0, not in the paper) | yes (`FILES` required) | runs 88, 92, 98, 101 |
| `2-features/featurize` | `featurize.py`, `check_features.py`, `refeaturize_nonpe.py` | yes | runs 01-02, 94, 102 |
| `2-features/files` | `build_metadata.py`, `select_files.py` | yes (the evaluation set: 1,000 malware, 1,000 benign, complete files) | runs 03-04 |
| `2-features/file-store` | `build_store.py` | yes (the evaluation set, the donor sets, the material's training malware) | session 69 |
| `3-directions/derived` | `directions.py`, `compare_tables.py`, `expert_directions.py` | yes (`directions.py`, the check) | runs 97, 102, 140, 142 |
| `3-directions/gate` | `gate.py` | yes (stops the detectors unless the derived check is clean) | session 74 |
| `3-directions/trial` | `trial_probe.py`, `trial_table.py` | yes (the evaluation set, donor set 0's imports) | run 144 |
| `4-detectors/train` | `train_classic.py`, `train_erdalt.py` | yes (Table 5 and the expert set; the learned defenses in `adversarial-training`) | runs 99, 105, 128, 140 |
| `4-detectors/adversarial-training` | `attack_training.py` | yes (the material: array over 10,000 training malware) | runs 122, 125, 133 |
| `4-detectors/learned` | (`train_classic.py`, `train_erdalt.py`, `pv_hole.py`) | yes (PV, ERDALT, adversarial training, leave-one-out) | runs 133, 135 |
| `4-detectors/iterated` | (`adaptive.py --save_rows`, `train_classic.py`) | yes (two rounds) | none (R18 step 3) |
| `4-detectors/price-list` | `price_list.py` | protocol session | run 126 |
| `4-detectors/monotone-check` | `check_monotone.py` | no (reads the finished models; one core, minutes; confirms the Setup's (§6.1) comment that no monotone tree violates its constraints) | none (checked by hand on the pilot's models) |
| `5-attacks/toolkit` | `toolkit.py` (with `--escape`), `pv_attacks.py` (pilot only) | yes (array: detectors, escapes, folds, R19's donor control) | runs 81, 100, 123-124, 131, 133, 135 |
| `5-attacks/adaptive` | `adaptive.py`, `expert_adaptive.py` | yes (array: escapes x shards, the expert set) | runs 127, 120, 143, 144 |
| `5-attacks/incomplete` | `incomplete_sample.py` (then `adaptive.py` with `--threat_model M_full`) | yes | 2026-12-18 (`seeds/fill-exports-image-seed0`; not yet the paper's detector) |
| `5-attacks/mab-malware` | `mab.py` | yes (ours, the expert set, Zainab et al.'s setting) | runs 139, 144 |
| `6-results` | `scaleup_tables.py`, `coverage.py`, `erdalt_hole.py` (`pv_hole.py` runs in `learned`; `toolkit_split.py` pilot only) | yes | runs 131-135, 144 |
| `6-results/trial-audit` | `trial_audit.py --rows` (a sample of adaptive evasions searched again with saved rows) and `--mab_rows` (MAB's minimal files) | yes (session 114, job 1340983) | run 144 |

## Where each result of the paper comes from

Every number, table and example the paper reports comes from the scale-up (one protocol, the same
files); pilot runs are for tests and explorations only. Table numbers are the compiled PDF's
(`manuscript/main.aux`).

| Paper | Result | Steps |
|---|---|---|
| §4 (*From Sound Directions to Robust Detectors*) | none (Definition 11, Corollary 1, the construction) | none |
| §5.2, Table 2 (*The operations of the threat models*) | the operations; which the toolkit attacks use | none (definitions) |
| §5.4 | the population's share of files, by clause | `1-audit/population` |
| §6.1, Table 3 (*The detectors*) | detection at 1% FPR (0.1% in `detection.csv`); malware of the same 1,000 detected before and after all attacks (`still_detected.csv`) | `4-detectors/train`, `4-detectors/learned`, `4-detectors/iterated`, `5-attacks/*`, `6-results` |
| §5.3 (the test of the signature), §6.2's lead (the edit count) | the edit counts of the checks (sound, exact); closure (0 edits leave the population) | `1-audit/catalogue-checks`, `1-audit/item-checks` |
| §6.1 | no monotone tree violates its constraints (comment only) | `4-detectors/monotone-check` |
| §6.2, Table 4 (*The seven errors of the hand-written table*) | the hand table's errors and the files where a real edit shows each (`witness_counts.json`, by population) | `1-audit/hand-table`, `1-audit/catalogue-checks`, `1-audit/population`, `3-directions/derived` |
| §6.2 *What the error costs* | the hand-table detector lowered and evaded | `4-detectors/train` (`hand-overlay`), `5-attacks/adaptive` (`TAG=s114`), `6-results` |
| §6.2 | the expert set's directions and its MAB-Malware and adaptive cells | `3-directions/derived` (`expert_directions.py`), `5-attacks/adaptive` (`expert_adaptive.py`), `5-attacks/mab-malware` |
| §6.3 | PV, ERDALT, adversarial training: evasions; the lowerable features the toolkit's outputs lowered; PV's hole; ERDALT's weight share | `4-detectors/adversarial-training`, `4-detectors/learned`, `5-attacks/*`, `6-results` (`coverage.py`, `pv_hole.py`, `erdalt_hole.py`) |
| §6.3 *Trial* | the trial detector and trial-toolkit: evasions, and the features carrying them; PV with unmoved features free (`pv-free`) | `3-directions/trial` (`TOOLKIT=1`), `4-detectors/train`, `5-attacks/*` (`TAG=s114`), `6-results`, `6-results/trial-audit` |
| §6.4 | robustness of Derived-Sums and Derived-Features; where the guarantee holds (escapes); the price; the threat model's width | `4-detectors/train`, `5-attacks/*` (escapes included), `1-audit/population`, `6-results` |
| §6.4, Appendix E, Table 11 (*Derived-Sums, and the same detector with one operation at a time left out of its threat model*) | the price per operation | `4-detectors/price-list` |
| Appendix D, Table 6 (*Our changes to EMBER*) | our deviations from EMBER v3 and the parser heuristics left as they are, with the files each applies to | `1-audit/deviations`, `1-audit/population` |
| Appendix D, Table 7 (*EMBER's features by the readout forms*) | the readout forms | none (the extractor's code) |
| Appendix D, Table 8 (*Side effects computed by Proposition 1*) | exact, declined and wrong edits, inside and outside the population; random in-place writes | `1-audit/catalogue-checks`, `1-audit/item-checks` |
| Appendix D | combined edits exact when the item table is carried forward | `1-audit/catalogue-checks` (`--chained`: three added sections, then an append; `chains.json`) |
| Appendix E, Table 9 (*Malware evaded by each attack, per detector*) | evasion per attack | `5-attacks/*`, `6-results` |
| Appendix E, Table 10 (*Leave-one-out over the toolkit attacks*) | each fold's detection and the held-out attack's evasions | `4-detectors/adversarial-training`, `4-detectors/learned`, `5-attacks/toolkit` |
| Appendix E | MAB-Malware against Zainab et al.'s setting (0.1% FPR, no byte cap) | `5-attacks/mab-malware` |

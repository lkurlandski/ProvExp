# Resume: the stores' update, on tigris

**Where.** A Claude session on an interactive tigris node, in tigris's checkout, after the user has
pulled. **Goal.** Smoke-test the six jobs below, then submit them as batch jobs (approved by the
user, 2026-12-23), read them, and compare the new stores with the old. Do not put the new stores in
place of the old ones without the user's word.

Read first: `docs/resume-prompt-issues.md` (what the update is for), decision 38, and in
`docs/evidence/mab-actions.md` the section "Before the stores' update".

## 0. Before anything

- `git log --oneline -1` must show the commit that added this file, or a later one. Nobody may pull
  or edit this checkout while the jobs wait or run: each imports the code when it starts.
- No job of the user's may still be using the checkout (`squeue -u $USER`).
- Tests on this machine: `env/bin/pytest -q tests/test_ember2024_layouts.py
  tests/test_ember2024_parser.py`. The fixes were tested on x86 only.

## 1. A new output root

The steps look for their inputs under `OUT_ROOT`, so link the file lists and the file store:
```
export OUT_ROOT=artifacts/stores-2026-12-23
mkdir -p $OUT_ROOT/2-features logs
ln -s "$(readlink -f artifacts/scaleup/2-features/files)" $OUT_ROOT/2-features/files
```
Space: the three stores take about 84 GB; 2.1 TB were free on 2026-12-23.

## 2. Smoke tests, on the interactive node

Use another root (`artifacts/smoke-stores`, linked the same way), and `NUM_WORKERS` for the cores
you have. Say what you expect first, and time the slowest file.

| Job | Smoke test | Done on the workstation |
|---|---|---|
| 1-3 `featurize` | `EXTRACTORS=<one> EVERY=264` | `sums` on 16 shards, the others on one: fine |
| 4 `3-directions/derived` | `VARIANTS=fill-exports-image LIMIT=50` | not since the last fixes |
| 5 `1-audit/population`, `ALL=1` | first link `2-features/sums`; it has no limit (7 min) | no |
| 6 `1-audit/catalogue-checks`, `IMAGE=1` | after 4's smoke test; `NUM_FILES=4` | six slow files: pass |

The smoke table of 4 comes from 50 files and lacks moves, so 6 can report violations against it.
Test 6 against the hand-changed table instead, if it was copied from the workstation
(`artifacts/experiments/layout-search-2026-12-22/directions_sums.csv`).

## 3. Submit

One `sbatch` per line, from the repository's root, with `OUT_ROOT` exported. Check each script's
`#SBATCH` time and memory against section 2 first, and correct them on the command line.

| Job | Variables | Script | Earlier runs, 72 cores |
|---|---|---|---|
| 1 | `EXTRACTORS=sums` | `pipeline/2-features/featurize/run.sh` | about 1.3 h |
| 2 | `EXTRACTORS=sums-exports` | the same | 1 h 17 |
| 3 | `EXTRACTORS=expert` | the same | about 1 h, a guess |
| 4 | `VARIANTS=fill-exports-image` | `pipeline/3-directions/derived/run.sh` | 19 min, and its check |
| 5 | `ALL=1`, after 1 | `pipeline/1-audit/population/run.sh` | 7 min, with 300 GB |
| 6 | `IMAGE=1`, `POPULATIONS=loose`, after 4 | `pipeline/1-audit/catalogue-checks/run.sh` | see below |

- "After" is `--dependency=afterok:<job id>`.
- Job 6: about 190 CPU-hours, but one file can take an hour or more, so ask for 6 hours. Then
  the same with `POPULATIONS=fill`, as its own job. It writes its report only at the end: a job
  that runs out of time loses everything.
- Read each log within minutes of the start.

## 4. Read the results

- *Stores:* no failures, the same number of rows, and the difference from
  `artifacts/scaleup/2-features/`. Expected on training files: 0.09% of the rows differ beyond
  pefile's warnings, 1.9% with them, **if** the old store has had `recut-body`. Tigris's has not, so
  there the 687 body columns differ too, on about 3.7% of the training files.
- *Directions:* against the stored `fill-exports-image` table no threat model's column should
  change. The entry-name cells of `op_app_pre`, `op_shf_pre` and `op_hgr_pre` become `+-`.
- *Population:* the counts in `docs/resume-prompt-issues.md`, on top of the stored list.
- *Catalogue check:* `pass`, `closed` and `exact` true for `loose`; for `fill`, not closed.

A difference that these lines do not explain goes to the user before the stores are used.

## 5. The jobs from before the issues work

The user asked what they were. They are two batches of 2026-12-20, both finished and now read:
- **Seeds** (1464139, 9 models): Unconstrained and Derived-Additions trained with more seeds, to
  tell a real difference in Table 3 from a training run's noise.
- **Breakdown** (1464140, 39 models): 13 variants of Derived-Sums, three seeds each, to see which
  operations and features the guarantee's cost of 4.9 points comes from.

The results, and how far they are outdated: `docs/evaluation-plan.md`, A2. Section 6.4's 3.8 points
for import addition do not hold on the new table (1.2). Before Table 3's rerun, decide with the user
which of the 48 to train again on the new stores. Not decided yet.

## Constraints

- The head node is for light work only. Tell the user before every `scancel` or resubmission.
- Do not rescore detectors trained on the old stores with the new ones.
- Do not look for more parser bugs (decision 38).

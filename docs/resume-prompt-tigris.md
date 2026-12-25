# Resume: read the stores' jobs, on tigris

**Goal.** Finish reading the jobs submitted on 2026-12-23, then put the new stores in place of the
old ones (decision 48). Delete this file when done.

Output root on tigris: `artifacts/stores-2026-12-23`. Two jobs are still in the queue (estimated
start: 2026-12-26), and they import the code of the main checkout when they start: **change nothing
in `~/Documents/code/ProvExp` on tigris until they end.** Newer code runs there from a separate
copy, `~/Documents/code/ProvExp-sequences` (its `env` and `artifacts` are links; `PYTHONPATH` must
name its `src`).

| Job | ID | State | Output under the root |
|---|---|---|---|
| `sums`, `sums-exports` | 1471084, 1471085 | read, as expected | `2-features/` |
| directions | 1471087 | read, as expected | `3-directions/` |
| catalogue, `loose` and `fill` | 1471089, 1471090 | passed | `1-audit/catalogue-image/` |
| `expert` | 1471086 | **pending** | `2-features/expert` |
| population | 1471088 | **pending** | `1-audit/population/all` |

If one fails, submit it again (the store resumes).

## What was read (2026-12-24)

- *Stores* (`compare/compare_stores.py`; log in `artifacts/tier-sequences-2026-12-24/`): no
  failures, the same rows, names and labels. Rows that differ in the training split: 3.72% in the body
  columns, 1.92% in the warnings, 0.08% elsewhere (1,634 malware, 32 goodware); test split: 2.11%,
  1.43%, 0.03%. `sums` and `sums-exports` differ in the same rows. As predicted.
- *Directions* (`compare/compare_tables.py`): every file the detectors read is the same as on
  2026-12-16, and the shared `_pre` columns gain the 794 cells expected. The table rebuilt from the
  evaluation set agrees on every tier. **Not predicted:** the strict columns of `ren` (1,281 import
  features) and `slk` (512 body sums) no longer allow any move. Tables from 2026-12-21 on already
  show it, so it comes from an earlier change (likely the population fixes of 2026-12-16 to 18). No
  detector reads those columns.
- *Catalogue check:* `pass` and `exact` for both, `closed` for `loose` only, as expected.

## Still to read

- *Population:* compare with `artifacts/recount-2026-12-18/`, not with the stored `population/all`,
  which predates decision 27. Test malware: 939 + 33 + 1 move from complete to incomplete, and 63 +
  28 leave the population (decisions 36 to 38, on top of that list; check which decision each count
  belongs to in `docs/evidence/mab-actions.md`).
- *Expert:* `compare_stores.py` against `artifacts/scaleup/2-features/expert`.

A difference that these lines do not explain goes to the user before the stores are used.

## After that

- Put the new stores, table and population list in place, on both machines,
  with `2-features/files/tr-rounds.parquet` and `tr-donors-2` to `-21` (on the workstation only),
  and rebuild the file store, which must hold them (`2-features/file-store` finds the lists).
- Do not rescore detectors trained on the old stores with the new ones.
- Write the results into `docs/evidence/mab-actions.md` and the costs into the scripts' headers.
- `artifacts/smoke-stores`, `smoke-pad`, `smoke-density` and `smoke-erdalt` can be deleted, once the
  user agrees. They contain links: remove the links, not what they point to. So can `tier4-smoke`.
- Do not look for more parser bugs (decision 38).

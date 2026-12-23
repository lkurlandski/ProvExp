# Resume: read the stores' jobs, on tigris

**Goal.** Read the seven jobs submitted on 2026-12-23, and compare the new stores with the old. Do
not put the new stores in place of the old ones without the user's word. Delete this file when done.

They ran the code of commit `3a2b9d6`; later commits of that day change documents and one comment.
No code in this checkout may change until the last job ends: each imports the code when it starts.
Output root: `artifacts/stores-2026-12-23`. Scripts for the comparison: `compare/` there.

| Job | ID | After | Output under the root |
|---|---|---|---|
| `sums` | 1471084 | - | `2-features/sums` |
| `sums-exports` | 1471085 | - | `2-features/sums-exports` |
| `expert` | 1471086 | - | `2-features/expert` |
| directions | 1471087 | - | `3-directions/fill-exports-image`, `3-directions/check` |
| population | 1471088 | 1471084 | `1-audit/population/all` |
| catalogue, `loose` | 1471089 | 1471087 | `1-audit/catalogue-image/loose` |
| catalogue, `fill` | 1471090 | 1471087 | `1-audit/catalogue-image/fill` |

If a store job fails, submit it again: it resumes. If 1471084 or 1471087 fails, the jobs after it
never start and are submitted again too.

## What to expect

- *Stores:* `compare_stores.py OLD NEW --workers N`. No failures, the same rows and labels. Smoke
  test, 8,192 training files, `sums`: 0.05% of the rows differ beyond the warnings and the body
  columns, 1.9% in the warnings, 3.9% in the body columns (tigris's old store has not had
  `recut-body`). Earlier, 16,384 files: 0.09% beyond the warnings.
- *Directions:* `compare_tables.py OLD_DIR NEW_DIR`, against
  `artifacts/scaleup/3-directions/fill-exports-image` (2026-12-16). No threat model's column may
  change, and the detectors' input files are the same. The smoke test's gains in the shared `_pre`
  columns, 794 cells: 754 for decision 32 (`hdr`, `chk`, `rdb`, `rsg`, `ent`: section entropy), and
  40 entry-name cells (`app`, `ext`, `shf`, `hgr`). The `_hand` columns of `section_split` differ
  too. The new table also has columns for `dbg`, `crt`, `gap` and `M_unused`.
- *Population:* compare with `artifacts/recount-2026-12-18/`, not with the stored `population/all`,
  which predates decision 27. Test malware: 939 + 33 + 1 move from complete to incomplete, and 63 +
  28 leave the population (decisions 36 to 38, on top of that list; check which decision each count
  belongs to in `docs/evidence/mab-actions.md`).
- *Catalogue check:* `pass`, `closed` and `exact` true for `loose`; for `fill`, not closed. In the
  smoke test the `gap` overwrite applied to none of the 4 files, so this is its first run here.

A difference that these lines do not explain goes to the user before the stores are used.

## After that

- With the user's word, put the new stores, table and population list in place, on both machines.
- Do not rescore detectors trained on the old stores with the new ones.
- Write the results into `docs/evidence/mab-actions.md` and the costs into the scripts' headers.
- `artifacts/smoke-stores`, `smoke-pad`, `smoke-density` and `smoke-erdalt` can be deleted, once the
  user agrees. They contain links: remove the links, not what they point to.
- Do not look for more parser bugs (decision 38).

# Resume: the limitations of the guarantee, element 1

**Read first:** `docs/limitations-analysis.md`. Part 1 is the recap that the user agreed with on
2026-12-16. Part 2 is the plan: six elements, taken in order, one per session.

**Task.** Element 1, close the escapes. The guarantee covers files in the *population*: the layouts
for which the direction table is right. An *escape* is a write outside our threat model that takes a
certified file out of it. Raising the header's image size does that to every complete file.

## Where it stands (2026-12-17)

Part (a), the image size, is measured and adopted (decision 20). The rules for three more layouts
are written and tested (decision 21, which has the argument for presenting them and the costs).

**To submit on tigris once its maintenance ends** (2026-12-17, 20:00), as one batch, both commands
smoke-tested on the workstation. Push first, pull there, and copy
`artifacts/scaleup/1-audit/population/all/files.parquet` from the workstation (the recount with the
new rules). The two jobs do not depend on each other.

```bash
# The check on every certified file, now with append-then-insert pairs: 8 tasks, about an hour each.
DETECTOR=seeds/fill-exports-image-seed0 TABLE=fill-exports-image IMAGE=1 \
  sbatch pipeline/1-audit/certified-check/run.sh
# The table again, into its own root, so that it does not replace the one the check reads (19 min).
OUT_ROOT=artifacts/rederive-2026-12-17 VARIANTS=fill-exports-image CHECK_FILES="" \
  FILES=artifacts/scaleup/2-features/files/tr.parquet \
  FILE_STORE=artifacts/scaleup/2-features/files/files.sqlite \
  sbatch pipeline/3-directions/derived/run.sh
```

- *Expected:* no violation, against the original or at a pair's second step. Incomplete files may
  leave the population. Any violation means a layout that the four conditions should have caught.
- *The table:* compare `M_full_pre` in the two `directions_sums.csv`. It is a union over the training
  files in the population, and the rules only remove files, so it can only stay or allow less. The
  current table and the models trained on it are sound either way; a change would mean retraining
  only to gain detection.

**Part (b), the header sweep: the pilot is done** (2026-12-17, `1-audit/header-sweep`; 100 certified
test malware, half incomplete, an option B model, 1% FPR). One field written at a time, 37,657
writes. The choice of writes that join the threat model is the user's, and is open.

- *Control:* 4,416 writes to fields the operations already cover. None broke the table, lowered the
  score or left.
- *The rest:* 53 of 100 files are evaded by at least one single write, 48 of them by a write that
  keeps them in the population. So closing escapes does not settle this: the threat model's boundary
  does. All 6,575 writes that lowered a score also broke the table, so the detector does what the
  table says.
- *Fields that evade most (files of 100):* Subsystem 27, the TLS entry's address 17, the relocation
  and delay-import entries' addresses 14 each, SizeOfOptionalHeader 14, the resource entry's size
  13, the DLL flag 11. 85 of the 169 unmodeled fields and bits never lower a score.
- *Limits:* nothing was executed, and many of the values are extreme (the maximum). The best field is
  chosen per file after seeing the score, so 53 is an attacker with a free search.
- *Published attacks* name section names, checksum, debug, signature and timestamp, all covered.
  Demetrio et al. (TOPS 2021) say only "specific fields" of the PE and optional headers.

## Result 1: option B has no measurable cost

Two tables x 5 seeds, with the sweep's settings. Mean (SD), % of the 199,892 test malware
(`4-detectors/seeds/table.json`; outputs here are under `artifacts/scaleup/`):

| Table | Detected, 1% FPR | Certified, 1% | Detected, 0.1% FPR | Certified, 0.1% |
|---|---|---|---|---|
| today's | 93.36 (0.07) | 91.93 (0.06) | 80.22 (0.33) | 79.02 (0.26) |
| option B | 93.38 (0.09) | 92.04 (0.08) | 80.40 (0.40) | 79.23 (0.36) |

- Detection does not differ beyond seed noise. B admits 195 more test malware
  and certifies about 183 of them at 1% (160 at 0.1%), on average over its five models. The
  certified columns are from the recount with decision 21's rules (before them: 239, 226, 203).
- The gain is that raising the image size is no longer an escape. Lowering it below the sections'
  end still is.
- In the full table, only the image size changes direction for the whole threat model.
- B's checks passed. 2,000 evaluation files (664,569 edits) and the 239 new files (81,504 edits):
  none broke the table or left. Edit sequences on 1,431 incomplete files (668,380 states): no
  net-change violation.
- These are not the paper's detectors: they use the sweep's settings, which the paper has not
  adopted.

## Result 2: rare layouts the population should exclude

**Closed in the code** (`section_table_cut`, `misaligned_data` in `catalogue.py`). pefile stops at a
malformed section header, and rounds a section's start down to a multiple of 512. 27 files that the
paper's detector certifies broke its table, all through the second.

| Certified at 1% FPR | Before | With the two rules |
|---|---|---|
| The paper's detector | 160,219 (80.2%) | 160,149 (80.1%) |
| Today's fill detector | 174,510 | 174,424 |

No audit file that Derived-Sums certifies is affected, so Table 3 stands. **The manuscript is
unchanged:** the count in §5.4 and the description of the population need the user's decision.

**Closed on 2026-12-17.** `1-audit/certified-check` tried one edit of each kind on each of the
174,424 files (2,146,083 edits), and 5 files broke the table. None evaded.

| Layout | Files broken | Rule |
|---|---|---|
| Export table in the headers, over the directory entries that `imp` rewrites | 3 | `table_in_headers` |
| Size field near 2^32, which wraps around when a section is added | 1 | `size_wraps` |
| Empty section whose pointer puts the overlay's start inside unclaimed bytes | 1 | `overlay_inside_run` |

- `63ede8dd` has sections past 4 GiB; `size_wraps` now excludes such files.
- 175 incomplete files can leave the population with one edit, as expected under option (c).

## Also open for the user

Whether the paper adopts the sweep's settings (the price falls from 8.8 to 4.7 points at 1% FPR, and
from 20.8 to 13.2 at 0.1%).

**How to work with the user.** Plain words, define terms, one question at a time, as harsh on the
approach as a reviewer would be. The constraints are at the end of `docs/limitations-analysis.md`.

## Pointers

- The clause: `plain_layout` in `src/provexp/featuresets/ember2024/catalogue.py`; its mirror,
  `clauses` in `population.py`; the escape writes, `escapes.py`.
- The threat model's operations: `REGION_OPS`, `HDR_FIELDS` and `declared_changes` in
  `catalogue.py`. An added section recomputes the image size in `write_section`.
- Option B in the code: `image=True` (`plain_layout`, `precondition`, `declared_changes`) and
  `image_instances`; `VARIANTS=fill-exports-image`, `IMAGE=1`, `ALL=1`; `4-detectors/seeds/`.
- Scratch check: `docs/evidence/closure-options/image_size.py`.
- History of the escapes: `docs/evidence/r7-population-escape.md` (the certificate and debug entries
  were handled as in option B, and cost about 4 points on the pilot).
- Pipeline steps: `1-audit/{escapes,population,catalogue-checks,fill-sequences}`,
  `3-directions/derived` (`VARIANTS=fill-exports`), `4-detectors/train` (`monotone-sums-fill`).
- Outputs, under `artifacts/scaleup/`: `3-directions/fill-exports{,-image}/`,
  `4-detectors/{monotone-sums-fill,sweep,seeds}/`,
  `1-audit/{population,certified-check,catalogue-image,fill-sequences}/`. All on tigris.
  Copied to the workstation (gcis-mkwics-rl) on 2026-12-17, checked by checksum, without the
  file stores (`files.sqlite`) or `2-features/sums-exports` (45 GB), so training the fill detectors
  there needs that copied first. The SLURM logs of these jobs are in its `logs/` too. Seven files
  under `1-audit/population/` and `3-directions/logs/` differ between the machines: **the
  workstation's are newer** (2026-12-14 and 16) and hold the paper's 160,219. Do not overwrite them
  with tigris's.
- tigris has maintenance on 2026-12-17, 08:00-20:00 (next: 2027-01-05, same hours). No job was
  running or queued when it began.

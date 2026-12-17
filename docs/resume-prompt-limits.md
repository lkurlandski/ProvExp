# Resume: the limitations of the guarantee, element 1

**Read first:** `docs/limitations-analysis.md`. Part 1 is the recap that the user agreed with on
2026-12-16. Part 2 is the plan: six elements, taken in order, one per session.

**Task.** Element 1, close the escapes. A certified file can be taken out of the population with a
write that is not in our threat model, and raising the header's image size does it to every file.

1. Part (a), measured 2026-12-16, **direction to be agreed with the user (no fixed rule)**.
   Option B: too large an image is admitted, and the image size moves both ways, so the detector drops it.
   All checks passed: 2,000 evaluation files (664,569 edits, none broke the table or left), the 239
   files only B admits (81,504 edits, same), and edit sequences on 1,431 incomplete files (668,380
   states, no net-change violation). Then 2 tables x 5 seeds with the sweep's setting
   (`4-detectors/seeds/table.json`), mean and SD in % of the 199,892 test malware:

   | Table | Detected, 1% | Certified, 1% | Detected, 0.1% | Certified, 0.1% |
   |---|---|---|---|---|
   | today's | 93.36 (0.07) | 92.04 (0.06) | 80.22 (0.33) | 79.12 (0.26) |
   | option B | 93.38 (0.09) | 92.17 (0.08) | 80.40 (0.40) | 79.35 (0.36) |

   Detection does not differ beyond seed noise. B certifies about 226 more files at 1% (203 at
   0.1%) because its population is larger. Its real gain is that raising the image size no longer
   takes a certified file out. `certified-check` ran on today's fill detector, not on these models.
2. Found on the way (2026-12-16):
   - *Two holes in today's population, now closed* (`catalogue.section_table_cut`,
     `misaligned_data`). pefile stops at a malformed section header, and rounds a section's start
     down to a multiple of 512. 27 files that the paper's detector certifies broke its table when a
     section was added before the overlay, or the slack was written. The paper's count would go from
     160,219 to 160,149 (80.2% to 80.1%); the fill population's from 174,510 to 174,424. No audit
     file that Derived-Sums certifies is affected, so Table 3 stands. The manuscript is unchanged:
     the count in §5.4 and the description of the population are the user's call.
   - *One edit of each kind on every certified file* (`1-audit/certified-check`, job 1432620:
     174,424 files, 2,146,083 edits). 5 files break the table (the paper's table too), all complete
     and certified in the paper; on 3 of them an added import lowers the score (by at
     most 0.002; the threshold is 0.81, the lowest score after it 0.99). Three more layouts, **no rule added yet, the user decides**:

     | Layout | Files broken | Example |
     |---|---|---|
     | The export table lies in the headers, over the directory entries `imp` rewrites | 3 | `dc9d8ba6` |
     | A size field near 2^32: adding a section wraps it around | 1 | `59067ddf` |
     | A section without data whose pointer sets the overlay's start, inside an unclaimed run | 1 | `44adbf94` |

     Excluding the first two kinds costs at most 71 of the paper's certified files (63 have a parsed
     table in the headers, 8 a size near 2^32); the third is not counted. On one more file
     (`63ede8dd`, sections past 4 GiB) adding a section cannot be written. 175 incomplete files can
     leave the population with one edit, as expected under option (c).
   - *What B admits:* 239 test malware (147 complete, 92 incomplete), 213 of them certified by
     today's fill detector. The plan said up to 839: most of those have no section pefile can read.
   - In the full table, only the image size changes direction for the whole threat model.
   - Neither option covers lowering the image size below the sections' end: still an escape.
3. Part (b): the sweep of every header field, directory entry and section-table field. Agree with
   the user on the fields, the values and the sample before running it. Read what published attacks
   write to (`docs/evidence/literature-adversarial-malware.md`) before proposing which writes join
   the threat model. That choice is the user's.

**Still open for the user:** whether the paper adopts the sweep's settings (the price falls from 8.8
to 4.7 points at 1% FPR, 20.8 to 13.2 at 0.1%). The test above uses them without deciding that.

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
  there needs that copied first. Seven older files under `1-audit/population/` and
  `3-directions/logs/` differ between the machines, and each keeps its own.
- tigris has maintenance on 2026-12-17, 08:00-20:00 (next: 2027-01-05, same hours). No job was
  running or queued when it began.

# Resume: the limitations of the guarantee, element 1

**Read first:** `docs/limitations-analysis.md`. Part 1 is the recap that the user agreed with on
2026-12-16. Part 2 is the plan: six elements, taken in order, one per session.

**Task.** Element 1, close the escapes. A certified file can be taken out of the population with a
write that is not in our threat model, and raising the header's image size does it to every file.

1. Part (a), in progress: option B for the image size (the feature moves both ways; a file may have
   too large an image). The user approved measuring it on 2026-12-16, with **no firm decision rule:
   present the results, then discuss the direction together.** Check the jobs (`sacct`), in this
   chain, each started only if the one before succeeded:

   | Job | What | Output under `artifacts/scaleup/` |
   |---|---|---|
   | 1432493 | the table | `3-directions/fill-exports-image/`, `check/` |
   | 1432494 | population, all test malware | `1-audit/population/all/` |
   | 1432495 | check, evaluation files | `1-audit/catalogue-image/loose/` |
   | 1432496 | check, files only B admits | `1-audit/catalogue-image/admitted-check/fill/` |
   | 1432497 | edit sequences, incomplete files | `1-audit/fill-sequences/check-image/` |
   | 1432498 | gate: exits 1 unless the checks pass | `logs/image-gate_1432498.out` |
   | 1432499 | 2 tables x 5 seeds, the sweep's setting | `4-detectors/seeds/` |

   If the gate failed, find out why before any training. Then run
   `STEP=count bash pipeline/4-detectors/seeds/run.sh` and show mean and SD of detected and
   certified files at both rates. Record each job's cost in its script's header.
2. Already known, and it weighs on the choice:
   - In the full table, only the image size changes direction for the whole threat model.
   - Of the 199,892 test malware, only the image clause keeps out 885. Of these, 148 seemed
     complete, but pefile reads no section in any of them; nor in 149 of the 737 incomplete ones.
     Those 297 stay out, since the debug entry moves their overlay, which breaks closure. So B
     admits at most 588 files (before detection), **all incomplete**: they rest on the net change
     anyway. What B buys is closure for complete files after an image-size write, not certified
     files. The plan's "up to 839" was too high.
   - Smoke (the first 32 of the 885, before the 297 were excluded): 0 soundness violations.
   - Neither option covers lowering the image size below the sections' end: still an escape.
   - The sequence check does not yet start from the files that only B admits.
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
- Outputs on tigris, under `artifacts/scaleup/`: `3-directions/fill-exports/`,
  `4-detectors/{monotone-sums-fill,sweep}/`, `1-audit/population/detected-monotone-sums-fill/`.

# Resume: the limitations of the guarantee, element 1

**Read first:** `docs/limitations-analysis.md`. Part 1 is the recap that the user agreed with on
2026-12-16. Part 2 is the plan: six elements, taken in order, one per session.

**Task.** Element 1, close the escapes. A certified file can be taken out of the population with a
write that is not in our threat model, and raising the header's image size does it to every file.

1. Remind the user in a few plain sentences what an escape is and what the first result showed (0 of
   36,454 edited files break the table against the original; 4,314 do step by step). Then present
   options A and B for the image size, and the mock of the table they would fill. Get the user's
   agreement before any run.
2. Part (a), option B first: let the image-size feature move both ways, drop the clause
   `image_too_large` from the population, derive the table on the training files, check soundness
   and closure (`1-audit/catalogue-checks`), retrain Derived-Sums, and count the certified files.
   Take B if the loss in detection is within a training run's noise, and A (the net change)
   otherwise. "Noise" needs a number: retrain today's detector with a few seeds for comparison.
3. Part (b): the sweep of every header field, directory entry and section-table field. Agree with
   the user on the fields, the values and the sample before running it. Read what published attacks
   write to (`docs/evidence/literature-adversarial-malware.md`) before proposing which writes join
   the threat model. That choice is the user's.

**Also raise, briefly, at the start:** the sweep of decision 18 has finished. With longer training,
the price falls from 8.8 to 4.7 points at 1% FPR and from 20.8 to 13.2 at 0.1%. Adopting it changes
the detectors behind Table 3, and it decides which training setting to use in step 2.

**How to work with the user.** Plain words, define terms, one question at a time, as harsh on the
approach as a reviewer would be. The constraints are at the end of `docs/limitations-analysis.md`.

## Pointers

- The clause: `plain_layout` in `src/provexp/featuresets/ember2024/catalogue.py`; its mirror,
  `clauses` in `population.py`; the escape writes, `escapes.py`.
- The threat model's operations: `REGION_OPS`, `HDR_FIELDS` and `declared_changes` in
  `catalogue.py`. An added section recomputes the image size in `write_section`.
- Scratch check: `docs/evidence/closure-options/image_size.py`.
- History of the escapes: `docs/evidence/r7-population-escape.md` (the certificate and debug entries
  were handled as in option B, and cost about 4 points on the pilot).
- Pipeline steps: `1-audit/{escapes,population,catalogue-checks,fill-sequences}`,
  `3-directions/derived` (`VARIANTS=fill-exports`), `4-detectors/train` (`monotone-sums-fill`).
- Outputs on tigris, under `artifacts/scaleup/`: `3-directions/fill-exports/`,
  `4-detectors/{monotone-sums-fill,sweep}/`, `1-audit/population/detected-monotone-sums-fill/`.

# Resume: the limitations of the guarantee, element 4

**Read first:** `docs/limitations-analysis.md`. Part 1 is the recap that the user agreed with. Part
2 is the plan. Its order changed on 2026-12-17 (decision 22).

**The goal of this direction.** The guarantee covers files that react to our edits as declared (the
*population*), under a threat model built from published attacks. Of the 177,159 test malware that
the paper's detector catches, about 17,000 were not covered, nearly all incomplete (their headers
locate content past the file's end). We want to shrink that gap, and nothing wider. **Do not study
edits that published attacks do not make:** the user stopped that work.

## Task 1: what the added files are (element 4; under an hour, on the workstation)

Admitting incomplete files raises the certified test malware from 80.1% (160,027) to 87.2%
(174,220) at 1% FPR, with weaker evidence: the final file against the original, not every step. Are
the added files varied, or copies of a few programs? In a sample of 1,000, the four largest groups
with the same first 1,024 bytes held 420 files.

- *Do:* group the certified files by their first 1,024 bytes, and by malware family if the metadata
  has it. Compare the incomplete files with the complete ones, since ordinary test malware repeats
  too. Report certified groups beside certified files.
- *Before running:* mock the table, and agree with the user on what result would count as "few
  programs".
- *It decides:* if they are mostly copies, we could drop the incomplete files, keep about 80%, and
  skip elements 2 and 3 and the second route to the guarantee. If they are varied, the gain of
  about 7 points is real and element 2 comes next. Complete files keep the step-by-step argument
  under option B, so element 2 matters only for the incomplete ones. The user decides.
- Either way, §5.4's "whole files, not damaged copies" must be corrected.

## Task 2: two jobs on tigris (from 2026-12-17, 20:00, when its maintenance ends)

Ask the user before submitting. Both were smoke-tested on the workstation, and neither depends on
the other. Push first (the last commits are local), pull on tigris, and copy
`artifacts/scaleup/1-audit/population/all/files.parquet` there from the workstation.

```bash
# The check on every certified file, with append-then-insert pairs: 8 tasks, about an hour each.
DETECTOR=seeds/fill-exports-image-seed0 TABLE=fill-exports-image IMAGE=1 \
  sbatch pipeline/1-audit/certified-check/run.sh
# The table again, into its own root, so that it does not replace the one the check reads (19 min).
OUT_ROOT=artifacts/rederive-2026-12-17 VARIANTS=fill-exports-image CHECK_FILES="" \
  FILES=artifacts/scaleup/2-features/files/tr.parquet \
  FILE_STORE=artifacts/scaleup/2-features/files/files.sqlite \
  sbatch pipeline/3-directions/derived/run.sh
```

- *The check, expected:* no violation, against the original or at a pair's second step. Incomplete
  files may leave the population. A violation means a layout that decision 21's four conditions
  should have caught.
- *The table, expected:* the same `M_full_pre` column in both `directions_sums.csv`. The new rules
  only remove training files, so the table can only stay or allow less, and the current one and its
  models are sound either way.

## Element 1 is finished, apart from those jobs

- **Three layout rules** (decision 21: the argument for presenting them, and the cost, about 0.1
  points). Published edits broke the table on 5 certified files, and the rules exclude them.
- **Option B** (decision 20): raising the image size is covered, and the detector does not use it.
- **The header sweep was stopped** (decision 22). It stays out of the paper.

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
- Raising the image size no longer takes a file out of the population. Lowering it below the
  sections' end still does.
- In the full table, only the image size changes direction for the whole threat model.
- B's checks passed. 2,000 evaluation files (664,569 edits) and the 239 new files (81,504 edits):
  none broke the table or left. Edit sequences on 1,431 incomplete files (668,380 states): no
  net-change violation.
- These are not the paper's detectors: they use the sweep's settings, which the paper has not
  adopted.

## Open for the user

- The certified count in §5.4 (160,219 in the text, 160,027 with all the rules), the description of
  the population, and Table 3's 817, which becomes 816 (`04b53827` is now outside).
- Whether the paper adopts the sweep's settings (the price falls from 8.8 to 4.7 points at 1% FPR,
  and from 20.8 to 13.2 at 0.1%).

**How to work with the user.** Plain words, define terms, one question at a time, as harsh on the
approach as a reviewer would be. On the workstation, use at most 16 CPUs in all. The constraints are
at the end of `docs/limitations-analysis.md`.

## Pointers

- The population, in `src/provexp/featuresets/ember2024/`: `plain_layout` and `precondition` in
  `catalogue.py`; their mirror, `clauses`, in `population.py`.
- Every complete test malware with each clause: `1-audit/population/all/files.parquet`
  (`in_population_loose`: the paper's; `in_population_fill`; `in_population_fill_image`: option B;
  `category_loose`: incomplete or not). The counts before today's rules:
  `files.before-2026-12-17.parquet`.
- Scores: `4-detectors/<detector>/ts_predictions.parquet`; thresholds: `detectors.model_threshold`.
  The paper's detector is `monotone-sums`, the fill detector `monotone-sums-fill`.
- Binaries on the workstation: `EMBER2024_DATA=/shared/datasets/EMBER-2024/data` (set by
  `pipeline/common.sh`), read by shard. Reading one file by name takes about 3 s.
- Evidence: `docs/evidence/closure-options/` (`image_size.py`, `header_tail.py`), and
  `docs/evidence/r7-population-escape.md` (the history of the escapes).
- Outputs are under `artifacts/scaleup/`, on both machines. The workstation lacks the file stores
  and `2-features/sums-exports`, so the fill detectors train only on tigris. Under
  `1-audit/population/` and `3-directions/logs/` **the workstation's files are newer**: do not
  overwrite them with tigris's. Tigris's next maintenance is 2027-01-05, 08:00-20:00.

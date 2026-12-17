# Resume: close the work on which files the guarantee covers

**Goal.** Finish this line of work and retire this prompt. Everything here serves one claim, in
§5.4 (Population) and §6.3 (The Certificate Holds): the guarantee covers complete files and, on
weaker evidence, incomplete ones (files whose headers locate content past their end).

**Scope (user, 2026-12-17).** "Limits" means only which files the guarantee covers. The detection
cost, Table 3's rows, a second extractor and the rest belong to other sessions
(`docs/resume-prompt-pivot.md`). Do not rank them or plan them here.

## What is decided (decisions 20 to 25)

| Group | Test malware certified | Argument | Evidence |
|---|---|---|---|
| Complete files | about 80% | Proposition 2: no edit breaks the table or takes a file out, so any number of edits is covered | Single edits |
| Incomplete files | about 7% more | Proposition 3 (Net changes): the final file against the original | Sequences of up to nine edits, 1,347 files, 610,376 edited files, no violation |

- One detector serves both. The table for both groups allows every move that the complete files'
  table allows, so the complete files keep their argument.
- The paper reports the groups separately, never as a bare "87% certified". Table 3's certified
  column counts complete files only.
- Kept: Proposition 3, all the layout rules, and the raised image size (option B).
- Stopped: the header sweep, a proof for sequences of any length, and any further coverage.

## The tasks, in order

**1. How varied are the incomplete files? (at most an hour, local)** The user approved this small
analysis. It gives §5.4 one or two sentences on what these files are, and picks a varied sample for
task 2. It does not decide whether the files stay: they do.
- *Do:* compare the certified incomplete files with an equal-sized random sample of the certified
  complete ones, since ordinary malware repeats too.
- *Mock:*

  | Certified malware | Files | Families | Largest family | Left after removing near-duplicates |
  |---|---|---|---|---|
  | Incomplete | 15,032 | ? | ?% | ? |
  | Complete, same number | 15,032 | ? | ?% | ? |

- *Data, no binaries needed:* `tlsh` in `2-features/sums/ts/meta.parquet`, `family` in
  `artifacts/metadata/ember2024.parquet` (unknown for 5,249 of the 17,233 incomplete test malware).
  Remove near-duplicates as for the audit set (TLSH distance below 30, `provexp.data.tlsh`).
- *Expect* more repetition among the incomplete files. In a sample of 1,000, the four largest groups
  with the same first 1,024 bytes held 420 files. Cut copies may differ in TLSH, so if the two rows
  look alike, also group a sample by its first 1,024 bytes before concluding.

**2. Attack the incomplete files (small code change, then one run).** No attack has run on a
detector trained for both groups.
- *What the attack does today:* the scale-up search (`--score real`) writes and scores appends on
  every file, so donor bytes can land in missing content by chance. It never builds a valid import
  or export table where the headers expect one, whole or in two steps. Older notes say that it skips
  these appends; that holds only for `Engine`, which predicts scores, not for `RealEngine`.
- *Do:* add those appends to the candidates of `src/provexp/attacks/adaptive.py`, reusing
  `fill_instances` (`instances.py`) and `fill.py`. Check that the search accepts the
  `ember2024-sums-exports` features. Propose the change to the user before writing it.
- *Files:* the audit set has 91 certified incomplete malware, already free of near-duplicates. Ask
  the user whether to add a few hundred more from task 1.
- *Success:* no certified file evaded, and no score below the original's. *Against us:* either one.
  Find the cause first; if it is real, the paper reports only the complete files (decision 24).

**3. The two jobs on tigris (ask before submitting).** They were held when the work stopped. They
test the table that we now keep, so Claude recommends running them. Push and pull first, and copy
`artifacts/scaleup/1-audit/population/all/files.parquet` to tigris from the workstation.

```bash
# One edit of each kind on every certified file, with append-then-insert pairs: 8 tasks, about 1 h.
DETECTOR=seeds/fill-exports-image-seed0 TABLE=fill-exports-image IMAGE=1 \
  sbatch pipeline/1-audit/certified-check/run.sh
# The table derived again under the last layout rules, into its own root (19 min).
OUT_ROOT=artifacts/rederive-2026-12-17 VARIANTS=fill-exports-image CHECK_FILES="" \
  FILES=artifacts/scaleup/2-features/files/tr.parquet \
  FILE_STORE=artifacts/scaleup/2-features/files/files.sqlite \
  sbatch pipeline/3-directions/derived/run.sh
```

- *Expect* no violation from the first, and the same `M_full_pre` column of `directions_sums.csv`
  from the second. A violation means a layout that the rules should have excluded.

**4. The paper's text (show the user each block before committing).**

| Section | Change |
|---|---|
| 5.2 (Threat Model) | Raising the image size joins the operations (decision 20). Say that other header edits are not covered (decision 22; the text does not say so yet) |
| 5.4 (Population) | The two groups, with the `kernel32.d` example; drop "whole files, not damaged copies"; task 1's sentences |
| Appendix D.3 (Population) | The layout rules of decision 21, `section_table_cut` and `misaligned_data`; the image clause goes; what an append can fill |
| 6.3 (The Certificate Holds) | Coverage per group and how each was tested, including the limits: tables over 64 MiB past the end were skipped, and section data was filled up to 1 MiB |

Final counts come from the detector of the Table 3 rerun, which is another session's. Until then,
put them in `\synthetic{...}`.

## To ask the user first

Which detector does task 2 attack? Claude recommends `seeds/fill-exports-image-seed0`: it has the
final table, and the cluster check uses it too. It is trained longer than the paper's detectors, a
setting the user has not adopted, so Table 3's final detector will have to be attacked again anyway.

## When this is done

All four tasks finished, or the user drops one. Then delete this
file and its mentions in `docs/` (`docs/limitations-analysis.md` stays, since several scripts cite
it). Open no new question on this track: a loose end goes to the user as one sentence.

## Facts and pointers

Certified test malware at 1% FPR, of 199,892, under all the layout rules (one training run each):

| Detector | Training | Detected | Complete | Incomplete |
|---|---|---|---|---|
| `monotone-sums` (the paper's) | the paper's | 177,159 | 160,027 (80.1%) | - |
| `monotone-sums-fill` | the paper's | 176,891 | 159,933 (80.0%) | 14,287 (7.1%) |
| `seeds/fill-exports-image-seed0` (with option B) | longer | 186,690 | 168,984 (84.5%) | 15,032 (7.5%) |

- The text still says 160,219 (§6.3) and 715 (Table 3's audit count); with the rules, 160,027 and
  714. Those rules are needed: edits broke the table on 32 files that the paper counts as certified.
- Population code, in `src/provexp/featuresets/ember2024/`: `plain_layout` and `precondition` in
  `catalogue.py`; their mirror, `clauses`, in `population.py`.
- Each test malware's clauses: `1-audit/population/all/files.parquet` (`in_population_loose`: the
  paper's; `in_population_fill`; `in_population_fill_image`: with option B; `category_loose`).
- Scores: `4-detectors/<detector>/ts_predictions.parquet`; threshold: `detectors.model_threshold`
  with split `vl`.
- Outputs are under `artifacts/scaleup/` on both machines. The workstation lacks the file stores and
  `2-features/sums-exports`. Under `1-audit/population/` and `3-directions/logs/` the workstation's
  files are newer: do not overwrite them. Tigris's next maintenance: 2027-01-05, 08:00-20:00.
- Background, only if needed: `docs/limitations-analysis.md` Part 1,
  `docs/evidence/closure-options.md`.

**Working with the user.** Plain words, a worked example, one question at a time. Give the best case
against a recommendation together with it, and say what is measured and what is judgment. No argument
from assumed knowledge of Windows loaders. At most 16 CPUs on the workstation.

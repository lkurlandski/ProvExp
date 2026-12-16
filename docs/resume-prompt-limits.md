# Resume: extending the guarantee to incomplete files (on tigris)

**Task.** Measure what option (c) of decision 19 costs in detection. Smoke-test four steps in an
interactive session on tigris, submit them, and compare the new detector with today's Derived-Sums.
The user then decides whether (c) goes into the paper. Background:
`docs/evidence/closure-options.md` (its first block is current; the rest is the older analysis).

## What (c) is

- The guarantee covers only the *population*: complete files with a plain layout. An *incomplete*
  file's headers locate content past its end, so appended bytes become that content (a *fill*).
- The *fill population* admits incomplete files. It is not closed: an attacker can append half an
  import table and complete it later, and the second edit alone lowers a count. Relative to the
  original file nothing falls, so (c) gives the guarantee for the *net change* (Proposition 3, Net
  changes, in §3.3; Corollary 1 now takes it or Proposition 2).
- A fill can add exports, and EMBER's export hash is signed, so it would be dropped. The
  `sums-exports` extractor adds it split into two counts per bucket (256 features), which only rise.

## Where things stand

- **Today:** Derived-Sums detects 177,159 of the 199,892 test malware (88.6%) and certifies 160,219
  (80.2% of the test malware, 90.4% of the detected).
- **Under (c), projected with today's detector:** 174,667 (87.4%, and 98.6% of the detected). The
  detector for (c) has to be retrained, and may detect fewer files. That loss is unmeasured.
- **Checks on the audit files:** no net violation in 2,492 fills, 10,607 two-edit sequences, or
  5,066 files from sequences of up to nine edits. Imports and exports have a reason at any depth:
  those the original holds lie inside the file, so a fill only adds. The other features rest on
  these experiments. Only 9 audit files have an export table past their end.
- **Code:** all four steps ran end to end on a tiny slice on the local machine (2026-12-16).

## First, on tigris

1. `git pull`, and check that `git log` shows the `monotone-sums-fill` commit. If it does not, the
   user has not pushed yet from the local machine: ask.
2. Inputs that must exist under `artifacts/scaleup/`: `2-features/files/{tr,ts}.parquet` and
   `files.sqlite` (the file store), `2-features/sums/ts/meta.parquet`, `4-detectors/monotone-sums/`.
   The local machine's artifacts of 2026-12-14 to 16 (`3-directions/fill`, `closure-options`, the
   recounted population) are not on tigris, and these steps do not need them.

## Smoke tests (interactive; the head node is shared, so run nothing heavy there)

```
salloc --account=admalware --partition=tigris --constraint=gg --cpus-per-task=72 --mem=128G \
  --time=0-01:00:00
```

In it, with every output under a scratch root:

```
export OUT_ROOT=$PWD/artifacts/smoke-fill
export FILE_STORE=$PWD/artifacts/scaleup/2-features/files/files.sqlite
mkdir -p $OUT_ROOT/2-features/files
cp artifacts/scaleup/2-features/files/*.parquet $OUT_ROOT/2-features/files/
EXTRACTORS=sums-exports EVERY=2000 bash pipeline/2-features/featurize/run.sh
VARIANTS=fill-exports LIMIT=48 bash pipeline/3-directions/derived/run.sh
DETECTORS=monotone-sums-fill bash pipeline/4-detectors/train/run.sh
ln -sfn $OUT_ROOT/2-features/sums-exports $OUT_ROOT/2-features/sums
DETECTOR=monotone-sums-fill NUM_FILES=200 bash pipeline/1-audit/population/run.sh
```

Locally this took 8 minutes on 16 workers. Expect 3,911 features, `the table lacks 0` in the
population line of the directions check, and a nonzero `in_population_fill` in the last report.
`unset OUT_ROOT FILE_STORE` before submitting (`sbatch` passes the environment on).

## The batch

| Step | Command (`sbatch`, from the repository root) | Earlier cost |
|---|---|---|
| Directions | `VARIANTS=fill-exports sbatch pipeline/3-directions/derived/run.sh` | two variants: 55 min, 240.5 GiB |
| Store | `EXTRACTORS=sums-exports sbatch pipeline/2-features/featurize/run.sh` | the `sums` store: 1.7 h, 40 GB on disk |
| Detector | `DETECTORS=monotone-sums-fill sbatch --dependency=afterok:DIRECTIONS:STORE pipeline/4-detectors/train/run.sh` | minutes, 94 GiB |
| Certified count | `DETECTOR=monotone-sums-fill sbatch --dependency=afterok:DETECTOR_JOB --cpus-per-task=36 --mem=128G pipeline/1-audit/population/run.sh` | 10 min, 100.5 GiB |

The headers ask for the rest. `VARIANTS` must be set: the default recomputes the paper's `loose`
table. Check the output paths before submitting; nothing here may overwrite `loose`, `sums` or
`monotone-sums`. Ask the user before submitting.

## Reading the result

- The directions check must say the table lacks 0 cells in the population line. Otherwise stop.
- Table to show the user (the thresholds are each detector's own, at 1% FPR on validation):

| | Derived-Sums today | With (c) |
|---|---|---|
| Test malware detected | 177,159 (88.6%) | `listed` in `detected-monotone-sums-fill/files.json` |
| Certified | 160,219 (80.2%) | `in_population_fill` in `clauses/report.json` |
| Certified share of the detected | 90.4% | |
| Test benign flagged | from `ts_predictions.parquet` | the same |

- **Expected:** a small loss in detection, with well over 80.2% certified.
- **Counts against (c):** certified at or below 80.2%, or a detection loss the user finds too high.
  Report it as such. Judge the 0.1% FPR point too (`FPR=0.001` for the certified count; it writes
  to the same folder, so copy the 1% reports first).

## Next, if the user keeps (c)

1. The sequence check as a pipeline step at the scale-up protocol, from
   `docs/evidence/closure-options/{sequences,deep}.py`. More files with a past-end export table.
2. A fill-aware attack with two-step fills (the adaptive attack skips flagged appends today). Then
   the attacks on the new detector, and Table 3's Derived-Sums and Either flags rows.
3. §5.4 (Population), Appendix D.3 (Population) and §6.3 (Where the guarantee holds) rewritten for
   the two routes. Drop §5.4's "examine them by other means" (a hand rule), and state escapes
   without loader arguments (§6.3 still says "a single write the loader ignores").

## Constraints from the user

- No position that rests on the files running, and no argument from assumed knowledge of Windows
  loaders. No parser or loader is the gold standard. Running a small set of extremely malformed
  files on Windows (about 1,000 or fewer) is an option; raise it only with the file count.
- No large modifications to the dataset. Prefer the model to a hand-written rule.
- PE only for now. Mock the table and what would count against us before any run.
- Whether the fill population is a separate tier for practitioners waits for the core work.

## Pointers

- Code: `src/provexp/featuresets/ember2024/{catalogue,population,fill,sums}.py`
  (`FILL_PAST_END`, `FILL_APPEAR`, `gap_inside_section`, `SumsExportsFeatureExtractor`),
  `Change.keeps` in `src/provexp/reach.py`.
- Checks: `pipeline/1-audit/{population,fill-structures,catalogue-checks}/` (`FILL=1` for the last).
- Decisions 8, 11 and 19 in `docs/decisions.md`.

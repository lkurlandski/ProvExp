# Resume: the sequence check for incomplete files (on tigris)

**Task.** Run the sequence check of option (c) (decision 19) at scale, and report whether any net
change breaks the table. The plan, with its mock table and what counts against (c), is in
`docs/evaluation-plan.md` (*The sequence check*). The user kept (c) provisionally (2026-12-16) and
the check decides it. Get the plan approved before running. Background:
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

- **Detection and certification, at scale:** with (c), 176,891 detected (88.5% of the 199,892 test
  malware) and 174,510 certified (87.3%). Today: 177,159 (88.6%) and 160,219 (80.2%).
- **Checks on the audit files:** no net violation in 2,492 fills, 10,607 two-edit sequences, or
  5,066 files from sequences of up to nine edits. Imports and exports have a reason at any depth:
  those the original holds lie inside the file, so a fill only adds. The other features rest on
  these experiments. Only 9 audit files have an export table past their end.
- **On tigris** (under `artifacts/scaleup/`): `3-directions/fill-exports/`,
  `2-features/sums-exports/`, `4-detectors/monotone-sums-fill/`, and
  `1-audit/population/detected-monotone-sums-fill/clauses/files.parquet`, which lists the certified
  files (`in_population_fill`) and the directories past each file's end.
- **The control** (`artifacts/control-clause/`): Derived-Sums with the table rederived under the
  current population. The user does not want its byte counts revisited.

## Building the check

- A new step `pipeline/1-audit/fill-sequences/`, from `docs/evidence/closure-options/sequences.py`
  and `deep.py`. Scripts do not import each other, so what it shares with `catalogue_checks.py`
  moves to the package, and the catalogue check's results must not change.
- The files sit in about 528 SimpleDB shards, so copy the sample into a file store of its own first.
- Smoke-test on about 20 files, export files included, then submit.

## After the check, if it holds

1. A fill-aware attack with two-step fills (the adaptive attack skips flagged appends today). Then
   the attacks on the new detector, and Table 3's Derived-Sums and Either flags rows.
2. §5.4 (Population), Appendix D.3 (Population) and §6.3 (Where the guarantee holds) rewritten for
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

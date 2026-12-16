# Resume: the attacks on the detector for incomplete files

**Task.** Option (c) (decision 19) is measured and its sequence check held. Next is a fill-aware
attack, then the attacks on the new detector, then the paper's sections. Write a plan with a mock
table and what counts against (c), and get it approved before running. Background:
`docs/evaluation-plan.md` (*The population hole* to its end) and `docs/evidence/closure-options.md`
(its first block is current; the rest is the older analysis).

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
- **The sequence check, at scale** (`pipeline/1-audit/fill-sequences`): 0 net violations in 610,376
  edited files from 1,347 certified incomplete files, 347 of them every one with an export directory
  past its end; the step-by-step control found 16,282. Imports and exports also have a reason at any
  depth: those the original holds lie inside the file, so a fill only adds. The other features rest
  on this experiment.
- **On tigris** (under `artifacts/scaleup/`): `3-directions/fill-exports/`,
  `2-features/sums-exports/`, `4-detectors/monotone-sums-fill/`, and
  `1-audit/population/detected-monotone-sums-fill/clauses/files.parquet`, which lists the certified
  files (`in_population_fill`) and the directories past each file's end.
- **The control** (`artifacts/control-clause/`): Derived-Sums with the table rederived under the
  current population. The user does not want its byte counts revisited.

## Next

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
- Checks: `pipeline/1-audit/{population,fill-structures,catalogue-checks}/` (`FILL=1` for the last),
  `pipeline/1-audit/fill-sequences/`.
- Decisions 8, 11 and 19 in `docs/decisions.md`.

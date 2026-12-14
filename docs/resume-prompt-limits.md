# Resume: the limits the population puts on the guarantee

**Task.** Shrink the population hole through the incomplete files (decision 19). The guarantee
(Corollary 1) covers only the population: complete files with a plain layout. We are testing a
precise model of what our operations do to *incomplete* files (the headers locate content past the
end), so that those files can join the population with a proof. Soundness now holds; **closure
fails**, and the next task is to decide how to restore it. Discuss with the user before any run
longer than a few minutes, and before proposing a change to the population, the threat model or the
paper. Plan and results: `docs/evaluation-plan.md`, *The population hole*.

## Constraints from the user (2026-12-14)

- No position that rests on the files running, and no argument from assumed knowledge of Windows
  loaders. No parser or loader is the gold standard. *Softened later the same day:* for a small set
  of extremely malformed files (well under 10,000, likely about 1,000 or fewer), the user may test
  on Windows whether they execute. An option, not a decision; raise it only with the file count.
- No large modifications to the dataset.
- Prefer the model to a hand-written rule (no "flag every unusual file").
- PE only for now. Mock the table and what would count against us before any run.
- Framing (a separate "tier" for practitioners?) waits until the core work is done.
- Resources: 16 workers by default (`NUM_WORKERS`); 32 when nothing else runs; 8 beside the user's
  jobs.

## The reasoning (decision 19)

- Leaving the population takes an edit outside the threat model: closure holds, 0 of 294,407 edits.
- What an escape through a clause gains is the undeclared changes that clause excludes; for
  incompleteness, appended bytes fill the missing content. So both parts of the hole are worked
  through the incomplete files.
- The old strict table (2,559 of 2,568 features lowerable) modelled an append on an incomplete file
  with `flag`, an upper bound by construction, not a finding.

## Where things stand

1. **Counts (done).** Detected test malware: 160,223 of 177,159 certified (80.2%; 15,546
   incomplete, 1,390 unusual). §5.4 and §6.3 corrected.
2. **The fill model (done)**: `catalogue.FILL_PAST_END`, `FILL_APPEAR`, and `FILL_GROW_FAMILIES`
   (a grown section's entropy moves either way; found by step 3). `--fill` in `directions.py`,
   `VARIANTS=fill` in `pipeline/3-directions/derived/run.sh`. Full table:
   `artifacts/scaleup/3-directions/fill/` (training files only, rebuilt after the entropy fix; the
   evaluation-set check, `check/fill.json`, predates the fix and found no cell the table lacks).
   Fill population 19,711 of 19,983 training PE files (loose: 18,450). Against `loose/`, 232
   features become two-sided under M_add and M_shift (129 exports, 100 `section_split:entropy`, 3
   others), 130 under M_full.
3. **Step 3, soundness and closure (done, closure fails).** `pipeline/1-audit/fill-structures/`
   (`fill_structures.py`, package `featuresets/ember2024/fill.py`, tests `test_ember2024_fill.py`),
   output `artifacts/scaleup/1-audit/fill-structures/` (`report.json`, `fills.parquet`), 2 min on
   16 workers. Appends write valid import tables, export tables and relocation blocks where the
   headers put them, on the 114 fill-population files among the 123 incomplete audit files.
   - Sound: 0 of 2,492 fills move a feature against the fill table's append column (the loose
     table is violated by all 2,492, so the check has power).
   - Closure fails in 294 fills, all import or export items, never relocations:
     - 244 *extent-only*: the table is complete, but the directory's declared extent (RVA + Size;
       `features.directory_locating` records it as locating) runs past the end. pefile reads
       import descriptors to the first zero one and uses the export Size only to classify
       forwarders; a second append after such fills never moved an import or export feature.
     - 50 *real partial tables*: a cut inside the table, or a section too small to hold it, leaves
       bytes pefile reads past the end. A later append can then change an import (a name
       completed), which the fill table does not allow.

## Next: restore closure (the user decides; explain each option plainly)

1. Check the premise of the composition argument: can any operation other than an append (add a
   section, add imports, the three insertions, the in-place writes) create or extend a partial
   import or export table on a fill-population file? Measure it with `catalogue_checks.py` on the
   fill population (it needs a `--fill` flag and `--db`, small additions).
2. Then put the options to the user, with that evidence:
   - (a) exempt the declared extent of the import and export directories in the fill check (an
     addition in `catalogue.precondition`, not a pefile patch); fixes the 244 only.
   - Widen the model: a partial import or export table may change under a later fill. Costs
     monotone constraints on imports and exports.
   - Composition: appends compose into one append, which step 3 covers; closure would be needed
     only up to a run of appends. Viable only if step 1 finds no other operation makes partial
     tables.
3. Once closure holds: closure of the other operations on the fill population (`catalogue_checks`
   with `--fill`), then propose widening the population, retraining Derived-Sums (ideally with the
   A1 sweep's retraining), and rerunning Table 3's Derived-Sums and Either flags rows. The cost to
   weigh: 100 `section_split:entropy` constraints lost under M_add and M_shift. If closure cannot be
   restored: a fill attack on the detected malware outside the population, reported as measured
   there.
4. In the paper, later: drop §5.4's "examine them by other means" (a hand rule), and state escapes
   without loader arguments (§6.3 still says "a single write the loader ignores").

## Pointers

- Code: `src/provexp/featuresets/ember2024/{catalogue,population,fill}.py`,
  `pipeline/3-directions/derived/`, `pipeline/1-audit/{population,fill-structures}/`.
- No file store on this machine: read files from the SimpleDB (`--db
  /shared/datasets/EMBER-2024/data/ts`); about 1.6 s per file to decompress a shard.
- Earlier record (evidence, not verdicts): decisions 8, 11 and 19; `docs/evidence/r7-population-escape.md`.
- How comparable defenses report inputs they don't cover: per-file certificates count them as
  uncertified (certified accuracy), as our certified count does (`docs/literature-defenses.md`).

# Resume: the limits the population puts on the guarantee

**Task.** Shrink the population hole through the incomplete files (decision 19). The guarantee
(Corollary 1) covers only the population: complete files with a plain layout. We are testing a
precise model of what our operations do to *incomplete* files (the headers locate content past the
end), so that those files can join the population with a proof. Discuss with the user before any run
longer than a few minutes, and before proposing a change to the population, the threat model or the
paper. Plan and results so far: `docs/evaluation-plan.md`, *The population hole*.

## Constraints from the user (2026-12-14)

- No position that rests on the files running, and no argument from assumed knowledge of Windows
  loaders. No parser or loader is the gold standard.
- No large modifications to the dataset.
- Prefer the model to a hand-written rule (no "flag every unusual file").
- PE only for now. Mock the table and what would count against us before any run.
- Framing (a separate "tier" for practitioners?) waits until the core work is done.

## The reasoning (decision 19)

- Leaving the population takes an edit outside the threat model: closure holds, 0 of 294,407 edits.
  An escape write followed by our operations is itself an edit outside the threat model.
- What an escape through a clause gains is the undeclared changes that clause excludes. For an image
  that is too large, an added section lowers SizeOfImage, never below the original ("Beyond" column:
  no evasion). For incompleteness, appended bytes fill the missing content. That is the same
  mechanism as files that start outside, so both parts are worked through the incomplete files.
- The old strict table (2,559 of 2,568 features lowerable) modelled an append on an incomplete file
  with `flag`: any item of 14 kinds added *or removed*. That is an upper bound, not a finding.

## Where things stand

1. **Done: counts.** `population.clauses` reports the loose check (`*_loose`, the paper's
   population) beside the strict one. Audit set: 989 benign and 879 malware in the population.
   Detected test malware: 160,223 of 177,159 (15,546 incomplete, 1,390 unusual), so 80.2% of the
   test malware is certified. §5.4 and §6.3 are corrected.
2. **Done: fills with plain content.** The 123 still-incomplete audit files were filled to half or
   all of their missing range with zeros, random bytes or a benign file's bytes (738 fills). No
   feature moved against the population's M_full table, but no fill built an import or export
   table.
3. **Done: the precise model**, `catalogue.FILL_PAST_END` and `FILL_APPEAR`, with `--fill` in
   `directions.py` and `VARIANTS=fill` in `run.sh`. Structures cut by the end grow; structures
   wholly past the end appear. Files with a partial import, export or field past the end stay out.
   Pilot slice (640 training files): population 592 -> 634 of 638, and 132 more features become
   two-sided (129 exports, `has_relocs`, `has_dynamic_relocs`, `section:max_vsize_ratio`).
4. **Running (the user, this machine): the full fill derivation**, about 70-80 minutes:
   `DB=/shared/datasets/EMBER-2024/data/tr CHECK_DB=/shared/datasets/EMBER-2024/data/ts
   VARIANTS=fill NUM_WORKERS=32 bash pipeline/3-directions/derived/run.sh`. Outputs:
   `artifacts/scaleup/3-directions/fill/` and `check/fill/`; logs `3-directions/logs/*-fill.log`.

## Next

1. Read the full derivation: features newly two-sided against `loose/` (expected: about the
   pilot's 132), the population share, and the evaluation-set check (any move the tables lack
   counts against us).
2. Step 3, the soundness check: fill the incomplete audit files with *valid structures* (an import
   table, an export table, relocation blocks) at the offsets their headers give, extract the files,
   and compare them with the fill tables. Also closure: our operations on files of the fill
   population must keep them in it. Any feature moving against the table counts against the model.
3. If the model holds: propose to the user widening the population, retraining Derived-Sums
   (ideally with the A1 sweep's retraining), and rerunning Table 3's Derived-Sums and Either flags
   rows. If it fails: a fill attack on the detected malware outside the population, reported as
   measured there.
4. In the paper, later: drop §5.4's "examine them by other means" (a hand rule), and state escapes
   without loader arguments (§6.3 still says "a single write the loader ignores").

## Pointers

- Code: `src/provexp/featuresets/ember2024/{catalogue,population}.py`,
  `pipeline/3-directions/derived/`, `pipeline/1-audit/population/`.
- Earlier record (evidence, not verdicts): decisions 8, 11 and 19; `docs/evidence/r7-population-escape.md`.
- How comparable defenses report inputs they don't cover: per-file certificates count them as
  uncertified (certified accuracy), as our certified count does (`docs/literature-defenses.md`).

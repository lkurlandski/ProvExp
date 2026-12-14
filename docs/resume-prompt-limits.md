# Resume: the limits the population puts on the guarantee

**Task.** Decide, with the user, how the population hole ends (decision 19). The guarantee
(Corollary 1) covers only the population: complete files with a plain layout. A precise model of
what our operations do to *incomplete* files (the headers locate content past the end) is sound, but
its population is not closed. The user chooses between **option (c)**, the guarantee for the net
change from the original, and **doing nothing**. Start by going over
`docs/evidence/closure-options.md` with the user, plainly and section by section; answer questions,
re-test anything they doubt, and record the decision. Discuss before any run longer than a few
minutes, and before proposing a change to the population, the threat model or the paper.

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

- **Today:** 160,223 of the 177,159 detected test malware are certified (80.2% of the test
  malware); 15,546 detected files are incomplete, 1,390 have an unusual layout.
- **The fill model** (`catalogue.FILL_PAST_END`, `FILL_APPEAR`, `FILL_GROW_FAMILIES`; table in
  `artifacts/scaleup/3-directions/fill/`) is sound: 0 of 2,492 appends that build real import,
  export and relocation structures move a feature against it (`pipeline/1-audit/fill-structures`),
  and 0 edits in the catalogue check on the fill population (`pipeline/1-audit/catalogue-checks`,
  `FILL=1`, which adds sections holding such structures).
- **Closure fails** through the append and the added section (its content lies past the old end),
  never another operation: partial import or export tables, which a later edit can complete,
  lowering import hash counts the table holds `up`.
- **The options, measured** (`docs/evidence/closure-options.md`; scripts beside it, outputs in
  `artifacts/scaleup/1-audit/closure-options/`):
  - (c): certifies 87.4% of the test malware (98.6% of the detected). Net change from the
    original: 0 of 10,607 two-step sequences through intermediates outside the population violate
    the table; per step, 973 do. Costs a route besides closure in §3 and the 129 export features
    (3.3% of today's Derived-Sums gain), unless the 400 files with a past-end export directory are
    also excluded (87.2%).
  - Doing nothing: 80.2%, no change; the fill work stays as evidence for the discussion.
  - Recorded, not offered: (a) exempting the declared extent does not restore closure (40 files);
    (a\*), keeping closure by excluding past-end import and export directories, certifies 82.6%.
  - Claude's recommendation: (c), without (a).

## Next

1. Review the analysis with the user; they decide (c) or nothing. Record it in decision 19.
2. If (c): decide the export lever (now, or after measuring its TPR cost by retraining) and how (c)
   enters §3.3 (Sound Directions): a remark after Proposition 2, or a numbered statement. Then: the
   sequence check as a pipeline step at the scale-up protocol (from
   `docs/evidence/closure-options/sequences.py`; the catalogue check's escaped copies are the model,
   and deeper sequences should be added); a fill-aware attack (the adaptive attack skips flagged
   appends today) with two-step fills; retraining Derived-Sums on the fill table (ideally with the
   A1 sweep's retraining); Table 3's Derived-Sums and Either flags rows rerun; §3.3, §5.4
   (Population), Appendix D.3 (Population) and §6.3 (The Certificate Holds) written.
3. If nothing: decide whether to run the fill attack on the detected malware outside the
   population (reported as measured there), and how the discussion presents the fill model.
4. Either way, in the paper: drop §5.4's "examine them by other means" (a hand rule), and state
   escapes without loader arguments (§6.3 still says "a single write the loader ignores").

## Pointers

- Code: `src/provexp/featuresets/ember2024/{catalogue,population,fill}.py`,
  `pipeline/3-directions/derived/`,
  `pipeline/1-audit/{population,fill-structures,catalogue-checks}/`.
- No file store on this machine: read files from the SimpleDB (`--db
  /shared/datasets/EMBER-2024/data/ts`); about 1.6 s per file to decompress a shard.
- Earlier record (evidence, not verdicts): decisions 8, 11 and 19;
  `docs/evidence/r7-population-escape.md`.
- How comparable defenses report inputs they don't cover: per-file certificates count them as
  uncertified (certified accuracy), as our certified count does (`docs/literature-defenses.md`).

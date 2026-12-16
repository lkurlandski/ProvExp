# Resume: extending the guarantee to incomplete files

**Task.** Build option (c) of decision 19, chosen by the user on 2026-12-16: the guarantee for the
net change from the original, which extends it to incomplete files (their headers locate content
past the end). Settle the export lever and how (c) enters §3.3 with the user first. Analysis:
`docs/evidence/closure-options.md`. Discuss before any run longer than a few minutes, and before
changing the population, the threat model or the paper's structure.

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

- **Today:** 160,219 of the 177,159 detected test malware are certified (80.2% of the test
  malware); 15,546 detected files are incomplete, 1,394 have an unusual layout. The clause
  `catalogue.gap_inside_section` (2026-12-16) removed four files on which an inserted gap broke the
  table; §6.3 and Appendix D.3 have it.
- **Under (c):** 174,667 (87.4%; 98.6% of the detected).
- **The fill model** (`catalogue.FILL_PAST_END`, `FILL_APPEAR`, `FILL_GROW_FAMILIES`; table in
  `artifacts/scaleup/3-directions/fill/`) is sound for one edit. Its population is not closed: an
  append or an added section can leave a partial import or export table, and an added section or
  import table can lie inside a section declared past the end.
- **Net change from the original:** 0 violations in 10,607 two-step sequences and in 5,066 files
  from sequences of up to nine edits. For imports there is a reason at any depth: a past-end import
  directory means zero imports in the original, and a count cannot fall below zero. The other
  features rest on experiment.
- **Cost:** a route besides closure in §3, and 129 export features (3.3% of the Derived-Sums gain).

## Next

1. With the user: the export lever. Split the signed export hash into two counts, which should be
   `up` (untested; needs the fill derivation to use "exports start at zero"); or also exclude the
   400 files with a past-end export directory (87.2%); or accept the loss.
2. With the user: how (c) enters §3.3 (Sound Directions): a remark after Proposition 2, or a
   numbered statement. The zero-start argument may belong there as its reason.
3. The sequence check as a pipeline step at the scale-up protocol (from
   `docs/evidence/closure-options/{sequences,deep}.py`).
4. A fill-aware attack (the adaptive attack skips flagged appends today) with two-step fills;
   Derived-Sums retrained on the fill table (ideally with the A1 sweep's retraining); Table 3's
   Derived-Sums and Either flags rows rerun.
5. §3.3, §5.4 (Population), Appendix D.3 (Population) and §6.3 (The Certificate Holds) written. Drop
   §5.4's "examine them by other means" (a hand rule), and state escapes without loader arguments
   (§6.3 still says "a single write the loader ignores").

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

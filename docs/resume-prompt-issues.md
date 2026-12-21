# Resume: edits our threat model misses

**Goal.** Unit 2 of decision 30: a new threat model above full, with three overwrites that
published attacks make. Unit 1, the holes found while studying those attacks, is done (decisions 31
and 32). The user gave the go-ahead on 2026-12-21. Decision 30 stays provisional until the work is
nearly finished: if its ideas break down on the way, tell the user and reassess.

**Start here:** the three overwrites are in the package and pass at small scale (step 1 below).
Next: their table from the 20,000 training files and the catalogue check at full scale. Both are over 10
minutes (about 11 and 116 CPU-hours on tigris in earlier runs), so ask first. In parallel, a session
of its own to brainstorm the hierarchy of edits (decision 33).

**The hierarchy.** The user expects it to play a large role in the research and wants it thought
through, not improvised. Nothing is settled: levels, order, names. Instruction
transformations and packing should join it before submission if they can. It is fine if the monotone
detectors do poorly on the permissive levels. A finding to bring: overwriting any section content
outside the parsed tables, code included, widened no more features than the three overwrites do.

The Table 3 rerun (`docs/resume-prompt-experiments.md`) waits for this.

**How to work.** Explain each item from the start, with an example: what is computed, what it is
compared with, why it matters. Before changing code, propose the change with its alternatives and
their costs, and implement what the user approves. Report a failed check as such. Keep to 16 CPUs
and one or two GPUs on the workstation unless the user allows more; estimate run times at 16 and
ask before anything over about 10 minutes.

## Background

The full threat model covers the operations of `tab:instances:catalogue`. MAB-Malware, AMG and
Abusnaina et al. overwrite three things that none of them overwrites: the debug data (zeroed), the
certificate (zeroed), and the bytes between sections. These lower the body sums (`sums.py`: counts
of byte values, byte-entropy and strings over the body), which our table says can only rise. On
`c2439c99...`, MAB-Malware's debug removal lowers the score of the new Derived-Sums from 0.801 to
0.765, below its threshold of 0.776. Our "remove the debug entry" clears only the 8-byte entry and
changes no score. All evidence: `docs/evidence/mab-actions.md`, both sessions of 2026-12-20. Data
and scripts: `artifacts/experiments/uncovered-edits-2026-12-20/` (workstation). Its `edits.py`
applies every edit below to the audit malware and compares the features with the table; reuse it
to check each fix.

## Unit 1: done (2026-12-21)

Results: `docs/evidence/mab-actions.md`, from "The content-shift fix, checked" on.

**The store update** is done on the workstation (2026-12-21): no mismatch in `tr`, `vl` or `ts`,
94,995 rows rewritten. Do not rescore the old detectors from the store: they were trained on the
old body sums.

Left for the Table 3 rerun: the full derivation of the table; and whether the adaptive attack
inserts gaps before later sections and adds unaligned sections. The threat model has both, and the
attack makes neither. Claude recommends adding the gaps; the user has not decided.

What AMG's actions showed for unit 2:
- its debug removal zeroes every debug type, but `pe.write` puts the CodeView records back;
- its certificate removal breaks the table on 95 of 147 files; on the other 52 the certificate lies
  past the end of the file;
- on three files it overwrites the start of the overlay, by accident, through pefile's overlay rule.

## Unit 2: the new threat model

Decision 30 (a), provisional. Three operations, any content: overwrite the debug data (every debug
entry's data, as AMG does), overwrite the certificate, overwrite the bytes between sections (the
unclaimed runs that are not the overlay). The features stay as they are, so the new detector loses
the 683 body sums: 2.3 and 2.1 points at 1% and 0.1% FPR in the pilot. That cost is reported as the
price of the step. The steps:
0. Done: the definitions, approved by the user (decision 33).
1. Done at small scale: the operations `dbg`, `crt` and `gap` (`catalogue.regions`), their declared
   changes to the body sums, and the threat model `M_unused` (`directions.THREAT_MODELS`, a
   provisional name; a threat model is only a named set of operations). `M_full` is unchanged.
   Evidence: `docs/evidence/mab-actions.md`, "The three overwrites of decision 30, defined and
   measured". Left: the full table and the full catalogue check.
2. The detector at full scale on tigris (8 to 19 CPU-hours), the adaptive attack with the new
   operations (its menu also lacks raising the image size), and MAB-Malware inside this threat
   model.
3. Table 3 gains a column. MAB-Malware's place in the columns changes, and the full detector's
   evasion of `c2439c99` becomes a reported result outside its threat model.
4. Names for the threat models: the user finds the current ones poor, and "full" does not mean
   every edit. A suggestion, not settled: add, move, rewrite filler, discard unused data.
5. A list of manuscript changes (5.2's table and text, 6.1, 6.3, 6.4) for a writing session. From
   decision 32: the layout rules in `_j2_ember.tex` ("Inserted bytes land between two pieces") still
   require aligned section data; and the body sums' definition gets its sentence on shared bytes.

Not chosen (decision 30 (b)): leaving the edits out, adding them to full, and redefining the body
sums. If the new rung's price matters later, the redefined sums may come back as an added feature
group. Its pieces are tested in `docs/evidence/mab-actions.md`. Without reading the debug record as
zeros it saves nothing, and that recognizer must be bounded by the record's own contents.

## Machines

Do not touch tigris's checkout until jobs 1464139 and 1464140 are done; check them before any
push. Decision 31 makes the breakdown (1464140) obsolete for Table 3, whose rerun replaces it:
tell the user before relying on it, and before any `scancel`. Tigris's store needs `recut-body` too,
before the rerun. `artifacts/experiments/content-shift-2026-12-20/store-a/` (12 GB) can go.

## What each session should leave

The fixes committed with their checks; `docs/decisions.md` updated by what the user decides;
`docs/evidence/mab-actions.md` with any new measurement; this prompt and `docs/status.md` rewritten
for the next step.

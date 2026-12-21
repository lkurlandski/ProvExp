# Resume: edits our threat model misses

**Goal.** Unit 2 of decision 30: a new threat model above full, with three overwrites that
published attacks make. Unit 1, the holes found while studying those attacks, is done (decisions 31
and 32). The user gave the go-ahead on 2026-12-21. Decision 30 stays provisional until the work is
nearly finished: if its ideas break down on the way, tell the user and reassess.

**Start here:** check the store update (below), then write the proposal of unit 2's step 0 for the
user. No code before it is approved.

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

**The store update.** The user started it on the workstation on 2026-12-21, in tmux:
`APPLY=1 pipeline/2-features/recut-body/run.sh`. It is done when the last line of
`artifacts/scaleup/2-features/logs/recut-body.log` starts with "Wrote"; `mismatches` must be 0 for
`tr`, `vl` and `ts`.
Until then, do not change the package's code, and train or score nothing on the store. After it, do
not rescore the old detectors from it: they were trained on the old body sums.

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
0. A short proposal that defines the three overwrites, for the user to approve: which bytes count as
   debug data (the entry can point at anything, real code included, so the overwrite needs limits);
   certificates cut by the end of the file or past it; whether the population stays closed; and the
   overlay, which Claude recommends leaving out.
1. The operations in `catalogue.regions` and `REGION_OPS`; whether the population stays closed (a
   malformed debug directory crashes pefile: `docs/upstream-issues.md` §5); the table derived for
   the new level; the catalogue check.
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

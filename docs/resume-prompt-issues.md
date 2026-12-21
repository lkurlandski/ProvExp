# Resume: edits our threat model misses

**Goal.** Two units of work, in this order, each over one or more sessions (decision 30):
1. **Fix the holes** found while studying the published edits: the content-shift hole, the format
   exploit's bug, the gap before any section, and the search for further holes. Do these first:
   they may change decision 30.
2. **Then extend the taxonomy**: a new threat model above full, with three overwrites that
   published attacks make. Start it only after unit 1 is done and the user has confirmed that
   decision 30 still stands.

The Table 3 rerun (`docs/resume-prompt-experiments.md`) waits for both.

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

## Unit 1: the holes

### 1, 2 and 3. Done (2026-12-21)

The content-shift fix, the gap before any section, and the format exploit's patch. Results:
`docs/evidence/mab-actions.md`, "The content-shift fix, checked". Decision 31 records one
refinement and one refusal, both approved by the user.

**The scale-up store waits (user, 2026-12-21)** until the issues are closed, so that it is updated
once: after item 4, and before unit 2's detector is trained (its step 2), on each machine that
trains. About 20 minutes on 16 CPUs; the checks passed on 8 shards. The step compares the old body
regions with the package's, so it also covers a later change to the regions, but not one to how
they are counted. Until then the store holds the old body sums: train nothing on it.

    APPLY=1 pipeline/2-features/recut-body/run.sh

Not changed: the adaptive attack still inserts before the first section only (in the rerun's plan),
and the appendix tables that say "before the first section" describe runs that did just that.

### 4. The rest of the search for holes (measured 2026-12-21; one fix awaits the user's approval)

- AMG's other actions: no new hole. Where they break the table they overwrite what decision 30
  names, or overwrite other content (`mab-actions.md`, "AMG's other actions"). For unit 2: AMG's
  debug removal is undone by its own `pe.write` for CodeView records; on three files AMG overwrites
  the start of the overlay, which is in none of the three overwrites.
- MAB-Malware's unaligned section: a fix is proposed, tested as a prototype, and not implemented.
  1. `body_layout`: the bytes a section claims start at its declared start, not rounded down.
  2. `regions`: slack leaves out the bytes the loader maps from another section's rounded start.
  3. `misaligned_data` keeps only its FileAlignment clause; `gap_inside_section` ignores a
     section's own start; `gap_breaks_program` refuses a gap before an unaligned section.
  4. The add-section operation includes the unaligned placement, in the writer and the checks.
- Read, with nothing to do: gym-malware and its forks, and MiniMal, clear only the entries;
  `malware_rl` fills zero runs inside sections, which no threat model of ours includes (the
  program may use them).

**Then** derive the table again if anything changed, run the catalogue and closure checks, and tell
the user whether anything bears on decision 30. One thing already does: decision 30 (b) turned
down redefining the body sums partly because it "would change every table". Decision 31 changes
every table anyway; the other reason (no saving without a recognizer of debug records) stands.

## Unit 2: the new threat model (after unit 1 and the user's go-ahead)

Decision 30 (a), provisional. Three operations, any content: overwrite the debug data (every debug
entry's data, as AMG does), overwrite the certificate, overwrite the bytes between sections (the
unclaimed runs that are not the overlay). The features stay as they are, so the new detector loses
the 683 body sums: 2.3 and 2.1 points at 1% and 0.1% FPR in the pilot. That cost is reported as the
price of the step. The steps:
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
5. A list of manuscript changes (5.2's table and text, 6.1, 6.3, 6.4) for a writing session.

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

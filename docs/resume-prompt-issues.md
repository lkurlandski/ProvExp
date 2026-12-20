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

### 1. The content-shift hole (an operation we claim, at a position we never tested)

*What happens.* "Insert a gap before the first section" moves the sections' data by a gap.
secml-malware's content shift, and GAMMA's shift, insert it where section content starts: the
smallest non-zero raw offset, our patch of upstream issue 14. Our writer (`catalogue.write_gap`,
through `first_section_data`) takes the first section data at or past SizeOfHeaders. The two differ
on files whose section data starts below SizeOfHeaders: 24 of 327 audit malware, 21 of them
complete, UPX-packed files among them. There the published gap moves section bytes across
SizeOfHeaders, where `sums.body_layout` clips the body regions. The byte-entropy windows are then
tiled again, and up to 84 byte-entropy sums fall: 36 runs on 18 files. Scores fell by at most
0.0006, and nothing evaded.

*Options to put to the user* (none is decided):
- (a) Our writer inserts where the published attacks do, and the body is clipped at the section
  table's end instead of SizeOfHeaders. Tested as `secF`: no violation remains. But it changes the
  sums, so the feature store, every table and every detector built from them change, and the
  cost breakdown (job 1464140) becomes obsolete.
- (b) A population rule excluding these files: about 6% of the covered malware (21 of 327).
- (c) Our writer at the published position only, letting the derived table widen. The byte-entropy
  sums would probably become two-sided under shifts, and every detector at that level or above
  would lose them.

*Before proposing:* find what the SizeOfHeaders clip is there for, and what else depends on it. The
`body_layout` docstring names the DOS extension, which raises SizeOfHeaders; also check header
growth, the clauses `gap_inside_section` and `section_in_headers`, and whether the table's
derivation (`regions`) assumes the clip. Then confirm with `edits.py` and the catalogue check.

### 2. The format exploit's bug

`docs/upstream-issues.md` §16. The attack overwrites 122 to 250 bytes of the first section, which
held the entry point on every file checked, so its outputs are probably broken programs. Patch it in
`third_party/secml_malware` as a `# PATCH (ProvExp)` commit (the fix is `format_exploit_fixed` in
`edits.py`), and update `third_party/README.md`. After the fix it breaks the table only where
content shift does (item 1). List every result that used the faulty attack: Table 3's toolkit
numbers, the leave-one-out table (`_j3_attacks.tex`), and the material of PV, ERDALT and
adversarial retraining. The Table 3 rerun replaces them; say so in that plan.

### 3. A gap before any section (widening the insertion)

Yuste et al. (Computers & Security 2022; github.com/JavierYuste/Optimization-of-code-caves-in-
malware-binaries-to-evade-Machine-Learning-detectors) insert gaps between sections and raise the
later sections' pointers. Tested as `GAP-mid` (one gap of FileAlignment before a later section):
no violation on 293 files. Widen `shf` so that it may insert before any section: the writer, its
predictor, the declared changes, tests, the catalogue check, then the table derived again. The table
should not change; check that. Fit it in with item 1, since both touch `write_gap`. The manuscript's
operation row changes ("before the first section"), and Yuste et al. join its citation.

### 4. The rest of the search for holes

- AMG's other actions, through `edits.py`: `shuffle_sections`, `append_section`, `add_section`,
  the overlay appends, the timestamp changes, `append_imports`. Its debug removal zeroes every
  debug type, not only CodeView: unit 2 needs that.
- MAB-Malware's added section starts at an unaligned offset, which takes 344 of 688 files out of
  the population (`misaligned_data`). The operation is covered but the layout is not: fix the rule,
  or explain why it stays.
- Read, with nothing to do: gym-malware and its forks, and MiniMal, clear only the entries;
  `malware_rl` fills zero runs inside sections, which no threat model of ours includes (the
  program may use them).

**Then** derive the table again if anything changed, run the catalogue and closure checks, and tell
the user whether anything bears on decision 30.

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

Do not touch tigris's checkout until jobs 1464139 and 1464140 are done. If option (a) of item 1 is
chosen, the breakdown (1464140) becomes obsolete: tell the user before relying on it, and before any
`scancel`.

## What each session should leave

The fixes committed with their checks; `docs/decisions.md` updated by what the user decides;
`docs/evidence/mab-actions.md` with any new measurement; this prompt and `docs/status.md` rewritten
for the next step.

# Status

Updated 2026-12-24. At most 500 words. The tracks and their order are in `PLAN.md`.

## Where things stand

**Manuscript.** Sections 2-7 and Appendices A-E are drafted; the introduction, discussion, abstract,
ethics and open science are empty and come last. Section 6 evaluates a defense (decision 17) around
Table 3: nine detectors, attack columns by threat model. All changes to make:
`docs/resume-prompt-writing.md`.

**Experiments.** The first round is finished, and its numbers are provisional until the Table 3
rerun (decision 26). Its lessons: Derived-Sums keeps every file it detects; the best rival,
adversarial retraining, keeps 382 of 954. With longer training the guarantee costs 4.9 points at 1%
FPR, where the paper says 8.8. Most of the cost comes from allowing overwrites: Derived-Additions
costs 1.2. Details: `docs/evaluation-plan.md`, A2.

**The guarantee.** It covers complete files (78% of the test malware) and incomplete ones (about 9%,
weaker evidence), for Derived-Sums and Derived-Additions (decisions 27, 34, 35). In the first round
no certified file was evaded. A review later found one that can be, and the parser fix (decision 34)
closes that; the detectors predate the fix. The search for parser bugs met its stopping rule
(decision 38).

**Theory.** Size bounds: `docs/evidence/theory-analysis.md`, part H; not in the manuscript.

## Running

Seven jobs on tigris, submitted 2026-12-23, write new feature stores, the direction table, the
population list and the catalogue check to `artifacts/stores-2026-12-23`: 1471084 to 1471090.
**Until they end, change no code in tigris's checkout.** Reading them:
`docs/resume-prompt-tigris.md`.

**The hierarchy, code edits, and our attack (decisions 40-42, 2026-12-23).** The levels are Tier
I-IV (additions, shifts, header overwrites, content overwrites and code edits), nested and separate.
Code edits join Tier IV (decision 41): rewriting code moves body sums; displacement also frees the
relocation table. Our own attack is Table 3's main benchmark, the
published ones an appendix check (scripted, `6-results/published_split.py`). The attack is finished
(units A-D): the content overwrites (`dbg`, `crt`, `gap`) are in its menu, and it is now a package
(`attacks/adaptive/`). The **functional code attack**
(Tier IV `cod`, decision 42b) is built: register swaps (IPR) on real Ghidra instruction boundaries,
equivalent by construction (static check, the user's choice). The batch export is done: 976 of
1,000 disassembled, 714 with code sites, in `artifacts/scaleup/setup/disasm/`. `disassemble.py`
reads the scale-up's file store; `adaptive/run.sh` plumbs `DISASM_DIR`.
`docs/evidence/code-attack-functional.md`; `disasm.py`.

## Next

The 2026-12-24 review redesigned the core experiment (decision 44): the detector set had drifted out
of step with the Tier I-IV levels (two Tier III detectors, none for Tier IV). The new design is one
detector per tier (Tier I, III, IV; II optional), each attacked at every tier -- Table 3 becomes
four detector rows plus rivals. This is not a polish; it gates the rerun, and the procedure still
needs real work. Continue on the workstation (mkwics), not tigris (frozen).

1. The hierarchy/detector redesign: `docs/resume-prompt-hierarchy.md` (decisions 44, 45).
2. On tigris, after the store jobs end: the Tier IV direction table and catalogue check (the jobs of
   2026-12-23 predate the code edits), then the appendix reruns. `docs/resume-prompt-tigris.md`.
3. The Table 3 rerun, around the four-detector design: `docs/resume-prompt-experiments.md`.

## Waiting on the user

- Whether the new stores replace the old, once they are read.
- What theory enters the manuscript (`docs/resume-prompt-theory.md`).
- A full read of the manuscript, when the user chooses. Do not send it in snippets.

## Open elsewhere

- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is
  checked, not proven.

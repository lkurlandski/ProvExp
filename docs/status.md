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

## Running

Seven jobs on tigris, submitted 2026-12-23, write new feature stores, the direction table, the
population list and the catalogue check to `artifacts/stores-2026-12-23`: 1471084 to 1471090.
**Until they end, change no code in tigris's checkout.** Reading them:
`docs/resume-prompt-tigris.md`.

**The tiers and our attack (decisions 40-42).** Tiers I-IV: additions, shifts, header overwrites,
content overwrites with code edits; nested. Our own attack (`attacks/adaptive/`) is Table 3's main
benchmark and finished; the published ones are an appendix check. Its code edit (`cod`, register
swaps) needs the Ghidra export in `artifacts/scaleup/setup/disasm/` (`DISASM_DIR`): 714 of 1,000
files have code sites. `docs/evidence/code-attack-functional.md`.

## Next

The core experiment was redesigned on 2026-12-24 (decisions 44, 46, 47): one detector per tier, a
combined one (unconstrained + II + IV) in place of Either flags, each attacked at its own tier and
above, 1% FPR only. First detection rates: 95.0, 94.8, 88.5, 85.3 for Tiers I-IV; combined 96.5.
All built and smoke-tested. The full sequence test is clean and the full Tier IV table
equals the pilot's, so Tiers II and IV may also claim incomplete files.

1. After the store jobs: put the new stores in place, then train the five detectors (approved,
   decision 49). `docs/resume-prompt-tigris.md`, `docs/resume-prompt-hierarchy.md`.
2. The rerun's script (`pipeline/submit-table3.sh`) and Table 3 per tier are built; its inputs
   still have to reach tigris (`docs/evaluation-plan.md`, A3).
3. The Table 3 rerun itself: `docs/resume-prompt-experiments.md`.

## Waiting on the user

- The rerun's plan, rewritten with measured costs: 4,800-6,100 CPU-hours, in two approvals
  (training the rivals; the attacks). `docs/evaluation-plan.md`, A3.
- What theory enters the manuscript (`docs/resume-prompt-theory.md`; size bounds are ready).
- A full read of the manuscript, when the user chooses. Do not send it in snippets.

## Open elsewhere

- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is
  checked, not proven.

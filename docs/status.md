# Status

Updated 2026-12-23. At most 500 words. The tracks and their order are in `PLAN.md`.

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

**The hierarchy and code edits (decision 40, 2026-12-23).** The levels are settled: additions,
shifts, header overwrites (old "full"), content overwrites (old `M_unused`), nested and separate.
Code-level attacks join this track now. A pilot (`docs/evidence/code-edits-feasibility.md`)
shows substitution, displacement and a random code overwrite move only the 683 body sums, break
nothing the content table rules out, and evade little; so code edits look like content overwrites,
needing no new level or disassembler for the guarantee. Our own attack becomes Table 3's main
benchmark, the published ones an appendix check. Next: two pilots (scale the code-edit derive and
check; close the attack's 231-file bulk-import gap), then the names.

## Next

1. The hierarchy and code edits: `docs/resume-prompt-hierarchy.md`. Does not wait for the jobs.
2. The Table 3 rerun: `docs/resume-prompt-experiments.md`.

## Waiting on the user

- The level and detector names (the levels themselves are settled).
- Whether the new stores replace the old, once they are read.
- What theory enters the manuscript (`docs/resume-prompt-theory.md`).
- A full read of the manuscript, when the user chooses. Do not send it in snippets.

## Open elsewhere

- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is
  checked, not proven.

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
Code edits join the content level (decision 41): rewriting code moves only body sums, but
displacement also changes the relocation table, so its size and address are freed too (pilot cost:
1.2 points at 1% FPR). Our own attack becomes Table 3's main benchmark, the published ones an
appendix check. The attack's 231-file bulk-import gap: the bulk multi-library import candidate is
built and tested at pilot scale (commit 9661ae0, session on Opus 4.8); the additions-column rerun
that measures whether it closes the gap is pending (needs the EMBER db). Then the names.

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

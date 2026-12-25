# Status

2026-12-25. At most 500 words. Tracks: `PLAN.md`.

## Where things stand

**Manuscript.** Sections 2-7 and Appendices A-E are drafted; the introduction, discussion, abstract,
ethics and open science are empty and come last. Section 6 evaluates a defense (decision 17) around
Table 3. All changes to make:
`docs/resume-prompt-writing.md`.

**Experiments.** The first round is finished, and its numbers are provisional until the Table 3
rerun (decision 26). Its lessons: Derived-Sums keeps every file it detects; the best rival,
adversarial retraining, keeps 382 of 954. With longer training the guarantee costs 4.9 points at 1%
FPR, where the paper says 8.8. Most of the cost comes from allowing overwrites: Derived-Additions
costs 1.2. Details: `docs/evaluation-plan.md`, A2.

**The guarantee.** It covers complete files (78% of the test malware) and incomplete ones (about 9%,
weaker evidence), for Derived-Sums and Derived-Additions (decisions 27, 34, 35). In the first round
no certified file was evaded. A review later found one that can be, and the parser fix (decision 34)
closes that; the detectors predate the fix. The search for parser bugs is over (decision 38).

## Running

Two of the store jobs of 2026-12-23 were still pending on tigris when last seen (2026-12-24):
1471086 (expert) and 1471088 (population). They write to `artifacts/stores-2026-12-23`.
**Until they end, change no code in tigris's checkout.** Reading them:
`docs/resume-prompt-tigris.md`.

**The tiers and our attack (decisions 40-42).** Tiers I-IV: additions, shifts, header overwrites,
content overwrites with code edits; nested. Our own attack (`attacks/adaptive/`) is Table 3's main
benchmark; the published ones are an appendix check.

## Next

The core experiment was redesigned on 2026-12-24 (decisions 44, 46, 47): one detector per tier, a
combined one (unconstrained + II + IV) in place of Either flags, each attacked at its own tier and
above, 1% FPR only. First detection rates: 95.0, 94.8, 88.5, 85.3 for Tiers I-IV; combined 96.5.

**The plan was reviewed on 2026-12-25 (decision 52).** The design stands; the rivals became
stronger. Adversarial retraining gets one detector per tier and new donors every round, since the
first round's had partly learned its 100 donors. ERDALT and PAD learn from single edits. The attack
also runs without signature cloning, which may narrow our lead. Built and slice-tested; nothing has
run.

1. A bug-hunting session on that code: `docs/resume-prompt-experiments.md`.
2. After the store jobs: put the new stores in place, copy the lists and the disassembly exports
   (`docs/resume-prompt-tigris.md`), then train the five detectors (approved, decision 49).
3. The rivals and the attacks, stage by stage (`docs/evaluation-plan.md`, A3): roughly 9,600-13,300
   CPU-hours in all, most of it adversarial retraining.

## Waiting on the user

- An hour's comparison on the workstation (donors, entry write; the experiments prompt).
- The rivals' training and the attacks, one stage at a time.
- What theory enters the manuscript (`docs/resume-prompt-theory.md`; size bounds are ready).
- A full read of the manuscript, when the user chooses.

## Open elsewhere

- Lemma 1 on EMBER: until the population's clauses are written as counts over items, closure is
  checked, not proven.

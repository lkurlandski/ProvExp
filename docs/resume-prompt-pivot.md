# Resume: planning the next round of experiments

**Task:** brainstorm and plan, with the user, the next round of experiments on PE files. Section 6
is drafted around the first round (`manuscript/_f_evaluation.tex`; decision 17), and the user judges
that its results are not yet enough for a top-tier venue. Start with the agenda below, in its order;
for each item, read the closest work first (CLAUDE.md), sketch the table it would fill and what
result would count against us (memory `mock-the-result-first`), then propose. Record what is decided
in `docs/decisions.md` and the plan in a new section of `docs/evaluation-plan.md`, not a new
document. Nothing is run before the user agrees.

## The user's priorities (2026-12-14)

1. **PE first.** Polish and finish the PE work before a second extractor or domain. The second
   domain stays open (`docs/domain-selection-brainstorming.md`), not now.
2. **The price, in a careful and dedicated analysis.** Derived-Sums costs 8.8 points of TPR at a 1%
   false-positive rate and 20.8 at 0.1% (Table 3; `tab:ember:price` has the per-operation
   breakdown). Either flags recovers clean detection, not detection under attack. Ideas so far:
   other monotone learners (monotone networks, lattices; decision 15 wants several kinds of robust
   classifier), a Derived-Shifts detector (the missing middle threat model), the cost by file type,
   and which constraints (import buckets, the entry write, the checksum) could be relaxed or
   modelled more finely without losing soundness.
3. **The population hole (the user's new item).** The guarantee covers only the population (complete
   files with a plain layout, section 5.4). See the facts below. At the least, design experiments
   that show whether the hole matters in practice. Better, shrink it.
4. **Expanding Table 3 is gated on item 2.** Weigh it before scheduling. New *rows* that do not
   depend on the derived detectors (feature-space adversarial training; a raw-byte certified
   detector such as DRSM or RS-Del; stripping) do not need rerunning if the price work changes
   Derived-Sums. Either flags does, since it contains Derived-Sums. New *columns* (more attacks,
   e.g. MAB-Malware's code randomization or packing in "Beyond") must run on every row, including
   any new derived detector, and attacks on a detector that holds cost the full budget on every
   file. Claude's view: start independent rows if the cluster is idle; defer new columns and any
   change to the base learner, features or attacks until the price work settles which rows exist.
5. **Sandboxes: a small literature count only.** The user is not worried about validity being two
   parsers agreeing. Count how many comparable papers (`docs/literature-defenses.md`'s list) run
   their adversarial files in a sandbox, for one sentence in the paper. Sandboxing matters even less
   across domains.
6. **Low priority, appendix at most:** certified coverage over time and the derivation's cost
   against a hand analysis.

## Facts for the population hole

- Audit set: the population holds 98.5% of the benign files and 86% of the malware. Derived-Sums
  detects 817 of the 1,000 malware, and 715 of them are in the population (certified).
- Test set: Derived-Sums detects 177,159 of 199,892 malware, and 159,003 are in the population
  (79.5% of the test malware, 89.8% of the detected). The 18,156 detected files outside: 16,789
  incomplete, 1,367 with an unusual layout.
- Incomplete means the headers locate content past the file's end. Our 4 MB cut is no longer a
  cause, since every split uses only files held in full (decision 1(iv)). On the pilot's 2,000
  files, 87 were incomplete in the dataset itself, and 63 lacked more than 4 KB of their sections.
- Tried before: extending the signatures to incomplete files gives a strict table, with 2,559 of
  2,568 features lowerable, which leaves a monotone detector nothing to use (decision 1(iv)).
- Empirically the hole has not been used. No attack evaded Derived-Sums on any of the 102 detected
  audit malware outside the population, nor on any other file. The "Beyond" column reruns every full
  attack after raising the image size, a single write that takes every file out of the population
  (not one of our operations), and evades nothing.
- **Open questions:**
  - Is the image-size write a hole in the threat model, since any attacker can leave the population
    with it, rather than only in the population?
  - Can a per-file table for an incomplete file (its missing content is known from the parse) be
    tighter than the strict table?
  - Can a defender route the files outside the population elsewhere? 1.5% of benign files are
    outside it, more than the whole 1% false-positive budget.
  - Would an attack built to exploit incompleteness (appending supplies missing content) evade
    where ours did not?

## The first round is finished (2026-12-14)

Every job is done and transferred. `6-results/tables` is rebuilt, and Table 3 has no synthetic
cells. Adversarial retraining keeps 840 / 387 / 382 (Add. / Full / Beyond) of 954. Its toolkit
evasions are at most 4, and MAB-Malware evades 43.

**Decide first (the user's call): the doubled-budget rule fired.** At 10,000 candidates, the
adaptive attack evades 24 more of retraining's files than at 5,000 (581 against 557), above the
plan's threshold of 10. The plan then attacks every row at the doubled budget. The paper reports the
5,000-candidate table and says so in 6.1.3 and 6.2.

Doubling can change only these rows:
- the unconstrained detector (20 left);
- smoothing (46 left);
- Derived-Additions under the full threat model (16, outside its guarantee);
- retraining itself, where Table 3's 387 would fall by at most 24.

It cannot change the rest:
- Derived-Sums: 0 evaded at both budgets.
- Either flags: its 771 are the files its Derived-Sums half detects.

So the runs are small: the files that hold cost the full budget, about 80 of them. Options:
- (a) Rerun those rows at 10,000 and report one budget.
- (b) Report retraining at 10,000 alongside 5,000 for the rest, saying why.
- (c) Keep it as is.

Claude's view: (a), for one protocol (memory `simple-consistent-experiments`).

Remaining bookkeeping: write the sacct figures into `submit-evaluation.sh`'s resource lines.
Where and how to run: `docs/resume-prompt-experiments.md`.

## Loose ends

- Either at 0.1% FPR: the tables tighten Either's 1% threshold (90.5%), while Either built at 0.1%
  gives each half an equal share (89.9%, the figure section 6 uses). This matters only if the 0.1%
  counts are reported.
- tigris's checkout is separate from the workstation's. GitHub is unreachable from compute nodes, so
  push and pull on the head node.

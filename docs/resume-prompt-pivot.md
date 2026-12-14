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
   files with a plain layout, section 5.4). See the facts below. At the least, design experiments that
   show whether the hole matters in practice. Better, shrink it.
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
- Test set: Derived-Sums detects 177,159 of 199,892 malware, and 159,003 are in the population (79.5% of
  the test malware, 89.8% of the detected). The 18,156 detected files outside: 16,789 incomplete,
  1,367 with an unusual layout.
- Incomplete means the headers locate content past the file's end. Our 4 MB cut is no longer a
  cause, since every split uses only files held in full (decision 1(iv)). On the pilot's 2,000 files, 87
  were incomplete in the dataset itself, and 63 lacked more than 4 KB of their sections.
- Tried before: extending the signatures to incomplete files gives a strict table, with 2,559 of
  2,568 features lowerable, which leaves a monotone detector nothing to use (decision 1(iv)).
- Empirically the hole has not been used. No attack evaded Derived-Sums on any of the 102 detected
  audit malware outside the population. The "Beyond" column reruns every full attack after raising
  the image size, a single write that takes every file out of the population (not one of our
  operations), and evades nothing.
- **Open questions:**
  - Is the image-size write a hole in the threat model, since any attacker can leave the population
    with it, rather than only in the population?
  - Can a per-file table for an incomplete file (its missing content is known from the parse) be
    tighter than the strict table?
  - Can a defender route the files outside the population elsewhere? 1.5% of benign files are
    outside it, more than the whole 1% false-positive budget.
  - Would an attack built to exploit incompleteness (appending supplies missing content) evade
    where ours did not?

## Finishing the first round (in parallel, on tigris)

The attacks on retraining-10 (jobs 1412796-98, 1412807, 1412811, started 2026-12-14 07:40) fill the
last row of Table 3. Check them with
`sacct -M tigris -j 1412796,1412797,1412798,1412807,1412811 -X -o JobName%24,State`. When they are
done:
- Apply the doubled-budget rule. If retraining loses more than 10 further files at 10,000
  candidates, every row is attacked at the doubled budget (ask the user first).
- Rsync to the workstation, excluding `work/`, `material/`, `*.sqlite`, `2-features/`, `diag/`,
  `superseded-*` and `6-results/tables/`, with `--update`.
- Copy session 127's outputs to tigris (`5-attacks/toolkit/main/expert-set` and its
  `6-results/tables`).
- Rebuild `6-results/tables` with `pipeline/6-results/scaleup_tables.py`, record the sources in
  `docs/number-sources.md`, and write the sacct figures into `submit-evaluation.sh`'s resource
  lines.

Then the writing track replaces the `\synthetic{}` cells (`docs/resume-prompt-writing.md`).
Where and how to run: `docs/resume-prompt-experiments.md`.

## Loose ends

- Either at 0.1% FPR: the tables tighten Either's 1% threshold (90.5%), while Either built at 0.1%
  gives each half an equal share (89.9%, the figure section 6 uses). This matters only if the 0.1%
  counts are reported.
- tigris's checkout is separate from the workstation's. GitHub is unreachable from compute nodes, so
  push and pull on the head node.

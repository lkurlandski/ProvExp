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
3. **Which files the guarantee covers.** Its own track, now being closed
   (`docs/resume-prompt-limits.md`; decisions 24 and 25). Not this session's work.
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

## From the assessment of 2026-12-17 (Claude's proposals; the user has decided none of them)

Claude assessed the whole paper while closing the coverage track. The user wants these taken up in
their own sessions. The first block is measured, the second is judgment to challenge.

**Measured**
- *The cost is partly undertraining.* With longer training, Derived-Sums costs 4.7 points instead of
  8.8 at 1% FPR, and 13.2 instead of 20.8 at 0.1% (`4-detectors/sweep/table.json`, one run each).
  Five runs of a close variant average 93.4%, so nearer 5 points at 1%.
- *Retraining was stopped while still improving.* Evaded training malware per round: 962, 903, 718,
  590, 530, 469, 443, 379, 329, 309. The plan said to go past ten rounds in that case.
- *83% of Derived-Sums' training gain is on 201 features that no modeled edit moves,* 38% on the DLL
  flag alone. The guarantee assumes that nobody edits them.
- *Table 3 has no rival whose constraints come from another source.* That comparison is in Appendix
  E: trial is evaded on most files, and the detector with one of our hand table's errors on 3 of 816.

**Proposed**
1. Adopt the longer training and rerun all of Table 3 once, with the table for both groups of files
   (decision 24), the run without certificate cloning, and more retraining rounds. *Against:* every
   row is attacked again, the compute is not worked out, retraining may gain too, and Appendix E's
   other defenses use the old training length. Work out the compute first.
2. A small table in section 6 where only the source of the constraints differs. *Against:* decision
   17 moved this comparison to the appendix.
3. Rename Table 3's "Beyond" column, which reads as robustness to any other edit. Raising the image
   size, one of its attacks, joins the threat model (decision 20).
4. A second extractor once the PE work is finished: in Claude's view, the largest gap left.

## The first round is finished (2026-12-14)

Every job is done and transferred. `6-results/tables` is rebuilt, and Table 3 has no synthetic
cells. Adversarial retraining keeps 840 / 387 / 382 (Add. / Full / Beyond) of 954. Its toolkit
evasions are at most 4, and MAB-Malware evades 43.

**Doubled budget: settled (user, 2026-12-14).** At 10,000 candidates the adaptive attack evades
24 more of retraining's files (581 against 557), above the plan's threshold of 10. The user keeps
the 5,000-candidate table: no core finding can change. A rerun at a larger budget may come later,
for example with the next round's attacks. The paper states the 24 in 6.1.3 and 6.2.

Remaining bookkeeping: write the sacct figures into `submit-evaluation.sh`'s resource lines.
Where and how to run: `docs/resume-prompt-experiments.md`.

## Loose ends

- Either at 0.1% FPR: the tables tighten Either's 1% threshold (90.5%), while Either built at 0.1%
  gives each half an equal share (89.9%, the figure section 6 uses). This matters only if the 0.1%
  counts are reported.
- tigris's checkout is separate from the workstation's. GitHub is unreachable from compute nodes, so
  push and pull on the head node.

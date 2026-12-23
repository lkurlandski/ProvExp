# Resume: the hierarchy of edits

**Goal.** Settle, with the user, the threat models of the paper: their levels, order, names and
operations. This blocks the Table 3 rerun, since it sets the table's columns, the detectors to train
and what the attacks may do. It is a brainstorming session: nothing below is settled unless marked
as the user's decision. Propose, and let the user decide.

Read first: decisions 9, 22, 30, 33 and 39; section 5.2 of the manuscript (`_e_instances.tex`); in
`docs/evidence/mab-actions.md`, "The features that the uncovered edits move" and "The three
overwrites of decision 30, defined and measured".

## Why there is a hierarchy

A detector that resists more kinds of edits detects less malware. The paper shows this as nested
threat models, each with its own derived table and detector. Showing where a monotone detector does
poorly is a benefit of the hierarchy (user, decision 33).

| In the code | Operations | Detector | Detection at 1% / 0.1% FPR |
|---|---|---|---|
| none | - | Unconstrained | 98.3 / 93.6 |
| `M_add` | append, add a section, add imports | Derived-Additions | 97.1 / 90.5 |
| `M_shift` | those, and the three insertions | none trained | - |
| `M_full` | those, and the overwrites | Derived-Sums | 93.4 / 80.4 |
| `M_unused` | those, and overwriting the debug data, the certificate and the bytes between sections | none at full scale | - |

Detection: means of five seeds on the old stores (`docs/evaluation-plan.md`, A2). `M_unused` frees
the 683 body sums that `M_full` lets only rise. In a pilot, a detector without them lost 2.3 points
at 1% FPR and 2.1 at 0.1% (300,000 training files, two seeds). The breakdown in A2 points the same
way: byte and string content accounts for more of the cost than any other group of features.

## Decided (user)

- The three overwrites get a threat model of their own, above full (decision 30, provisional: it is
  reassessed if its ideas break down).
- The names are poor. "Full" does not mean every edit.
- Edits come from published attacks, plus the image size (decision 22).
- Code transformations and packing do not hold up the rerun (decision 39).

## To settle, one question at a time

1. **Levels and order.** Is one chain right, or are some edits side by side? Does the shifts level
   stay, and does it get a detector (`docs/evaluation-plan.md`, optional run 2.3)?
2. **Names** for the levels and their detectors, in the paper and the code.
3. **The overlay.** Is overwriting it an operation? `ent` followed by `crt` already does it, and
   `ent` followed by `dbg` reaches code. Claude recommended not listing it.
4. **MAB-Malware's place in Table 3's columns.** Most of its edits equal our operations. Removing
   the debug entry or the certificate also zeroes the data, which only `M_unused` covers. Is the
   Beyond column still needed?
5. **What the adaptive attack may do.** It lacks the three overwrites, raising the image size, gaps
   before later sections and unaligned sections, all of which the threat models have.
6. **The count of operations.** The paper says fourteen and fifteen in different places.

## The feasibility study (beside the rerun, not before it)

Can code transformations and packing be levels? Short: what each edit writes, which features it
moves, and what a detector could still use.
- *Code transformations:* published are MAB-Malware's code randomization, IPR and Disp (Lucas et
  al.) and MalGuise. Decision 9 says that the framework needs no new machinery: an in-place write
  inside code sections, and an added section for two of them. The cheap first step is a direction
  table at pilot scale with that operation. A hint, not a result: random content over all mapped
  section content outside the parsed bytes, code included, widened only body sums.
- *Packing:* it replaces most of the file. Read how published attacks use it before deriving
  anything.

If one works, Table 3 needs another column, run on every detector: tell the user early.

## When it is settled

Record it as a decision, update A3 of `docs/evaluation-plan.md`, add the manuscript's changes to
`docs/resume-prompt-writing.md`, and delete this file once the feasibility study is done too.

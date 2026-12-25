# Plan

## Thesis

For the feature extractors that security classifiers use (find the pieces of the input, add up what
each contributes, compute each feature by a formula over a few totals), the feature-space
consequences of an attacker's edits can be *computed* from the instrumented extractor: exactly for
one edit (Proposition 1), and as sound directions for a whole threat model (Theorem 1). Attacks and
defenses usually get this knowledge by trial, from an analyst's reading of the extractor, or from
observed attacks. The computed answer is more correct than hand analysis, more complete than
constraints learned from attacks, and yields monotone detectors that no edit in the threat model can
evade (Corollary 1).

The framework is format-free. PE malware with EMBER is the primary instance. Other domains may come
later, and the paper's structure must accommodate them.

## Tracks

Sorted with the user on 2026-12-23 (decision 39). A track's details are in the file named, not here.

| Track | State | Where | What moves it |
|---|---|---|---|
| The stores' update | **Active** | `docs/resume-prompt-tigris.md` | the seven jobs of 2026-12-23 end |
| The Table 3 rerun | **Active, 1** | `docs/resume-prompt-experiments.md` | a critical review of its plan (2026-12-25) |
| The hierarchy and code edits | Built | `docs/resume-prompt-hierarchy.md` | its detectors are trained in the rerun |
| Writing | **Next, 3** | `docs/resume-prompt-writing.md` | some items can be done now, most after the rerun |
| Theory | On hold | `docs/resume-prompt-theory.md` | the user decides what enters the paper |
| A second domain | On hold | `docs/domain-selection-brainstorming.md` | revisit while the rerun runs |
| Additional defenses and comparisons | On hold | `docs/literature-defenses.md`, second part | the rerun is done |
| Optional runs | On hold | `docs/evaluation-plan.md` | the rerun is done |
| Line length of the code | On hold | `docs/resume-prompt-linelength.md` | no job is queued |
| Which files the guarantee covers; parser bugs | Closed | decisions 27 and 38 | the stores' jobs show a break |

A second domain is, in Claude's view, the largest gap left in the paper: one extractor carries its
claims of generality. The user wants the PE work finished first.

## Closed unless the user reopens them

Converses of Corollary 1; a bound on the cost of robustness; redesigning the extractor for
robustness. Standing decisions, with reasons: `docs/decisions.md`.
Dropped ideas: `docs/graveyard.md`.

Code and older records cite steps and decisions of earlier plans: "decision N" is in
`docs/decisions.md`, and "step 3" is `docs/scaleup-protocol.md`.

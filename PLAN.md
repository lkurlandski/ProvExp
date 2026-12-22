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

## Next steps

1. **The defense paper** (decision 15): a literature review and where our work fits
   (`docs/resume-prompt-pivot.md`), then the experiments redesigned as a direct evaluation of
   robustness (`docs/resume-prompt-experiments.md`). Section 6 is rewritten after that.
2. **Other experiments to fold in.** Candidates: reducing the price of the guarantee, 8.8
   points of detection at a 1% false-positive rate (`docs/experiments-to-reconsider.md`, 5.4), and
   the next round of reruns (the list at the end of `docs/scaleup-protocol.md`), held so that one
   rerun covers both.
3. **Theory:** the user decides what of the bounds on size enters the paper.
4. **A second domain**, the user's call.
5. **Introduction, discussion, abstract, ethics, open science**, once the body is settled.

**Idea to consider under step 2 (user, 2026-12-09):** modified EMBER features that avoid being
two-sided, in the spirit of training on the sums, which recovers 1.5 points. Caution: in session 71
the user rejected features that are robust only while the attacker leaves some part of the file
alone.

**Defense to consider under step 2 (user, 2026-12-22):** MalSets (Herzog et al. 2026,
`papers/herzog2026more.pdf`; notes in `docs/literature-defenses.md`). We might need to consider it
more closely, and perhaps attack it. It is monotone under additions by construction, so an attack
would have to remove or change features, which the paper puts out of scope, or find an addition that
removes a feature, which it assumes cannot happen. It is built for Android feature strings; on EMBER
the closest fit is the imports.

## Closed unless the user reopens them

Converses of Corollary 1; a bound on the cost of robustness; redesigning the extractor for
robustness. Standing decisions, with reasons: `docs/decisions.md`.
Dropped ideas: `docs/graveyard.md`.

Code and older records cite steps and decisions of earlier plans: "decision N" is in
`docs/decisions.md`, and "step 3" is `docs/scaleup-protocol.md`.

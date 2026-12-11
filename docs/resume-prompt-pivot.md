# Resume: the pivot to a defense paper

**Task:** a literature review of malware defenses, then work out with the user where our work fits
among them. Stop there: no experiment plans, code or manuscript edits. Planning comes afterwards,
from `docs/resume-prompt-experiments.md`.

## Why

The paper is becoming a defense paper (decision 15, at the end of the list in `docs/decisions.md`).
Sections 6.2 and 6.3, on what other ways of finding the constraints miss, were too small a
contribution. Our novelty is deriving a detector's constraints from its feature extractor. Monotone
malware detectors already exist (Incer et al. 2018, Gimenez et al. 2025). Before redesigning the
experiments, the user wants to know:

1. How do our ideas stack up against the state of the art?
2. What kind of defense is ours? Is it a *certified* defense?
3. How do the best papers of this type run their experiments?

## Start here

Bostani et al., *Towards Certified Robustness of Feature-Engineered Malware Detectors via
Randomized Smoothing*, arXiv 2612.08302, 4 December 2026 (`papers/bostani2026towards.pdf`). It is
our closest competitor so far. It has only been skimmed, so read it in full.

- **Same features and goal.** It uses EMBER 2024's 2,568 features, and its guarantee is for edits to
  real files.
- **Its method.** It deletes random bytes from a file many times and averages the detector's
  scores. The guarantee holds with high probability, for any feature-based detector.
- **Its guarantee is narrower than ours in two ways.** It covers edits only in the last section's
  slack and the overlay, and only up to a number of bytes (a median of at most 9,054). Ours covers
  fourteen operations at any size, but needs a monotone detector and covers only files in the
  population.
- **What it says of monotone detectors** (section 2, under certified robustness): they "require
  monotonic features and classifiers, excluding common features such as byte histograms and often
  reducing accuracy". This is close to the gap our derivation fills. It also claims to be the first
  to certify feature-based Windows detectors "against realizable problem-space modifications
  without constraints on the features or the model".
- **A simple alternative it reports:** stripping the bytes an attacker can edit before extracting
  features. Within its threat model that gives a guarantee of unlimited size. Ask how far the same
  idea would go in ours.

## The review

1. **Collect.** Malware defenses from top venues (S&P, USENIX Security, CCS, NDSS; NeurIPS, ICML,
   ICLR) or highly cited on Google Scholar, plus recent preprints as close as the one above. Cover
   Windows, Android and PDF. Follow references in both directions, starting from its section 2.
2. **Show the user the list before reading deeply:** one line per paper with venue, citations, type
   of defense and why it matters to us.
3. **Read the chosen papers from their PDFs.** Say which were read in full, and check every quote.
   For each, record:
   - what it guarantees, if anything: against which edits, of what size, proven or tested;
   - what it needs to know about the attacker's edits, and where that comes from;
   - its experiments: data and split, detectors, baselines, false-positive rate, robustness metric,
     attacks and their budgets, whether an attack was adapted to it, and the main results.
4. **Keep one note,** `docs/literature-defenses.md`, with a table for each of the three questions.

We already hold notes and many of the PDFs: `docs/evidence/literature-adversarial-malware.md`
(section 2 is defenses), `docs/evidence/r6-prior-work.md`, `docs/evidence/related-work-sources.md`,
and section 7 of the paper. Build on them.

## The conceptualization, with the user

- **What "certified" means** in this literature, and which of our claims meet it. Points to weigh:
  our guarantee bounds the kind of edit rather than its size; it is deterministic; it protects only
  malware from being missed; and it holds on the population. Some of its premises on EMBER are
  checked on files rather than proven (decision 2).
- **Our claim in one sentence,** with the closest paper that could dispute each part of it.
- **Which defenses we must compare with** in experiments, and which we only cite.
- **The practices to adopt** for our own evaluation, and any we fall short of.

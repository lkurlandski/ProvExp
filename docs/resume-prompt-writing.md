# Resume prompt (writing track): the user's section-by-section read of §4 and §5

Written 2026-12-07 (end of session 118; replaces session 117's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-07-s117.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
this prompt. Run on Opus. Use no subagents unless the user asks.

## 1. The project in brief

ProvExp is the user's dissertation research. Its subject is *sum-then-readout* feature extractors, the kind security
classifiers use: they find the pieces of the input (items), add up what each contributes (sums), and compute each
feature by a formula over a few totals (readouts). From the instrumented extractor the paper computes what an
attacker's edits do to the features: exactly for one edit (Proposition 1), as sound directions for a whole threat
model (Theorem 1, the *derived table*: for each feature, whether edits can raise it, lower it, both, or neither), and
from those, monotone detectors no edit in the threat model can evade (Corollary 1, in §5's lead). PE malware with
EMBER 2024 is the instance. The paper is `manuscript/*.tex` (ACM CCS format; `make` and `make check` in
`manuscript/`). Every number in §4, §5 and the appendices is the scale-up's; no `\synthetic{}` value remains. The
experiments are wrapped up for now; after the writing, the user reassesses (`PLAN.md`).

Compiled outline (`main.aux`, 2026-12-07; Tables 1-11): 1 Introduction (empty); 2 Background and Motivation; 3
Measuring Edits Across Feature Mappings (3.1-3.3); 4 Instantiating the Framework (4.1 Extractor, 4.2 Threat Model, 4.3
Signature, 4.4 Population); 5 Evaluation (5.1 Setup, 5.2 What Hand Analysis Misses, 5.3 What Observed Edits Miss, 5.4
What Robustness Costs); 6 Related Work; 7 Discussion (empty). Appendices: A Symbol Table, B Types, Monoids, and Folds,
C Proofs, D The EMBER Instance (D.1-D.3), E Attacks and Defenses (E.1 Setup, E.2 What Observed Edits Miss, E.3 What
Robustness Costs), F Ethics, G Open Science. Tables: 2 operations (4.2), 3 hand-table errors (5.2), 4 detectors
(5.3/5.4), 8 side effects (D.2), 11 price (E.3). Check `main.aux` before naming any number.

## 2. Where things stand (session 118)

The automated round is done on §4 with Appendix D and on §5 with Appendix E, followed by a joint §4/§5 consistency
pass. Each section went through `security-paper-writing` (content and claims, every number checked against
`artifacts/scaleup/`), `humanistic-paper-review` (prose), and a light `cut-to-length`. Logs:
`docs/reviews/2026-12-automated-round/` (`s4.md`, `s5.md`, `joint.md`). The round mostly found stale numbers and
misreadings: 5.2's "eight places" (seven), ERDALT's 72% weight share (misread), E.2's ERDALT criterion (356, not the
pilot's 381), "Authenticode signature" in §4 (now "certificate"; "signature" means only Δ). Tables 3 and 11 now use
Table 2's operation names.

Both ⚑ items were decided by the user's rules in session 118 and kept: D.1's one repeated sentence (one or two
repeated sentences in an appendix are fine, a whole paragraph is not) and 5.2's forward reference from Severi et al.
to 5.3 (kept because it helps). The user has the word count of every subsection against its budget (session 118's
status entry) and may ask for more cuts (the `cut-to-length` skill).

## 3. This session

The user reads the revised §4 and §5 section by section ("I like to do a full review, section-by-section"). Start from
their choice of cuts, if any, then follow their lead. For each passage they comment on:
- Answer questions first; find the passage's role before changing words (a structural complaint needs a structural
  answer).
- One fix at a time: show the exact old and new text, apply, and wait for their verdict.
- Record their reactions raw in `docs/writing-spec.md` (newest first), as close to their words as possible.

## 4. How the user reacts (sessions 111-118)

- Find a subsection's role first. Write from the role outward, tie it to the framework where the framework gives it
  meaning, and say what *we* do.
- Proportional fixes; varied sentence structure; a good colon stays, but not as a silver bullet. Plain words over odd
  phrasing.
- Don't oversell or undersell; no obvious statements; numbers only where they matter ("numerous" over "34").
- Explain an unclear rule in its own sentence with its reason.
- Few cross-references ("Try not to overwhelm the reader with too many forward/backward references"). Standard PE
  names stay (section table, data directory, debug directory entry, certificate table entry).
- 5.4's statement that the price is too large for most practical use is the user's decision (session 114).
- The two added operations (header growth, the entry write) are steps that factor an existing edit, said in one
  sentence (session 113); do not split them apart again.

## 5. Open items carried over (raise when the work touches them)

- The methodology reassessment (user, later).
- Deferred, low priority: an appendix showing the ERDALT port is faithful (register 5.7); do not start it.
- Not applied, do not re-propose unless the user raises them: session 109's two ⚑ cuts.
- The rebuttal's number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos
  et al. (`papers/tsingenopoulos2024train.pdf`), the closest work: an experimental comparison is the user's call;
  Giri et al.'s author names in `main.bib`.
- What §5 uses Proposition 1 for (content map (i)) and §2's closing sentence: deferred by the user.
- Not yet written or reviewed: abstract, introduction, discussion, ethics, open science (the introduction comes last).

## 6. At the end

`make`, `make check`, `texcount -1` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`), the changed passages read in the rendered PDF. Session entry at the
top of `docs/status.md` *Current state*; the user's reactions raw in `docs/writing-spec.md` (newest first); commit in
logical pieces. Archive this prompt under `docs/archive/` (list it in `docs/README.md`), then write the next one here,
self-contained.

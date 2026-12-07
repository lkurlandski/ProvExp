# Resume prompt (writing track): the user's paragraph-by-paragraph feedback on §4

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
pass (logs: `docs/reviews/2026-12-automated-round/`, `s4.md`, `s5.md`, `joint.md`). It mostly fixed stale numbers and
misreadings; "signature" now means only Δ ("certificate" for code signing), and Tables 3 and 11 use Table 2's
operation names. The two ⚑ items were decided by the user's rules and kept (D.1's one repeated sentence; 5.2's
forward reference from Severi et al. to 5.3, because it helps).

§5 was then cut toward 4,000 words: the user took the sixteen unflagged items (4,932 -> 4,628: lead 441, 5.1 830, 5.2
859, 5.3 1,473, 5.4 1,025) and deferred the rest: "We can take a more aggressive pass after my review." The deferred
items (four ⚑ sentences, nine whole passages, Claude recommending only *What the attacks reveal*) are listed at the end
of `s5.md`. §4 stands at 1,898 words (lead 264, 4.1 Extractor 431, 4.2 Threat Model 521, 4.3 Signature 424, 4.4
Population 258; mock 1,000, session-106 target 1,500).

## 3. This session: the user's paragraph-by-paragraph feedback on §4

The user reads §4 *Instantiating the Framework* (`manuscript/_e_instances.tex`) paragraph by paragraph, with
Appendix D where §4 points to it, and gives feedback; §5 follows in later sessions, then the aggressive cut. Open
the compiled PDF's §4 and the .tex side by side; do not pre-review or propose changes before the user speaks. For
each paragraph they comment on:
- Answer questions first; find the paragraph's role in the subsection before changing words (a structural complaint
  needs a structural answer, which may reach across paragraphs or into Appendix D).
- One fix at a time: show the exact old and new text, apply, and wait for their verdict.
- Record their reactions raw in `docs/writing-spec.md` (newest first), as close to their words as possible; read the
  newest entries there and §4's history in it (sessions 111-113) before the first fix.
- After a subsection is settled: `make`, `make check`, and commit (`Manuscript: §4 user review, ...`).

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

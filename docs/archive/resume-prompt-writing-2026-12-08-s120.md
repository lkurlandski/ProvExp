# Resume prompt (writing track): the user's paragraph-by-paragraph read of §5

Written 2026-12-08 (end of session 120; replaces session 119's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-08-s119.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
this prompt. Run on Opus. Use no subagents unless the user asks.

## 1. The project in brief

ProvExp is the user's dissertation research. Its subject is *sum-then-readout* feature extractors, the kind security
classifiers use: they find the pieces of the input (items), add up what each contributes (sums), and compute each
feature by a formula over a few totals (readouts). From the instrumented extractor the paper computes what an
attacker's edits do to the features: exactly for one edit (Proposition 1), as sound directions for a whole threat
model (Theorem 1, the *derived table*: for each feature, whether edits can raise it, lower it, both, or neither), and
from those, monotone detectors no edit in the threat model can evade (Corollary 1, in §5's lead). PE malware with
EMBER 2024 is the instance. The paper is `manuscript/*.tex` (ACM CCS format; `make` and `make check` in
`manuscript/`). Every number in §4, §5 and the appendices is the scale-up's. The experiments are wrapped up for now;
after the writing, the user reassesses (`PLAN.md`).

Compiled outline (`main.aux`, 2026-12-08; Tables 1-11): 1 Introduction (empty); 2 Background and Motivation; 3
Measuring Edits Across Feature Mappings (3.1-3.3); 4 Instantiating the Framework (4.1 Extractor, 4.2 Threat Model, 4.3
Signature, 4.4 Population); 5 Evaluation (5.1 Setup, 5.2 What Hand Analysis Misses, 5.3 What Observed Edits Miss, 5.4
What Robustness Costs); 6 Related Work; 7 Discussion (empty). Appendices A-G (D The EMBER Instance, D.1-D.3; E Attacks
and Defenses). Tables: 2 operations (4.2), 3 hand-table errors (5.2), 4 detectors (5.3/5.4), 6 changes to EMBER
(D.1), 8 side effects (D.2), 11 price (E.3). Definition 7 is *Threat models and directions*;
Proposition~\ref{prop:fw:sequences} compiles as *Proposition 2*. Check `main.aux` before naming any number.

## 2. Where things stand (session 120)

**§4 is approved** for this stage. The user's second read: "a significant improvement ... one round of feedback away
from ... an 'adequate' rough draft"; after two rounds of patches, "Both are approved! Great work!" (3523282, 0eb26c6).
§4 is 2,289 words (lead 288, 4.1 491, 4.2 472, 4.3 641, 4.4 397). A comment in 4.1 marks the overlay paragraph as a
candidate for Appendix D (the user's note; not now).

**§5 has had two automated sentence-level passes** ("be sure not to change the meaning"), and the user has not read it
paragraph by paragraph yet. Logs with every old/new pair: `docs/reviews/2026-12-automated-round/s5-revision.md`
(session 119) and `s5-revision-2.md` (session 120, 13 pairs from the §4 lessons: the three attacks numbered,
fragments folded, Table 4's caption without its colon chain, a repeated closer cut, 5.4's population-escape write
marked as "not one of our operations" so it agrees with 4.4). §5 is 4,716 words (lead 457, 5.1 828, 5.2 854, 5.3
1,517, 5.4 1,060).

Still open from the automated passes (raise them when the user's read reaches the passage; do not fix unprompted):
1. §5's lead says "a detector built from the derived table" before the Gimenez/Corollary 1 paragraph says how a
   table becomes a detector; reordering the lead's first two paragraphs would fix it (structural).
2. 5.2 *Why it errs*: the five facts are a semicolon list after a colon (a list colon the user accepts), but dense.
3. The deferred cuts of session 118 (end of `docs/reviews/2026-12-automated-round/s5.md`), *What the attacks reveal*
   among them.
(Resolved in session 120: GAMMA's LIEF sentence in 5.1 stands; the session-106 comment saying the body omits it was
stale and is updated.)

## 3. This session: the user's read of §5

The user reads §5 *Evaluation* (`manuscript/_f_evaluation.tex`) paragraph by paragraph and gives feedback. Do not
pre-review or propose changes before the user speaks. The method that worked for §4 (sessions 119-120):
- The user sends comments for a whole section or subsection at once, grouped by paragraph (e.g. "5.1.2"). Answer
  questions first; find the paragraph's role before changing words.
- Apply every patch, then show the new text per paragraph (the old where it helps) and the word counts per
  subsection against the start of the session (texcount -sub=subsection).
- On the next round the user comments only where there is room for improvement: apply the uncommented patches as
  they are, apply the fixes you are highly confident address a comment in full, and present only the rest.
- When the user gives exact wording, use it verbatim.
- About +100 words for a whole section was acceptable in §4's final round; more needs care.
- Record the reactions raw in `docs/writing-spec.md` (newest first), as close to their words as possible.
- After each approved round: `make`, `make check`, commit (`Manuscript: §5 user review, ...`).

## 4. How the user reacts (sessions 111-120)

Read the taste section of `.claude/skills/paper-prose/SKILL.md` (its paragraph on the §4 rounds is new) and the top
entries of `docs/writing-spec.md`. In short, what §4 showed (tendencies to watch, not rules):
- Short fragments dropped mid-paragraph ("We derive a table for each.", "Their capability is broad."): fold them into
  the sentence they belong to.
- Colons as a stand-in for "because" or a new sentence; a colon that introduces a definition or a short list is fine.
- Conclusions without their reasons; if the reason cannot be stated simply, a plain statement beats a weak motive.
- Passive or agentless phrasing ("This section makes", "The instrumented extractor records"): use "we".
- Objects that act ("the table lets a feature move"): fine in small doses, annoying as a habit.
- Hedging by judging other work ("the natural one", "none of them is the correct one"); state the neutral fact.
- Framing that takes one side (protection only) where the paper serves both attack and defense.
- Terms the reader has not met yet; too many forward and backward references.
- Praised: subsections opening on the framework piece they implement; "the first ... the second ..."; a worked
  example where the pace is too fast; a limitation's practical consequence stated where it appears.
- Fixes that use more words than the idea needs are noticed.
Earlier: find a subsection's role first and write from it outward; proportional fixes, no overcorrection; don't
oversell or undersell; numbers only where they matter; standard PE names stay; 5.4's "too large for most practical
use" is the user's decision.

## 5. Open items carried over (raise when the work touches them)

- After the user's read: the aggressive cut of §5 (deferred items at the end of `s5.md`), and a cut of §4.
- The user's larger concern: §4 must be well motivated as a prerequisite to §5 (fine for the rough draft).
- The methodology reassessment (user, later).
- Deferred, low priority: an appendix showing the ERDALT port is faithful; do not start it.
- Not applied, do not re-propose unless the user raises them: session 109's two ⚑ cuts.
- The rebuttal's number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos
  et al. (`papers/tsingenopoulos2024train.pdf`), the closest work: an experimental comparison is the user's call;
  Giri et al.'s author names in `main.bib`.
- What §5 uses Proposition 1 for, and §2's closing sentence: deferred by the user.
- Not yet written or reviewed: abstract, introduction, discussion, ethics, open science (the introduction comes last).

## 6. At the end

`make`, `make check`, `texcount` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`), the changed passages read in the rendered PDF. Session entry at the
top of `docs/status.md` *Current state*; the user's reactions raw in `docs/writing-spec.md`; commit in logical pieces.
Archive this prompt under `docs/archive/` (list it in `docs/README.md`), then write the next one here, self-contained.

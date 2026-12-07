# Resume prompt (writing track): the user's second read of §4, then §5

Written 2026-12-07 (end of session 119; replaces session 118's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-07-s118.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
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

Compiled outline (`main.aux`, 2026-12-07; Tables 1-11): 1 Introduction (empty); 2 Background and Motivation; 3
Measuring Edits Across Feature Mappings (3.1-3.3); 4 Instantiating the Framework (4.1 Extractor, 4.2 Threat Model, 4.3
Signature, 4.4 Population); 5 Evaluation (5.1 Setup, 5.2 What Hand Analysis Misses, 5.3 What Observed Edits Miss, 5.4
What Robustness Costs); 6 Related Work; 7 Discussion (empty). Appendices A-G (D The EMBER Instance, D.1-D.3; E Attacks
and Defenses). Tables: 2 operations (4.2), 3 hand-table errors (5.2), 4 detectors (5.3/5.4), 6 changes to EMBER
(D.1), 8 side effects (D.2), 11 price (E.3). Note: Proposition~\ref{prop:fw:sequences} compiles as *Proposition 2*.
Check `main.aux` before naming any number.

## 2. Where things stand (session 119)

The user read §4 paragraph by paragraph for the first time and gave detailed feedback (raw, three entries at the top
of `docs/writing-spec.md`; read them before anything else). In short: lead, 4.1, and 4.2 "not horrible" but far from
an adequate rough draft at the paragraph and sentence level; 4.3 and 4.4 "abysmal" at both. Lead, 4.1 and 4.2 were
revised in two rounds with the user (95ba3e7); the lead was accepted ("Good. No comments."). 4.3 and 4.4 were rebuilt
from the comments (2b5349f), and **the user has not read them yet**:
- 4.3: plain opening (what Theorem 1 needs: what edits can do to each kind of item); "the first source" (declared
  changes) and "the second source" (the sample's item tables, for the four overwrites and the entry write; also which
  sums each kind reaches; complete only if the sample is representative); the positions the parser reads to find
  other items (the signature then allows any change; single edits are *declined*); the three ways the signature
  could be wrong, each tied back to one of these, and one sentence of references.
- 4.4: two conditions, *complete* and *plain layout*, each with what it is and why; closure checked by experiment;
  the shares on the 2,000 test files, files left out not truncated, one pointer to §5.
§4 grew from 1,898 to 2,288 words (lead 287, Extractor 503, Threat Model 566, Signature 585, Population 347); the
user noticed the growth ("It feels like more than that"). A cut comes after the prose works.

The user also had an automated sentence-level pass run over §5 with the same feedback ("be sure not to change the
meaning"): `docs/reviews/2026-12-automated-round/s5-revision.md` has every old/new pair and five ⚑ items left for the
user (the lead uses "a detector built from the derived table" before saying how a table becomes one; 5.1 mentions
GAMMA's LIEF rebuild against a session-106 comment saying the body does not; Table 4's caption; 5.2's dense five-fact
list; the deferred cut items). §5 4,628 -> 4,710 words.

## 3. This session: the user's second read of §4, then §5

The user re-reads §4 *Instantiating the Framework* (`manuscript/_e_instances.tex`) paragraph by paragraph, the new
4.3 and 4.4 for the first time, and gives feedback; then §5 (`manuscript/_f_evaluation.tex`) the same way. Do not
pre-review or propose changes before the user speaks. The user allows grouping similar points and proposing several
patches at once. For each comment:
- Answer questions first; find the paragraph's role in the subsection before changing words.
- Apply the patches, show the exact new text (and the old where it helps), and report word counts honestly
  (texcount, per subsection, against the previous version).
- Record the reactions raw in `docs/writing-spec.md` (newest first), as close to their words as possible.
- After a subsection is settled: `make`, `make check`, and commit (`Manuscript: §4 user review, ...`).

## 4. How the user reacts (sessions 111-119)

What session 119's feedback showed about Claude's prose (tendencies to watch, not rules):
- Colons as a stand-in for "because", "for example", or a new sentence; the user accepts a colon that introduces a
  rule or a definition, and calls the habit of replacing em-dashes with colons "stupid".
- Objects or concepts that act ("the table lets a feature move", "items survive", "this marks the edge"): fine in
  small doses, annoying as a habit.
- Conclusions without their reasons (why the threat models split along these lines); paragraphs whose later
  sentences rely on setup the earlier ones never gave (4.3's three risks).
- Framework terms used in their everyday sense ("parts"); terms the reader has not met yet ("the detector", "the
  dataset", "population" before 4.4, Corollary 1 before §5); too many forward and backward references.
- Robotic or distant phrasing ("leaves to an instance", "fit the form", "sum of its own", "says nothing").
- Fixes that add words: make the reasoning explicit at the cheapest wording.
Earlier: find a subsection's role first and write from it outward, tied to the framework; proportional fixes, no
overcorrection (session 111: "You overcorrected like crazy"); don't oversell or undersell; numbers only where they
matter; standard PE names stay; 5.4's "too large for most practical use" is the user's decision; the two added
operations are one sentence of factoring.

The user's larger concern (session 119): the reader may not see why §4 exists in the broader research; it must be
well motivated as a prerequisite to §5. Fine for the current rough draft; keep it in mind.

## 5. Open items carried over (raise when the work touches them)

- The aggressive cut of §5 after the user's read (deferred items at the end of
  `docs/reviews/2026-12-automated-round/s5.md`); §4 will need one too.
- The methodology reassessment (user, later).
- Deferred, low priority: an appendix showing the ERDALT port is faithful; do not start it.
- Not applied, do not re-propose unless the user raises them: session 109's two ⚑ cuts.
- The rebuttal's number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos
  et al. (`papers/tsingenopoulos2024train.pdf`), the closest work: an experimental comparison is the user's call;
  Giri et al.'s author names in `main.bib`.
- What §5 uses Proposition 1 for, and §2's closing sentence: deferred by the user.
- Not yet written or reviewed: abstract, introduction, discussion, ethics, open science (the introduction comes last).

## 6. At the end

`make`, `make check`, `texcount -1` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`), the changed passages read in the rendered PDF. Session entry at the
top of `docs/status.md` *Current state*; the user's reactions raw in `docs/writing-spec.md`; commit in logical pieces.
Archive this prompt under `docs/archive/` (list it in `docs/README.md`), then write the next one here, self-contained.

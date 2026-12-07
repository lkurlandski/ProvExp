# Resume prompt (writing track): the automated round, §5's second half, then the joint pass

Written 2026-12-07 (end of session 117; replaces session 116's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-07-s116.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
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

## 2. Where things stand (session 117)

Before the user reads anything, each section gets one automated round (user, session 116): `security-paper-writing`
(content and claims), then `humanistic-paper-review` (prose), then a light `cut-to-length` (no word target, no verdict
round). Done so far, with logs in `docs/reviews/2026-12-automated-round/`:
- **§4 with Appendix D** (`s4.md`): all three steps. One ⚑ cut left for the user (D.1's section-size rewrite repeats
  4.1). Lesson: a step-1 "fix" split the entry write from header growth and so reopened the user's session-113
  decision (both added operations are steps that factor an existing edit, said in one sentence); it was reverted.
  Read the newest entries of `docs/writing-spec.md` *before* step 1, not only before the cut.
- **§5's first half** (`s5.md`): lead, 5.1, 5.4, E.1, E.3. Nothing left for the user.

## 3. This session

1. **§5's second half: 5.2 *What Hand Analysis Misses* and 5.3 *What Observed Edits Miss*, with E.2** (in
   `_f_evaluation.tex` from `\subsection{What Hand Analysis Misses}` to before `\subsection{What Robustness Costs}`,
   about 2,800 words; `_j3_attacks.tex`, E.2). Run the three steps in order, each on the text the previous one left:
   - Step 1, content: a reviewer's reading (over- or under-claiming, what rests on a check, missing scope, drift
     from §4's threat model and Table 4). Filter every finding (memory: distrust simulated reviews): quote the claim
     from the .tex, state the strongest rebuttal, classify it (wrong, outside the claim, real). Never reopen a
     decision in `CLAUDE.md`, `docs/decisions.md`, the content map (`docs/paper-mock.md`) or `docs/writing-spec.md`;
     never propose an experiment; list such items for the user. Verify every number touched against
     `artifacts/scaleup/` (copied here; the stores and binaries are not).
   - Step 2, prose: apply findings proportionally, each on its merits; no sweeps.
   - Step 3, light cut: exact old/new text, measured savings (the items-file method of the skill), apply only items
     that cost nothing on correctness or the reader; ⚑ items go to the log for the user. Never move body text to the
     appendix.
   Append to `s5.md`; commit per half or per step (`Manuscript: §5 automated round, ...`).
2. **The joint §4/§5 consistency pass**: terms (the operations' names as in Table 2 everywhere, Tables 8 and 11
   included; "signature" = Δ, "certificate" = code signing; standard PE names), each number stated once where the
   content map puts it, cross-references only where needed (the user: "Try not to overwhelm the reader with too many
   forward/backward references"), and §4's promises (4.3: 5.1 tests the signature; 4.4: 5.1 checks closure, 5.4
   measures files outside) kept by §5. Log in `docs/reviews/2026-12-automated-round/joint.md`.
3. Then tell the user the round is done: they read the revised text and the logs' "Left for the user" parts, and
   start their own section-by-section read.

## 4. How the user reacts (sessions 111-117)

- Find a subsection's role first; a structural complaint needs a structural answer. Write from the role outward, tie
  it to the framework where the framework gives it meaning, say what *we* do.
- Proportional fixes; varied sentence structure; a good colon stays, but not as a silver bullet. Plain words over odd
  phrasing.
- Don't oversell or undersell; no obvious statements; numbers only where they matter ("numerous" over "34").
- Explain an unclear rule in its own sentence with its reason.
- Few cross-references. Standard PE names stay (section table, data directory, debug directory entry, certificate
  table entry).
- 5.4's statement that the price is too large for most practical use is the user's decision (session 114).

## 5. Open items carried over (raise when the work touches them)

- The methodology reassessment (user, later).
- Deferred, low priority: an appendix showing the ERDALT port is faithful (register 5.7); do not start it.
- Not applied, do not re-propose unless the user raises them: session 109's two ⚑ cuts; session 117's D.1 ⚑ cut waits
  on the user.
- The rebuttal's number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos
  et al. (`papers/tsingenopoulos2024train.pdf`), the closest work, an experimental comparison is the user's call;
  Giri et al.'s author names in `main.bib`.
- What §5 uses Proposition 1 for (content map (i)) and §2's closing sentence: deferred by the user.
- Not in this round: abstract, introduction, discussion, ethics, open science.

## 6. At the end

`make`, `make check`, `texcount -1` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`), the changed passages read in the rendered PDF. Session entry at the
top of `docs/status.md` *Current state*; any user reactions raw in `docs/writing-spec.md` (newest first); commit in
logical pieces. Archive this prompt under `docs/archive/` (list it in `docs/README.md`), then write the next one here,
self-contained.

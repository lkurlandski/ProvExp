# Resume prompt (writing track): the user's read of the refactored §6, then §4's sums TODO

Written 2026-12-09 (end of session 124; replaces session 123's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-09-s123.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
this prompt. Run on Opus. Use no subagents unless the user asks.

## 1. The project in brief

ProvExp is the user's dissertation research. Its subject is *sum-then-readout* feature extractors, the kind security
classifiers use: they find the pieces of the input (items), add up what each contributes (sums), and compute each
feature by a formula over a few totals (readouts). From the instrumented extractor the paper computes what an
attacker's edits do to the features: exactly for one edit (Proposition 1), as sound directions for a whole threat
model (Theorem 1, Proposition 2 and the *derived table*: for each feature, whether edits can raise it, lower it, both,
or neither), and from those, monotone detectors no edit in the threat model can evade (Corollary 1). PE malware with
EMBER 2024 is the instance. The paper is `manuscript/*.tex` (ACM CCS format; `make` and `make check` in
`manuscript/`). Every number in §5, §6 and the appendices is the scale-up's. The experiments are wrapped up for now.
The paper reports findings; it is not a defense paper (decision 10 stands; never reopen the paper's direction unless
the user asks).

Compiled outline (`main.aux`, end of session 124): 1 Introduction (empty); 2 Background and Motivation; 3 Measuring
Edits Across Feature Mappings (3.1-3.3); 4 From Sound Directions to Robust Detectors (`_d2_detectors.tex`, 738 words;
Definition 11 *Monotone detector*, Corollary 1 *Robustness*; approved, one TODO); 5 Instantiating the Framework
(approved); **6 What Each Source of Directions Misses** (`_f_evaluation.tex`, 4,404 words: lead ~140; 6.1 Setup 1,037
with Table 3 *The detectors*; 6.2 What Hand Analysis Misses 849 with Table 4; 6.3 What Observed Edits Miss 1,433, with
subsubsections *Observed attacks* and *Trial*; 6.4 What the Guarantee Buys and Costs 942, with *Robustness* and
*Price*); 7 Related Work; 8 Discussion (empty); appendices (C proofs, D the EMBER details, E Attacks and Defenses,
mirroring §6). Check `main.aux` before naming any number.

## 2. What happened in session 124

§6 was planned again top-down (story, headings, paragraph plan, each approved by the user; record in
`docs/evaluation-note.md`, section 9) and refactored from its existing sentences (commit 8fc2681, plus the title).

- **Story.** §4 holds the method and what a wrong table costs, so §6 only asks, on EMBER: where does each source's
  table differ from the derived one, and do attacks get through the difference? Reading misses directions (6.2);
  learning from edits that were made misses the moves not made, and trial the contents not tried (6.3); the derived
  table misses nothing, and the price in detection is the finding (6.4; robustness is a short confirmation).
- **Applied.** Title *What Each Source of Directions Misses*. The lead and 6.4's opening no longer restate §4.
  **"The derived detector", unqualified, is the one on the sums for the full threat model**; a detector that reads
  EMBER's features is compared with the derived detector on the features (PV, trial); Table 3's derived rows are
  *Sums*, *Features*, *Sums (additions)* (Appendix E's per-attack table too), and its caption no longer repeats §4's
  two errors. Setup's last paragraph, *Checking the computation*, is now *Edits* (still last, as decision 10 and
  session 121 settled): it opens on the edits we made and ends with what they supply (6.2's witnesses, the trial).
  PV's hole states the 164 lowerable features before the attacks; trial's first paragraph is the table, its detection
  and what it leaves free, the second the attacks through those features. ERDALT and adversarial training unchanged.
  The 0.1% recoveries are cut from *Where the cost lies* (one operating point; 0.1% appears once, in *The price*).
- On the plan, the user asked Claude to review it carefully once more before proceeding; the second pass found that
  it had moved the checks to the front of Setup against settled decisions and imposed one paragraph order everywhere.
  Review your own proposals against `docs/decisions.md` before showing them.

## 3. This session: the user reads §6, then the revision process

The user has not read §6's Setup or 6.2-6.4 since session 121, and none of it since this refactor. Run the revision
process the user set in session 123: the user reads and makes small comments; Claude answers questions first, then
proposes each modification as exact old/new text; the user comments; Claude adjusts and applies. Before showing any
text, read it rendered (`pdftotext manuscript/main.pdf -`), as the user will.

Then settle **§4's sums TODO** (in `_d2_detectors.tex`, paragraph "Many features are two-sided only because of their
readout"): the user wanted to see where the sums come up in §6 before deciding how §4 presents training on them. They
now come up in Setup's *Detectors* (the derived detector is the one on the sums; its variants), Table 3, *No edit
evades* and *Where the guarantee holds* (both variants), and *Where the cost lies* ("Reading the sums instead of the
features recovers 1.5 points"). Since the sums detector is now §6's main derived detector, §4 should present training
on the sums as part of our construction rather than an aside; propose the wording as old/new text, keeping the user's
preferred original as the base.

Points to raise only where the read touches them:
- *Edits* (Setup) is about 190 words of checks; the proofs carry the weight, so it may shrink in the later cut.
- *Severi et al.'s hashed features* (6.2) concerns an attacker's choice, not a detector: the weakest fit, a candidate
  for the cut.
- Eight lines of `_f_evaluation.tex` run past 120 columns (they predate session 124); rewrap them when editing nearby.

## 4. How the user reacts (sessions 111-124)

Read the taste section of `.claude/skills/paper-prose/SKILL.md` and the top entries of `docs/writing-spec.md`.
Tendencies to watch (not rules):
- **Do the task asked.** A user's musing is not a task; never open with unrequested analysis of the paper's direction
  ("I'm disappointed. I never ask for you to re-evaluate the direction of the manuscript.").
- **Weigh structure before recommending**, and check settled decisions before proposing a move (session 124: the
  user had to ask for the second review that caught one).
- **Passive and agentless phrasing**; use "we" for what we did.
- **Unscoped claims** ("robust detectors can be built a million different ways; this is just our way").
- **Over-crediting**: cite, do not narrate who observed what.
- **Mouthfuls, indirect sentences, repetition**; "In this section, we ..." roadmaps in a short section. (§6's lead
  keeps "In this section, we build ...": the user's own wording from session 121.)
- **LLM-flavoured openers** ("The construction takes any direction table", "A defender need not derive the table");
  vague nouns standing for something said earlier.
- Weak transitions into formal statements: one sentence saying what comes, then the statement.
- Each paragraph needs a point the reader can name ("what does it communicate?").
- Praised: subsections opening on the framework piece they implement; worked examples where the pace is fast.
- When the user gives exact wording, use it (spell out abbreviations and contractions the paper does not use).

## 5. Open items (raise when the work touches them)

- The intro and discussion are empty; §2's closing sentence and what §6 uses Proposition 1 for are deferred.
- After §6's read: the cut of the evaluation (`docs/reviews/2026-12-automated-round/s5.md`, deferred items) and of §5
  (the instance; 5.1's overlay paragraph is a candidate for Appendix D); the rebuttal's number-free fixes R4, R5, R15,
  R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos et al. (closest work): an experimental
  comparison is the user's call. More benchmarked defenses may come later (decision 13: a row and an appendix
  paragraph each).
- The user's idea of re-encoding EMBER's features around the two-sided ones is recorded in PLAN.md; not this track.

## 6. At the end

`make`, `make check`, `texcount` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`). Session entry at the top of `docs/status.md` *Current state*;
the user's reactions raw in `docs/writing-spec.md`; decisions in `docs/decisions.md` and the evaluation note;
`pipeline/README.md`'s mapping if section or table titles change; commit in logical pieces. Archive this prompt under
`docs/archive/` (list it in `docs/README.md`), then write the next one here, self-contained.

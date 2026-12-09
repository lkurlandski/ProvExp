# Resume prompt (writing track): the user's read of §6.2-6.4, then §4's sums TODO

Written 2026-12-09 (end of session 125; replaces session 124's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-09-s124.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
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
The paper reports findings; it is not a defense paper (decision 10 stands; never reopen the paper's direction or §6's
structure unless the user asks for it outright).

Compiled outline (`main.aux`, end of session 125): 1 Introduction (empty); 2 Background and Motivation; 3 Measuring
Edits Across Feature Mappings; 4 From Sound Directions to Robust Detectors (`_d2_detectors.tex`; approved, one TODO);
5 Instantiating the Framework (approved); **6 Attacking Detectors Built from Each Source** (`_f_evaluation.tex`,
4,523 words: lead; 6.1 Setup with Table 3 *The detectors*, paragraphs *Dataset*, *Detectors*, *Attacks*, *Our edits*;
6.2 What Hand Analysis Misses with Table 4; 6.3 What Observed Edits Miss (*Observed attacks*, *Trial*); 6.4 What the
Guarantee Buys and Costs (*Robustness*, *Price*)); 7 Related Work; 8 Discussion (empty); appendices (C proofs, D the
EMBER details, E Attacks and Defenses). Check `main.aux` before naming any number.

## 2. What happened in session 125

The user read §6's title, lead and Setup ("not terrible", many comments). All were applied after two old/new rounds
("Please apply them all. I tire of this."): new title, lead rewritten (Claude's first redraft was "LLM slop"; the
accepted one is plain and concrete), a Setup lead, *Dataset* with file types and splits, *Detectors* in three
paragraphs, *Attacks* one paragraph per kind (black- or white-box stated), the evasion rules folded into *Attacks*,
*Edits* renamed *Our edits* with its purpose first. Mid-read the user wondered whether 6.2-6.4 ask questions
practitioners care about; Claude proposed a reframing and a 6.2 reorder and was rejected sharply ("more interested in
jumping around and burning tokens than really making good progress"). Raw reactions: top of `docs/writing-spec.md`.

## 3. This session: the user reads 6.2-6.4, then §4's sums TODO

Run the revision process: the user reads and comments; answer questions first (briefly, against the source and
`papers/`), then give old/new text grouped per comment; apply when approved. Keep rounds few: the user tired of
many. Read the rendered text (`pdftotext manuscript/main.pdf -`) before showing any. Write plainly; avoid tidy
parallel formulas, tricolons and abstract summaries (they read as "LLM slop").

Then settle **§4's sums TODO** (`_d2_detectors.tex`, paragraph "Many features are two-sided only because of their
readout"): the derived detector in §6 is now the one on the sums (Setup's *Detectors*, Table 3's *Sums* rows,
6.4's *No edit evades*, *Where the guarantee holds*, *Where the cost lies*), so §4 should present training on the
sums as part of our construction rather than an aside; propose old/new text keeping the user's original as the base.

Points to raise only where the read touches them: *Severi et al.'s hashed features* (6.2) is the weakest fit, a cut
candidate; a few lines of `_f_evaluation.tex` run past 120 columns, rewrap when editing nearby.

## 4. How the user reacts

Read the taste section of `.claude/skills/paper-prose/SKILL.md` and the top entries of `docs/writing-spec.md`.
Tendencies (not rules): do the task asked, and answer a wondering question in a few sentences rather than proposing a
restructure; passive and agentless phrasing; unscoped claims; over-crediting; mouthfuls and lists of sentences
without flow; LLM-flavoured openers; each paragraph needs a point; use the user's exact wording when given.

## 5. Open items

- Intro and discussion empty; §2's closing sentence deferred.
- After §6's read: the cut of the evaluation (`docs/reviews/2026-12-automated-round/s5.md`) and of §5; the rebuttal's
  number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos et al.:
  an experimental comparison is the user's call. More defenses may come (decision 13).

## 6. At the end

`make`, `make check`, `texcount` per changed file, every table present. Session entry at the top of
`docs/status.md` *Current state*; reactions raw in `docs/writing-spec.md`; decisions in `docs/decisions.md`;
`pipeline/README.md`'s mapping if titles change; commit in logical pieces. Archive this prompt under `docs/archive/`
(list it in `docs/README.md`), then write the next one here, self-contained.

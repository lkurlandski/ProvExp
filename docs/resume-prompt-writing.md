# Resume prompt (writing track): the user's re-read of §6's lead and Setup, then 6.2-6.4

Written 2026-12-10 (end of session 126; replaces session 125's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-09-s125.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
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

Compiled outline (end of session 126): 1 Introduction (empty); 2 Background and Motivation; 3 Measuring Edits Across
Feature Mappings; 4 From Sound Directions to Robust Detectors (`_d2_detectors.tex`; approved, one TODO); 5
Instantiating the Framework (approved); **6 Attacking Detectors Built from Each Source** (`_f_evaluation.tex`, 4,351
words: lead; 6.1 Setup, with paragraphs *Dataset*, *Detectors*, *Attack procedure*, *Attacks* and Table 3 *The
detectors*; 6.2 What Hand Analysis Misses with Table 4; 6.3 What Observed Edits Miss (*Observed attacks*, *Trial*);
6.4 What the Guarantee Buys and Costs (*Robustness*, *Price*)); 7 Related Work; 8 Discussion (empty); appendices (C
proofs, D the EMBER details, E Attacks and Defenses). Check `main.aux` before naming any number.

## 2. What happened in session 126

The user read §6's lead and Setup again, in two rounds, and was very unhappy: "Everytime we try to edit this section,
it feels like you just make it worse ... You repeatedly disregard my criticisms and make adjustments I didn't ask for."
The last version was accepted provisionally: "Okay, I'm going to accept this for now. I will re-read and provide
another round of feedback in a fresh session." It is applied and committed:

- **Lead:** what a defender must know, prior work's two ways against ours, the three findings enumerated in one
  sentence. Prior work by citation number, not by authors' names.
- **Setup's own lead and *Our edits* are deleted.** The checks' numbers are now in 5.3 (*Signature*), which announced
  the test; the edits' count opens 6.2's lead; 6.3's trial and Appendix E point to 6.2 for the edits.
- **Dataset:** session 125's text with file counts by type after the 4 MB rule (1.18M malware, 1.27M goodware, 85% of
  the corpus), how the evaluation set is drawn (at random, no detector involved, TLSH distance below 30), and that the
  attacks use its malware only (the benign files only measure what edits do).
- **Detectors:** grouped by source (hand analysis 1, observed edits 5, extractor 3, plus the unconstrained baseline).
  **Names: Derived-Sums, Derived-Features, Derived-Additions; never "the derived detector(s)"** (the user could not
  tell them apart). Renamed throughout §6 and Appendix E. Derived-Sums is what "the derived detector" meant.
- **Attack procedure** (new, before *Attacks*): the same 1,000 malware for every detector, attacked where it is
  detected; what counts as success. **Attacks:** one paragraph; toolkit, MAB-Malware, adaptive; Appendix E at the end.
- **Table 3:** the *Evaded* column (different denominators; the user: "that doesn't seem like a good methodology")
  became *Detected of 1,000, before / after* the attacks; rows and groups renamed.

The toolkit attacks on the expert set, missing when Setup was revised, were run in session 127: 0 of 161 evaded.
Appendix E's per-attack table has the row, 6.2 says that our runs confirm Gimenez et al.'s report, and Table 3 is
unchanged. The expert set now faces the same toolkit and MAB-Malware attacks as every detector; only its adaptive
attack differs (renames and the DOS stub, the only edits that can lower its features).

## 3. This session

1. **Wait for the user's comments on the lead and Setup**, and work through them. Do not propose changes first.
2. Then their read of **6.2-6.4** (not read since the refactor; only names, references and 6.2's lead changed).
3. Then **§4's sums TODO** (`_d2_detectors.tex`, paragraph "Many features are two-sided only because of their
   readout"): Derived-Sums is our main detector in §6, so §4 should present training on the sums as part of our
   construction rather than an aside; propose old/new text with the user's original as the base.

Raise only where the read touches it: *Severi et al.'s hashed features* (6.2) is the weakest fit, a cut candidate.

## 4. How to handle the comments (what went wrong in session 126)

- **Edit the current text; do not rewrite it.** Claude answered comments on *Dataset* and *Detectors* with new
  paragraphs and the user rejected both ("I didn't ask you to completely rewrite the paragraph ... demonstrably
  worse. Revert"). Start from the sentences on the page, change what each comment names, and bold what changed.
- **Go through every comment and check it is answered**, including those repeated from earlier rounds ("I feel like a
  broken record"). Where a comment is a question, the text failed there: answer it, and fix the text.
- Keep the paragraphs full: splitting *Detectors* into six of three sentences or fewer was "horrible". One paragraph
  per idea, and sentences that carry on from one another; if a lead's points cannot flow, enumerate them explicitly.
- Check facts (counts, what was run) before drafting; report a gap plainly rather than explain around it in the text.
- When the user leaves a choice to Claude ("ultimately your call"), choose and say so.
- Read the rendered text (`pdftotext manuscript/main.pdf -`) before showing any. Few rounds.
- Standing tendencies: the taste section of `.claude/skills/paper-prose/SKILL.md`, the top entries of
  `docs/writing-spec.md`. Plain prose, no fragments ("They are black-box."), no obvious statements ("with one seed"),
  no constant "Gimenez et al.", one name per thing.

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

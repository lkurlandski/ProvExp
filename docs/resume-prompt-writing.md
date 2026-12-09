# Resume prompt (writing track): plan the evaluation (§6) again, then refactor it

Written 2026-12-09 (end of session 123; replaces session 122's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-09-s122.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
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
The paper reports findings; it is not a defense paper (decision 10 stands; do not reopen the paper's direction).

Compiled outline (`main.aux`, end of session 123): 1 Introduction (empty); 2 Background and Motivation; 3 Measuring
Edits Across Feature Mappings (3.1-3.3); **4 From Sound Directions to Robust Detectors** (new, `_d2_detectors.tex`,
738 words; Definition 11 *Monotone detector*, Corollary 1 *Robustness*); 5 Instantiating the Framework (5.1 Extractor,
5.2 Threat Model with Table 2, 5.3 Signature, 5.4 Population; approved); **6 Testing Each Source of Directions**
(`_f_evaluation.tex`, 4,699 words: lead, 6.1 Setup with Table 3 *The detectors*, 6.2 What Hand Analysis Misses with
Table 4, 6.3 What Observed Edits Miss with subsubsections *Observed attacks* and *Trial*, 6.4 What the Guarantee Buys
and Costs with *Robustness* and *Price*); 7 Related Work; 8 Discussion (empty); appendices (C proofs, D the EMBER
details, E Attacks and Defenses, mirroring §6). Check `main.aux` before naming any number.

## 2. What happened in session 123

Corollary 1 moved out of the evaluation into a section of its own, **between §3 and §4** (decision 14 holds the
reasons: nearly all of it rests on §2-§3 alone, §5 already speaks of robust detectors, the evaluation leans on §5's
concrete operations and population, the framework stays format-free). §4's paragraphs: a bridge from Proposition 2
and the monotonicity argument (Incer et al., Gimenez et al.); Definition 11 and Corollary 1; a plain restatement and
the proof note; our construction (monotone constraints per direction, *two-sided* features dropped, defined here);
features or sums (**a TODO in the .tex**: the user prefers the current wording until they see where the sums come up
in §6); the three sources' tables, ending "the sources can be compared through their tables"; what a wrong table
costs (missed direction: evaded; over-cautious: detection lost; the derived detector's loss is the price of the
guarantee). The user read it ("This is really good. I'm very happy.") and one revision round was applied (comments
verbatim at the top of `docs/writing-spec.md`).

In §6 only what the move forced changed: the lead now opens "Section 4 showed that a detector built from a direction
table is evaded where the table misses a direction and detects less where it constrains features no edit moves", then
the findings, unchanged; Setup's *Detectors* says the derived detectors are "built from the derived table as Section 4
describes"; 6.4 opens with one sentence on the guarantee and its price. Nothing else in §6 has been reworked.

## 3. This session: plan §6 again, then refactor

The user: "We'll probably need to plan the section again, then refactor existing sentences where possible to
implement the plan." Use the top-down process of session 121, each step shown to the user before the next:
1. **The story** of §6 now that §4 carries the method: what question §6 answers, what each subsection shows, in a few
   sentences. Start from the evaluation note (`docs/evaluation-note.md`, sections 6-8) and decisions 10, 13, 14 in
   `docs/decisions.md`; read all of `_f_evaluation.tex`, the new `_d2_detectors.tex`, and Appendix E
   (`_j3_attacks.tex`) first.
2. **The headings**, including §6's own title (open: "too vague and largely uninteresting", user; earlier candidates
   *What Each Source of Directions Misses*, *Hand-Made Versus Derived Directions*; decide with the story).
3. **A paragraph plan**, one line per paragraph, marking which existing sentences each paragraph reuses.
4. After approval, **refactor existing sentences** to the plan (move and rework rather than redraft), then `make`,
   `make check`, word counts per subsection.

Then the revision process the user asked for in session 123: Claude proposes modifications as exact old/new text, the
user makes small comments, Claude adjusts and applies.

Points the plan must settle (raise them where the plan touches them):
- **The sums.** Where §6 uses them: Setup's derived detectors ("one for the same threat model on the sums"), Table 3's
  "Monotone, sums" rows, and 6.4 *Where the cost lies* ("Reading the sums instead of the features recovers 1.5
  points"). Once the user has seen these, settle how §4 presents training on the sums and resolve the TODO there.
- **Repetition with §4.** The lead's first sentence and 6.4's opening sentence restate §4's last paragraph; Setup's
  detector list partly restates §4's sources paragraph (PV, the expert set). Say each thing once.
- **Setup's order and weight**: *Dataset*, *Detectors* (with Table 3), *Attacks*, *Counting evasions*, *Checking the
  computation*. Whether the checks belong in Setup at all is a fair question for the plan.
- Unread by the user since session 121's refactor: Setup and 6.2-6.4. 6.2 *Why it errs* explains only the overlay rule
  in full. 6.4 *Where the cost lies* reports numbers at 0.1% next to 1% (check against the one-operating-point
  decision: 1% in the body, 0.1% once in *The price*).

## 4. How the user reacts (sessions 111-123)

Read the taste section of `.claude/skills/paper-prose/SKILL.md` and the top entries of `docs/writing-spec.md`.
Tendencies to watch (not rules):
- **Do the task asked.** Session 123 opened with an unrequested analysis of whether to reframe the paper as a defense
  paper ("I'm disappointed. I never ask for you to re-evaluate the direction of the manuscript."). A user's musing is
  not a task.
- **Weigh structural choices before recommending.** On placement, Claude first backed the user's lean without
  analysis ("you didn't carefully evaluate the placement"); the second answer, built on what the section depends on and
  what depends on it, was accepted. Do this for §6's structure too.
- **Passive and agentless phrasing**; use "we" for what we did.
- **Unscoped claims** ("robust detectors can be built a million different ways; this is just our way").
- **Over-crediting**: cite, do not narrate who observed what.
- **Mouthfuls, indirect sentences, repetition**: "A detector decides by its score" ("says nothing substantial");
  "In this section, we ..." roadmaps in a short section ("the section can just do what it needs to do").
- **LLM-flavoured openers**: "The construction takes any direction table" ("a whiff of LLM-speech"), "A defender need
  not derive the table." Vague nouns standing for something said earlier ("The construction" was "confusing").
- Weak transitions into formal statements: one sentence saying what comes, then the statement ("as stated below").
- Each paragraph needs a point the reader can name ("what does it communicate?").
- Praised: subsections opening on the framework piece they implement; worked examples where the pace is fast.
- When the user gives exact wording, use it (spell out abbreviations and contractions the paper does not use).

## 5. Open items (raise when the work touches them)

- The intro and discussion are empty; §2's closing sentence (references updated in session 123, wording still for the
  end-to-end pass) and what §6 uses Proposition 1 for are deferred.
- After §6: the cut of the evaluation (`docs/reviews/2026-12-automated-round/s5.md`, deferred items) and of §5 (the
  instance; 5.1's overlay paragraph is a candidate for Appendix D); the rebuttal's number-free fixes R4, R5, R15, R21
  (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos et al. (closest work): an experimental
  comparison is the user's call. More benchmarked defenses may come later (decision 13: a row and an appendix
  paragraph each).
- The user's idea of re-encoding EMBER's features around the two-sided ones is recorded in PLAN.md; not this track.

## 6. At the end

`make`, `make check`, `texcount` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`). Session entry at the top of `docs/status.md` *Current state*;
the user's reactions raw in `docs/writing-spec.md`; decisions in `docs/decisions.md` and the evaluation note;
`pipeline/README.md`'s mapping if section or table numbers change; commit in logical pieces. Archive this prompt under
`docs/archive/` (list it in `docs/README.md`), then write the next one here, self-contained.

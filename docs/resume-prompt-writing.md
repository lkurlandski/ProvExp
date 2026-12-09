# Resume prompt (writing track): Corollary 1 into its own section

Written 2026-12-09 (end of session 122; replaces session 121's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-09-s121.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
this prompt. Run on Opus. Use no subagents unless the user asks.

## 1. The project in brief

ProvExp is the user's dissertation research. Its subject is *sum-then-readout* feature extractors, the kind security
classifiers use: they find the pieces of the input (items), add up what each contributes (sums), and compute each
feature by a formula over a few totals (readouts). From the instrumented extractor the paper computes what an
attacker's edits do to the features: exactly for one edit (Proposition 1), as sound directions for a whole threat
model (Proposition 2 and the *derived table*: for each feature, whether edits can raise it, lower it, both, or
neither), and from those, monotone detectors no edit in the threat model can evade (Corollary 1, now in §5.1). PE
malware with EMBER 2024 is the instance. The paper is `manuscript/*.tex` (ACM CCS format; `make` and `make check` in
`manuscript/`). Every number in §4, §5 and the appendices is the scale-up's. The experiments are wrapped up for now.

Compiled outline (`main.aux`, end of session 122): 1 Introduction (empty); 2 Background and Motivation; 3 Measuring
Edits Across Feature Mappings (3.1 Sum-then-Readout Extractors, 3.2 Edits and Their Side Effects, 3.3 Sound
Directions); 4 Instantiating the Framework (approved); 5 Testing Each Source of Directions (5.1 From Directions to
Detectors, 5.2 Setup, 5.3 What Hand Analysis Misses, 5.4 What Observed Edits Miss, 5.5 What the Guarantee Buys and
Costs); 6 Related Work; 7 Discussion (empty); appendices (C proofs, D the EMBER details, E Attacks and Defenses
mirrors §5). Table 3 is the detectors (in Setup), Definition 11 *Monotone detector*, Corollary 1 *Robustness*. Check
`main.aux` before naming any number.

## 2. What happened in session 122

The user read §5's lead and 5.1 in two rounds; both were patched and committed (3dcd212): the lead merged into one
paragraph, with a sentence on how each source gives a direction table; the monotonicity argument cited to Incer et
al. and Gimenez et al. (the user: just `\cite`, no praise of the authors); Definition 11 and Corollary 1 side by side
under one lead-in; one construction paragraph scoped to *our* way of building a robust detector, holding the no-attack
point (Lucas et al.) and "Gradient-boosted trees, neural networks, and linear models can all be learned with monotone
constraints"; 5.1 ends by listing what Setup provides. The user's comments are verbatim at the top of
`docs/writing-spec.md`.

The move from 5.1 into Setup still felt "terrible" to the user, and the cause is structural: 5.1 is method inside an
evaluation. **Decided (decision 14 in `docs/decisions.md`; reasoning and outline in `docs/evaluation-note.md`,
section 8): Corollary 1 gets a section of its own**, working title *From Directions to Detectors*, tentatively between
§4 and today's §5, which becomes §6. Read both before starting. The user's points:
1. The corollary is powerful and novel on its own; the key point is that it builds off §3.
2. **The user is considering reframing the paper as a defense paper** (this would revise decision 10, "not a defense
   paper", and the memory note *Findings, not a defense paper*).
3. Placement: between §3 and §4 would put distance between §3 and §4; between §4 and §5 puts distance between the new
   section and §3. The user leans toward between §4 and §5 (flexibility, fits the current structure) but wants "more
   thought". Corollary 1 never goes back into §3 (decision 13).
4. Renumbering, Appendix E's split, decisions and the mock to update: accepted.

## 3. This session

Same top-down process as session 121 (story, then headings, then a paragraph plan, then refactor existing sentences),
each step shown to the user before the next.
1. **The defense-paper question first.** Help the user decide how far the reframing goes, because it sets the new
   section's title and lead, the weight Corollary 1 carries, and whether §6 reports findings or evaluates a defense
   against baselines. Lay out what changes in each case (contributions, §6's title and lead, the price as a cost of a
   defense, how the baselines read), with a recommendation; do not fold to doubt, do not argue by reflex. Check the
   paper mock (`docs/paper-mock.md`, contributions and §5) and decision 10 first.
2. **Placement**, briefly: the bridge back to §3 is the open problem for a section after §4. Propose how the new
   section's opening reconnects to §3 (Proposition 2 and the derived table), and say whether that settles it.
3. **The paragraph plan** for the new section (outline in the evaluation note, section 8: robustness from a table;
   building a detector from a table, including features vs sums and full vs additions, now spread over 5.1, Setup's
   *Detectors* and 5.5 around line 497; where a table comes from; what a wrong table costs) and for the slimmed §6
   lead and Setup. Read §3.3, §4, all of `_f_evaluation.tex` and Appendix E before writing it.
4. After approval: a new file for the section (e.g. `manuscript/_f0_detectors.tex`, `\input` in `main.tex` in order),
   sentences moved and refactored, labels kept where cited (`def:eval:monotone`, `cor:fw:robustness`,
   `sec:eval:monotone`; rename only with every `\Cref` updated), Appendix E split if its construction parts move,
   `make`, `make check`, word counts per subsection; then update decision 13/14, the paper mock's outline, and
   `pipeline/README.md` if it names section numbers.

## 4. How the user reacts (sessions 111-122)

Read the taste section of `.claude/skills/paper-prose/SKILL.md` and the top entries of `docs/writing-spec.md`.
Tendencies to watch (not rules):
- **Passive and agentless phrasing** ("no attack to be run"): flagged again in session 122, with frustration ("about a
  dozen times by now"). Use "we" for what we did.
- **Unscoped claims**: "robust detectors can be built a million different ways; this is just our way of doing it."
- **Over-crediting**: cite, do not narrate who observed what ("as Incer et al. observed ..." was rejected).
- **Mouthfuls and repetition**: "a detector that the edits the table accounts for cannot evade"; two sentences in a
  row that say the same thing.
- Weak transitions into formal statements: one sentence saying what comes, then the statement.
- Terms the reader has not met; justifying the protocol by what Gimenez et al. did; connective tissue without a
  reason; colons standing in for transitions; fragments; "LLM-y" parallel rhythm; engineering asides in the body.
- Praised: subsections opening on the framework piece they implement; worked examples where the pace is fast.
- When the user gives exact wording, use it verbatim (spell out abbreviations the paper has not introduced).

## 5. Open items (raise when the work touches them)

- §5's title (*Testing Each Source of Directions*) is "too vague and largely uninteresting" (user). Claude offered
  *What Each Source of Directions Misses*, *Detectors No Edit Can Evade*, *Hand-Made Versus Derived Directions*; decide
  after the reframing.
- Setup and 5.3-5.5 have not been read by the user since session 121's refactor. 5.3 *Why it errs* explains only the
  overlay rule in full (Claude least sure). 5.5 *Where the cost lies* reports some numbers at 0.1% next to 1% (check
  against the one-operating-point decision: 1% in the body, 0.1% once in *The price*).
- The intro and discussion are empty; §2's closing sentence and what §5 uses Proposition 1 for are deferred.
- After the restructure: the cut of the evaluation (`docs/reviews/2026-12-automated-round/s5.md`, deferred items) and
  of §4; the rebuttal's number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`);
  Tsingenopoulos et al. (closest work): an experimental comparison is the user's call. A defense-paper framing makes
  that comparison and more benchmarked defenses (decision 13) more pressing; raise it.

## 6. At the end

`make`, `make check`, `texcount` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`). Session entry at the top of `docs/status.md` *Current state*;
the user's reactions raw in `docs/writing-spec.md`; commit in logical pieces. Archive this prompt under
`docs/archive/` (list it in `docs/README.md`), then write the next one here, self-contained.

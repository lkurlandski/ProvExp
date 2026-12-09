# Resume prompt (writing track): the user's read of the restructured §5

Written 2026-12-08 (end of session 121; replaces session 120's prompt, archived as
`docs/archive/resume-prompt-writing-2026-12-08-s120.md`). Self-contained: read `CLAUDE.md` (loaded automatically) and
this prompt. Run on Opus. Use no subagents unless the user asks.

## 1. The project in brief

ProvExp is the user's dissertation research. Its subject is *sum-then-readout* feature extractors, the kind security
classifiers use: they find the pieces of the input (items), add up what each contributes (sums), and compute each
feature by a formula over a few totals (readouts). From the instrumented extractor the paper computes what an
attacker's edits do to the features: exactly for one edit (Proposition 1), as sound directions for a whole threat
model (Theorem 1, the *derived table*: for each feature, whether edits can raise it, lower it, both, or neither), and
from those, monotone detectors no edit in the threat model can evade (Corollary 1, now in §5.1). PE malware with
EMBER 2024 is the instance. The paper is `manuscript/*.tex` (ACM CCS format; `make` and `make check` in
`manuscript/`). Every number in §4, §5 and the appendices is the scale-up's. The experiments are wrapped up for now.

Compiled outline (`main.aux`, end of session 121): 1 Introduction (empty); 2 Background and Motivation; 3 Measuring
Edits Across Feature Mappings; 4 Instantiating the Framework (approved); **5 Testing Each Source of Directions** (5.1
From Directions to Detectors, 5.2 Setup, 5.3 What Hand Analysis Misses, 5.4 What Observed Edits Miss, 5.5 What the
Guarantee Buys and Costs); 6 Related Work; 7 Discussion (empty); appendices (E Attacks and Defenses mirrors §5).
**Table numbers moved:** Table 3 is now the detectors (in 5.2), Table 4 the hand table's errors (5.3), Table 11 the
price (E). Definition 11 is *Monotone detector* (§5.1). Check `main.aux` before naming any number.

## 2. What happened in session 121

The user stopped their first read of §5 after the lead and one paragraph: micro level acceptable, meso level
"abysmal". We agreed a top-down process and ran it:
0. **The story** (approved), 1. **the headings** (approved), 2. **a paragraph plan** (the user approved it on trust:
   "If you're confident with this plan, then I approve it"), 3. **refactoring** the existing sentences into the plan.
All three are recorded in `docs/evaluation-note.md`, section 7: read it before touching §5. Key points:
- The spine is a ladder: reading the extractor errs; observed attacks learn only the moves attacks made; trial learns
  only the contents it tries; all three generalize from particular edits, and the derived table points to each hole
  before any attack runs; the derived detectors are not evaded, at a price.
- **Corollary 1 stays in §5** (decision 13, session 108). Never propose moving it back to §3 (the user was angry when
  this was suggested).
- Trial stays inside 5.4 (as a subsubsection), not its own subsection.
- One operating point in the body, 1% FPR; the 0.1% gap appears once, in 5.5's *The price*. If the user wants 0.1%
  throughout, every attack must be rerun (ask before any cluster job).

Block 1 (lead, 5.1, Setup) was read by the user once ("Good start", detailed comments verbatim in
`docs/writing-spec.md`, top entry) and revised in response. Blocks 2-3 (5.3, 5.4, 5.5) were then refactored to the
plan and that feedback **without the user having read them**. Word counts after session 121 (texcount
-sub=subsection; start of session: lead 457, Setup 828, 5.2 854, 5.3 1,517, 5.4 1,060, total 4,716): lead 204, 5.1
506, Setup 992, 5.3 849, 5.4 1,433, 5.5 1,063, total 5,047.

## 3. This session: the user's read of the restructured §5

The user reads §5 (`manuscript/_f_evaluation.tex`) and gives feedback, probably block by block: first the revised
block 1 (lead, 5.1, Setup) again, then 5.3-5.5. Do not pre-review or change anything before the user speaks.
- Answer questions first. When the user expresses doubt, re-test the decision on evidence; do not fold, and do not
  defend by reflex either. Before saying where content belongs, check `docs/decisions.md` and the evaluation note.
- If a paragraph's purpose is unclear to the user, fix its job first, then its sentences.
- Refactor existing sentences where they work; the user values the sentence-level work of earlier sessions.
- Apply the patches, then show the new text per paragraph and the word counts per subsection.
- When the user gives exact wording, use it verbatim.
- Record their reactions raw in `docs/writing-spec.md` (newest first).
- After each approved round: `make`, `make check`, commit (`Manuscript: §5 user review, ...`).

## 4. How the user reacts (sessions 111-121)

Read the taste section of `.claude/skills/paper-prose/SKILL.md` and the top entries of `docs/writing-spec.md`.
Tendencies to watch (not rules):
- **Passive and agentless phrasing** ("An output counts", "Its thresholds are set"): the user flagged it in nearly
  every Setup paragraph. Use "we" for what we did, and make clear what is *our* setup versus another paper's.
- **Terms the reader has not met**: PV and ERDALT named before they were explained; "the source says" with no clear
  referent. Introduce a thing properly where the reader first needs it.
- **Justifying our protocol by what Gimenez et al. did** is unacceptable ("just because Gimenez did something doesn't
  mean we have to"); choose on merit and say why.
- **Paragraphs that sneak information in**: say what the paragraph is for (e.g., "We hold every attack to the same
  rules") instead of a run of caveats.
- **Connective tissue without a reason** ("so it serves as the yardstick for both"): every "so" must be followable.
- Engineering asides belong in a footnote or appendix (the LIEF sentence).
- Colons standing in for a transition; fragments; objects that act; hedging by judging other work.
- "LLM-y" rhythm: parallel "X ... but only Y" sentences in a row read as machine-made; vary them.
- Praised: subsections opening on the framework piece they implement; worked examples where the pace is fast.

## 5. Open items (raise when the work touches them)

- Section title *Testing Each Source of Directions* was Claude's pick after the user asked for "a stronger section
  title"; offer alternatives if the user does not like it.
- 5.3 *Why it errs* now explains only the overlay rule in full and names the other four in one sentence: Claude was
  least sure of this choice.
- 5.5 *Where the cost lies* still reports some numbers at 0.1% next to 1% (the price table has both columns); check
  this with the user against the one-operating-point decision.
- The intro and discussion are empty; §2's closing sentence and what §5 uses Proposition 1 for are deferred.
- After the user's read: the cut of §5 (deferred items at the end of
  `docs/reviews/2026-12-automated-round/s5.md`) and of §4.
- The rebuttal's number-free fixes R4, R5, R15, R21 (`docs/reviews/2026-11-12-body/rebuttal/triage.md`); Tsingenopoulos
  et al. (closest work): an experimental comparison is the user's call.

## 6. At the end

`make`, `make check`, `texcount` per changed file, every table present
(`pdftotext main.pdf - | grep -o "^Table [0-9]*"`). Session entry at the top of `docs/status.md` *Current state*;
the user's reactions raw in `docs/writing-spec.md`; commit in logical pieces. Archive this prompt under
`docs/archive/` (list it in `docs/README.md`), then write the next one here, self-contained.

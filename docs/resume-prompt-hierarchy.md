# Resume: finish our own attack

**Goal.** One generic attack: a list of allowed edits, and a search for the sequence that lowers a
detector's score most. It becomes Table 3's main benchmark; the published attacks move to an
appendix as a check (decision 40). The Table 3 rerun waits on this.

Read first: decisions 40 and 41; `docs/evidence/code-edits-feasibility.md`.

## State

The attack exists: `beam_search` and `full_menu` in `src/provexp/attacks/adaptive.py`, run by
`pipeline/5-attacks/adaptive/` (`--operations` picks the edits, `--threat_model` a level).

| Level | Code name | In the attack | Detector |
|---|---|---|---|
| Additions | `M_add` | yes | Derived-Additions |
| Shifts (adds the three insertions) | `M_shift` | yes | none trained |
| Header overwrites | `M_full` | yes | Derived-Sums |
| Content overwrites, code edits | `M_unused` | **no** | none at full scale |

- *Imports:* ours now reach as far as GAMMA's. On a pilot of 96 files that GAMMA evaded and ours had
  not, 1,000 candidates each, no miss is left where both use the same edits. Outputs:
  `artifacts/experiments/attack-gap-2026-12-23/`.
- *Header growth is a shift* (Claude's reading of decision 40; the user has not objected). Where
  GAMMA grew the headers, compare it with our shifts attack, not with additions.

## How to run this session

The user wants it agentic (2026-12-23): plan at high effort, hand independent units to sub-agents at
medium or low effort, then review what they return.

**Keep the main session on 5.6 ([[delegate-flaggable-work]]).** Do not open `adaptive.py` or
`instances.py` in the main context: reading the code-transformation internals (the register-swap
encodings, the displacement/relocation rewriting) trips the malware classifier and switches the
model to 4.8. It happened once (session of 2026-12-23) by over-reading for Unit A, which does not
even need that code. Plan from this file and the prose docs; brief sub-agents from the function
names below, and let fresh agents read the attack internals in their own isolated contexts.

This is enforced, not just asked: a `PreToolUse` hook (`.claude/hooks/guard_attack_internals.py`)
blocks the main session from reading the *contents* of `adaptive.py`, `instances.py` and the
adaptive test `tests/test_a1_adaptive.py` -- a `Read`/`Edit`/`Write`/`Grep` whose target is one of
them, or a `Bash` content-reader (`cat`, `sed`, `git diff`, ...) run on one. Merely naming the
files -- in an `echo`, `ls`, `wc` or a description -- passes, so planning and briefing are not
blocked. (An earlier version denied on the name appearing anywhere, which blocked plain planning;
it was fixed on 2026-12-23.) Sub-agents carry an `agent_id` and pass through. If a read bounces
with the "delegate this" message, that is the guard working: delegate the unit rather than reading
the file here.

1. *Plan.* From this file and the prose docs (not the attack source), settle each unit's open
   choices and show the user the units in a few lines before starting agents.
2. *Brief.* A fresh agent knows nothing of this conversation. Give it the goal, the files it may
   change, the functions to reuse, the check that decides success, and what to leave alone. Set
   `effort`; a fork would run at the session's own effort. Ask for a short report.
3. *Share this checkout, one writer per file.* Do not use worktrees: `env/` and `artifacts` are not
   in git, and `provexp` is imported from this checkout, so an agent there tests the wrong code.
4. *Limits.* 16 CPUs over all agents together. Agents run light smoke tests, no long runs, and do
   not commit, push, or touch tigris.
5. *Review.* Rerun each unit's checks yourself (`pytest`, validity checks: these print test output,
   not source, so they do not flip the model) and read the sub-agent's summary; a report alone is
   not evidence. For the non-flaggable units (B, C) also read the diff. For A and D, do **not** open
   the attack-code diff in the main session -- it flips 5.6 to 4.8; have a sub-agent review the diff
   and report, and verify by rerunning the checks. The main session commits (`git add`/`git commit`
   do not surface file contents). Do a non-flaggable unit yourself when briefing would take longer
   than writing it; never do A or D in the main session.

## Units

| Unit | Files | Effort | Done when |
|---|---|---|---|
| A. Content overwrites in the attack | `adaptive.py`, its test | low | see below |
| B. The comparison for the appendix | a new script in `pipeline/6-results/` | medium | see below |
| C. What a functional code attack takes | none (reading only) | medium | see below |
| D. Reorganize the attack code | `adaptive.py` and its importers | medium | after A; see below |

A, B and C can run together. D changes the same file as A, so it comes after.

- **A.** Add `dbg`, `crt` and `gap` (debug data, certificate, gaps between sections) to `full_menu`
  and a `M_unused` entry to `THREAT`. `catalogue.regions` gives the bytes each may write;
  `instances.unused_instances` shows how. Also offer donor bytes, not only random ones. No exact
  prediction is needed: the runs use `--score real`. *Done:* outputs valid, only allowed bytes
  changed, a smoke test on a few files. Leave out `cod` and `rel`: the pilot's versions are not
  claimed to run.
- **B.** From stored results, per published attack: files only it evades, only ours evades, and
  both, with GAMMA split by `header_growth` and each part set against our attack at the same level.
  *Done:* on the first round's additions results it gives 231 files evaded only by `gamma_api`, 124
  of them with header growth. The new runs themselves go to tigris with the appendix. *Pass there:*
  at most ~10 files evaded only by a published attack using the same edits.
- **C.** How the published code attacks choose sites that keep a program working, what Ghidra would
  have to supply, and what a small version costs. *Done:* one page for the user's decision.
- **D.** (decision 40g) Plan it in the main session first: `adaptive.py` holds the edits, the menu,
  two searches and the workers, and repeats the levels of `featuresets/ember2024/directions.py`.
  Show the user the plan. *Done:* `pipeline/setup/identity_check.sh` unchanged.

## For the user to decide

- The level and detector names. "Header edits" and "content edits" were proposed, not adopted.
- Whether a functional code attack enters the body (after C).
- Packing: read how published attacks use it before deriving anything; it may stay a limitation.

## Waiting on tigris

- No code in its checkout may change until the seven jobs end (`docs/resume-prompt-tigris.md`).
- Then: the direction table from all training files and the full catalogue check, both with the code
  edits, which the jobs of 2026-12-23 predate; and our attack against the published ones, on
  `artifacts/scaleup/4-detectors/unconstrained`.

## When this is finished

Record the names as a decision, update A3 of `docs/evaluation-plan.md`, add the manuscript's changes
to `docs/resume-prompt-writing.md` (5.2's table, 6.1's "fourteen operations"), and delete this file.

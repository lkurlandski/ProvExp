# Resume: the hierarchy of edits, and code-level attacks

**Goal.** Finish bringing code-level edits into the framework, and build our own attack so it can be
Table 3's main benchmark. The levels and the plan are settled (decision 40); what remains is to run
the two pilots, then decide the names and whether code edits get their own level. This still blocks
the Table 3 rerun, which waits on the threat models and the attack.

Read first: decision 40, then 30, 33, 39; `docs/evidence/code-edits-feasibility.md`; section 5.2 of
the manuscript (`_e_instances.tex`).

## Settled (decision 40)

- The chain of levels, each nested and separate: **additions, shifts, header overwrites** (today's
  "full"), **content overwrites** (today's `M_unused`, the 683 body sums). Shifts stays its own
  level; header and content stay apart.
- Code transformations come in now, starting with code edits, then packing; crypters likely out of
  scope. Even "the defense is ineffective against them" is an acceptable result.
- Our adaptive attack is the paper's main attack; the published attacks move to an appendix. Our
  attack must first match them.
- Published defenses run against our attacks unchanged. Ghidra (not IDA/Binary Ninja) for
  disassembly, installed only when a functional attack needs it (needs JDK 25; box has 17).

## The levels today (old stores; `docs/evaluation-plan.md`, A2)

| Threat model | Operations | Detector | 1% / 0.1% FPR |
|---|---|---|---|
| none | - | Unconstrained | 98.3 / 93.6 |
| `M_add` | append, add a section, add imports | Derived-Additions | 97.1 / 90.5 |
| `M_shift` | those, and the three insertions | none trained | - |
| `M_full` | those, and the overwrites | Derived-Sums | 93.4 / 80.4 |
| `M_unused` | those, and the three content overwrites | none at full scale | - |

Widening, newest table (`layout-search-2026-12-22/directions_sums.csv`): add→shift 35 features,
shift→full 332, full→content 683 (all body sums). Shift widens only 2 once overwrites are
allowed (the Rich header is already freed by `dos`/`hdr`).

## Next, in order

1. **Scale the code-edit pilot (step 1 of the feasibility study).** Re-derive the content table with
   the code edits in the signature (an in-place write to executable section content, and an added
   executable section for displacement), then run the catalogue check on the 2,000 evaluation files.
   *Pass:* nothing beyond the 683 body sums and the two relocation flags widens, and no file leaves
   the population. *Then:* code edits fold into the content level with no new operation, and the
   content level is renamed (and `M_unused`'s poor name with it). *If anything else widens:* code
   edits may need their own level after all — bring it to the user. Pilot code and the residuals
   (relocations, cost): `docs/evidence/code-edits-feasibility.md`.
2. **Close the attack gap (step 2).** The adaptive attack evades 231 additions-column files fewer
   than GAMMA's import attack, because it adds one library per step. Add a bulk multi-library import
   candidate (and confirm header growth fires), then rerun the additions column on the unconstrained
   detector. *Pass:* at most ~10 files evaded only by a published attack. Attack code:
   `src/provexp/attacks/adaptive.py`, `full_menu`/`_imp_candidate`; GAMMA writes one section per
   donor library (`docs/upstream-issues.md`, item 7).

Both are modular; either can go to a sub-agent (triage first, one deep agent at a time:
memory `agent-pipelines`). Keep worker counts at 16 (memory `compute-limits`).

## Then: names, a functional code attack, refactoring

- **Names.** Once step 1 settles whether code folds in, name the levels and detectors by what the
  attacker may change ("header edits", "content edits" were proposed, not adopted). Record as a
  decision; update `docs/resume-prompt-writing.md` (5.2's table, 6.1's "fourteen operations").
- **A functional code attack** for the Table 3 column, if the user wants one in the body: Ghidra
  headless to pick same-length substitution and displacement sites that preserve behaviour. The
  guarantee does not need it; only the attack does.
- **Packing** (after code edits): read how published attacks use it before deriving anything; it may
  stay a measured limitation rather than a level.
- **Refactoring** (decision 40g): reorganize the attack and feature code as the levels and attack
  change it; `pipeline/setup/identity_check.sh` after any move.

## When the feasibility study is done

Record the outcome as a decision, update A3 of `docs/evaluation-plan.md`, add the manuscript's
changes to `docs/resume-prompt-writing.md`, and delete this file.

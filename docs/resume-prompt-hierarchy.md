# Resume: the hierarchy of edits, and code-level attacks

**Goal.** Build our own attack so it can be Table 3's main benchmark, then settle the names. The
levels are settled (decision 40), and code edits have joined the content level (decision 41). This
still blocks the Table 3 rerun, which waits on the threat models and the attack.

Read first: decisions 40 and 41, then 30, 33, 39; `docs/evidence/code-edits-feasibility.md`; section
5.2 of the manuscript (`_e_instances.tex`).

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
| `M_unused` | those, the three content overwrites, code edits | none at full scale | - |

Widening, newest table (`layout-search-2026-12-22/directions_sums.csv`): add→shift 35 features,
shift→full 332, full→content 683 (all body sums). Shift widens only 2 once overwrites are
allowed (the Rich header is already freed by `dos`/`hdr`).

## Next, in order

1. **Code edits: done at pilot scale (decision 41).** They join the content level as `cod` and
   `rel`, which also frees `basereloc_size` and `basereloc_virtual_address`. *Left for the cluster:*
   the table from all training files on the new stores, and the full catalogue check. The jobs of
   2026-12-23 ran older code, so their table lacks both operations.
2. **The gap to GAMMA's imports: closed at pilot scale.** Our import edit was allowed but too
   narrow (one library per step). It now also adds 8 or 20 libraries, or a random part of every
   donor library's functions as GAMMA does, and stops at pefile's symbol limit. On a random 96 of
   the 231 gap files, 1,000 candidates, additions only: the 8-or-20 version evaded 36, and of the
   47 that GAMMA evades without growing the headers, 35; the broad version evades the other 12.
   GAMMA grew the headers on the other 49 files, which makes its edits shifts; with header growth
   ours evades all 49. *Left for tigris,* with the appendix runs (no long check on the
   workstation; user, 2026-12-23): our attack against the published ones on the scale-up's
   `unconstrained` detector, GAMMA's results split by header growth. *Pass:* at most ~10 files
   evaded only by a published attack using the same operations. Outputs:
   `artifacts/experiments/attack-gap-2026-12-23/`.
3. **The content level in the attack's menu.** `THREAT` (`src/provexp/attacks/adaptive.py`) stops at
   `M_full`: the content overwrites are missing, and so are code edits (`cod`, `rel`), whose
   functional version is the user's decision (below). New attack edits only need a writer:
   `--score real` extracts the written file, so derive an exact prediction only if the guarantee's
   checks need it.

Both are modular; either can go to a sub-agent (triage first, one deep agent at a time:
memory `agent-pipelines`). Keep worker counts at 16 (memory `compute-limits`).

## Then: names, a functional code attack, refactoring

- **Names.** Code folds into the content level (decision 41), so name the levels and detectors by
  what the attacker may change ("header edits", "content edits" were proposed, not adopted). Record
  as a decision; update `docs/resume-prompt-writing.md` (5.2's table, 6.1's "fourteen operations").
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

# Resume: the functional code attack (Tier IV)

**Goal.** Build a functional code attack as Tier IV's deepest edit (decision 42b): outputs that run,
not just the feature-level bound we already have. Start with the cheapest form, IPR (same-length
register swaps), on real instruction boundaries from Ghidra.

Read first: decision 42; `docs/evidence/code-attack-functional.md` (how the published code attacks
pick functional sites, what Ghidra supplies, the cost); `docs/evidence/code-edits-feasibility.md`.

## State (units A-D done, 2026-12-23)

The attack is finished and reorganized. `src/provexp/attacks/adaptive/` is now a package: `levels`
(THREAT derived from `directions.THREAT_MODELS`), `donors`, `edits`, `engine`, `menu`, `search`,
`workers`, and `disasm` (reserved, empty, the home for this unit). The content overwrites `dbg`,
`crt`, `gap` are in `full_menu`; `M_unused` is the content level without the code edits `cod`/`rel`.
The package refactor changed no computation (a before/after diff of the search: every output equal
but `seconds`). The appendix comparison is `pipeline/6-results/published_split.py`.

The levels are **Tier I-IV** (decision 42a): additions, shifts, header overwrites, content
overwrites and code edits. The code keeps the names `M_add`/`M_shift`/`M_full`/`M_unused`.

## This unit

- **Toolchain.** Ghidra 12.2 needs JDK 25; the workstation has JDK 17 (decision 40f). Install both,
  then a headless-Ghidra script that exports, per binary, the instruction boundaries (and, for the
  larger builds, the CFG and function ranges) into `disasm.py`'s format.
- **Functional IPR.** Reuse `instances.SWAPS` with real boundaries in place of the pattern match: a
  `cod` candidate in `menu.py` that rewrites confidently-decoded same-length register ops. No code
  moves, so no relocations or x64 unwind data. Add `cod` (and later `rel`) to the implemented ops in
  `levels.py` so Tier IV's menu offers it.
- **Validate.** Outputs parse and run (decide the equivalence check with the user: static, or a
  dynamic trace as MalGuise does); only code bytes change; the feature movement matches the content
  table. Smoke on a few files, then the protocol run.

Decisions for the user: the equivalence check (static vs dynamic); detector names (a "Tier-N
detector", or keep Derived-Additions/Derived-Sums); packing (read how published attacks use it
before deriving; may stay a limitation).

## Waiting on tigris (after the seven jobs end; `docs/resume-prompt-tigris.md`)

- The appendix's new runs with `published_split.py`: our attack against the published ones on
  `artifacts/scaleup/4-detectors/unconstrained`, with an `M_shift` adaptive run so GAMMA's
  header-growth outputs are set against our shifts search. *Pass:* at most ~10 files evaded only by
  a published attack at its own level (now 107 at M_add and 124 at M_shift, pre-fix).
- The direction table from all training files and the full catalogue check, both with the code edits
  (the jobs of 2026-12-23 predate them).

## Manuscript (defer to the writing track)

Tier I-IV naming throughout; §5.2's table gains Tier IV's content overwrites; §6.1's "fourteen
operations" becomes seventeen (`dbg`, `crt`, `gap`). Noted in `docs/resume-prompt-writing.md`.

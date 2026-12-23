# Resume: the functional code attack (Tier IV)

**Goal.** Build a functional code attack as Tier IV's deepest edit (decision 42b): outputs that run,
not just the feature-level bound we already have. Start with the cheapest form, IPR (same-length
register swaps), on real instruction boundaries from Ghidra.

Read first: decision 42; `docs/evidence/code-attack-functional.md` (how the published code attacks
pick functional sites, what Ghidra supplies, the cost); `docs/evidence/code-edits-feasibility.md`.

## State (units A-D done, 2026-12-23)

The attack is finished and reorganized. `src/provexp/attacks/adaptive/` is now a package: `levels`
(THREAT derived from `directions.THREAT_MODELS`), `donors`, `edits`, `engine`, `menu`, `search`,
`workers`, and `disasm` (now the functional code attack, this unit). The content overwrites `dbg`,
`crt`, `gap` are in `full_menu`; `M_unused` (Tier IV) is the content level with `cod` but not `rel`.
The package refactor changed no computation (a before/after diff of the search: every output equal
but `seconds`). The appendix comparison is `pipeline/6-results/published_split.py`.

The levels are **Tier I-IV** (decision 42a): additions, shifts, header overwrites, content
overwrites and code edits. The code keeps the names `M_add`/`M_shift`/`M_full`/`M_unused`.

## This unit: functional IPR is built (2026-12-23)

Done, wired, and validated on a smoke set. Details and numbers:
`docs/evidence/code-attack-functional.md`, "Built: functional IPR".

- **Toolchain.** Ghidra 12.2 + JDK 25 on scratch (not committed; the `ghidra-toolchain` memory note
  holds the paths). `disasm.export` runs it via `GHIDRA_HOME`/`GHIDRA_JDK`.
- **Functional IPR.** `disasm.py` (+ `ExportInstructions.java`): per-file instruction boundaries as
  RVAs, and `swap_edits`, the register swap on real boundaries (2-byte, or REX+2 with R/B swapped),
  reusing `instances.SWAPS`. `menu.cod_candidate` offers it given `--disasm_dir`; `cod` is in
  `levels.IMPLEMENTED`, so Tier IV carries it. `rel` is still not realized (needs CFG + x64 unwind).
- **Equivalence check: static, by construction** (user, 2026-12-23), spot-checked by re-disassembly.
  A dynamic trace stays the fallback and would be needed for `rel`/displacement.
- **Validated:** 560 real swap sites vs the pilot's 626 byte matches (66 not real starts);
  re-disassembly of the swapped output identical; every edit inside the `cod` region; output parses.
  Tests in `tests/test_disasm.py`.

### Next for this unit

- **Batch export** over the whole attacked set: `pipeline/setup/disassemble.py --files <list>
  --db <simpledb> --outdir <dir>` (export ~25-30 s, ~1.2 GB RSS per file; parallel). A longer job --
  smoke-test a slice, then run or hand off.
- **Protocol run** of the adaptive attack at `M_unused` with `--disasm_dir`; confirm the
  catalogue/feature movement at scale (ties into the tigris code-edit direction table below).

Still for the user: detector names (a "Tier-N detector", or keep Derived-Additions/Derived-Sums);
packing (read how published attacks use it before deriving; may stay a limitation).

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

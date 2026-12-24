# Resume: the functional code attack (Tier IV)

**Goal.** Build a functional code attack as Tier IV's deepest edit (decision 42b): outputs that run,
not just the feature-level bound we already have. The cheapest form, IPR (same-length register
swaps) on real instruction boundaries from Ghidra, is built and wired. What is left is to run it at
the protocol's scale and confirm the catalogue/feature movement.

Read first: decision 42; `docs/evidence/code-attack-functional.md` (how the published code attacks
pick functional sites, what Ghidra supplies, the cost, and the "Built: functional IPR" section).

## State (2026-12-24)

The attack package `src/provexp/attacks/adaptive/` has `disasm` (the functional code attack):
`disasm.py` + `ExportInstructions.java` export per-file instruction boundaries as RVAs, and
`swap_edits` does the register swap on real boundaries (2-byte, or REX+2 with R/B swapped), reusing
`instances.SWAPS`. `menu.cod_candidate` offers it given `--disasm_dir`; `cod` is in
`levels.IMPLEMENTED`, so Tier IV (`M_unused`) carries it. `rel` is still not realized (needs CFG +
x64 unwind). Equivalence check: **static, by construction** (user, 2026-12-23), spot-checked by
re-disassembly; a dynamic trace stays the fallback and would be needed for `rel`/displacement.

The levels are **Tier I-IV** (decision 42a): additions, shifts, header overwrites, content
overwrites and code edits. The code keeps `M_add`/`M_shift`/`M_full`/`M_unused`.

### Done overnight 2026-12-23/24

- **`disassemble.py` now reads the file store.** It read a SimpleDB; the scale-up's attack reads
  every file from the file store (`provexp.data.paths.file_store`), so the export now reads the same
  store (`FILE_STORE`/`--store`) and an export matches the bytes the attack disassembles. A
  malformed PE Ghidra cannot load is logged and gets no `cod` candidate. (`14a8b2b`.)
- **Batch export done.** 976 of 1,000 malware disassembled into `artifacts/scaleup/setup/disasm/`
  (on this machine's scratch; not committed). 25 Ghidra could not load and 42 decoded to no
  instructions (likely packed), so 714 files carry swap-eligible `cod` sites (2.8M at p=1); the rest
  simply get no code candidate. Command used:
  `FILE_STORE=artifacts/scaleup/2-features/files/files.sqlite GHIDRA_HOME=... GHIDRA_JDK=...
  env/bin/python pipeline/setup/disassemble.py --files <malware>.parquet
  --outdir artifacts/scaleup/setup/disasm --num-workers 16 --malware-only`.
- **`adaptive/run.sh` plumbs `DISASM_DIR`.** An additive, default-off knob appends `--disasm_dir` to
  the main search; its `THREAT_MODEL` comment now names `M_unused`. A run without it is unchanged.
- **`swap_edits` end-of-file guard (`1425169`).** Over real malware, an executable block Ghidra
  decoded can map past the file's end (a section's virtual tail), which crashed the read. It now
  skips any site whose bytes are not fully file-backed -- never swappable anyway. Found by running
  all 977 exports through `swap_edits`; last session's single-file check had not hit it. **Review
  this fix** if you want a second look (it is small and easy to revert).

## Next: the M_unused protocol run on tigris (prepared, not submitted)

This is a cluster batch (~2.5-3k CPU-h; hours per shard), so it waits for the user and
for tigris to free up. **Do not submit without the user, and not until the seven store jobs end**
(`docs/resume-prompt-tigris.md`: those jobs import the checkout's code when they start).

1. **Transfer the exports to tigris.** The local `artifacts/scaleup/setup/disasm/` is on this
   machine's scratch; a tigris job runs on tigris's filesystem. `rsync` the directory to tigris's
   output root (needs the user's cluster access) and point `DISASM_DIR` at the copy. The exports are
   keyed by file name and RVA-invariant, so they transfer as-is.
2. **Submit, mirroring the existing protocol** (one protocol, decision): the same `run.sh` as the
   `M_full`/`M_add` columns, with `THREAT_MODEL=M_unused DISASM_DIR=<tigris path>`. Outputs go under
   `.../5-attacks/adaptive/M_unused/`. *Scope is the user's call:* whether all escapes or just
   `ESCAPES=none`, and how many detectors, for a feature-movement/catalogue confirmation rather than
   the full evasion plan. Mirror `M_full` unless the user narrows it.
3. **Confirm at scale:** the catalogue/direction check gains the `cod` movement (directions table
   already has an `M_unused` column; `docs/resume-prompt-tigris.md`). Compare against the bound.

## Decisions for the user

- **Detector names:** decided (user, 2026-12-24) -- rename the monotone detectors to **Tier-N
  detectors**. The manuscript-wide rename is a writing-track task (`docs/resume-prompt-writing.md`);
  first pin down the detector-to-Tier mapping (which Tier each detector provably resists).
- **Packing:** the user chose to set it aside for now (2026-12-23). A stated limitation, not a task.

## Manuscript (defer to the writing track)

Tier I-IV naming throughout; §5.2's table gains Tier IV's content overwrites; §6.1's "fourteen
operations" becomes seventeen (`dbg`, `crt`, `gap`). Noted in `docs/resume-prompt-writing.md`.

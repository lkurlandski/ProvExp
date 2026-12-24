# What a functional code attack would take (2026-12-23)

Unit C of `docs/resume-prompt-hierarchy.md`: for the user's decision on whether a functional code
attack enters the body. The pilot (`code-edits-feasibility.md`) finds code sites by byte pattern and
does not claim its outputs run; this asks what it would take to make them run, and what that buys.

## How the published code attacks keep the program working

All of them work on disassembled code, not on bytes found by pattern, and preserve semantics *by
construction* rather than by testing the output.

- **IPR — in-place replacement (Lucas et al., AsiaCCS 2021; MAB-Malware's code randomization, Song
  et al., AsiaCCS 2022).** Disassemble the executable sections, find instructions with an equivalent
  encoding of the *same length* (register-to-register `mov`/`add`/… under a different ModR/M
  direction bit, `xchg`, swapped operands), and rewrite in place. No code moves, so no address
  changes; correctness needs only that each rewritten run really is one instruction of that form.
  Our pilot approximates this with a fixed opcode table (`instances.SWAPS`); the gap to a functional
  version is only knowing an instruction boundary, which needs a disassembler.
- **Disp — displacement (Lucas et al., same papers).** Move chosen instructions into a new
  executable section, leave a 5-byte near jump in their place, and append a jump back. Any moved
  instruction that holds an absolute address must have its relocation-table entry moved with it
  (`orp/peLib.py::_adjust_reloc`), so `basereloc_size` changes. Correctness needs instruction
  boundaries, the control flow around each site (so the jump lands on a boundary and the
  fall-through is preserved), and the relocation table.
- **Call-based redividing (MalGuise, Ling et al., USENIX Sec. 2024; PhantomCall).** Split a basic
  block at a `call`, displace the tail, and patch the call — a graph edit that changes CFG nodes
  and edges. Relative calls need no relocation (MalGuise's cheapest variant), which is why our
  pilot's `calls` displacement rewrites only `E8` relative calls. Correctness needs the CFG.

MalGuise reports ~91% of outputs keep semantics on *their* check (a dynamic trace); none of these
attacks proves correctness, they argue it from the rewrite being equivalent.

## What Ghidra would have to supply

The guarantee needs no disassembler (the directions and the population hold over the whole code
region, instruction or not; `code-edits-feasibility.md`). A *functional attack* needs, per file:

1. **Instruction boundaries** in the executable sections — which bytes are code and where each
   instruction starts and ends. This is the one thing the pilot fakes; everything below follows from
   it. Recursive disassembly from the entry point and exports, falling back to linear sweep.
2. **The control-flow graph** (basic blocks, call sites) for Disp and redividing, so a jump replaces
   a whole instruction and returns correctly.
3. **Relocations** — already parsed by `pefile`; Disp needs to rewrite entries, which we can do
   (`edits.write_relocations`, `move_relocations`).
4. **64-bit unwind data** (the exception directory, `.pdata`/`.xdata`): x64 needs an unwind record
   per non-leaf function, keyed by function range. Moving or growing code invalidates it; the pilot
   never looked at this. IPR (same length, no move) is the one edit that does not disturb it.

Ghidra 12.2 needs JDK 25; the workstation has JDK 17 (decision 40(f)), so the toolchain is a
headless-Ghidra export (boundaries + CFG + function ranges per binary) feeding our existing byte
writers. Per-binary disassembly is seconds to a few minutes; the export has to run once per file in
the attacked set, not per candidate.

## What a small version costs, and what it buys

- **Cheapest: functional IPR only.** Same-length register-swap rewrites on confidently decoded
  instructions. No code moves, so no CFG, no relocations, no unwind data — only boundaries (item 1).
  This reuses `instances.SWAPS` with real boundaries in place of the pattern match. Cost: the
  Ghidra toolchain (JDK 25 + a headless boundary export) plus wiring; no new feature machinery.
- **Disp / redividing** add the CFG, relocation rewriting (we have the writers) and, on x64, unwind
  data (we do not). This is the larger build and the one most likely to break outputs.

**What it buys is small.** The pilot already bounds the feature effect: IPR, Disp and a random
overwrite of all code bytes move *only* the 683 body sums the content level frees (rewriting the
relocation table adds its size and address, decision 41), break nothing the content table rules out,
and take no file out of the population. They also evade almost nothing: substitution and
displacement evade 0 on both the unconstrained detector and Derived-Sums, the random overwrite 12 of
446 on Derived-Sums. A functional attack would produce *runnable* outputs but would not change the
feature-space conclusion. (Corrected 2026-12-24: this paragraph called Derived-Sums "the content
detector". It is built for Tier III and has no guarantee against code edits.)

## Built: functional IPR (2026-12-23)

The cheapest functional form is done, wired into the attack, and validated end-to-end.

**Toolchain.** Ghidra 12.2 + JDK 25 (Temurin 25.0.5.1) on scratch; `disasm.export` (in
`provexp.attacks.adaptive`) runs headless Ghidra via `GHIDRA_HOME`/`GHIDRA_JDK` (install not
committed; see the memory note). A per-file run is ~25-30 s wall, ~1.2 GB RSS. The batch export is
`pipeline/setup/disassemble.py` (`<name>.txt` per binary, parallel over NUM_WORKERS).

**The export.** `ExportInstructions.java` (a package resource) writes each decoded instruction in
an executable block as `rva length`, image-base-relative. RVAs, not file offsets, so an export is
reused after an earlier edit shifts the file; `disasm.swap_edits` maps the RVA to the current
offset with pefile.

**The swap (`disasm.swap_edits`).** Reuses `instances.SWAPS` on real boundaries in place of the
pilot's byte-pattern scan: a byte run is rewritten only when Ghidra confirms it is one same-length
register-to-register op -- a bare two-byte `op r/m, r` (mod == 11), or that with one REX prefix
whose R and B bits are exchanged along with the ModR/M fields. The swap flips the opcode's
direction bit and exchanges the operands: a documented x86 identity, so equivalence holds by
construction and no code moves. The menu offers it as the `cod` candidate (`menu.cod_candidate`)
when a search is given `--disasm_dir`; `cod` is now in `levels.IMPLEMENTED`, so Tier IV (M_unused)
carries it. `rel` (displacement's relocation rewrite) stays unrealized -- it needs the CFG and, on
x64, unwind data.

**Static equivalence check (the user's choice of 2026-12-23).** By construction (each changed run
is a known equivalent encoding), spot-checked by re-disassembly: after swapping every register op
of an i386 goodware sample (560 sites), Ghidra re-disassembles to the identical boundary set
(8,486 instructions, 0 differences) -- no decode desync. On that file the real boundaries give 560
swap sites where the pilot's byte-pattern scan found 626 "matches", 66 (~11%) of them not real
instruction starts: exactly the sites a byte rewrite would corrupt. Every edit lies inside the
`cod` region, so the move stays within Tier IV's content bound by construction (the scaled
catalogue check with code edits is the formal confirmation). Outputs parse; only code bytes
change; the length is kept. Tests: `tests/test_disasm.py` (hermetic swap tests, and a
Ghidra-guarded round trip skipped without `GHIDRA_HOME`).

### Batch export done (2026-12-24)

`pipeline/setup/disassemble.py` exported the whole attacked set (the 1,000 evaluation-set malware)
into `artifacts/scaleup/setup/disasm/` on 16 workers in ~32 min. It reads the bytes from the
scale-up's file store (not a SimpleDB), so an export matches the bytes the attack disassembles. 976
of 1,000 were disassembled; 25 Ghidra could not load (malformed PEs), and 42 more decoded to no
instructions (likely packed) -- all of these get no `cod` candidate, as designed.

Running all 977 exports through `swap_edits` uncovered a crash the single-file smoke had missed: an
executable block Ghidra decoded can map past the file's end (a section's virtual tail, or a block
the file does not back), and the read ran off the buffer. Fixed (`1425169`) by skipping any site
whose bytes are not fully file-backed -- never a legal file edit anyway. After the fix: 0 crashes,
every edit in-bounds and length-preserving; **714 of the 1,000 files carry swap-eligible code
sites**, 2.8M in all at `p = 1`.

**Next:** the `M_unused --disasm_dir` protocol run on tigris (prepared, not submitted;
`docs/resume-prompt-hierarchy.md`), whose scaled catalogue check with code edits is the formal
confirmation of the bound. The equivalence check is static, as chosen; a dynamic trace stays the
fallback and would be needed for `rel`/displacement.

## Decision (user, 2026-12-23)

**Build it.** The user chose a functional code attack in the body, as part of Tier IV, the deepest
layer (decision 42(b)), overriding the recommendation below. Start with the cheapest functional form
(IPR, same-length register swaps) on a Ghidra boundary export; this becomes its own unit. The
analysis below is kept as the input to that decision, not as the standing position.

## Recommendation (superseded by the decision above)

Keep code edits in the body only as content overwrites (the guarantee covers them soundly and the
attack already writes those bytes), and do **not** build a functional code attack for the body now.
If a reviewer presses for a running artifact, the fallback is a minimal functional IPR in the
appendix, beside the published code attacks — the cheapest build, and the one whose equivalence is
easiest to defend.

*The case against this recommendation.* A running code attack is the most direct answer to "does the
defense survive the line of work most active since 2021", and an appendix that only cites IPR/Disp
without running them invites the straw-man charge the appendix exists to avoid (decision 40(d)). If
the body is to claim code edits are handled, a functional IPR makes the claim concrete at a bounded
cost; deferring it leaves the strongest held-out attack family tested only at the feature level.

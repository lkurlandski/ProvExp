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
overwrite of all code bytes move *only* the 683 body sums the content level frees, break nothing the
content table rules out, and take no file out of the population; and they evade almost nothing
(substitution and displacement evade 0 on both the unconstrained and the content detector; the
random overwrite 12 of 446 on the content detector). A functional attack would produce *runnable*
outputs but would not change any feature-space or evasion conclusion — the content detector already
treats the 683 sums as adversarial, so it is no weaker against code edits than the unconstrained
detector is.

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

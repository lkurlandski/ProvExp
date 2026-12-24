# Resume: holistic review of the hierarchy track

**Goal.** Step back from the hierarchy track and review it as a whole before building more. The
track defines a nested set of threat models (Tier I-IV) and the monotone detectors with a provable
evasion bound against each, and stress-tests those detectors with an equivalence-preserving code
rewrite (the functional IPR attack). Several pieces were added quickly and have loose ends. This
session enumerates the loose ends and the methodology wobbles, triages them with the user, decides
the fix for each, and updates the docs to match. Fix the small ones here; give the larger ones their
own unit.

**This is defensive security research:** the deliverable is a detector with a guarantee and an
honest account of what the guarantee does and does not cover. Keep that framing in the writing.

Read first: `docs/decisions.md` (40-43); `docs/evidence/code-attack-functional.md`;
`docs/evidence/code-edits-feasibility.md`; `docs/resume-prompt-writing.md` (the manuscript changes).

## Environment

Interactive session on the cluster: **36 CPUs and 1 GPU** (express permission, above the usual
16-CPU default; `NUM_WORKERS=36` here). The Ghidra 12.2 + JDK 25 toolchain is on scratch (the
`ghidra-toolchain` memory note). Build and smoke-test here; submit batch jobs to tigris.

## State (2026-12-24)

The levels are **Tier I-IV** (decision 42a): additions, shifts, header overwrites, content
overwrites, code edits; nested. Code names `M_add`/`M_shift`/`M_full`/`M_unused`. The attack package
`src/provexp/attacks/adaptive/` carries `cod` (functional IPR) in Tier IV: `disasm.py` +
`ExportInstructions.java` export per-file instruction boundaries as RVAs; `swap_edits` does the
same-length register swap (a provable x86 identity); `menu.cod_candidate` offers it given
`--disasm_dir`. The batch export of the 1,000 evaluation malware is done
(`artifacts/scaleup/setup/disasm/`, this machine's scratch): 976 disassembled, 714 with swap sites.
Equivalence check is static, by construction (decision, user). Recent commits: `14a8b2b`, `1425169`
(end-of-file guard), `0ee6507`.

## Loose ends to triage (the point of this session)

Work through these with the user; decide fix vs. own-unit vs. accept-and-document for each.

1. **Detector-to-Tier labels (decision 43).** The rule is simple -- the tiers are nested, so a
   detector's guarantee is prefix-closed; name each detector by the deepest tier it provably
   resists. Two things are not automatic: (a) there are three detectors
   (Derived-Additions/Features/Sums) and four tiers, so the assignment is not one-per-tier --
   Derived-Features' tier needs deciding, and a tier may end up with no detector or two; (b) in
   Table 3 a detector is a row evaluated against every tier, so "Tier-N detector" must be defined as
   the deepest tier whose guarantee *holds*, not merely those it is tested against.
2. **Does Tier IV's guarantee still hold now that code edits are in it?** Tier IV was content
   overwrites; `cod` was folded in (decision 42b). The bound says `cod` only moves body sums within
   the same content bound, so Derived-Sums should still resist it -- but that is the claim the
   `M_unused` run confirms. So labeling Derived-Sums a "Tier IV detector" presumes the result of a
   run not yet done. Run it before the manuscript asserts it.
3. **The `M_unused` protocol run (prepared, not submitted).** `adaptive/run.sh` has an additive,
   default-off `DISASM_DIR` knob. To run on tigris: `rsync` `artifacts/scaleup/setup/disasm/` to
   tigris and point `DISASM_DIR` there (the exports are name-keyed and RVA-invariant), then submit
   with `THREAT_MODEL=M_unused DISASM_DIR=<path>`, mirroring the `M_full` protocol unless the user
   narrows the scope. Gate: not until the seven store jobs end (`docs/resume-prompt-tigris.md`).
   This confirms the catalogue/direction movement for `cod` at scale (the table has an `M_unused`
   column).
4. **`rel` (displacement) is unrealized.** Tier IV's code edits are IPR only; `rel` needs the CFG
   and x64 unwind data. Decide whether that is an accepted scope limit of the functional attack (the
   feature-level bound still covers displacement) or a unit to build. Say which in the paper.
5. **Code-edit coverage is uneven.** Of 1,000 malware, 714 carry swap sites; 25 do not load, 42
   decode to no instructions (likely packed), the rest have no eligible site. The attack's "code
   edits" claim should report this honestly -- it is a per-file capability, not universal.
6. **Equivalence evidence at scale.** The static-by-construction argument is spot-checked by
   re-disassembling one output. Decide whether to re-disassemble a sample of the `M_unused` outputs
   as a scaled check, or rely on the per-instruction identity plus the unit tests.
7. **Packing** is set aside as a stated limitation (decision 43). Confirm the paper says so plainly.

## Carried to other tracks

- **Manuscript (writing track).** Tier I-IV naming throughout; the Tier-N detector rename (decision
  43, gated on item 1); §5.2's table gains Tier IV's content overwrites; §6.1's "fourteen
  operations" becomes seventeen (`dbg`, `crt`, `gap`). All in `docs/resume-prompt-writing.md`.
- **tigris.** The appendix reruns and the code-edit direction table/catalogue, after the store jobs
  (`docs/resume-prompt-tigris.md`).

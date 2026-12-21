# Resume: what comes next on the edits our threat models missed

**State.** The work of decisions 30 to 33 is reviewed. The fixes hold after two corrections
(decisions 31 and 32, as amended 2026-12-21), which are in the package, the tests and the
workstation's store. Evidence: `docs/evidence/mab-actions.md`, last section.

**Next: agree with the user on the order** of the open work in `docs/evaluation-plan.md`, A3, "Edits
that the threat model misses". Explain it plainly and briefly: the user found the details of the
review hard to follow. Recommended order:
1. The hierarchy of edits: its levels, order and names (decision 33). One fact to start from: with
   the entry write, the three overwrites already reach the overlay and even code, so the new level
   is wider than its list says.
2. The direction table from the 20,000 training files, and the catalogue check on the 2,000
   evaluation files (about 11 and 116 CPU-hours), once the operations are settled.
3. The adaptive attack's missing operations, the detector, and the manuscript.

## Constraints

- At most 16 CPUs and one or two GPUs on the workstation. Estimate run times, and ask before
  anything over about 10 minutes.
- Do not touch tigris's checkout until jobs 1464139 and 1464140 are done; check them before any
  push, and tell the user before any `scancel`. Its store still needs `recut-body`.
- Detectors trained before the store updates were trained on other body sums: do not rescore them
  from the store.

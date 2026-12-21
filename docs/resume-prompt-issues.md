# Resume: the fifth review

**Goal.** Settle the open question below, bring the stores and the paper up to the parser fix, then
run a fifth review. Rounds repeat until one finds no bug; only then does the hierarchy of edits
start (decision 33).

Read first: decision 34, and `docs/evidence/mab-actions.md`, "The parser fix, built and checked".
The parser fix is built, tested and committed. No edit tried on 7,004 real files breaks the table in
use.

## 1. Ask the user first: are files with a dropped table complete?

A table that points where the loader maps nothing is dropped. An added section can supply it, with
pointers into the headers, and later edits then change it. So one-step closure, which the paper
claims for complete files, fails on these (5,559 of 196,998 malware in the population have one).
From the original to the final file nothing broke the table in 868 chains.

- **Recommended:** count them as incomplete (`precondition` without `fill`: no read at an address of
  rule 1). Derived-Sums keeps every certified file, since one table serves both groups.
  Derived-Additions covers complete files only and loses about 2.1 points of certified malware at 1%
  FPR, unless it is extended to such files by the original-to-final argument.
- Or keep them complete and weaken the closure claim.

Then change the code, and Appendix D "Population" and 5.4 with it.

## 2. Change A

Letting `has_relocs` only rise does not recover the point lost at 0.1% FPR (expected: most of it).
The relocation features are declared rising in the catalogue. The complete-file table must be
derived again: it also lacks the export hashes, the export count and decision 32's entropies.

## 3. Bring the rest up to the fix

- Not measured: the training files, and pefile's warning features on all test files (22 of 2,048
  rows changed; the unconstrained detector uses them).
- The feature stores, then the direction table on 20,000 files and the catalogue check on 2,000
  (about 11 and 116 CPU-hours: ask first).
- `identity_check.sh` hangs with a new `OUT_ROOT` (no file store at the catalogue step): fix it.

## 4. The fifth review

Not reviewed so far: the pilot detectors' numbers, the runs of MAB-Malware's and AMG's own code,
whether edited files run on Windows. Also open:
- a table read through a section without data; a table with no end at the last section;
- a file none of whose sections holds data leaves the population when its headers grow;
- on a file with no string, the exact prediction misses the first one an edit creates;
- one attack row gained a debug warning in the identity check (cause not traced).

## Lessons

- Do not call a break "generated files only" before trying the edits on real certified files.
- Check that a test can fail, and count its errors, before believing a zero.
- A scan answers only for the features it compares: name the ones left out.

**After the last round:** the hierarchy of edits, in its own session; the adaptive attack's missing
operations, the detector, the manuscript. Details: `docs/evaluation-plan.md`, A3.

## Constraints

- At most 16 CPUs and one or two GPUs. Ask before anything over about 10 minutes.
- Do not touch tigris's checkout until jobs 1464139 and 1464140 are done; check them before any
  push, and tell the user before any `scancel`. Its store still needs `recut-body`.
- Detectors trained before the store updates were trained on other body sums: do not rescore them
  from the store.

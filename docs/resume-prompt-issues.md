# Resume: the stores under the parser fix, then the fifth review

**Goal.** Bring the evidence and the stores up to the parser fix, then run a fifth review. Rounds
repeat until one finds no bug; only then does the hierarchy of edits start (decision 33).

Read first: decision 34, and `docs/evidence/mab-actions.md`, "The parser fix, built and checked".

**Where it stands.** The parser fix is built, tested and committed (not pushed). A table that points
where the loader maps nothing is dropped, and its file counts as incomplete if an added section could
supply the table. 128,858 edits on 7,004 real files break neither table, and no complete file leaves
its group. The population text (5.4, D.3) and the counts in 5.4, 6.3 and Table 3 are updated.

## 1. Ask the user first

- The full-scale runs: the direction table on 20,000 files (about 11 CPU-hours) and the catalogue
  check on 2,000 (about 116).
- Whether Derived-Additions should cover incomplete files too, by the original-to-final argument.
  It covers complete files only, and the new grouping costs it about 2.1 points of certified malware
  at 1% FPR.
- The new sentences in 5.4 and D.3, which the user has not read.

## 2. Evidence the paper now needs

6.3's tests on incomplete files (1,431 files, up to nine edits) hold none with a dropped table. Our
evidence for those is 868 chains on 217 files, with no break from the original to the final file
(`seq.py`). Extend `pipeline/1-audit/fill-sequences` with an added section that supplies such a
table, its pointers into the headers included, and run it on a sample of them.

## 3. Bring the rest up to the fix

- Not measured: the training files, and pefile's warning features on all test files (22 of 2,048
  rows changed; the unconstrained detector uses them).
- The feature stores and the stored population lists, which predate the fix. Then the direction
  tables: the stored complete-file one also lacks decision 32's entropies, and `has_relocs` rising.
- Change A is settled as a measurement: letting `has_relocs` only rise is sound and costs about 1
  point of detection at 0.1% FPR, no less than removing both relocation features.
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

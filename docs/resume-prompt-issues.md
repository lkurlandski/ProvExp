# Resume: fix what the fourth review found

**Goal.** Implement the parser fix, try the cheaper form of change A, evaluate both, then run a
fifth review. Rounds repeat until one finds no bug; only then does the hierarchy of edits start.
The user approved these steps (2026-12-21).

Read first: `docs/evidence/mab-actions.md`, "The fourth review". Two real certified files break
the table in use, so the guarantee is false for them until this is fixed.

## 1. The parser fix (no new population rule)

1. An address in no section and past the headers reads nothing, as pefile already treats one past
   the end of the file. pefile instead reads the file at that offset.
2. A read through a section stops at the next section's address.
3. The overwrites leave out every byte the parser reads for the tables, skipped entries and empty
   names included (`catalogue.regions`).

The trial is `patchq.py` in `artifacts/experiments/fourth-review-2026-12-21/`. It covers
`get_data`, `get_string_at_rva` and `get_offset_from_rva`.

**Where:** installed on pefile at import in `features.py`, like the guard and the overlay rule. A
fork was considered: Claude recommends against it, and the user asked but has not decided. Check
that the pefile version is the one the patch was written for.

- Tests: `0319da1dc4` and `8117fe4e36` (test split; malware, never commit the bytes), and small
  generated files for each finding.
- Explain the two remaining breaks: `0cdf591107` (complete-file table) and one generated file.
- See which clauses and which parts of `_read_starts` are then unneeded: fewer rules is the aim.
- Note the quirks in `docs/upstream-issues.md` and record a decision.

## 2. Change A, and its cheaper form

Adding a section or imports can change `has_relocs`, which the catalogue does not declare. The exact
prediction must recompute it too, not decline every added section.

Dropping both relocation features costs Derived-Additions about 1 point of detection at 0.1% FPR.
**The cheaper form, untested:** keep `has_relocs` as rising-only for the additions threat model. On
complete files adding content only raises SizeOfImage, so relocations should only appear. Check:
- that it never falls, on real and generated files, when content is added;
- that `has_dynamic_relocs` can stay fixed there, now that a size-0 load configuration is read;
- files whose image is larger than needed: an added section lowers SizeOfImage, and the feature can
  fall. The complete-file population excludes them; the one with incomplete files does not;
- insertions, where a table in no section made it fall (the parser fix may end that).

Then retrain with `retrain/one.sh` (8 minutes per pair) and compare with the numbers recorded.

## 3. Evaluate

- Rerun `hazard.py` and the generators (32- and 64-bit) on the package's code, with load
  configurations. Vary the contents: the first run used fixed ones.
- Relocation features, the training files and the direction table under the fix; then the stores.
- `pipeline/setup/identity_check.sh`: report the files that change.
- Appendix D, "Population", and the claim that no edit moves a feature against the table.

## Lessons

- Do not call a break "generated files only" before trying the edits on real certified files.
- Check that a test can fail, and count its errors, before believing a zero.

## Open

- A table read through a section without data; a file none of whose sections holds data leaves the
  population when its headers grow; a table with no end at the last section.
- Not reviewed: the pilot detectors' numbers, the runs of MAB-Malware's and AMG's own code, whether
  edited files run on Windows, the 20,000-file table and 2,000-file catalogue check (about 11 and
  116 CPU-hours: ask first).

**After the last round:** the hierarchy of edits, in its own session (decision 33); the table and
catalogue check at full scale; the adaptive attack's missing operations, the detector, the
manuscript. Details: `docs/evaluation-plan.md`, A3.

## Constraints

- At most 16 CPUs and one or two GPUs. Ask before anything over about 10 minutes.
- Do not touch tigris's checkout until jobs 1464139 and 1464140 are done; check them before any
  push, and tell the user before any `scancel`. Its store still needs `recut-body`.
- Detectors trained before the store updates were trained on other body sums: do not rescore them
  from the store.

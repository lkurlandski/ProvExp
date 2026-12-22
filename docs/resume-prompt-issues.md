# Resume: the fifth review, while the last checks finish

**Goal.** Run the fifth review of the edits, the parser and the evidence. Rounds repeat until
one finds no bug. Then the stores are updated once, and the hierarchy of edits starts (decisions 33,
35).

Read first: decisions 34 and 35, and `docs/evidence/mab-actions.md`, its last section.

## 1. Read the runs that were going

- **Tigris job 1468103**: 6.3's sequence test under the parser fix, 1,375 files, additions-only
  sequences included. Report: `artifacts/sequences-2026-12-22/1-audit/fill-sequences/check-image/`
  there. Expected: `net_union` and `net_full` 0, `step_full` above 0, no errors. If clean,
  Derived-Additions covers incomplete files (decision 35).
- **The catalogue check on 200 files** (workstation), under
  `artifacts/experiments/fix-evidence-2026-12-22/table/1-audit/catalogue-{s0,s1,s2,s3}/loose/`, and
  40 incomplete files in `catalogue-incnow/fill/`. s1 passed. A run writes `report.json` only at its
  end: without one, and with no `catalogue_checks.py` process, it died with the session. Then rerun
  that shard on tigris, not here (`shard.sh`, `lists/`; its slowest file can take hours).
  In `fill`, `closed` may be false: incomplete files are not closed.

If they are still going, start the review: it needs neither.

## 2. Finish `identity_check.sh`

It hung because pool workers failed on a missing file store; `catalogue_checks.py` now checks first.
Left: `1-audit/catalogue-checks/run.sh` must pass `--db "$DB"` when `DB` is set, in its default mode
(`identity_check.sh` already sets it). Edit it only when no shard is running. Then run the check
into a new `OUT_ROOT` under `artifacts/refactor-baseline/`, and compare with `id34-new` there.

## 3. The fifth review

In a fresh context, without our conclusions. Scope:
- what earlier rounds did not cover: the pilot detectors' numbers, the runs of MAB-Malware's and
  AMG's own code, whether edited files run on Windows;
- the code of 2026-12-22: `instances.missing_table_fills`, the `fill-sequences` step;
- skipped tables whose address lies more than 16 MB past the last section;
- a table read through a section without data; a table with no end at the last section;
- a file none of whose sections holds data, when its headers grow;
- the exact prediction on a file with no string;
- the debug warning that one attack row gained in the identity check.

## 4. After a review that finds no bug

- One update of the feature stores and population lists, on both machines. Not measured before: the
  training files, and pefile's warning features on all test files. Tigris's store also needs
  `recut-body`.
- The full catalogue check on tigris (about 350 CPU-hours).
- The hierarchy of edits, in its own session. Details: `docs/evaluation-plan.md`, A3.

## Manuscript changes to make as one batch

- 5.4 and D.3: accepted. 5.4's "up to nine edits" also needs the test of section 1 to be true.
- 6.3, "Evidence on incomplete files": the counts of job 1468103, and the 592 files with a skipped
  table. State what the test does not reach.
- Derived-Additions covers incomplete files: 6.1, Table 3's caption and its Certified cell, 6.3. Its
  final numbers come from the Table 3 rerun.

## Lessons

- Before a run, estimate from the slowest single file, not only the total over the cores, and tell
  the user both. On 2026-12-22 a check announced as 45 minutes was unfinished after two
  hours and expected to take over three.
- Check that a test can fail, and count its errors, before believing a zero.
- Do not call a break "generated files only" before trying the edits on real certified files.
- A scan answers only for the features it compares: name the ones left out.

## Constraints

- At most 16 CPUs and one or two GPUs: the permission for 32 ended on 2026-12-22. Ask before
  anything over about 10 minutes, and send long runs to tigris.
- Do not pull or change tigris's checkout while job 1468103 is queued or running.
- Detectors trained before the store updates were trained on other body sums: do not rescore them
  from the store.

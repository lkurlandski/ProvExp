# Resume: the seventh review, then the stores

**Goal.** Rounds of review repeat until one finds no bug. Then the stores are updated once, and the
hierarchy of edits starts (decisions 33, 35, 36, 37).

Read first: decision 37, and `docs/evidence/mab-actions.md`, "The sixth review and its fixes".

**Where it stands.** The sixth review found bugs, several of them in the guarantee for complete
files, on generated files. They are fixed, tested and committed (not pushed). 28 evaluation malware
leave the population, and 33 move from complete to incomplete.

## 1. The seventh review

Start from the fuzzer, `artifacts/experiments/sixth-review-2026-12-22/fuzz6.py` (against the whole
direction table; `fuzz6.py SEED SECONDS TAG`). Scope:
- what it does not build: 64-bit files, more than 8,192 imports, SectionAlignment below a page, an
  overlay with a certificate, overwrites (`slk`, `dos`, `hdr`, `ent`, the three of decision 33);
- the sixth review's fixes themselves, on real files with these shapes (`lost.parquet` and
  `moved.parquet` there);
- the fixes' speed: every check of the population now parses the import table once more.

## 2. Read the runs that were going

- **Tigris job 1468103** (6.3's sequences on 1,375 incomplete files), queued on 2026-12-22 with the
  code from before decision 36. Report: `artifacts/sequences-2026-12-22/1-audit/fill-sequences/`
  `check-image/` there. Expected: `net_union` and `net_full` 0, `step_full` above 0, no errors.
  Decision 35 needs it. It does not cover the fifth review's bug 1 or the sixth's.
- **The catalogue check on 200 files** (workstation, old code): `catalogue-{s0,s2,s3}/loose/` under
  `artifacts/experiments/fix-evidence-2026-12-22/table/1-audit/`. s1 passed, and so did the 40
  incomplete files (`closed` false, as expected). A shard without `report.json` and without a
  `catalogue_checks.py` process died: rerun it on tigris (`shard.sh`, `lists/`).

## 3. Finish `identity_check.sh`

Once no shard runs: `1-audit/catalogue-checks/run.sh` must pass `--db "$DB"` when `DB` is set, in its
default mode (`identity_check.sh` already sets it). Then run the check into a new `OUT_ROOT` under
`artifacts/refactor-baseline/`, and compare with `id34-new` there.

## 4. After a review that finds no bug

- One update of the feature stores and population lists, on both machines. Not measured before: the
  training files, and pefile's warning features on all test files. Tigris's store also needs
  `recut-body`.
- The full catalogue check on tigris (about 350 CPU-hours).
- The hierarchy of edits, in its own session. Details: `docs/evaluation-plan.md`, A3.

## Manuscript changes to make as one batch

- 5.4 and D.3: accepted. 5.4's "up to nine edits" also needs job 1468103 to be clean.
- D.3 for decision 36: some section holds data; an incomplete file whose kept imports or exports the
  end cuts is left out; a relocation table that goes on past the image makes a file incomplete. The
  sentence "those the parser already read stay as they are" is true only with the second rule.
- D.3 for decision 37: the imports stay within the parser's limit; a section the end cuts does not
  overlap another; a load configuration that names a missing section makes a file incomplete.
- The counts: 939 + 33 test malware move from complete to incomplete, 63 + 28 leave.
- 6.3, "Evidence on incomplete files": the counts of job 1468103, and the 592 files with a skipped
  table. State what the test does not reach.
- Derived-Additions covers incomplete files: 6.1, Table 3's caption and its Certified cell, 6.3. Its
  final numbers come from the Table 3 rerun.

## Lessons

- Give a hostile test a file that must break. The first fills of `attack63.py` broke nothing at all.
- Before a run, estimate from the slowest single file, and tell the user.
- Count a test's errors before believing a zero, and name the features a scan leaves out.
- Do not call a break "generated files only" before trying the edits on real certified files.

- A fuzzer finds what reading does not: 5 of the sixth review's causes came from it. Check that a
  feature is constrained before calling its fall a break.

## Constraints

- At most 16 CPUs and one or two GPUs. Ask before anything over about 10 minutes, and send long runs
  to tigris.
- Do not pull or change tigris's checkout while job 1468103 is queued or running.
- Detectors trained before the store updates were trained on other body sums: do not rescore them
  from the store.

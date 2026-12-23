# Resume: update the stores once, then the hierarchy of edits

**Goal.** The search for parser and population bugs is over: its stopping rule is met (decision 38).
Update the stores, population lists and direction tables once, for all fixes since decision 31. Then
start the hierarchy of edits (decisions 33, 35).

Read first: decision 38, and in `docs/evidence/mab-actions.md` the section "The layout search".
Do not look for more bugs. If one turns up, sort it by decision 38: fix it if it affects a real file
or the fix is cheap, otherwise write it down as a known limit.

## 1. Read tigris job 1468103

6.3's sequences on 1,375 incomplete files, with the code from before decision 36. Still queued on
2026-12-22 (`ssh lk3591@tigris.rc.rit.edu`; the short name does not resolve). Report:
`artifacts/sequences-2026-12-22/1-audit/fill-sequences/check-image/` there. Expected: `net_union`
and `net_full` 0, `step_full` above 0, no errors. Decision 35 needs it.

## 2. Update the stores (ask the user first: long runs)

- Feature stores and population lists, on both machines. Tigris's store also needs `recut-body`.
- The direction tables, `fill-exports-image` first: the entry-name cells of `app`, `shf` and `hgr`
  become `+-` (40 cells; the hand-changed copy is
  `artifacts/experiments/layout-search-2026-12-22/directions_sums.csv`). Compare with it.
- Measured on 16,384 training files: 0.09% of the rows change beyond pefile's warnings, 1.9% with
  them. Cost of `sums`: at most 100 CPU-hours, 6 to 7 hours here or about 1.5 on a tigris node.
- Decide first: re-extract every file, or only patch the rows that change.
- Expected on the test files: one more complete malware file becomes incomplete, on top of decision
  36's and 37's counts.

## 3. The full catalogue check on tigris

First ask the user to approve the fix of its slow step: merge the overlapping ranges of `dbg`
(`docs/evidence/mab-actions.md`, "Before the stores' update"). It turns 48 minutes into seconds, and
the check then costs about 190 CPU-hours. The local shards s0 and s2 were stopped: do not rerun them.

## 4. The hierarchy of edits, in its own session

Details: `docs/evaluation-plan.md`, A3.

## Manuscript changes to make as one batch

- 5.4 and D.3: accepted. 5.4's "up to nine edits" also needs job 1468103 to be clean.
- D.3 for decision 36: some section holds data; an incomplete file whose kept imports or exports the
  end cuts is left out; a relocation table that goes on past the image makes a file incomplete. The
  sentence "those the parser already read stay as they are" is true only with the second rule.
- D.3 for decision 37: the imports stay within the parser's limit; a section the end cuts does not
  overlap another; a load configuration that names a missing section makes a file incomplete.
- D.3 for decision 38: a data directory past the last section makes a file incomplete. This part of
  the guarantee is tested by the search, not proven; say what it does not show.
- The counts: 939 + 33 + 1 test malware move from complete to incomplete, 63 + 28 leave.
- 6.3, "Evidence on incomplete files": the counts of job 1468103, and the 592 files with a skipped
  table. State what the test does not reach.
- Derived-Additions covers incomplete files: 6.1, Table 3's caption and its Certified cell, 6.3. Its
  final numbers come from the Table 3 rerun.

## Lessons

- Give a hostile test a file that must break, and count its errors before believing a zero.
- Try every mode of a search at scale before a final run: 993 altered real files were too few.
- Before a run, estimate from the slowest single file, and tell the user.
- Do not call a break "generated files only" before trying the edits on real certified files.

## Constraints

- At most 16 CPUs and one or two GPUs. Ask before anything over about 10 minutes, and send long runs
  to tigris.
- Do not pull or change tigris's checkout while job 1468103 is queued or running.
- Detectors trained before the store updates were trained on other body sums: do not rescore them
  from the store.

# Resume: plan how to find the remaining bugs, then the stores

**Goal.** Six rounds of review each found bugs that the one before missed. Before looking for more,
plan a method that finds them systematically and says when to stop. Then carry it out, update the
stores once, and start the hierarchy of edits (decisions 33, 35, 36, 37).

Read first: decision 37, and in `docs/evidence/mab-actions.md` the sections on the reviews, the
parser fix and the unaligned section. They are the list of known bugs.

**Where it stands.** The sixth review's bugs are fixed, tested and committed (not pushed). All its
cases are generated files. The last run of its fuzzer, on 16,000 generated files, found nothing.

## 1. Plan the method (first task; no bug hunting before the user agrees to the plan)

**Why the rounds did not converge.**
- The claims rest on how pefile behaves after any allowed edit of any covered file. Its special
  cases combine, and a reader finds only the combinations they think of.
- Each fix covered the shape found, and most of the sixth review's bugs were in or next to earlier
  fixes.
- Tests on real files say little: these shapes are rare or absent there.
- The fuzzer came only in round six. It found five causes that reading had missed.

**What the plan must settle.**
1. *The claims to test*, each as a check a program can make: directions (one edit, and original to
   final), closure of the complete files, exact predictions. Which file group and which operations
   each covers.
2. *The known bugs, sorted by cause*, all six rounds: what the parse depended on (the file's
   length, SizeOfImage, a pointer, the read before, a limit) and which operation changed it. Which
   pairs of dependency and operation has nobody tried?
3. *How to search.* Compare at least these, and combine them if that is better:
   - extend the fuzzer: 64-bit files, SectionAlignment below a page, certificates and overlays, the
     symbol limit, every operation (the overwrites included), and altered copies of real files;
   - list every value pefile's parse of the four tables reads, from the code or from a trace, and
     argue or test each one against each operation;
   - define the population by what a normal layout is, instead of by a growing list of exclusions.
     This could rule out whole families of bugs. Its cost in certified malware is not measured, and
     it would touch decision 32 (unaligned sections stay in): the user decides.
4. *Proof that the search works.* Switch off each earlier fix in turn: the search must find that
   bug again. One it cannot find shows what it does not build.
5. *A stopping rule, set before the run*: how many files and edits, of which kinds, with no find,
   and whether one last read of the code follows. State what the rule cannot show: a fuzzer never
   finds a shape it does not build.
6. *The cost*: CPU time from a smoke test, and what is new code.

Give the user the plan with a recommendation and the case against it.

**What exists.** `artifacts/experiments/sixth-review-2026-12-22/`: `fuzz6.py SEED SECONDS TAG`
(checks the whole direction table; small 32-bit files, no overwrites), `triage6.py` (sorts finds by
known shape), `scan6.py` and `cost6.py` (real files with a shape, and a fix's cost), `lost.parquet`
and `moved.parquet` (real files the last fixes affect). A smaller fuzzer is in
`tests/test_ember2024_layouts.py`.

**Also to check.** The speed of the population checks: each now parses the import table once more.

## 2. Read the runs that were going

- **Tigris job 1468103** (6.3's sequences on 1,375 incomplete files), queued on 2026-12-22 with the
  code from before decision 36. Report: `artifacts/sequences-2026-12-22/1-audit/fill-sequences/`
  `check-image/` there. Expected: `net_union` and `net_full` 0, `step_full` above 0, no errors.
  Decision 35 needs it. It does not cover the fifth review's bug 1 or the sixth's.
- **The catalogue check** (workstation, code from before decision 36) is over: 100 complete files
  (s1, s3) and 40 incomplete ones passed. s0 and s2 were stopped, and their results are lost. Do not
  rerun them: the full check replaces them, once its slow step is fixed (section 4).

## 3. Finish `identity_check.sh`

No shard runs any more. `1-audit/catalogue-checks/run.sh` must pass `--db "$DB"` when `DB` is set, in its
default mode (`identity_check.sh` already sets it). Then run the check into a new `OUT_ROOT` under
`artifacts/refactor-baseline/`, and compare with `id34-new` there.

## 4. Once the stopping rule is met

- One update of the feature stores and population lists, on both machines. Not measured before: the
  training files, and pefile's warning features on all test files. Tigris's store also needs
  `recut-body`.
- The full catalogue check on tigris. First fix or limit the exact prediction (`_c1`) of the `dbg`
  overwrites, which took up to 3.3 hours for one edit. No estimate of its cost holds until then
  (`docs/evidence/mab-actions.md`, "The catalogue check on 200 evaluation files").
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

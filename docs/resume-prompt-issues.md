# Resume: second review of the "issues" work

**Goal.** One more round of analysis and bug hunting on this track (user, 2026-12-21), before the
work on the hierarchy of edits starts. Review everything done since 2026-12-20, the first review's
own changes included: look for bugs, mistakes and flaws in the reasoning, and summarize the findings
briefly to the user.

The track: published attacks were found to make edits that our threat models did not cover, and some
of our own operations did not match the published ones. Code, data, tables, tests, decisions and two
manuscript passages changed.

## How to review

- Take nothing recorded as established. The notes, commit messages, docstrings and tests were
  written by the sessions that made the changes. A test or check can share the mistake of the code
  it checks, and a decision the user approved can rest on a wrong explanation or measurement.
- Form your own view first: read the code and the diffs, work out what should hold, and only then
  read the evidence document and compare. The first review gets no more trust than the work it
  reviewed: its fixes were written, tested and documented by one session.
- Look at the reasoning as well as the code: definitions, what each argument assumes, whether a
  check could have failed, which files and edits it ran on, and whether the conclusion follows.
- Verify a finding before reporting it (a file, an edit, a recomputed number), and say which
  findings are confirmed and which are only suspected. Rebut your own criticism before keeping it.
- Do not fix anything during the review: collect the findings, with what each would change. A
  settled decision is not reopened without evidence that its basis is wrong.

## What to review

**The diff:** `git log 6477ac6..HEAD`, and `git diff 6477ac6 HEAD -- src pipeline tests third_party
manuscript`. The commits that change more than documents:

| Commit | Subject |
|---|---|
| `8ca014e` | body sums cut at the section table's end; gaps before any section (decision 31) |
| `9abe3db` | the format exploit in `third_party/secml_malware` |
| `9eec9f7` | `2-features/recut-body`: the store of features updated in place |
| `6814e2b` | manuscript: the insertion operation |
| `e311865` | sections that start unaligned (decision 32) |
| `ff7ee4c`, `075e34f` | three overwrites, a threat model that holds them, tables and checks (decision 33) |
| `03a9f17` | the first review's corrections (decisions 31 and 32, as amended), and a second store update |

**The reasoning:** `docs/decisions.md`, 30 to 33, and `docs/upstream-issues.md` §16.

**The measurements:** `docs/evidence/mab-actions.md`. Scripts in `docs/evidence/mab-actions/`;
scripts and outputs in `artifacts/experiments/` (workstation), the folders dated 2026-12-20 and
2026-12-21: `mab-actions`, `uncovered-edits`, `content-shift` (two), `amg-actions`, `new-rung`,
`declared-start`.

**The updated store:** `artifacts/scaleup/2-features/sums`. It was updated twice; both updates are in
`manifest.json` and `patches/`, the log of the second in `2-features/logs/recut-body.log`.

**Questions to answer for each change:**
- What does it claim, for which files and edits, and is that claim true?
- Does the code do what the decision and the notes say it does?
- Does it still agree with the rest: the paper's definitions, the other operations, the population,
  the tables, the attacks, the store, earlier results that we still cite?
- Is it the right change for the problem, and was the problem described correctly?

## What the first review did not cover

Read this after a first pass of your own. The first review did not rerun or check:
- the pilot detectors and their accuracy numbers;
- the runs of MAB-Malware's and AMG's own code, neither the old ones nor on the corrected package;
- whether any edited file still runs on Windows (every such claim is an argument, not a test);
- the direction table from the 20,000 training files, and the catalogue check on the 2,000
  evaluation files (about 11 and 116 CPU-hours: ask first);
- the package's own final code in the random edit sequences: they ran on a prototype copy
  (`declared-start/code-refuse`) with the same rules, and only the tests ran on the package;
- the full test suite, and `pipeline/setup/identity_check.sh`, after the corrections.

## The report

Brief and in plain, complete sentences: the most serious findings first, each with what is wrong,
how it was verified and what it affects; then what was checked and held, and what was not checked.
Say it plainly if little or nothing is wrong. The user got lost in the details of the first review:
say first what each finding means for the guarantee or the paper, and keep file names, offsets and
function names out unless asked.

**After it (order agreed with the user, 2026-12-21):**
1. The hierarchy of edits, in a session of its own: its levels, order and names (decision 33).
2. The direction table and the catalogue check at full scale, once the operations are settled.
3. The adaptive attack's missing operations, the detector, and the manuscript.

Details: `docs/evaluation-plan.md`, A3, "Edits that the threat model misses".

## Constraints

- At most 16 CPUs and one or two GPUs on the workstation. Estimate run times, and ask before
  anything over about 10 minutes.
- Do not touch tigris's checkout until jobs 1464139 and 1464140 are done; check them before any
  push, and tell the user before any `scancel`. Its store still needs `recut-body`.
- Detectors trained before the store updates were trained on other body sums: do not rescore them
  from the store.

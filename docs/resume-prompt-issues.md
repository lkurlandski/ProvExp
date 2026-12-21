# Resume: fourth review of the "issues" work

**Goal.** Another round of analysis and bug hunting on this track. The rounds repeat until one finds
no bug; only then does the session on the hierarchy of edits start (user, 2026-12-21). Review
everything done since 2026-12-20, the three earlier reviews' changes included: look for bugs,
mistakes and flaws in the reasoning, and summarize the findings briefly to the user.

The track: published attacks were found to make edits that our threat models did not cover, and some
of our own operations did not match the published ones. Code, data, tables, tests, decisions and two
manuscript passages changed.

## How to review

- Take nothing recorded as established. Notes, commit messages, docstrings and tests were written by
  the sessions that made the changes, and a check can share the mistake of the code it checks. The
  third review's fixes were found, written, tested and documented by one session: start with them.
- Form your own view first: read the code and the diffs, work out what should hold, and only then
  read the evidence document and compare.
- Look at the reasoning as well as the code: definitions, what each argument assumes, whether a
  check could have failed, which files, edits *and tables* it ran on, and whether the conclusion
  follows.
- Verify a finding before reporting it, say which are confirmed and which only suspected, and rebut
  your own criticism before keeping it.
- Do not fix anything during the review: collect the findings, with what each would change, and ask.
  A settled decision is not reopened without evidence that its basis is wrong.
- Keep each script to about a minute, and run independent ones side by side.

**Where the earlier rounds went wrong**, as places to look:
- A fix for one group of features (the body sums) was not followed through to the others read from
  the same bytes (entropy, imports).
- Checks compared with the table in use only. It is lenient about complete files, because one table
  serves both groups, so it hid an error in the argument for complete files.
- A rule was argued per table where the parser reads per entry, and the generated files almost never
  held a table that crosses two sections: "no violation" said little.
- A count of natural files used the same incomplete list of reads as the rule it was judging, and
  found none where there were two.
- Generated files had no imports, exports or relocations, and natural files rarely have the layout
  in question.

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
| `ff7ee4c`, `075e34f` | three overwrites, a threat model that holds them, tables, checks (decision 33) |
| `03a9f17` | the first review's corrections (decisions 31 and 32), and a second store update |
| `926e3a2` | the second review's: tables before an unaligned section's start, declared entropy |
| `e9e155f` | the third review's: every entry the parser reads, entropy under header overwrites |

**The reasoning:** `docs/decisions.md`, 30 to 33, and `docs/upstream-issues.md` §16.

**The measurements:** `docs/evidence/mab-actions.md`. Scripts and outputs are in
`artifacts/experiments/` (workstation), the folders dated 2026-12-20 and 2026-12-21. The second
review's is `second-review-2026-12-21`: `fuzz.py` and `fuzz2.py` generate files with odd layouts
(the second with imports, exports and relocations) and run random operations against the tables.
The stored table for complete files (`3-directions/loose`) predates the last fix, so `fuzz2.py`
reports entropy violations against it unless `SMALL` names a table derived with the current code
(`out/t-new-loose/directions_sums.csv`, from 120 files).

**Questions for each change:** What does it claim, for which files and edits, and is that true? Does
the code do what the decision says? Does it agree with the rest: the paper's definitions, the other
operations, the population, *both* tables, the attacks, the store, earlier results we still cite?
Was the problem described correctly, and is this the right change for it?

**About the newest change in particular** (`_read_starts`, `HEADER_OVERWRITES`; evidence document,
last section; scripts in `third-review-2026-12-21`):
- Is every read a feature depends on walked, for 64-bit files too? The generated files are 32-bit.
- The walk goes on where pefile gives up. Can that take a file out of the population after an edit?
- `read_below_sections` still uses the declared sizes (`_table_reads`). Does the same mistake matter
  for tables below the first section?
- Does the new appendix paragraph (Appendix D, "Population") say what the code does?

## Known and open

A table with no end at the last section can run into a section added after it (third review, argued
and not tried).

Found by the second review, older than this track, and not fixed. Confirmed on generated files only
(evidence document, last section). Decide with the user whether to fix each or leave it:
- a table at an address in no section, or read through a section without data: imports or exports
  can fall under the table in use. Few audit malware have such a layout, and none is known to break.
  Try the files that read through a section without data first: the program may still run, since
  the loader sees zeros where the parser reads bytes of the file;
- an import descriptor the parser skips can become readable, or an invalid import be dropped;
- a file none of whose sections holds data leaves the population when its headers grow.

## What no review has covered

Read this after a first pass of your own.
- the pilot detectors and their accuracy numbers;
- the runs of MAB-Malware's and AMG's own code;
- whether any edited file still runs on Windows (every such claim is an argument, not a test);
- the direction table from the 20,000 training files, and the catalogue check on the 2,000
  evaluation files (about 11 and 116 CPU-hours: ask first). The stored tables predate the fixes;
- the pipeline's catalogue check on the final code, and `pipeline/setup/identity_check.sh`.

Checked by the second review: the full test suite; 1,812 rows of the store against fresh extraction;
the format exploit's patch, byte by byte on 12 files.

## The report

Brief and in plain, complete sentences: the most serious findings first, each with what is wrong,
how it was verified and what it affects; then what held, and what was not checked. Say first what
each finding means for the guarantee or the paper, and keep file names, offsets and function names
out unless asked. Say plainly if nothing is wrong. End with whether another round is needed: a round
that finds a bug is followed by its fix, an evaluation of the fix, and another round.

**After the last round (order agreed with the user, 2026-12-21):**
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

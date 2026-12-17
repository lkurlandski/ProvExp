# Limitations of the guarantee: the analysis and the plan

Written 2026-12-16 from a session in which Claude recapped the work on the population hole and the
user agreed with the assessment. Part 1 is that recap, lightly compressed. Part 2 is the plan for
the limitations, proposed by Claude, whose elements are taken in order, each in its own session.
Details: `docs/evidence/closure-options.md`, `docs/evaluation-plan.md` (*The population hole*).

**Being closed (decisions 24 and 25, 2026-12-17).** Part 1 is background. Part 2 is replaced by the
four tasks in `docs/resume-prompt-limits.md`: element 4 in a small form, element 5 only as an attack
on the incomplete files, and element 6. Elements 2 and 3 are not pursued. Do not work from Part 2.

# Part 1: the recap

## The problem

- The detector scores a file from its features. The attacker makes *edits* from a fixed list, the
  *threat model*. The *direction table* says, for each feature, whether those edits can raise it,
  lower it, both or neither. The detector is trained so that no movement the table allows lowers
  the score.
- The table is right only for files that react to edits as we declared: the *population*. A file is
  *certified* if it is detected and in the population.
- Files outside the population are the *hole*. It has two parts.
  - *Starting outside.* Derived-Sums detected 177,159 of the 199,892 test malware and certified
    160,219. Of the other 16,940, 15,546 are *incomplete* (their headers locate content past the
    file's end) and 1,394 have an unusual layout.
  - *Escaping.* A write outside the threat model takes a certified file out. Raising the image size
    in the header did so on all 1,849 files tried.
- It was a gap in the proof, not a known weakness: no attack evaded Derived-Sums on these files.

**The running example.** Malware `5144dd8e…` is 4,895 bytes long, and its headers describe 7,168.
Its import list should start at byte 5,676. Appended bytes become that missing content, which the
table for appends did not allow:

| Feature | Before | After an append | Old table for appends |
|---|---|---|---|
| Libraries imported | 0 | 1 (a small import list) | cannot change |
| Entropy of the cut-off section | 3.97 | 0.81 (zeros), 7.70 (random bytes) | cannot change |

The old table for *all* edits combined, which the detector is trained on, did hold for the four
appends tried, and the score did not fall (0.968 to 0.970; threshold 0.807).

## What we did

1. **Described the appends correctly.** Bytes past the end of an incomplete file can fill what is
   missing. The table was derived again on the 20,000 training files, for a wider population that
   admits incomplete files (the *fill population*).
2. **Found that the usual argument fails.** For long sequences the old guarantee uses *closure*: no
   edit takes a file out of the population, so the table holds at every step. The fill population
   is not closed:

   | `5144dd8e…` | Library the parser sees | In the fill population? |
   |---|---|---|
   | Original | none | yes |
   | After append 1, which stops inside the name | `kernel32.d` | no |
   | After append 2, which finishes it | `kernel32.dll` | yes |

   Libraries are counted in buckets chosen by name, so append 2 lowers the count of
   `kernel32.d`'s bucket from 1 to 0, and the table says that count can only rise.
3. **Compared only the two ends.** From the original to the final file, one library was added and
   nothing fell. This *net change* is what an attacker needs to turn in their favor (option (c);
   Proposition 3, Net changes, in §3.3).
4. **Made it usable and tested it.** The export features were split by sign so that they only rise
   (256 features); a layout where an inserted gap broke the table was excluded (four certified
   files); Derived-Sums was retrained; and sequences of up to nine edits were applied to 1,347
   certified incomplete files. Of the example's 441 edited versions, 18 break the table against the
   previous step and none against the original.

## How well it worked

| Of 199,892 test malware | Before | Now | Change |
|---|---|---|---|
| Detected, 1% FPR | 177,159 (88.6%) | 176,891 (88.5%) | -268 |
| Certified, 1% FPR | 160,219 (80.2%) | 174,510 (87.3%) | +14,291 |
| Detected, 0.1% FPR | 141,185 (70.6%) | 140,268 (70.2%) | -917 |
| Certified, 0.1% FPR | 130,079 (65.1%) | 138,290 (69.2%) | +8,211 |

- 98.7% of the detected malware is certified (before: 90.4%). Of the 2,381 left, 2,320 have an
  unusual layout, so being incomplete is almost never the only reason.
- The sequence check found 0 net violations in 610,376 edited files, and 16,282 step by step, so it
  can find failures. It says nothing about sequences of other kinds.
- Escaping saw no measured progress at the time. Part 2, element 1 has a first result.
- The change of -268 is within what one training run can show: the new detector misses 2,083 files
  that the old one caught and catches 1,815 that it missed.

## Strengths

1. A large gain in certified files for a small loss in detection.
2. It proves what the robustness result states: the final file against the original.
3. It does not assume which files run, and adds no hand-written rule for incomplete files.
4. The idea is not specific to PE, though we have shown it only there.

## Weaknesses, most serious first

1. **Escaping is open.** The attacker can still leave the population with one write. This weakens
   the guarantee for every file, not only the incomplete ones.
2. **The evidence is weaker in kind.** With closure, checking one edit at a time extends to any
   length. The net change is checked only for the sequences we tried; only imports and exports have
   an argument at any length.
3. **The model of what a fill does is written by hand,** and an experiment corrected it once (the
   entropy of a filled section).
4. **The check has gaps.** Export tables were filled on 230 of the 347 files that declare one past
   their end. Tables over 64 MiB past the end were skipped, and section data was filled up to 1 MiB.
5. **No attack has targeted the new detector,** and the adaptive attack never builds the missing
   structures. (Corrected 2026-12-17: it does append to these files, with donor bytes.)
6. **The added files may be few programs.** Of 1,000 certified incomplete files drawn at random, 228
   share their first 1,024 bytes and have 226 different lengths, which looks like one program cut
   off at arbitrary points. The four largest such groups hold 420 files. §5.4 (Population) says
   these are "whole files, not damaged copies", which we cannot support.
7. **The paper gets harder to explain:** two routes to the guarantee. §5.4 also says that no edit
   of ours takes a file out of the population, which is false for the fill population.

## Not caused by this work: the price

The detector misses malware that the unconstrained one catches, because it may not use evidence
that the modeled edits can fake. At 1% FPR it misses 23,001 test malware; the unconstrained
detector catches 18,591 of those. That is ten times the 2,381 files left in the hole.

**Much of this price may be undertraining.** The sweep of decision 18 finished on 2026-12-14, but no
document recorded its result (`4-detectors/sweep/table.json`). Every detector had
stopped at 500 trees while still improving. With up to 10,000 trees, the setting chosen on
validation gives on the test set (one run each, and the table from before the fill population):

| | Unconstrained | Derived-Sums | Price (points) |
|---|---|---|---|
| 1% FPR, 500 trees (the paper) | 97.4% | 88.6% | 8.8 |
| 1% FPR, chosen setting | 98.3% | 93.6% | 4.7 |
| 0.1% FPR, 500 trees (the paper) | 91.5% | 70.6% | 20.8 |
| 0.1% FPR, chosen setting | 93.6% | 80.4% | 13.2 |

This matters to the plan because adopting it changes the detector that the attacks must run on.

# Part 2: the plan

**Changed on 2026-12-17 (decisions 20 to 22).** Element 1 is finished: option B is adopted, three
layout rules were added, and part (b) was stopped. Element 4 comes next, because it decides whether
the incomplete files are worth elements 2 and 3, which matter only for them.

| # | Element | Weakness | Cost | The user decides |
|---|---|---|---|---|
| 1 | Close the escapes | 1 | a session or two; small retraining | which writes join the threat model |
| 2 | An argument for sequences of any length | 2 | mostly thinking; one check | whether it enters §3.3 |
| 3 | Test the fill model and close the check's gaps | 3, 4 | one cluster job, shared with 2 | - |
| 4 | Find out what the added files are | 6 | under an hour, local | how the paper describes them |
| 5 | Fix the detector, then attack it | 5 | the largest: a round of attacks | whether to adopt the sweep's settings |
| 6 | Rewrite the paper's account | 7 | writing | - |

**Why this order.** Element 1 comes first because it concerns every file, and it can change the
table. Element 2 follows because element 1 may rest on it. Element 5 waits for 1 to 3, so that the
attacks run once, on the final detector. Element 4 depends on nothing and can be done at any time.

## Element 1: close the escapes

**Part (a): the image size.** The table already says that the image-size feature can only rise, and
raising it is all this write does. What breaks is the next step: an added section recomputes the
size from the sections and lowers it again, though never below the original's, since sections are
only added.

*First result (2026-12-16, `docs/evidence/closure-options/image_size.py`).* On 300 files of the fill
population, all under 1.5 MB (150 complete, 150 incomplete), we raised the image size by one
alignment, by 16 MiB, or to the maximum, then applied every operation. Of 36,454 edited files, 0
break the table against the original. Step by step, 4,314 do, all through the image-size feature.
This covers one operation after the write, not longer sequences.

| Option | What changes | For | Against |
|---|---|---|---|
| A: net change | The write joins the threat model; the population keeps its clause for the original | Expected: same table, no retraining | Complete files lose closure too and rest on element 2 |
| B: let the feature move both ways | The detector drops the feature; the clause goes | Expected: complete files keep closure; up to 839 more certified | Costs detection: the feature is 27th of 3,911, with 0.5% of the model's gain |

*Recommendation:* measure B first, by rederiving the table, checking it and retraining. Take B if
it costs no more than a training run's noise, and A otherwise. The 839 are the uncertified detected
files that fail only this clause. In the small sample, files that start with too large an image also
moved other features, so expect fewer than 839.

*Result (2026-12-16):* B has no measurable cost over five seeds, and admits 239 more test malware,
not 839. The numbers and the open questions are in `docs/resume-prompt-limits.md`.

**Part (b): every other header write.** *Stopped (decision 22); kept as the record.* Our
list of escapes has six hand-picked writes. Replace it
with a sweep: every header field, directory entry and section-table field, several values each, on
a sample of certified files. For each write, ask three things: does the file leave the population,
does a feature break the table, and can the score fall below the original's?

- *Already known for the fill population* (299 files): the certificate and debug writes stay in and
  respect the table. The reserved architecture entry stays in, but moves two features the table
  holds fixed.
- *Why it matters beyond escapes:* 69 header, directory and section features that no modeled edit
  touches carry 82% of the model's gain, and the DLL flag alone 41%. The guarantee says nothing
  about writes to them. A reviewer will ask which of those writes an attacker can make for free.
- *The decision it feeds:* which writes join the threat model, each with its measured price. The
  reason to include or exclude a write must come from what published attacks do, not from our
  beliefs about the Windows loader.

**Counts against us:** many free-looking writes that lower the score, or a price for covering them
that undoes the gain. Then the threat model's boundary has to be argued openly in §5.

## Element 2: an argument for sequences of any length

**The idea.** Closure works because a property of the *file* survives every edit. For net changes,
look for a property of the *pair* (original, current file) that survives every edit:
- every item the parser found in the original is still there, and has changed only in directions the
  table allows;
- everything else in the current file was added, so it can only raise the counts marked "up";
- the image size is at least the original's (if option A is taken).

If each single edit preserves this, it holds after any number of edits. The evidence is then of the
same kind as for closure: one edit at a time, extended by induction. The existing argument for
imports and exports is this one, for two kinds of item. This is the standard notion of an inductive
invariant, so it is a tool we use, not a contribution.

**Steps.** State it precisely; find which original items each operation can touch; then check it one
edit at a time from many intermediate files, including those built to be awkward.

**Expected difficulty:** a gap inserted inside filled section data pushes bytes out of the section.
We must show that they are always filled bytes, never the original's.

**Counts against us:** an edit that damages an original item while added content hides it in the
totals. The net result would then hold by luck, and the affected files leave the population. If no
clean property exists, we keep today's evidence and say so.

## Element 3: test the fill model and close the gaps

- **Coverage.** For each kind of item that can lie past the end, and each way a fill can change it,
  count the files that have it and the fills that exercised it. An empty cell is an untested claim.
- **Hostile fills.** Generate contents aimed at features the table holds fixed or one-way, rather
  than only well-formed structures.
- **The gaps.** Give a reason for each of the 117 export files that were not filled. Run the tables
  beyond 64 MiB and the section data beyond 1 MiB, or stop certifying those files.

The same harness serves element 2, so run both as one job (the last one: 45 min on 72 cores).

**Counts against us:** any effect the model does not declare. The entropy error was one.

## Element 4: what the added files are

- Group the certified files by their first 1,024 bytes and by malware family. Compare the 14,386
  incomplete ones with the 160,124 complete ones, since ordinary test malware also repeats.
- Report certified *groups* beside certified files, and correct the sentence in §5.4.

**Counts against us:** the incomplete files collapse to a few programs while the complete ones do
not. The gain is then real but narrow, and the paper must say so. It would not undo element 1,
which needs the net change or closure for every file.

## Element 5: fix the detector, then attack it

1. Read the sweep with the user and decide whether to adopt its settings (decision 18 says that a
   changed detector means attacking its rows of Table 3 again).
2. Train the final Derived-Sums once: the table from element 1 and the chosen settings. Use several
   seeds, so that small differences in detection can be told from noise.
3. Make the adaptive attack use what we now claim to cover: appends that fill, in one piece or cut
   and completed later, and the writes added in element 1. Attack certified incomplete files as
   well as the audit set, which has few of them.
4. Rerun the rows of Table 3 that changed.

**Counts against us:** any certified file evaded. Everything then stops until we know why.

## Element 6: the paper

§5.4 (Population), Appendix D.3 (Population), §6.3 (Where the guarantee holds), and §3.3 if element
2 succeeds. Aim for one route to the guarantee instead of two: if element 2's property covers
complete files as well, closure becomes its simplest case.

## Left out, with reasons

- **The other unusual layouts.** About 1,500 detected files, 0.8% of the test malware, spread over
  several clauses that would each need their own treatment.
- **The price**, beyond the sweep. It has its own track (`docs/resume-prompt-pivot.md`).

## Constraints from the user

- No position that rests on the files running, and no argument from assumed knowledge of Windows
  loaders. No parser or loader is the gold standard. Running about 1,000 or fewer extremely
  malformed files on Windows is an option; raise it only with the file count.
- No large modifications to the dataset. Prefer the model to a hand-written rule. PE only for now.
- Mock the table and what would count against us before any run.
- Whether the fill population is a separate tier for practitioners waits for the core work.
- The byte counts missing from the old table are not to be revisited (decision 19).

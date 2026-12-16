# Resume: recap of the work on the population hole

**Task.** Recap this line of work with the user, then decide together what comes next. Four
questions, in this order:
1. What problem were we trying to address?
2. What did we do to address it?
3. How well did it work?
4. What are the strengths and weaknesses of the approach?

Do not plan, build or run anything until the user is satisfied with the recap. The user has been
away from the details: explain in plain words, define each term when it first appears, use one
concrete file as the running example, and take one question at a time. Be as harsh on the approach
as a reviewer would be. The notes below are material for the answers, gathered by Claude on
2026-12-16. The user has not reviewed them as a recap: check a number before leaning on it.

Sources: decision 19 (`docs/decisions.md`); *The population hole* to the end of
`docs/evaluation-plan.md` (every number); `docs/evidence/closure-options.md` (the options and the
arguments); §3.3, §5.4 and §6.3 of the manuscript.

## 1. The problem

- The guarantee says that no edits in the threat model lower a certified file's score. It holds
  only for files in the *population*: complete PE files with a plain layout. Derived-Sums detected
  177,159 of the 199,892 test malware and certified (detected and in the population) 160,219.
- The *hole* is everything outside, and it has two parts:
  - *Starting outside.* 16,940 detected malware, 15,546 of them *incomplete*: their headers locate
    content past the file's end, so appended bytes become that content (a *fill*) instead of
    harmless extra data. The other 1,394 have an unusual layout.
  - *Escaping.* An attacker moves a file out with a write outside the threat model. Raising the
    image size, one header field, takes every file out. (Pointing the certificate or debug entry
    past the end is already covered: the population exempts their data.)
- It was a gap in the guarantee, not an observed evasion: no attack had evaded Derived-Sums on the
  102 detected audit malware outside the population, nor after the image-size write.

## 2. What we did

- Modeled what each operation does to an incomplete file, and derived a direction table for a wider
  population that admits them (the *fill population*).
- Found that this population is not closed: an attacker can append half an import table and complete
  it later, and the second edit alone lowers a count. Proposition 2 (Sequences) then does not apply.
- Chose option (c): guarantee the *net change* from the original file, not each step. Proposition 3
  (Net changes) in §3.3 states it.
- Split the export hash by sign, so that added exports only raise counts (256 new features).
- Fixed a hole found on the way: four certified files where an inserted gap lands inside a section.
- Derived the table on the 20,000 training files, retrained Derived-Sums, and counted again.
- Checked sequences of up to nine edits on 1,347 certified incomplete files.

## 3. How well it worked

| Test malware (199,892) | Before | With (c) |
|---|---|---|
| Detected, 1% FPR | 177,159 (88.6%) | 176,891 (88.5%) |
| Certified, 1% FPR | 160,219 (80.2%) | 174,510 (87.3%) |
| Certified share of the detected | 90.4% | 98.7% |
| Detected, 0.1% FPR | 141,185 (70.6%) | 140,268 (70.2%) |
| Certified, 0.1% FPR | 130,079 (65.1%) | 138,290 (69.2%) |

- *Starting outside:* 2,381 detected malware stay uncertified, against 16,940: 1,275 with an unusual
  layout and 1,106 incomplete files that the fill population does not admit.
- *Escaping:* not addressed directly. The image-size write is a layout clause, so it still takes
  every file out. Whether any other escape now stays inside was not measured
  (`1-audit/escapes` has not been rerun with the fill population).
- *The sequence check:* 0 violations of the net change in 610,376 edited files. Step by step, 16,282
  violate the table, so the check can fail.
- *Not measured:* any attack on the new detector. Table 3 still describes the old one.

## 4. Strengths and weaknesses

**Strengths**
- It certifies 14,291 more malware for 268 fewer detected at 1% FPR.
- It asks for what Corollary 1 states: a comparison between the original and the final file.
- It needs no argument about which files run, and no hand rule for incomplete files.
- The idea is not specific to PE: it applies where a parser reads declared but missing content.

**Weaknesses**
- It leaves the escaping half of the hole open.
- The evidence is weaker in kind. Closure is checked one edit at a time and extends to any length by
  induction. The net change is checked only for the sequences we tried. Imports and exports have an
  argument at any depth; the other features rest on experiment.
- The fill model was corrected once after an experiment contradicted it (section entropy). The
  checks after that found nothing, but the model is declared by us, not derived from the parser.
- The check skips some cases: tables more than 64 MiB past the end, missing section data beyond
  1 MiB, and added sections or gaps on the 6 files with a FileAlignment above 1 MiB. Of the 347
  files with an export directory past the end, 230 could be filled.
- The guarantee takes more explaining: two routes in §5.4, and a new proposition in §3.3.
- An intermediate file can score lower than the one before it, though not lower than the original.
- §5.4's statement that a defender recognizes the files outside the population from the parse no
  longer helps: an edited file seen outside may come from a certified original.
- One training run per detector, so the small differences in detection may be noise.
- It does not touch the price. 23,001 test malware are undetected with (c), about ten times the
  2,381 detected but uncertified. The unconstrained detector detects 97.4%.

## After the recap: candidates, none chosen

- Work on a limitation: the escapes, the unusual layouts, or a stronger argument for the net change.
- A fill-aware attack (the adaptive attack skips appends that fill), then the attacks on the new
  detector, and Table 3's Derived-Sums and Either flags rows.
- Rewrite §5.4 (Population), Appendix D.3 (Population) and §6.3 (Where the guarantee holds).
- Return to the price, which the user ranked before the population hole
  (`docs/resume-prompt-pivot.md`).

## Constraints from the user

- No position that rests on the files running, and no argument from assumed knowledge of Windows
  loaders. No parser or loader is the gold standard. Running a small set of extremely malformed
  files on Windows (about 1,000 or fewer) is an option; raise it only with the file count.
- No large modifications to the dataset. Prefer the model to a hand-written rule.
- PE only for now. Mock the table and what would count against us before any run.
- Whether the fill population is a separate tier for practitioners waits for the core work.
- The byte counts missing from today's table are not to be revisited (decision 19).

## Pointers

- Code: `src/provexp/featuresets/ember2024/{catalogue,population,fill,sums,instances}.py`
  (`FILL_PAST_END`, `FILL_APPEAR`, `gap_inside_section`, `SumsExportsFeatureExtractor`),
  `Change.keeps` in `src/provexp/reach.py`.
- Checks: `pipeline/1-audit/{population,escapes,fill-structures,catalogue-checks,fill-sequences}/`.
- Outputs on tigris, under `artifacts/scaleup/`: `3-directions/fill-exports/`,
  `2-features/sums-exports/`, `4-detectors/monotone-sums-fill/`,
  `1-audit/population/detected-monotone-sums-fill/`, `1-audit/fill-sequences/check/`.

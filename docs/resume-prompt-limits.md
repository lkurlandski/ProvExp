# Resume: the limits the population puts on the guarantee

**Task.** Assess, from scratch, the limitations of our approach caused by:

1. **an attacker moving a file out of the population**, and
2. **files that start outside the population**,

and determine what, if anything, can or should be done about each. "Nothing" is an acceptable
answer if it is argued. Discuss with the user before running anything that takes longer than a
few minutes, and before proposing a change to the population, the threat model or the paper.

**Start without conclusions.** Earlier sessions analysed parts of this (decisions 1, 8 and 11;
`docs/evidence/r7-population-escape.md`). Their measurements are evidence, but their reasoning
and verdicts are not to be adopted without rechecking them. The user found the previous attempt
(2026-12-14) muddled: proposals were made before the record was read, then contradicted without
saying so. Read first, then reason, then propose, and say plainly when a new claim reverses an
earlier one.

## What the population is

Read section 4.4 and Appendix D's population section in the manuscript (`_e_instances.tex`,
`_j2_ember.tex`; numbers from `main.aux`) and the code (`src/provexp/featuresets/ember2024/
population.py`, `catalogue.precondition`). In short: a file is in the population if it is
*complete* (nothing the parser locates lies past its end; the debug data and certificate are
exempt) and has a *plain layout* (five clauses). The guarantee (Corollary 1) needs the operations'
signatures to cover the threat model on the population, and the population closed under it.
Outside, the detectors still score files, without a guarantee.

## Constraints from the user (2026-12-14)

- **No position that rests on the files running.** Do not filter the dataset by whether files
  would load, and do not argue from assumed knowledge of Windows loaders, of which there are many
  versions. No parser or loader is the gold standard (CLAUDE.md).
- **No large modifications to the dataset.**
- **Prefer the model to a hand-written rule.** A rule added on top of the detector (for example,
  flag every file with an unusual layout) weakens the defense. Showing that the detectors handle
  such files reliably is better.
- PE only for now. Be harsh about novelty, and read the closest work before building (CLAUDE.md).
  Mock the table and what would count against us before any run (memory `mock-the-result-first`).

## Checked facts

- **Coverage (scale-up).** On the audit set the population holds 98.5% of the benign files and
  86% of the malware. Of the 1,000 audit malware, Derived-Sums detects 817, 715 of them in the
  population. On the test set it detects 177,159 of 199,892 malware, 159,003 in the population;
  of the 18,156 detected outside, 16,789 are incomplete and 1,367 have an unusual layout.
- **Audit set by category** (`artifacts/scaleup/1-audit/population/files.parquet`, one row per
  file with each clause): benign 985 in the population, 15 incomplete, 0 unusual; malware 864,
  127 incomplete, 9 unusual.
- **The incomplete files are as EMBER distributes them.** All 136 audit malware outside the
  population hash to their names (SHA-256) in the file store
  (`artifacts/scaleup/diag/s127/files.sqlite`), and their stored length is the parsed length. The
  15 incomplete benign files are not in that store and were not checked (the SimpleDB on tigris
  holds them). Every split uses only files held in full (decision 8 (iv)).
- **What lies past the end** (audit malware, 127 incomplete): 98 have section data past the end,
  81 the import table; 7 have only certificate or debug structures past the end. Median missing
  section data 336 KB; the headers describe a median of 5.5 times the file's length. Extremes:
  3 KB missing; a 65 KB file whose headers put its sections' end at 3.9 GB.
- **Closure.** No edit of our operations took a file out of the population (0 of 60,934; Section 4
  and decision 2). Closure is checked, not proven, since the conditions concern the parse rather
  than features.
- **Known exits.** An audit of single loader-ignored writes (run 137, decision 11) found three that
  take population files out: pointing the certificate or debug entry past the end, and raising
  `SizeOfImage` above what the sections need. The first two became the entry write (`ent`) and
  the population was widened for them (decision 11; cost about 4 points of TPR). The third is not
  one of our operations; Table 3's "Beyond" column reruns every full attack after it and evades
  no file of Derived-Sums.
- **Attacks outside.** No attack has evaded Derived-Sums on any file, including the 102 detected
  audit malware outside the population. None of the attacks was designed to exploit
  incompleteness or the unusual layouts.
- **Tried before.** Extending the signatures to incomplete files gives the strict table, in which
  2,559 of 2,568 features can be lowered (decision 8 (iv)).
- **Decision 11:** no router; one detector scores every file; the guarantee is proven on the
  population and measured outside it.

## Questions to answer

- For each part, what can an attacker actually gain, and how would we know?
- How do comparable certified defenses handle inputs their certificate does not cover, and how do
  they report it?
- Is there a way to shrink either part that stays within the constraints above, and what would it
  cost in detection, theory and compute?
- What should the paper say, and with what evidence?

Record what the user decides in `docs/decisions.md`, and the plan in `docs/evaluation-plan.md`.

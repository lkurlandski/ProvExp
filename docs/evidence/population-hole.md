# The population hole: the work on incomplete files

Moved word for word from `docs/evaluation-plan.md` on 2026-12-23. The work is closed (decisions 24
to 27), and later decisions (34 to 38) changed some counts. The analysis of the options:
`closure-options.md`.

## The plan and its results (approved by the user, 2026-12-14)

**Approach.** Leaving the population takes an edit outside the threat model (closure), and what it
gains is the undeclared changes our operations make on files outside it, chiefly appended bytes
filling content that incomplete files lack. So both parts of the hole reduce to the incomplete
files. No argument from the Windows loader. The steps, each gated on the one before:
1. *Done.* Count the population with the paper's loose check (`population.clauses`, `*_loose`).
   Audit set: 989 benign, 879 malware (112 incomplete, 9 unusual). Detected test malware: 160,219
   of 177,159 (15,546 incomplete, 1,394 unusual; 2026-12-16). §5.4 and §6.3 corrected.
2. *Done.* Model an append on an incomplete file precisely. The old strict table's `flag` lets it
   add and remove items of 14 kinds, an upper bound by construction. Scratch check: the 123
   incomplete audit files filled (half or all of the missing range; zeros, random, benign bytes; 738
   fills) moved no feature against the population's M_full table, but built no import or export
   table. Past the end in the 112 malware: section data 98, import 79, resources 84, exports 6.
   Expected: the precise model frees only export, header and data-directory features (fixed on the
   population, so unconstrained in the detector), not the strict table's 2,559.
3. *Done, closure fails.* A soundness check that builds valid structures in the gaps. The user
   decides between option (c), the guarantee for the net change from the original, and doing
   nothing (`docs/evidence/closure-options.md`).
4. If 2 and 3 hold: the population widened to incomplete files, the detectors retrained, Table 3's
   Derived-Sums and Either flags rows rerun (cluster; ideally with A1's retraining). *Derived-Sums
   is retrained; the rest waits for a recap with the user (2026-12-16).* Otherwise a
   fill attack on the detected malware outside the population, reported as measured there.

**Counts against us.** A precise table nearly as wide as the strict one; any feature moving against
it in step 3; an evasion by the fill attack.

*Pilot slice of step 2 (640 training files, 2026-12-14):* the fill model takes the population from
592 to 634 of 638 files and makes 132 more features two-sided (129 exports, `has_relocs`,
`has_dynamic_relocs`, `max_vsize_ratio`).

*Full derivation (20,000 training files, 2026-12-14):* fill population 19,711 of 19,983 PE files
(loose: 18,450). The evaluation-set check found no cell the table lacks (before the entropy fix
below; not rerun since, and the fix only widens). Against `loose/`, 232 features become two-sided
under M_add and M_shift (129 exports, 100 `section_split:entropy`, 2 data-directory, 1 section) and
130 under M_full.

*Step 3, soundness and closure (`1-audit/fill-structures`, 123 incomplete audit files, 2026-12-14):*
appends that write valid import tables, export tables and relocation blocks where the headers put
them (each alone and together; one entry or many; zero or random pad; ending at the structures, at
the section's end, or cut inside), compared with the fill table's append column.
- The first run found section entropy moving while the table held it fixed: `grow` moved only
  byte-counting terms. Fixed by `catalogue.FILL_GROW_FAMILIES` (commit 88f0a36), table rederived.
- Soundness after the fix: 0 of 2,492 fills move a feature against the table (85 files; 40 fills
  over 64 MiB skipped). Against the loose table all 2,492 violate it, so the check can fail.
- Closure fails: 294 fills leave the fill population, all through import or export items. 244 only
  because the directory's declared extent (RVA + Size, which `directory_locating` records as
  locating) runs past the end of a complete table; pefile reads import descriptors to the first
  zero one and uses the export Size only to classify forwarders, and a second append after these
  fills never moved an import or export feature (832 second appends; 18 moves, all on files still
  inside and allowed). 50 are real partial tables (a cut inside, or a section too small to hold the
  table): pefile reads bytes past the end.
- Options: first (a) exempting the declared extent, widening the model, or composition of appends.
  Superseded by the measurements below; the analysis is `docs/evidence/closure-options.md`.

*The composition premise (`1-audit/catalogue-checks`, `FILL=1`, the same 123 files, 2026-12-14):*
every operation of the catalogue on the fill population, against the fill table, plus adversarial
added sections whose content puts a valid import or export structure where the headers locate the
past-end directory, whole and cut inside its last string (`fill_whole`, `fill_cut`).
- The premise fails: an added section writes its content past the old end, so it fills as an append
  does. On the 68 passing files with a past-end import or export directory a section can reach,
  `fill_cut` leaves the population in 70 of 70 cases (63 imports, 7 exports; 4 import directories
  had no aligned cut) and `fill_whole` in 59 of 74 (extent only, as with appends; 16 directories
  lay before the section's aligned offset or over 64 MiB past it). `imp` adds a section too; its
  content is fixed, and none of its 556 edits left.
- No other operation leaves: 0 of 4,325 non-fill edits on the 114 passing originals (and none on
  the escaped copies). Soundness holds for every edit, the section fills included (0 violations).
- So composition must cover every operation that lengthens the file with content the attacker
  chooses past the old end (`app`, `sec`; `imp` only through its fixed table), not appends alone.

*The two options, measured (exploratory scripts, not yet pipeline steps; 2026-12-14):*
- Populations on the 15,546 incomplete detected test malware (certified today 160,223, 80.2% of the
  test malware): the fill population admits 14,449 (87.4%); exempting the import and export
  declared extents (a) adds 40; 9,556 of the 14,449 have the import directory wholly past the end
  and 400 the export directory. Keeping per-step closure needs those out (no directory past the end
  for a fill to build a partial table in): 4,800 admitted (82.6%), 40 of them through (a).
- (c) on sequences (`seq.parquet`): from 81 incomplete fill-population audit files, 248 first steps
  (appends of a table cut in its last string or whole, sections holding a cut table; 228 leave the
  population), then every operation and an append completing the cut table: 10,607 second steps.
  Per step against the second operation's column: 973 violate it (all import hash counts, `up` at
  the threat-model level: a completed name leaves one bucket for another; extent-only intermediates
  never). Net, from the original, against the union of both columns: 0.
- Cost in the current Derived-Sums model: the 129 export features that `FILL_APPEAR` makes
  two-sided carry 3.3% of the gain and 10.6% of the splits (all used); the 100
  `section_split:entropy` features are unused.
*Detection with (c), at scale (2026-12-16, tigris).* Control: today's extractor with the table
rederived under the current population, which frees the 256 byte counts. Thresholds from validation.

| Test malware (199,892) | Today | Control | With (c) |
|---|---|---|---|
| Detected, 1% FPR | 177,159 (88.6%) | 177,345 (88.7%) | 176,891 (88.5%) |
| Certified, 1% FPR | 160,219 (80.2%) | 160,424 (80.3%) | 174,510 (87.3%) |
| Detected, 0.1% FPR | 141,185 (70.6%) | 141,519 (70.8%) | 140,268 (70.2%) |
| Certified, 0.1% FPR | 130,079 (65.1%) | 130,170 (65.1%) | 138,290 (69.2%) |
| Test benign flagged, 1% / 0.1% FPR (254,890) | 2,332 / 263 | 2,318 / 260 | 2,310 / 237 |

One training run each. The directions check lacked 0 of 54,754 population cells.

**The sequence check: held (approved and run 2026-12-16, `1-audit/fill-sequences`, job 1432195).**
- *Claim tested:* from a certified incomplete file, the net change after any sequence of edits stays
  within the fill-exports table.
- *Files:* from the 14,386 incomplete files the new detector certifies, all 347 whose export
  directory ends past the file's end, and 1,000 drawn at random from the rest. The audit files gave
  at most 9 of the former.
- *Sequences:* those of `closure-options/{sequences,deep}.py` (a table cut or whole, then every
  operation; chains of 7 random edits; a table appended in 5 pieces with edits between). New: fills
  cut inside section data and relocation blocks, since the features other than imports and exports
  rest on experiment alone and the old chains start only from import and export tables.
- *Compared with:* the union of the columns of the operations used, and the M_full column the
  detector uses. The per-step comparison is the control: it must find violations.

| Files | Sequences' end states | Net violations | Per-step violations (control) |
|---|---|---|---|
| Export directory past the end (347) | 163,938 | 0 | 6,302 in 233 files |
| Random incomplete (1,000) | 446,438 | 0 | 9,980 in 610 files |

- *Coverage:* sequences of up to 9 edits; 131,075 end states lie outside the fill population. Fills
  of export tables were built on 230 of the 347 files, of import tables on 871 files, of relocations
  on 435, of section data on 1,127. On most of the other 117 export files the directory lies past
  its section's raw data, where pefile reads nothing.
- *The control* finds falls in import and export features, and in byte counts, byte-entropy windows
  and strings (18 files, mostly a gap inserted inside filled section data).
- *Skipped and reported:* tables more than 64 MiB past the end (6 export, 5 import, 5 relocation
  directories) or without room, and the operations that pad to FileAlignment on 6 files that declare
  more than 1 MiB. Missing section data is filled up to 1 MiB.

- *Counts against (c):* any net violation. Then find its cause: a modeling error is fixed and the
  table rederived; a real fall takes those files out of the population, and 87.3% drops.
- *What 0 would support:* with 0 of 1,000 random files violating, under 0.3% of the incomplete
  files do for these sequences (95% confidence). It is not a proof for every sequence.
- *Cost:* 45 min on 72 cores, 53 core-hours.

*Framing, later (user):* the fill population might become another tier a practitioner can choose,
beside the threat models. Not decided; the core work comes first.

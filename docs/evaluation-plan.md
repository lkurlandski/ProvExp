# Evaluation plan

Approved by the user 2026-12-11. A starting point, to be adjusted as results come in. Run, and
written up as section 6, on 2026-12-14 (decision 17); the next round is being planned in
`docs/resume-prompt-pivot.md` and goes in a new section here.

## The claim

We derive a detector's robustness constraints automatically from its feature extractor's code. The
resulting detector is certified against any number of edits of the kinds we model, a guarantee
earlier monotone detectors get from hand-written constraints.

## The main table

Counts are out of the audit set's 1,000 malware, at a 1% false-positive rate. Each attack column
includes the one before it, so a row can only fall from left to right.

| Detector | TPR at 1% / 0.1% FPR | No attack | Additions | All 14 operations | Other edits too | Certified |
|---|---|---:|---:|---:|---:|---:|
| Unconstrained | 97.4 / 91.5 | 953 | ? | 20 | at most 19 | 0 |
| Adversarial retraining | ? | ? | ? | ? | ? | 0 |
| Smoothing | ? | ? | ? | ? | ? | 0 for our edits |
| Derived-Sums | 88.6 / 70.6 | 817 | ? | 817 | 817 | 715 |
| Derived-Additions | 95.0 / 85.5 | 917 | ? | 16 | ? | 801, additions only |
| Either flags | 96.6 / 89.9 | 948 | ? | ? | ? | 674 |

- *Either flags*: the unconstrained detector or Derived-Sums, each given half the false positives.
- *Certified*: detected and in the population. We also report it for the whole test set.
- Derived-Additions is new here. It shows what the defender gains by assuming a weaker attacker.
- The other detectors of today's Table 4 move to the appendix, with no new attacks.

## The attacks

| Column | Attacks |
|---|---|
| Additions | The adaptive attack with the three adding operations; padding, GAMMA sections and imports |
| All 14 operations | The adaptive attack with every operation; all eight toolkit attacks |
| Other edits too | MAB-Malware; the column before, rerun after raising the header's image size |

- **Budget:** the adaptive attack scores 5,000 candidate files per malware, for every detector.
- **Is it enough?** We double it on retraining and on Derived-Sums. If that evades more than ten
  further files, every row gets the larger budget.
- **Either flags:** the attack lowers whichever of the two scores is further above its threshold.
- **Smoothing:** we attack the unsmoothed detector and score the results on the smoothed one. That
  is weaker, so if many files survive, we attack the smoothed detector directly.

## How each rival is trained

**Adversarial retraining** (Tong et al.). Start from the detector already trained on the toolkit's
outputs. Each round attacks 1,000 new training malware, adds the results as malware, and retrains.
Today's version is unfair to the rival in three ways, all fixed here:

| | Tong et al. | Ours today | Plan |
|---|---|---|---|
| Operations the attack may use | All | 13 of 14 | All 14 |
| Rounds | 10 | 2 | 10, more if evasion is still falling |
| Added per round, as a share of the training malware | 0.7% | 0.1% | 0.7%, by repeating each row six times |

**Smoothing** (Bostani et al.). Score 100 copies of a file, each with a random 99% of the bytes in
its overlay and its last section's slack deleted, and average. It is not retrained, as in their
paper. Its threshold comes from 10,000 benign validation files. It leaves headers and imports
alone, so we expect it to lose nearly everything: it is there because a reader will ask.

## What would count against us

- **Retraining keeps more than 817 files after all 14 operations.** It would then be better in
  detection and in measured robustness, and we would have only the proof.
- **Any certified file is evaded.** The guarantee is wrong, and everything stops until we know why.
- **Either flags keeps far fewer than 771**, the files its Derived-Sums half detects. The files
  outside the population would then be easy to evade.
- **Already against us:** Derived-Sums detects 8.8 points less than the unconstrained detector, and
  the combination trades robustness for it (674 certified, against 715).

## Cost and order

1. Smoke test of retraining, locally: 20 malware, two rounds, a slice of the training set.
2. Retraining on tigris: 40-100 CPU-hours a round, so ten rounds take about a day on one node.
3. The attacks on it, up to 100 CPU-hours, or 200 at the doubled budget.
4. The same for smoothing, then *Either flags*, then the additions column.

## Next round (planned 2026-12-14; decision 18)

### A1: model selection for the LightGBM detectors

Step `pipeline/4-detectors/sweep/` (an array of eight tasks on tigris, then `STEP=select`). Up to
10,000 trees, stopping after 200 without a gain in validation AUC; the configuration with the best
validation TPR at 1% FPR is chosen for each detector, with today's 500-tree model as a candidate.

| Detector | Configurations |
|---|---|
| Unconstrained | EMBER's feature fractions (0.9); fractions 1 |
| Derived-Sums | basic; intermediate and advanced (fractions 1) |
| Derived-Additions | the same three |

**What I expect.** Derived-Sums recovers 1-3 points at 1% FPR and more at 0.1%; the unconstrained
detector gains under 0.5. **Against us:** the unconstrained detector gains as much, so the price
stays, and it belongs to the table rather than to the learner.

**Smoke test (local, 20,000 files per split, 300 trees).** All eight configurations train, early
stopping fires, and the methods give different models once the fractions are 1. The selection step
reproduces Table 3's TPRs for today's models (88.6 / 70.6, 95.0 / 85.5, 97.4 / 91.5).

**Cost.** Today's models took 1.5-6 minutes for 500 trees, loading included; at worst 10,000 trees
and advanced at twice basic's cost per tree, about 2 hours per task. 72 cores and 128 GB per task,
as `train/run.sh`.

**What follows.** If a detector's choice changes, its Table 3 rows (and Either flags, from
Derived-Sums and the unconstrained detector) are attacked again, and adversarial retraining reruns
from the chosen unconstrained setting. The price list (`tab:ember:price`) is retrained with
Derived-Sums' chosen setting.

### A2: training settings and where the cost lies (approved by the user, 2026-12-19; decision 29)

**What the sweep already says.** Validation picks one setting for all three detectors: up to 10,000
trees, feature fractions 1, and the intermediate method where there are constraints. No run hit the
tree limit. For Unconstrained and Derived-Additions the choice is close to a tie. On the paper's new
table (`fill-exports-image`, five seeds) Derived-Sums detects 93.4% of the test malware at 1% FPR
(sd 0.09) and 80.4% at 0.1% (sd 0.40). Unconstrained (one run) detects 98.3% and 93.6%, so the
guarantee costs about 4.9 and 13.2 points.

**Step 1, `4-detectors/seeds`.** First 256 leaves per tree instead of 64, for Unconstrained and
Derived-Sums, one run each (tasks 20-21). More trees add up more small rules, while more leaves let
one rule combine more features. The user doubts that it matters when there are already more trees.
No rule is fixed in advance: read both rates, validation first, next to the spread over seeds, the
training time and the gap between the two detectors. *Result (2026-12-20): 64 leaves stay (user).*
With 256, validation TPR at 1% and 0.1% FPR is 98.41% and 93.44% for Unconstrained (64 leaves:
98.38% and 93.17%), and 92.75% and 77.97% for Derived-Sums (64 leaves, mean of five seeds: 92.49%
and 77.56%). The gap between the two moves by 0.1-0.2 points (`seeds/leaves.json`). Then five seeds
each of Unconstrained and Derived-Additions (tasks 11-19), with the leaves chosen. Table 3 uses seed
0.

**Step 2, `4-detectors/price-list/breakdown.sh`.** 13 variants of Derived-Sums on the new table,
three seeds each:
- one operation or group left out: `imp`, `ext`, `dos`, `hdr`, `chk`, `ren`, `ent`, the overwrites;
- one feature group's constraints lifted: import buckets, byte and string content, exports (this
  accounts for the cost; these are not sound detectors);
- the import buckets, the entry write and the overwrites lifted together; and the two-sided features
  dropped with nothing constrained.

*Why groups of features.* On the new table every operation that adds bytes can complete an
incomplete file's import table, so all six raise the 1,282 import buckets. Leaving out import
addition lifts no constraint on them. Section 6.4's 3.8 points for import addition, and its reason,
hold only on the old table.

**What I expect.** Import buckets, the entry write and the checksum still lead, each at about half
its old cost. **Against us:** the three together recover little of the cost. It is then spread out,
and section 6.4's claim that a few operations cause most of it is wrong.

**Result (jobs 1464139 and 1464140, read 2026-12-23).** All 48 tasks finished; no run fell back to
the basic method. Test malware detected at 1% and 0.1% FPR, means over the seeds:

| Detector | 1% | 0.1% | Cost at 1% |
|---|---|---|---|
| Unconstrained (5 seeds) | 98.3 | 93.6 | |
| Derived-Additions (5) | 97.1 | 90.5 | 1.2 |
| Derived-Sums (5) | 93.4 | 80.4 | 4.9 |
| without `ext` / `dos` / `ren` (3 each) | 93.5 / 93.5 / 93.7 | 80.6 / 80.6 / 79.9 | 4.8 / 4.7 / 4.6 |
| without `hdr` | 94.2 | 81.7 | 4.0 |
| without `imp` | 94.6 | 82.8 | 3.7 |
| without `chk` | 95.2 | 85.0 | 3.1 |
| without `ent` | 95.7 | 85.8 | 2.6 |
| without the overwrites | 95.7 | 86.1 | 2.5 |
| exports free | 93.5 | 79.9 | 4.8 |
| import buckets free | 95.9 | 85.1 | 2.4 |
| byte and string content free | 97.4 | 90.5 | 0.9 |
| import buckets free, no `ent`, no overwrites | 97.6 | 91.3 | 0.6 |
| two-sided features dropped, nothing constrained | 97.8 | 91.8 | 0.5 |

- As expected, the import buckets, `ent` and `chk` matter. Together with the other overwrites they
  account for 4.3 of the 4.9 points, so the cost is not spread out. The parts overlap and do not add
  up. *Not expected:* the byte and string content accounts for the most of any one group (4.0).
- Import addition alone accounts for 1.2 points, not the 3.8 of section 6.4, as step 2 predicted.
- *How far it is outdated.* Trained on 2026-12-20, before decisions 31 to 38 changed the body sums
  and the parse of some files. Use it to understand the cost; the paper's numbers need detectors
  trained on the new stores. Nothing here says yet which of these runs must be repeated.

**After both:** Table 3 is rerun once (decision 26). Finer constraints stay out (decision 18).

### A3: the Table 3 rerun (draft, 2026-12-20; not approved)

**Not reviewed.** The user wants every item here assessed before anything goes to tigris. The steps
and costs were put together from the scripts' headers, not checked against the code or a dry run.

On tigris, under a new output root with links to today's features and file lists, so that the old
results stay. Costs are today's runs', or their scripts' estimates; the total is a rough sum.

| Step | Needs | Cost |
|---|---|---|
| 1. LightGBM detectors, seed 0 | the seed jobs | none |
| 2. Either flags, smoothing | 1 | 52 CPU-h |
| 3. Toolkit attacks on 10,000 training malware | 1 | 700-900 CPU-h |
| 4. Adversarial training, ERDALT | 3 | 25 min; 6.7 h on one GPU |
| 5. Adversarial retraining | 4 | 625 CPU-h and 20 h for ten rounds, about twice that for 20 |
| 6. Every attack on the nine detectors | 2, 4, 5 | about 350-400 CPU-h each |

About 5,000-6,000 CPU-hours in all. PAD and density boosting do not learn from the unconstrained
detector, so they are attacked again but not retrained.

**To settle or build first:**
- *Edits that the threat model misses* (user, 2026-12-20; blocks everything below). Decisions 30 to
  33; evidence in `docs/evidence/mab-actions.md`. Two reviews found and fixed four errors
  (decisions 31 and 32, as amended). Reviews repeat until one finds no bug (user, 2026-12-21;
  `docs/resume-prompt-issues.md`), then the hierarchy, then the rest. Open:
  - the catalogue check on the 2,000 evaluation files, on tigris, once a review finds no bug. Its
    exact prediction of the `dbg` overwrites must be made faster or limited first (up to 3.3 hours
    for one edit; `docs/evidence/mab-actions.md`), so its cost is not known yet. The
    direction table is done (2026-12-22), without a change of direction;
  - tigris's store brought up to date with `recut-body` (the workstation's is);
  - a session on the hierarchy of edits: its levels, order and names, and whether instruction
    transformations and packing can join it (decision 33);
  - whether overwriting the overlay is listed as an operation: `ent` followed by `crt` already does
    it, and `ent` followed by `dbg` reaches code;
  - the detector for the new threat model at full scale (8 to 19 CPU-hours), its column in Table 3,
    and MAB-Malware's place in the columns;
  - the adaptive attack's operations: it lacks the three overwrites, raising the image size, gaps
    before later sections and unaligned sections, all of which the threat models have;
  - the manuscript: 5.2's table and text, 6.1, 6.3 and 6.4; the layout rules in `_j2_ember.tex`
    ("Inserted bytes land between two pieces"), which still require aligned section data and still
    exclude a section that starts in another's slack, and lack the rule on tables before an
    unaligned section's start (decisions 31 and 32, as amended).
- *MAB-Malware's edits: documented* (`docs/evidence/mab-actions.md`). Append, rename and checksum
  equal our operations. Debug and certificate removal also zero the data, the slack action can write
  past the slack, and the added section starts unaligned. Debug removal alone evades the new
  Derived-Sums on one audit file that it covers, so expect its Beyond cell to fall below its full
  one, and 6.3's "never below its threshold" to change.
- *The Beyond column.* It holds MAB-Malware, and the full attacks repeated after raising the image
  size. Raising it is now an operation (decision 20), so the second part tests nothing outside the
  guarantee. Nor would our other single-field writes: on 147 audit malware in the fill-image
  population, none of the six in `escapes.py` took a file out of it. Keeping only MAB-Malware was
  proposed and not accepted.
- *The edits of incomplete files: checked* (same document). `fil` is an append or an added section,
  byte for byte, with a valid table as content; `img` is the operation "raise the image size". How
  the paper says it is still to be settled.
- *Operation counts.* Section 5's table (`tab:instances:catalogue`) lists fifteen operations, 6.1
  says fourteen, and adversarial retraining's `OPERATIONS` has fourteen, without `img` or `fil`.
  Decide whether retraining learns from the same attack that it is tested with.
- *Rounds: 20* (user, 2026-12-20). `2-features/files/tr.parquet` has 10,000 malware, and ten rounds
  of 1,000 use them all, so ten more rounds need 10,000 more, in the list and in the file store.
- *Either flags.* Derived-Sums now reads `sums-exports` (3,911 features), and the sweep's
  unconstrained detector `sums` (3,655), the first 3,655 of the same columns. The loader refuses
  rows wider than a LightGBM model. It must take the model's columns, or the unconstrained detector
  must be retrained on `sums-exports`. `registry.py` gives every detector of a set one store.

### The population hole (approved by the user, 2026-12-14)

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

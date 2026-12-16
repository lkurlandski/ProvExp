# Closure of the fill population: the options (2026-12-14)

**Decided 2026-12-16: option (c)** (decision 19). The text below is the analysis as the user read
it; this block holds what changed since.

- **A hole in the population itself, fixed.** `shf` inserts its gap at the first section that starts
  after the headers. When another section's data spans that point (it starts in the headers and runs
  past it), the gap pushes the end of that section out of it, and body counts the table holds `up`
  fall. `gap_scan.py` found 4 such files in the 160,223 certified test malware; the operation
  applies to 3, and all 3 violate the table (18 to 109 features under M_full; the fourth is
  low-alignment, where gaps are declined). On d6425798 the Derived-Sums logit falls by up to 0.25
  (10.17, threshold 1.43). The audit files in the population have none, so the catalogue check could
  not see it. Fix: the layout clause `catalogue.gap_inside_section`. Certified today: 160,219
  (80.2%); under (c): 174,667 (87.4% of the test malware, 98.6% of the detected).
- **Checks after the clause.** Loose population: none of the catalogue check's 294,407 edits
  creates the excluded layout, so closure holds. Fill population: still 0 violations, but 27 more
  edits leave it (19 added sections, 8 added import tables, which never left before), because
  content added past the old end can lie inside a section declared past it.
- **Depth.** `deep.py`: 496 random chains of 7 edits and 178 tables appended in 5 pieces with edits
  between (up to 9 steps), 81 files. Net violations: 0 of 5,066 resulting files, against the union
  of the operations used and against M_full. Per step, 229 violate M_full.
- **Why the net holds at any depth, for imports and exports.** Every import and export the parser
  reads in the original lies inside the file, so a fill adds new ones and leaves those as they are.
  Whatever later edits do to the added ones, relative to the original they are additions.
  `inside.py`: none lost in 14,448 incomplete detected files under 5 fills each, though 132 files
  gain some. It is not only that the original has none: in 49 files it has imports, and further
  library names past the end. The other features rest on experiment: the only other per-step falls
  seen came from the overlap above, created by an added section inside a section declared past the
  end, and they remove filled bytes only.
- **The export lever: split by sign, works on the audit files.** `SumsExportsFeatureExtractor` adds
  the signed export hash as two counts per bucket (256 features), and `Change.keeps` states that a
  fill leaves the existing exports alone. Derived on the audit files: all 256 are `up` under every
  threat model, and so is `num_exports`; the 128 signed buckets stay two-sided. Against that table:
  0 of 2,492 fills, 0 net of 10,607 two-step sequences (1,073 per step), 0 of 5,066 deep states.
  Only 9 audit files have a past-end export directory. The table still has to be derived on the
  training files (`VARIANTS=fill-exports`), and the detection it keeps is unmeasured until
  Derived-Sums is retrained.
- **Draft for §3.3 (awaiting the user).** Both propositions conclude that D is sound for the
  sequences, and Corollary 1 assumes only that.
  - Proposition 2, conclusion: "Then $D$ is sound for $\mathcal{T}$ over $Z$."
  - After Lemma 3: "Closure is sufficient but not necessary. Suppose an edit adds an item and a
    later edit changes it. The second edit alone may lower a sum that the signature says can only
    rise, but the two together have added one item. What matters to the detector is this net change,
    from the original input to the last."
  - Proposition 3 (Net changes): "Let $\Delta$ be a signature that covers $\mathcal{T}$, the
    finite sequences of $\mathcal{M}$, over $Z$. Then $D_\Delta$ is sound for $\mathcal{T}$
    over $Z$."
  - After it: "This is Theorem 1 with the sequences as the threat model, and it lets the
    intermediate inputs leave $Z$. The price is that the signature must hold for whole sequences,
    while closure is checked one edit at a time."
  - Corollary 1, hypothesis: "Let $D$ be sound for $\mathcal{T}$ over $Z$, and let $h$ be monotone
    with respect to $D$."

The analysis behind the decision the user takes next (`docs/resume-prompt-limits.md`): take option
(c), or do nothing. Written to be reread cold. Decision 19 and `docs/evaluation-plan.md` (*The
population hole*) hold the earlier steps.

## The problem in one paragraph

The guarantee (Corollary 1) covers the population: complete PE files with a plain layout, 160,223
of the 177,159 test malware Derived-Sums detects (80.2% of the 199,892 test malware). Most detected
files outside it (15,546) are *incomplete*: their headers locate content past the end of the file.
The fill model (`catalogue.FILL_PAST_END`, `FILL_APPEAR`, `FILL_GROW_FAMILIES`) says what our
operations do to such files: bytes written past the old end fill the missing content, so a section
cut by the end grows, and an import or export table that lay wholly past the end appears. Its table
is sound: no fill moved a feature against it (0 of 2,492 appends that build real tables; 0 in the
catalogue check below). But the *fill population* (incomplete files allowed, except where an import
or export item is already located past the end) is not *closed*: an edit can take a file out of it,
and Proposition 2 needs closure to extend the table from one edit to a sequence.

## How closure fails

- **Through which operations.** Every operation that writes attacker-chosen bytes past the old end:
  the append, and the added section, whose content goes at the old end rounded up to FileAlignment
  (`catalogue.write_section`). Nothing else: 0 of 4,325 other edits on the 114 incomplete audit
  files of the fill population left it (`pipeline/1-audit/catalogue-checks`, `FILL=1`; output
  `artifacts/scaleup/1-audit/catalogue-fill/`). Adding imports also adds a section, but its content
  is a fixed import table, and none of its 556 edits left.
- **Two kinds of exit.**
  - *Extent only*: a complete table is written, but the directory's declared extent (RVA + Size)
    runs past the new end. pefile reads import descriptors up to the first zero one and uses the
    export Size only to classify forwarders, so these exits are harmless in practice. Appends: 244.
    Added sections: 59 of 74.
  - *Real partial table*: the table is cut inside, so pefile reads bytes past the new end, such as a
    library name cut to `kernel32.d`. Appends: 50. Added sections: 70 of 70 where we built one.
- **Why it matters for the detector.** From such an intermediate file, completing the name moves
  the import from one hash bucket to another, so the first bucket's count falls. 55 of the 56
  features this lowers are `up` under every threat model. Measured step by step, this violates the
  table the detector uses, not only one operation's column.

## Terms

- **Per-step closure** (what Proposition 2 uses): every edit keeps every file of the population in
  it, so the table applies at each step of a sequence and the changes add up.
- **Net coverage** (option c): the change from the *original* file to the file at the end of any
  sequence is within the table, even if intermediate files leave the population.
- **(a)**: exempt the import and export directories' declared extent from the population check (an
  addition in `catalogue.precondition`). It removes the extent-only exits only.

## The options

**(a) alone does not restore closure.** The real partial tables remain (50 from appends, 70 from
sections). It also admits only 40 more original files. The two versions of (a) worth recording:

- **(a\*)**: keep per-step closure by shrinking the fill population. Exclude every file whose import
  or export directory starts at or past its end, so a fill has nowhere to build a partial table.
  The extent exemption is then optional (40 files). Recorded for completeness; the user's choice is
  between (c) and doing nothing.
- **(c)**: keep the fill population and the fill table as they are, and give the guarantee for the
  net change from the original. The extent exemption is not needed (40 files, and extent-only
  intermediates never violated anything).
- **Doing nothing**: the population stays the loose one (complete files); the fill model stays as
  evidence for the discussion.

## The evidence

Exploratory scripts in `docs/evidence/closure-options/` (not pipeline steps; usage in each
docstring); outputs in `artifacts/scaleup/1-audit/closure-options/`.

**Populations** (`variants.py`, on the 15,546 incomplete detected test malware):

| | Do nothing | (a\*) | (c) |
|---|---|---|---|
| Incomplete detected files admitted | 0 | 4,800 | 14,449 |
| Certified test malware (of 199,892) | 160,223 (80.2%) | 165,023 (82.6%) | 174,672 (87.4%) |
| Share of detected malware certified | 90.4% | 93.2% | 98.6% |
| Features two-sided beyond today's table, under M_add | 0 | ~103 (needs a rederivation) | 232 |
| Gain share of those features in today's Derived-Sums | 0 | ~0% | 3.3% |
| Change to the framework (§3) | none | none | a route besides closure |

- 9,556 of the 14,449 files (c) admits have their import directory wholly past the end, and 400
  their export directory. (a\*) must exclude them all, so it admits 31% of the incomplete files.
- Under (c), the detected files left uncertified are the 1,390 with an unusual layout, 1,035
  incomplete files with an unusual layout, and 62 with a real partial table in the original.
- The 232 features: 129 export features (all from `FILL_APPEAR` on exports; the loose table has
  them fixed, since no operation touches exports), 100 `section_split:entropy`, `has_relocs`,
  `has_dynamic_relocs`, `max_vsize_ratio`. Under M_full, 130. The 129 export features carry 3.3%
  of today's Derived-Sums gain and 10.6% of its splits, and all 129 are used. The 100 entropy
  features are unused (no cost). Import appearance costs nothing: `imp` already moves imports.

**Sequences** (`sequences.py`, option c's claim): from 81 incomplete fill-population audit files,
248 first steps (89 appends of a table cut inside its last string, 89 of a whole table, 70 added
sections holding a cut table; 228 leave the population), then every catalogue operation, plus an
append that completes the cut table: 10,607 second steps, 9,825 of them from outside the population.

| Check | Violating second steps |
|---|---|
| Per step: intermediate to end, against the second operation's column | 973 (296 after cut appends, 677 after cut sections, 0 after whole tables) |
| Net: original to end, against the union of both operations' columns | 0 |
| The completions alone (318): per step / net | 270 / 0 |

The per-step violations show the check has power. Net, nothing moves against the table: the
original had no import or export item past its end, so relative to it every such item is added.

## Option (c)

**What changes**
- §3.3 (Sound Directions): a paragraph after Proposition 2. Closure is one way to make the table
  hold for sequences; the other is to show directly that the signature covers every sequence's net
  delta (Theorem 1 applied to the sequences as the threat model). Possibly a second numbered
  statement.
- §5.4 (Population) and Appendix D.3 (Population): two routes. Complete files: closure, as now.
  Incomplete files: net coverage, from the fill model.
- The sequence check becomes a pipeline step at the scale-up protocol, reported in the paper.
- Derived-Sums retrained on the fill table, Table 3's Derived-Sums and Either flags rows rerun, and
  §5.4 and §6.3 recounted.
- A fill-aware attack: the adaptive attack skips every append on an incomplete file today, because
  the prediction engine flags it. The attacks must include two-step fills (partial, then complete),
  where the per-step argument breaks.

**Strengths**
- It certifies 98.6% of the detected malware (87.4% of the test malware). The hole shrinks to files
  that are truly broken.
- It asks for exactly what Corollary 1 states. The corollary compares the original with any file
  reachable from it; its proof is Gimenez et al.'s argument with the preorder "reachable from".
  Closure was only a sufficient way to get there.
- The guarantee loses nothing. Everything derived from a certified original, through any number of
  attackers, scores at least as high as the original. Only an intermediate's own score can drop on
  later steps, never below the original's.
- The fill model and table stay as they are, with no special case: no extent exemption, no reading
  particular to one parser.
- It generalizes: wherever an attacker can only append and a parser reads declared but missing
  content, closure fails and net coverage holds. A reusable tool for the framework's format
  independence.

**Weaknesses**
- It changes §3, which decision 2 kept free of new machinery.
- The evidence is weaker in kind. Closure is checked one step at a time and extends to any length
  by induction. Net coverage rests on an argument from the instance (relative to the original,
  bytes past its end only add import and export items, because the original has none located
  there), checked by experiment only to a fixed depth (2 so far).
- More to explain: two routes in §5.4, a relational statement where closure was a property of a
  set.
- The 129 export features. A lever exists: also exclude the 400 files whose export directory lies
  past the end (87.2% instead of 87.4%). That should make the export features fixed again; it needs
  a rederivation (about an hour on the cluster) to confirm.
- A defender can no longer tell an observed file's status from its parse. Under closure, an
  observed file outside the population cannot come from a certified original through in-model
  edits; under (c) it can, though it is still detected. Step 4 of the plan already drops §5.4's
  "examine them by other means", so little is lost.

## Doing nothing

**What stays**: the loose population, Table 3 and every number of §5 and §6 (the user found the
evaluation strong, and its numbers are final). The paper changes planned regardless (step 4 of the
plan) still apply: drop "examine them by other means", and state escapes without loader arguments.

**Strengths**
- No change to §3, the population, the tables or the detectors; no retraining, no cluster time.
- The guarantee keeps its simplest form (per-step closure, checked by experiment, 0 of 294,407
  edits).
- The fill model's soundness and the measurement of why closure fails remain usable in the
  discussion: we model incomplete files, and say precisely why they stay outside.

**Weaknesses**
- 16,936 detected malware (9.6%) stay uncertified, 15,546 of them incomplete, against 2,487 under
  (c). The population hole stays the paper's main limitation.
- The earlier fallback stays open: a fill attack on the detected malware outside the population,
  reported as measured there, to show what the hole costs in practice.
- The fill work (model, checks, `FILL_*` constants) stays unused by the detectors.

## Recommendation (Claude)

(c), without (a). It certifies nearly all detected malware with the model unchanged, asks for
exactly what the corollary states, and gives the framework a general tool rather than a special
case for PE. The cost is real but bounded: a paragraph in §3, an argument from the instance checked
to a fixed depth, and the export features unless the lever is taken. If (c) is taken, two decisions
follow: the export lever (now, or after measuring its TPR cost by retraining), and how (c) enters
§3 (a remark after Proposition 2, or a numbered statement).

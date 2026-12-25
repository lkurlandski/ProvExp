# Resume: the hierarchy track (detector redesign)

**Next is not this track:** the plan it led to is reviewed first, in
`docs/resume-prompt-experiments.md` (user, 2026-12-25). This file keeps the redesign's background.

**Where to work.** Continue this track on the workstation (`gcis-mkwics-rl.gccis.rit.edu`), which
has its own checkout. Do **not** pull on the tigris checkout: two feature-store jobs are still
pending there (see `docs/resume-prompt-tigris.md`), and its code is frozen until they finish.

**This is defensive security research.** The deliverable is a family of certified detectors, one per
threat-model tier, with an honest account of what each guarantee covers and what it does not. Keep
that framing throughout.

## What this track is

We define four nested threat models, Tier I-IV (decision 42a). A detector is built to be provably
robust against one tier: no input it covers can be pushed below its threshold by any edit in that
tier. The track builds one detector per tier and measures, for each, how detection falls as the tier
deepens -- the cost of a stronger guarantee.

The session of 2026-12-24 found the detector set had drifted out of step with the tiers and
**redesigned the core experiment** (decision 44). This is the work in progress: it is not a polish,
and it gates the Table 3 rerun. Read decisions 40-47 and `docs/evaluation-plan.md` (A3) first.

## The redesign (decision 44)

One detector per tier, each named by the deepest tier whose constraints none of its features break:

| Detector | Built for | Was | State |
|---|---|---|---|
| Tier I | additions | Derived-Additions | retrain on the new feature stores |
| Tier II | + shifts | none | **new**, in the training plan (decision 46) |
| Tier III | + header overwrites | Derived-Sums | retrain on the new feature stores |
| Tier IV | + content and code edits | none at scale | **new**; its table is done and checked |

- **Verified 2026-12-24** (`/tmp` scratch, re-run any time): for each model, which of its used
  features break each tier's directions, weighted by training gain. Tier III detectors break at Tier
  IV on the body sums and on the relocation size/location; the Tier I detector breaks at Tier II.
- **The second Tier III detector is dropped from the main table** (decision 44b). Derived-Features
  and Derived-Sums cover the same tier and differ only in feature representation; that comparison
  belongs in the price discussion or an appendix, not the main table.
- **Table 3 becomes** four detector rows (Tiers I, III, IV) plus the rival defenses, each attacked
  at all four tiers (decision 44c). Below/at the tier: guarantee holds. Above: measured failure.

## The review of the evaluation (2026-12-24)

`docs/evaluation-plan.md`, "The evaluation reviewed as a whole": the first detection rates per tier,
and what decision 47 settled about Table 3. Where the redesign above differs, decision 47 holds.
Built: the single attack for every file; the combined detector (`4-detectors/either`,
`NAME=combined`); retraining on the Tier IV operations but `cod`, its rounds also given to ERDALT.
The full sequence test for Tiers II and IV is done and clean, after a fix to our relocation writer
(same document, "The gap this exposed"). The 10,000 more training malware for retraining's 20 rounds
are drawn (`2-features/files/tr-rounds.parquet`) but not yet in the file store.

## Open tasks, in order

1. **Tier IV's direction table and catalogue check: done** (2026-12-24). Equal to the pilot table;
   `artifacts/experiments/tier4-2026-12-24/`. The jobs of 2026-12-23 predate the code edits, so use
   this table, not theirs, when the new stores are put in place.
2. **Train the five detectors and the combined one** on the new stores, once they are in place:
   `bash pipeline/submit-table3.sh own` on tigris (approved, decision 49). Part of the Table 3 rerun (`docs/resume-prompt-experiments.md`).
3. **The soundness flag: done** (2026-12-24; `docs/evaluation-plan.md`, change 5.1). The
   Tier II and IV detectors are in `registry.GUARANTEES`. Run the attacks on the new detectors with
   `POPULATION=fill-image`.
4. **The code-transformation attack at scale.** The functional edit is built and exported for the
   evaluation set; `rel` is left unbuilt and documented as a scope limit (decision 45a). The
   coverage figure (a per-file capability, not universal) is reported honestly (decision 45c). The
   instruction-level detail of this work lives in `docs/evidence/code-attack-functional.md` and
   `code-edits-feasibility.md`; **delegate the build/measurement steps to a sub-agent** pointed at
   those docs, rather than carrying the specifics here.
5. **Equivalence** is by construction and trusted; no sandbox (decision 45b). State the two
   assumptions (correct instruction boundaries; the program does not read its own code) in the
   paper. No further work.

## Carried to other tracks

- **Writing** (`docs/resume-prompt-writing.md`): the Tier I-IV detector rename throughout, now that
  the mapping is settled (decision 44); the four-row Table 3; §5's code-edit text (no longer "future
  work"); §7's limitation is packing, set aside until this track is done (decision 44, user).
- **tigris** (`docs/resume-prompt-tigris.md`): reading the last two store jobs, then putting the
  stores and the Tier IV table in place.
- **Experiments** (`docs/resume-prompt-experiments.md`): the Table 3 rerun, around the four-detector
  design.

## Note for whoever resumes

The 2026-12-24 session began assuming this track was near done; the user corrected that. The core
experimental procedure still needs real improvement, not light editing. Treat the redesign above as
the current state, and expect further changes to the procedure as it is built out.

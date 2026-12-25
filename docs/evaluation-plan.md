# Evaluation plan

What we run next and why, then the results that led there. The Table 3 rerun is a draft until the
user approves it. Changes of method are applied together in one full rerun, never one by one (user,
session 105). Lessons for planning a run are at the end.

| Section | Holds |
|---|---|
| A3 | the Table 3 rerun: steps, costs, what to settle first |
| Changes to consider | what the rerun might also change; decide each before it starts |
| Optional runs | not needed for the rerun |
| A2, A1 | results: training settings, seeds, where the cost lies |
| The first round | the plan of 2026-12-11, run and written up as section 6 |

## A3: the Table 3 rerun (reviewed 2026-12-25; only the five detectors are approved)

**Reviewed on 2026-12-25** (decision 52, with the evidence). The changes below are built and
slice-tested on the old store. What runs still needs the user's approval, stage by stage.

**The question.** What does each guarantee cost in detection, and what does it buy, next to defenses
that promise less? Table 3 has fourteen detectors and one attack, ours, at four depths.

| Rows | Attacked at |
|---|---|
| Unconstrained; smoothing; PAD; density boosting; ERDALT | Tiers I-IV |
| Adversarial retraining for Tier I, II, III, IV (20 rounds each) | their own tier and every deeper one |
| Ours for Tier I, II, III, IV | their own tier and every deeper one |
| Combined (unconstrained + II + IV) | Tiers I-IV |

Columns: false-positive rate on the test set, malware detected, and for each tier the malware still
detected after the attack, next to the number guaranteed (complete and incomplete files apart). All
at 1% FPR, on the evaluation set's 1,000 malware, 5,000 candidates per file. A file evaded at one
tier counts as evaded at every deeper one, since the deeper attacker may make the same edits. A
rival thus gets up to four searches by Tier IV. Ours get theirs too, on the detected files outside
the guarantee, the only ones that can be evaded.

**How the rivals learn.**
- *Adversarial retraining:* one detector per tier, trained on our attack with that tier's edits
  (without `cod`). Every round has donors of its own (sets 2 to 21) and its own seed. No donor is
  shared with the evaluation's attack (set 1).
- *ERDALT and PAD:* one each, from the Tier IV run. They read what every single edit changed
  (`steps/`), not an output's total.
- *Smoothing and density boosting:* as published. They use no knowledge of edits.

**What I expect.** No covered file of a Tier N detector is evaded at Tier N. Retraining for Tier III
keeps more than the first round's 397 of 954. The combined detector keeps at least what its
guaranteed members flag.

**Against us.** Either would mean that the guarantee buys certainty, not detection, and the paper
would have to say so:
- at some tier N, retraining for Tier N keeps as many malware under attack as our Tier N detector;
- retraining for Tier IV keeps more than the combined detector at Tier IV.

And if retraining comes close once the attack may not clone signatures, our lead rests on one trick,
which the paper would have to say too.

**What an attacked count means.** For a rival it is an upper bound: a stronger search could evade
more. For our covered files it is guaranteed. Retraining is also tested by the search that trained
it, which favors it. Give the sampling error with the counts: 387 of 1,000 is 35.7-41.8% (95%).

**Costs.** Measured in the first round unless marked. A search records its own time, so the attack
figures are CPU time; a job also holds idle cores while its longest search ends (a third more).

| Step (stage of `submit-table3.sh`) | After | CPU-hours | Time |
|---|---|---|---|
| 1. Five LightGBM detectors, combined (`own`; **approved**) | new stores | 40-95 | 20-30 min each |
| 2. Retraining for Tier IV (`rivals`) | 1 | 1,560-1,980 | 50-60 h, one job |
| 2. ERDALT, PAD, density boosting (`rivals`) | retraining IV (density: none) | GPU: ~17 h (estimate), 2.5 h, 0.5 h | in parallel |
| 2. Smoothing (`rivals`) | 1 | 54 | 70 min |
| 3. Retraining for Tiers I-III (`retraining`) | 1 | roughly 5,000-7,000 | 2-4 days, in parallel |
| 4. Our attack, 44 runs and 6 short ones (`attacks`) | 1-3 | roughly 2,100-3,200 | about a day |
| 5. Without cloning; doubled budget (`controls`) | 1, 2 | roughly 380-480 | half a day |
| 6. Published attacks, for the appendix (`published`) | 1, 2 | 470 | 3 h |
| **Total** | | **roughly 9,600-13,300** | **5-8 days, queue aside** |

- *Step 2* is ten measured rounds (600 CPU-hours; the last ones 73 to 82 each), ten more at 80 to
  100, and 20 trainings at 8 to 19. The last two figures are estimates. Its job asks for four days
  and resumes when submitted again.
- *Step 3* is the least certain: rounds at Tiers I and II were never run, and a search that fails
  uses its full budget. Read the Tier IV run's evasions per round before starting it.
- *Step 4.* A search that never succeeds uses its full budget: 330 to 400 s per file, so 75 to 90
  CPU-hours for a detector that holds, and 5 to 20 for one that breaks. Ours, ten runs: 550-830.
  Combined, four: 340-480. Retraining, ten: an estimate of 600-900. The five others, 20 runs:
  620-950. The six short ones: about 10 in all, on a dozen files each.
- *Step 5,* all at Tier IV: the attack without signature cloning on the unconstrained detector, the
  retrained one and the combined one (user's decision, 1.4 below), and 10,000 candidates on the
  retrained one, whose evasions were still rising at 5,000 in the first round.
- *Step 6* runs the toolkit (61 per detector) and MAB-Malware (6) on seven detectors: unconstrained,
  retraining for Tier IV, ours, and combined. Its purpose is to show that our attack is at least as
  strong as the published ones (decision 40d), which the other rivals add nothing to.

**Approve the stages apart.** Reading the trained detectors costs nothing and catches a bad model
before the attacks are paid for.

**Decided while planning, unless the user objects:**
- *The rivals get our training.* The settled settings (10,000 trees; decision 29) reached only the
  sweep and seed scripts. `train`, `learned` and `iterated` still used 500 trees and the old store
  and table, so the approved training would have repeated the first round's models. All now read
  `4-detectors/gbdt.sh`, `SUMS_STORE` and `TABLE`. For retraining this adds 160 to 380 CPU-hours;
  without it, part of the difference between the rows would be training length.
- *The rivals no longer learn from the toolkit's outputs* (user, decision 50), only from our
  attack's. That removes two steps and about 870 CPU-hours.
- *Not in this rerun:* the escape runs, the separate attack on incomplete files, `fill` runs and the
  0.1% columns (decision 47); PV, trial and the leave-one-out folds, which are appendix material and
  need the toolkit's outputs on training malware (860 CPU-hours), which this rerun no longer makes.

**Built** (2026-12-25):
- `pipeline/submit-table3.sh`, by stage (table above). It writes to a root of its own,
  `artifacts/table3`, checks every input first, and submits all of a call's jobs or none. `DRY=1`
  prints the chain: 81 jobs, 54 of them attack runs.
- `6-results/tier_table.py` (`PARTS=tiers`): Table 3, guaranteed next to attacked per tier.
  `VARIANT=no-clone` and `VARIANT=queries-10000` read the controls.
- `4-detectors/iterated`: `THREAT_MODEL`, donors and seed per round. `adaptive.py`: `--save_rows`
  also saves the single edits; `--no_clone`; `--uncovered_only`.

**Slice tests** (old store): one round at Tiers I and IV on 6 files each, then PAD's list of
features and ERDALT from its edits, and the attack without cloning and on uncovered files only. The
main attack gives the same results as before the changes (7 files). An earlier test (2026-12-25, 28
files, two rounds) ran PAD and density boosting to the end, and found PAD's default to be the
version that its pilot had rejected (the box rule). Not covered: the new store, the cluster's
GPU nodes, smoothing, and memory and time at full size.
- *Check on the new store:* on each file, the original's row plus its single edits must give the
  output's row. On the old one, all but pefile's warnings do (the store predates the parser fixes).

**Settled by the review** (decision 52 has the reasons): ERDALT and PAD get one version, for the
deepest tier; smoothing stays as published; `cod` stays out of the training rounds.

**Donors and the entry write, measured** (2026-12-25; exploratory, not for the paper). Our current
attack at Tier III on the first round's `retraining-10`: 64 detected evaluation malware, the same in
every arm, 1,000 candidates, one seed. Evaded:

| Donors | All Tier III edits | Without the entry write (`ent`) |
|---|---|---|
| Training's (set 0) | 36 (44-68%) | 37 (46-69%) |
| Evaluation's (set 1) | 48 (63-84%) | 37 (46-69%) |

- *The repeated donors matter, through the entry write alone.* New donors add 12 evaded files and
  lose none (+19 points, 95% interval 9 to 28; p = 0.0005). Without `ent` they add nothing (one file
  each way). With the training donors `ent` adds nothing either. So the detector had learned the
  entry write with its 100 donors' material, not the edit. This supports decision 52(a).
- *Evasion does not rest on the entry write here, against what we expected.* 37 of 64 files are
  evaded without it, 35 of them with added imports (with the evaluation's donors).
- *But that says little about the rerun.* The attack got imports of many libraries at once on
  2026-12-23, after this detector was trained, so it never saw them. On the same 64 files the first
  round's attack evaded 22 at 1,000 candidates, the current one 48; imports were in 4 of its 557
  evasions, the entry write in 535. The rerun's rounds train on these imports. Whether our lead then
  rests on signature cloning is for the control without it (step 5).
- *Still open:* how much of the first round's own gap (310 of 964 evaded in its last round, 557 of
  954 on the evaluation set) the donors explain. The attack has changed since, and that last round
  attacked `retraining-9`. The scores do not explain it: the training malware starts closer to the
  threshold (median margin 5.2 in logit against 6.1).
- *Limits:* one donor set of each kind, one detector. `artifacts/experiments/`
  `donors-entry-2026-12-25/` (`run.sh`, `compare.py`); 14.5 CPU-hours.

**The code checked** (2026-12-25), by running `submit-table3.sh` against a stand-in for `sbatch`:
all 54 attack runs on 6 files with 30 candidates and the first round's detectors, then Table 3 and
its two controls. Found and fixed:
- `6-results/run.sh` read a variable before setting it, so no Table 3 could be made.
- ERDALT would have run out of time. Its time grows with the edits it learns from: about 198,000
  single edits, against the 73,502 vectors of its 6.2 h run. Its job now asks for 36 h.
- A training cut off after writing its model counted as finished, and the next step failed on its
  missing scores. PAD and density boosting trained again at every submission.

Also run: two retraining rounds, the first with nothing to attack; a training cut off and resumed;
the published attacks on two files. The attack and the table agree on the population of all 1,000
evaluation malware. The rivals' settings match decisions 50 to 52.
*Not covered:* the cluster itself, GPU trainings, full size, and the new stores.

**Not measured:**
- Whether an ERDALT or PAD trained for a shallow tier would detect more. Look again if either holds
  at Tier I after the rerun.

**Still to do on tigris**, once the store jobs end: `tr-rounds.parquet` and `tr-donors-2` to `-21`
copied from the workstation and the file store rebuilt with them, and the code-edit exports copied
too (`artifacts/scaleup/setup/disasm`, 229 MB). The script refuses to submit without them.

**Needed first:** the new `sums-exports` store and table, which are finished and read. The two
pending store jobs do not block the rerun: no step reads their output. The full Tier IV table is
done and checked (below, "The gap this exposed").

**Known before the rerun:**
- *MAB-Malware's edits: documented* (`docs/evidence/mab-actions.md`). Debug and certificate removal
  zero the data too, the slack action can write past the slack, and the added section starts
  unaligned. Debug removal alone evades the new Tier III detector on one audit file that it covers:
  that edit belongs to Tier IV.
- *Retraining was stopped while still improving.* Evaded training malware per round: 962, 903, 718,
  590, 530, 469, 443, 379, 329, 309. Hence the 20 rounds (user, 2026-12-20).
- *The budget stays at 5,000 candidates (user, 2026-12-14).* At 10,000 the attack evades 24 more of
  retraining's files (581 against 557), but no core finding can change.
- *What a change reruns.* A new row that does not depend on our detectors can be added at any time.
  Combined contains Tiers II and IV, so it follows any change to them. A new attack must run on every
  row.
- *83% of Derived-Sums' training gain is on 201 features that no modeled edit moves,* 38% on the DLL
  flag alone (first round's detector). The guarantee assumes that nobody edits them.

## The evaluation reviewed as a whole (2026-12-24; decided in decision 47)

**One detector per tier, first measurement.** Full training split, first round's settings, one seed,
old direction table (`loose`; Tier IV adds the 685 features that the pilot table and decision 41
free). Exploratory, not for the paper. Test malware detected (%), thresholds from validation:

| Built for | 1% FPR | 0.1% FPR | Test FPR at each |
|---|---|---|---|
| nothing (unconstrained) | 97.4 | 91.5 | 1.005 / 0.134 |
| Tier I | 95.0 | 85.9 | 0.934 / 0.117 |
| Tier II | 94.8 | 84.8 | 0.979 / 0.115 |
| Tier III | 88.5 | 70.0 | 0.926 / 0.091 |
| Tier IV | 85.3 | 67.2 | 0.922 / 0.098 |

**Detectors combined** ("flags if any does", equal shares of one false-positive budget). Share of
the test malware that the members built for at least that tier flag, at 1% FPR:

| Members | No attack | Tiers I-II | Tier III | Tier IV |
|---|---|---|---|---|
| unconstrained + III (today's Either) | 96.6 | 84.4 | 84.4 | 0 |
| unconstrained + II + IV | 96.5 | 92.6 | 78.7 | 78.7 |
| II + IV | 93.6 | 93.6 | 80.8 | 80.8 |
| II + III + IV | 93.3 | 93.3 | 85.2 | 79.8 |

**How much of this is guaranteed.** The floors above count every detected file. The guarantee holds
for complete files (any number of edits) and incomplete ones (original against final file, weaker
evidence), and not for the rest. Share of the test malware, at 1% FPR:

| Detector | Detected | Complete | Incomplete | Neither |
|---|---|---|---|---|
| Tier I | 95.0 | 85.8 | 7.8 | 1.4 |
| Tier II | 94.8 | 85.6 | 7.8 | 1.4 |
| Tier III | 88.5 | 79.9 | 7.2 | 1.3 |
| Tier IV | 85.3 | 76.8 | 7.3 | 1.3 |
| combined, against Tiers I-II | 92.6 | 83.6 | 7.6 | 1.4 |
| combined, against Tiers III-IV | 78.7 | 71.0 | 6.8 | 0.9 |

The population list is the stored one, from before decisions 27 and 34 to 38, which move about 0.5
points from complete to incomplete. These detectors were trained on the table for complete files, so
the incomplete column shows what the rerun's table would cover, not what these models guarantee.

**The gap this exposed, and its test (2026-12-24).** The evidence for incomplete files is the
sequence test (`1-audit/fill-sequences`). It had never run with shifts alone or with the Tier IV
edits. It now has, on the 1,366 of its 1,431 files that are still in the population. Of 296,377
edited files in the population, none has a net change against the Tier II or Tier IV column, while
the control (one step against the one before) finds 69,451, on 1,359 files. Every edit occurred:
`crt` on 50 files, `dbg` on 214, the others on 644 or more.
- *The first run failed on one file.* Six of its edited files (`rel/split` with an append or a new
  section) broke the Tier IV column. The cause was our writer, not the table: a longer relocation
  table was written over the zeros that begin the import table next to it. The writer now refuses
  that. It gives another result on 10 of about 3,400 files; the six in this sample ran again, clean,
  and are counted above in place of their first run. Three quarters of the rest ran with the old
  writer, which gives the same result on them.
- *The full Tier IV table agrees with the pilot table* that the test used (2026-12-24,
  `artifacts/experiments/tier4-2026-12-24/`): all 17 files a detector is trained from are identical,
  and so is the table rebuilt from the evaluation set. Tier IV widens 685 features over Tier III:
  683 body sums, 2 on the relocation table.
- *The catalogue check of the code edits* (`cod`, `rel`, `dsp`; 2,000 files, 103,330 edits on the
  complete files, 107,831 with the incomplete ones): no violation, all predictions exact. It was not
  closed at first: 3 edits left the population. The check's own writer raised a section's virtual
  size past a lowered SizeOfImage, which Windows does not load. It now stops at SizeOfImage. That
  can change edits on 28 of the 2,000 files; on those the check ran again: pass, closed, exact.
  Our attack never writes a virtual size. The sequence test ran with the old writer; the states it
  took out of the population were not counted there.
- *What it allows.* The Tier II and Tier IV detectors may claim incomplete files, on the same
  evidence as Tier III.

**Attacks one tier above the detector** (first round's detectors, 60 audit malware, 1,000
candidates). Tier I detector: Tier II edits evade 1 of 58, Tier III edits all 58. Tier III detector:
Tier IV edits evade 3 of 48. So a detector is not simply lost above its tier: what breaks it is the
header overwrites. In the stored Tier III runs the entry write is in 96% of the evasions of the
unconstrained detector and of retraining, 82% of the Tier I detector's.

**What was decided** (decision 47), and what each part still needs:
1. *Guaranteed next to attacked, per tier.* Both groups of files, counted apart.
2. *The combined detector* (unconstrained + II + IV) replaces Either flags. Built:
   `4-detectors/either` with `NAME=combined`; in the registry `combined`, `shifts-only` (Tier II)
   and `content` (Tier IV). Smoke test with Tier IV edits, 12 files, 100 candidates: the 9 files
   that the Tier IV member flags at its share all held, the 3 that it does not were all evaded.
3. *The rivals* (replaced in part by decisions 51 and 52; A3 is current). One detector per defense,
   not one per tier. Those that learn from edits all learn
   from the same material: our attack's Tier IV outputs on training malware (decision 50; until
   then, the toolkit's outputs too).
   - Built and smoke-tested: the steps' defaults follow the points below.
   - Adversarial retraining: its rounds use the Tier IV operations. `cod` is left out: it needs
     10,000 or more training files disassembled, and code edits evaded nothing in the pilot.
   - ERDALT learned from the toolkit's outputs only; it now gets the rounds' outputs instead. Its
     leave-one-out folds do not, since they test an attack that was held out.
   - PAD's inner attack may lower the features that observed edits lowered, the rounds' included, so
     it follows once it is trained after them.
   - Smoothing and density boosting use no knowledge of edits. They stay as they are.
   So retraining runs first, then ERDALT and PAD.
4. *No row for the source of the constraints.*
5. *One attack for every file.* Done: `fil` is in every level and `img` in Tiers III and IV
   (`levels.py`). Fills are offered only where a table lies past the end. The separate incomplete
   run and the escape runs go. A black-box variant comes later.
6. *Our detectors at their own tier and above.* Saves six runs of 75 to 90 CPU-hours.
7. *The false-positive rate on the test set* gets a column, and 1% is the only operating point.

Scripts, models and the two attacks: `artifacts/experiments/tiers-2026-12-24/`.

## Changes to consider for the rerun

Merged on 2026-12-23 from the "next round" list of `docs/scaleup-protocol.md` and the open entries
of `experiments-to-reconsider.md`, which keep their numbers. "Next round" means that it was to be
applied in the next full rerun.

**1.1 The GAMMA section attack skips a quarter of the files at the literature budget.** *Open;
accepted for this round (user, session 110).* GAMMA's section attack writes one new section header
per donor section on every query (it injects all donors, even those whose weight is zero;
`docs/upstream-issues.md`, item 7). At the GAMMA paper's budget (75 donors, protocol item (22)),
many files' headers cannot hold 75 more, even after growing them, so the attack is not applicable to
them: 2,457 of 10,000 training malware in the session-105 material, against 126 at 30 donors (where
192 of 1,000 test malware already lacked room). Where it runs it evades little: 51 of 7,533 outputs
(0.7%), against 1.5% at the old budget, so the larger budget did not make it stronger, as we had
expected. *Why reconsider:* the attack is reported on a different, smaller set of files than every
other attack, and the budget we adopted to be faithful to the literature is the reason. *Options on
record* (weighed in session 103, `docs/evidence/gamma-lief-relayout.md`): keep it not applicable
(chosen); write only the donors that fit; use fewer donors for this attack; fall back to LIEF's
rebuild (rejected then: it relayouts the file, outside the threat model); a new operation that makes
room (e.g. growing the last section). A further option from the upstream note: let the attack skip
donors whose slice is empty, so it can choose how many sections to add (a change to the published
attack, so it would need saying).

**1.2 The GAMMA import attack is not applicable to 114 of the 1,000 test malware.** *Open, not
planned (user, session 103).* Same cause: no room for one more section header even after growth. The
only way to recover these files is an operation that reaches files with no header room (e.g. growing
the last section). Source: `docs/status.md`, session 103; resume prompt, "Noted for later".

**1.3 Drop the toolkit attacks that stay ineffective at a generous budget.** *Next round.* The five
byte-level attacks (DOS extension, content shift, padding, format exploit, header fields) barely
move a feature-based GBDT; they were built for byte-level models (checked against secml-malware's
MalConv: they evade 16, 14, 9, 6 and 5 of 20 there). They stay in this round, in an appendix, and
are dropped before the final submission (protocol item (22)(c)). *To decide:* the criterion for
"ineffective". *Knock-on:* the learned defenses' training material changes with them, so PV, ERDALT
and adversarial training must be retrained. Related: these attacks stop early once their search
stagnates, so the larger budget barely changes them (smoke: same run time); one sentence where the
paper states the budget.

**1.4 The adaptive search without signature cloning.** *Built, 2026-12-25 (A3, step 5; the clone
candidate alone is left out). Decided, next round (user, session 114): run it, and argue the entry
write's legitimacy in the paper meanwhile.* At scale nearly all evasions of the unconstrained
detector use the entry write and 192 need nothing else. 888 of its 932 evasions of the unconstrained
detector clone a signature (`ent`'s clone candidate). Expected (decisions.md, around line 208), but
it makes the result look like one trick. A run without the clone candidate would show what the
search achieves otherwise.

**3.1 Extractor quirks the validity rule exposes.** *Open.* Outputs
rejected by pefile alone ("pefile only": 21 in this round's material) point at parser quirks, e.g.
pefile's 8,192-import cap. List them from `invalid.parquet` and decide with the user which to patch
(CLAUDE.md: no result may rest on an extractor quirk).

**4.1 One seed.** *Deferred until the methodology is final* (protocol, item at line ~63). The
scale-up uses seed 0 only; compute went to more files instead of seeds 0-2. The final submission
reruns everything, which is when seeds would be added.

**5.1 The adaptive search's soundness flag ignores the threat model.** *Done, 2026-12-24.* It
flagged additions-only, whose 901 evasions all use overwrites outside M_add. It also flagged that
detector under additions alone, in 17 of 20 shards, for 26 files that are all outside the
population. A violation now needs a start file in the population and only edits of the detector's
own tier, where a section or import that grew the headers first counts as a shift. Each detector's
tier is in `registry.GUARANTEES`; the Tier IV detector must be added there. *For the rerun:* set
`POPULATION=fill-image` in `adaptive/run.sh` for detectors trained on `fill-exports-image`.

**5.2 gamma_api's "no room" failures.** *Fixed, 2026-12-25.* Not a lack of room: the two evaluation
files behind the 20 failed runs have no import directory entry (NumberOfRvaAndSizes is 0), so
nothing can point at a new import table. The attack now counts as not applicable to them.

**5.3 MAB-Malware's actions outside the threat model.** *Open, record only.* RD and RC zero data; SP
writes up to the next section's start (past SizeOfRawData, or from offset 0 when it is 0). They
lowered monotone-sums' score on 26 population files, never across the threshold; no soundness bug.
Possibly a per-action count in the results.

**5.6 Trial and the parser warnings.** *Open, the user's call.* The derived tables drop all 88
warning features (a monotone detector must drop features that are not sums; decision 8); trial drops
the 11 its edits moved and leaves 77 free. Faithful to trial's rule, but asymmetric; warnings lead 6
of MAB's 276 evasions of trial.

**5.8 Lost exports in the validity rule.** *Fixed, 2026-12-25* (exports by name or ordinal, both
parsers; appending to 336 training malware with exports loses none). The rule rejects outputs that lose a
section, DLL or imported function, not an export; 4 of the material's 73,502 outputs lost the export
table (diag/s115/exports_*).

*Since 4.1 was written:* the LightGBM detectors have five seeds each (A2). The attacks run on seed
0.

**Proposed by Claude on 2026-12-17, not decided:**
- a small table in section 6 where only the source of the constraints differs. Table 3 has no rival
  whose constraints come from another source; that comparison is in Appendix E, where trial is
  evaded on most files, and a detector with one of our hand table's errors on 3 of 816. *Against:*
  decision 17 moved it to the appendix;
- another name for Table 3's "Beyond" column, which reads as robustness to any other edit.

## Optional runs

**1.5 MAB-Malware against the official EMBER2024 model.** *Next round, optional.* At Zainab et al.'s
setting ours evades 52% (455 of 867) against their 83.4%. Accepted (user, session 105): their
detector (the official model) and their malware (files all eight of their models detect, checked for
executability in Cuckoo) differ from ours, and code randomization is not the cause. Running
MAB-Malware against the official model on our test malware would separate the detector's effect from
the malware's.

**2.2 The hand table extended to all fourteen operations.** *Open (user, session 106).* The hand
table lacks the entry write and header growth, while §5.2 says "each of the fourteen operations".
Extend it and check whether its errors (Table 3) change.

**2.3 A monotone-sums detector for the *shifts* threat model.** *In the training plan (decision 46;
earlier deferred, session 108).* The derivation already computes the *shifts* table and the adaptive search
accepts `--threat_model M_shift`; no detector is trained or attacked. It would give §5.4's
width-of-the-threat-model paragraph a middle point between additions and full, and it is the threat
model GAMMA's attacks need. Used in the paper only if implemented and run
(`docs/evaluation-note.md`, decision 6).

**3.2 Whether Windows loads the outputs is not checked.** *Open.* The validity rule is parser-based
(pefile and LIEF both read the output and lose no section, DLL or import). Not checked: whether
Windows loads a file whose section table runs past SizeOfHeaders (the population's fifth clause does
not depend on it), or GAMMA's consecutive empty sections at one RVA. Zainab et al. checked
executability dynamically (Cuckoo); we do not.

**4.4 A budget curve for the bounds-on-size theory.** *Open, the user's call (theory track).* At the
paper's budget nothing can be shown on EMBER for bounds on size; a curve over smaller budgets would
be a new experiment (`docs/resume-prompt-theory.md`; `docs/evidence/theory-analysis.md`, parts G and
H).

**4.5 Checks from the theory follow-ups.** *First part done (session 114:
`4-detectors/monotone-check`, 0 violating leaf pairs for every GBDT; §5.1 states it); the `reach.py`
rule stays open.* `monotone_violations` called in `4-detectors/train`, so that §5.1's predicted
sentence (proof note 5) is confirmed or reworded; optionally the tighter rule for a normalized bin
in `reach.py` (the current one is sound but looser).

**5.7 The ERDALT port appendix.** *Deferred, low priority (user, session 115: "obviously not
something we should do right now"). If taken up: a setup table in Appendix D only, from
`docs/evidence/erdalt-diagnosis.md`.* Originally *to do (user, session 114).* An appendix
demonstrating that our ERDALT port is accurate (their setup against ours, each rescaling, the
checks).

**Other ideas on the price, none scheduled:**
- other monotone learners (monotone networks, lattices, linear models). They widen the learners, and
  are not expected to lower the price (decision 18);
- the cost by file type, and every detector on natural and adversarial malware by stratum (decision
  18 (d));
- modified EMBER features that avoid being two-sided, in the spirit of training on the sums, which
  recovers 1.5 points (user, 2026-12-09). Caution: in session 71 the user rejected features that are
  robust only while the attacker leaves some part of the file alone.
Finer constraints are out (decision 18; the user: hacky or a dead end).

**Low priority, appendix at most (user):** certified coverage over time; the derivation's cost
against a hand analysis.

**Bookkeeping:** the sacct figures of the first round go into `submit-evaluation.sh`'s resource
lines. The seed and breakdown scripts' time, cores and memory are still to be corrected (`sacct -M
tigris -j 1464139,1464140 -o JobID,State,Elapsed,TotalCPU,MaxRSS`).

Additional defenses and comparisons (the register's 2.4): `docs/literature-defenses.md`. A second
domain (4.6): `PLAN.md`. Settled entries of the register (1.6, 1.7, 2.1, 2.5, 2.6, 3.3, 4.2, 4.3,
5.4, 5.5), with their measurements: `git show 3a2b9d6:docs/experiments-to-reconsider.md`.

## A2: training settings and where the cost lies (approved by the user, 2026-12-19; decision 29)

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

## A1: model selection for the LightGBM detectors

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

# The first round

Approved by the user 2026-12-11. Run, and written up as section 6, on 2026-12-14 (decision 17). The
text below is the plan as approved; Table 3 in the manuscript has the results.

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

## The population hole

Closed. The plan and its results: `docs/evidence/population-hole.md`.

## Lessons for planning a run

- Give a hostile test a file that must break, and count its errors before believing a zero.
- Try every mode of a search at scale before a final run: 993 altered real files were too few.
- Before a run, estimate from the slowest single file, and tell the user.
- Do not call a break "generated files only" before trying the edits on real certified files.
- Give a smoke test an input with every operation in it. A direction table that lacks an operation's
  column makes the catalogue check skip that operation in silence.

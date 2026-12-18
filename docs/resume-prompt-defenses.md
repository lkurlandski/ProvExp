# Resume: adding published defenses to Table 3

**Goal.** Table 3 (`tab:eval:main`, section 6.2) compares our detectors with at least one published
technique from each class of defense. Three are to be added (user, 2026-12-17, "for now"; more will
probably follow, so make the next one cheap to add).

| Class | In Table 3 today | To add |
|---|---|---|
| 1a. Train on attacked files | Adversarial retraining (Tong et al. 2019) | - |
| 1b. Train on changed features | none | **PAD** (Li et al., TDSC 2023; replaced Chen et al.) |
| 2. Transform the input | Smoothing (Bostani et al. 2026) | **Tian et al.**, density boosting, NDSS 2025 |
| 3. Monotone model | only our own | **Gimenez et al.**, ERDALT, IFIP SEC 2025 (now in Appendix E) |
| 4. Combine detectors | Either flags (Incer et al. 2018) | - |

The papers were weighed by venue, impact and date; the user wants that balance for later additions
too. Moving ERDALT up changes part of decision 17. Recorded as
decision 28.

**Two sessions run at once.** On the workstation: Tian et al. (next section). On tigris: PAD's last
attacks (the section after it); that session adds only its numbers to the PAD notes in
`docs/literature-defenses.md`, and leaves this file and `docs/status.md` to the workstation.

## Next task, on the workstation: Tian et al. (density boosting)

Follow what worked for PAD. The paper's method and the authors' code are read: notes at the end of
`docs/literature-defenses.md`. The code is public, so it can be vendored as PAD's was.

1. **Plan, and show the user before building** (see "For each defense" below), settling the open
   questions here.
2. **Vendor** the parts training needs into `third_party/`: the pristine commit first, then patches
   marked `# PATCH (ProvExp)`, and a row in its `README.md`.
3. **Model module** `src/provexp/models/<name>.py` with the interface of `PADDetector` (`predict`,
   `num_feature`, `sensitivity`), recognized by its own JSON file, with tests. Hook it in where PAD
   is: `grep -rn "is_pad\|PADDetector" src`. Add the registry name.
4. **Pilot at the authors' own size**, so that nothing is rescaled: 600K of our training files, the
   literal port first, then one change at a time, next to the plain network. Fix the rule for
   choosing a version before the run, and choose on validation.
5. **Full run** on the training split, rescaled by the number of updates (theirs: about 88,000).
   Time a slice first.
6. **Attacks**, with `TAG=<name>`: the adaptive attack (full, additions only, the three escapes) on
   the workstation; then MAB-Malware and the two toolkit runs, on tigris as for PAD. PAD's adaptive
   runs took one night: shards run side by side at `NUM_WORKERS=4`, each pinned with
   `SLURM_ARRAY_TASK_ID`, within 16 CPUs. Do not edit or merge code while shards are running: each
   one loads it afresh.

**Open questions for the plan**
- *H:* 8% (paper) or 16% (released script)? Candidates for the pilot.
- *Cost of the compression:* bundling rescans columns for each feature it bundles. Time it, and
  decide whether to fit it on a draw of the rows.
- *The adaptive attack needs its own adaptation.* Binning makes the score flat between steps:
  (a) the gradient that ranks the section-hash buckets (`target_buckets`) is zero, so rank them
  another way, such as by the change in score when a feature moves to a neighboring bin; (b) many
  candidates tie, so check that the beam search still finds its way. Files kept because the search
  is blind are not evidence of robustness.
- *Threshold:* 1% FPR on validation, as for the others; theirs is 0.5.

**Expected:** weak, by their own numbers. If it keeps about as many files as Either flags (771 of
948), that counts against our claim and is reported. If nearly all evade, first show that our
version is no weaker than theirs.

## On tigris: PAD's last three attacks

PAD is implemented and trained (`src/provexp/models/pad.py`, `third_party/pad4amd`,
`pipeline/4-detectors/pad/`, registry `pad`): rank scaling, binary move rule, no rounding; test TPR
94.7% at 1% FPR, 83.9% at 0.1%. The adaptive attack is finished, on the workstation. Files that
evade, of those detected:

| Full threat model | Additions only | `cert_entry` | `debug_entry` | `image_size` |
|---|---|---|---|---|
| 893/906 (98.6%) | 649/906 (71.6%) | 883/895 (98.7%) | 881/895 (98.4%) | 893/906 (98.6%) |

**Left:** MAB-Malware, the toolkit, and the toolkit after the image-size write (Either flags and
adversarial retraining have that third run too). The user runs them in a session on tigris.

The trained model is already on tigris (`4-detectors/pad`, a link to `pad-rank`), and the user
updates the code there.

1. **Smoke test on tigris**, not on the head node. PAD has not run on aarch64. Use a separate
   `OUT_ROOT` with symlinks to `2-features` and `4-detectors`, because a finished
   `table.json` makes the full run skip. On the workstation, the toolkit with `NUM_MALWARE=12`
   evaded 4 of 12 (one file breaks `gamma_shift`, `content_shift` and `format_exploit`, as it does
   against the other detectors), and MAB-Malware with `NUM_MALWARE=20` evaded 2 of 20.
2. **Submit**, from the repository root. The resources are `pipeline/submit-evaluation.sh`'s for
   one detector:

       SETTINGS=ours DETECTORS=pad TAG=pad sbatch \
         --job-name=mab-pad \
         --array=0 \
         --cpus-per-task=2 \
         --mem=24G \
         --time=1-00:00:00 \
         pipeline/5-attacks/mab-malware/run.sh
       PARTS="main escape" DETECTORS=pad ESCAPES=image_size ESCAPE_DETECTORS=pad TAG=pad sbatch \
         --job-name=toolkit-pad \
         --array=0-1 \
         pipeline/5-attacks/toolkit/run.sh

   Expect 2-3 h for MAB-Malware: its bandit learns from file to file, so it cannot be split. Expect
   about 2 h per toolkit task on 36 cores (smoke test: about 50 CPU-h each; Either flags took
   1.9 h and 63.5 GiB).
3. **Check** that each log says PAD detects 906 of 1,000, as here. Outputs, under
   `5-attacks/`: `mab-malware/ours-pad/`, `toolkit/main/pad/`, `toolkit/escape/image_size-pad/`.
4. **Bring the results together.** The adaptive results (`5-attacks/adaptive/**/shard-*-pad/`) are
   only on the workstation, so copy tigris's three directories here. Then `6-results` reads PAD
   beside the rest, and its Table 3 cells follow. Add the numbers to
   `docs/literature-defenses.md`.

The user's terms, still in force: take the released code as correct, and be careful only where our
setting forces a change to the method. On the workstation, no more than 2 GPUs and 16 CPUs. Push
only when asked.

## For each defense, in this order

1. **Read the paper** in `papers/`: method, what it assumes about the edits, training setup, and
   what it claims. Add notes to `docs/literature-defenses.md`.
2. **Look for code**, ideally the authors'. Record the URL, commit and license. Read it before
   running it. Vendored code goes in `third_party/`, by the conventions in its `README.md`.
3. **Plan the integration and show the user** before building: what we keep, what we change and why,
   how the settings are rescaled to our data (CLAUDE.md), and the cost. Say what result we expect
   and what would count against us.
4. **Build, pilot, train and attack**, as listed for Tian et al. above. Smoke-test each step on a
   small slice, and ask before any run much longer than 10 minutes.

## What we know about each

**Chen et al.** was replaced by PAD (decision 28); notes in `docs/literature-defenses.md`.

**Tian et al.** (`papers/tian2025density.pdf`): the next task, above; notes in
`docs/literature-defenses.md`.

**Gimenez et al.** (`papers/gimenez2025certifiably.pdf`; already implemented)
- ERDALT is in `src/provexp/models/erdalt.py`, trained by `pipeline/4-detectors/learned/run.sh`.
  Our changes and rescaling are in Appendix E and `docs/evidence/erdalt-diagnosis.md`.
- ERDALT is shown because it is the method they propose. Their PV keeps more malware under attack
  (53 of 1,000, against 5), and the text should say so. PV stays in Appendix E.
- To do: check which Table 3 attacks it lacks (the additions column, the attacks after raising the
  image size), and whether it must be retrained. It learns from toolkit attacks on the unconstrained
  detector, which will itself be retrained (decision 26). About 6.7 h per model on a GH200.

## Improving the code for existing defenses

The user invites a cleanup here. Propose it and get approval before starting; results must not
change (CLAUDE.md, *Code*).

Today each attack loads detectors in its own way, so a new kind of detector means edits in several
places:
- `padded_booster` in `src/provexp/attacks/adaptive.py`, `_load` in `attacks/toolkit.py`,
  `load_detector` in `models/erdalt.py` (used by the toolkit and MAB-Malware steps).
- The kind is recognized by a file in the model directory (`erdalt.json`, `either.json`,
  `pad.json`, `smoothing.json`).
- Smoothing has branches of its own in the adaptive attack and in MAB-Malware, and the toolkit
  cannot attack it.

A natural target is one loader and one small interface (`predict`, `num_feature`, and a ranking of
features for the attack), which `EitherDetector` already nearly follows. It would
come most cheaply before Tian's hooks; if not approved, hook Tian in as PAD is. Names and descriptions are in `src/provexp/registry.py`.

## Limits on this work

- **The limits track is closed** (decision 27), and its tigris jobs are done. Leave sections 5.2,
  5.4, 6.3 and Appendix D.3 alone.
- **No final numbers yet.** Table 3 is rerun once, with the improved training settings (decision
  26). The limits jobs left our direction table unchanged. The published defenses do not
  use that table. This track gets them ready for that rerun.
- **Every defense gets a fair chance:** tuned as ours are, and attacked as hard, with the attack
  adapted to it. One paper's negative result does not rule out a class of defenses.
- Other candidates considered, with reasons to cite only: `docs/literature-defenses.md`. Stripping gets no row: it is the limit of smoothing
  (Bostani et al., section 6.2.2).

## Start here

On the workstation: the plan for Tian et al. On tigris: the smoke test of PAD's attacks. After both:
Gimenez et al. (ERDALT).

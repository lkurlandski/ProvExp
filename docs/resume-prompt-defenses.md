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
too. Moving ERDALT up changes part of decision 17. Recorded as decision 28.

**What is left is on tigris:** all of Tian et al.'s attacks (next section) and PAD's last three (the
section after it). Then Gimenez et al.

## On tigris: all attacks on Tian et al. (density boosting)

Implemented, tested and trained on the workstation: `src/provexp/models/density.py`,
`third_party/density_boosting`, `pipeline/4-detectors/density/`, registry name `density`. Our
training loop was checked against the authors'; that, the pilot and the settings are in
`docs/literature-defenses.md`. Test TPR 97.8% at 1% FPR, 90.4% at 0.1%.

1. **Bring the code and the model.** The code is on `main`. The model is the workstation's
   `artifacts/scaleup/4-detectors/density/` (44 MB), to copy to the same place.
2. **Smoke test on tigris**, not on the head node: density boosting has not run on aarch64. Start
   with `pytest tests/test_density.py` (two tests need a GPU and are skipped without one). Then use
   a separate `OUT_ROOT` with symlinks to `2-features` and `4-detectors`, because a finished report
   makes the full run skip. The same smoke test on the workstation gave:

   | Attack | Files | Evaded |
   |---|---|---|
   | Adaptive, plain (`SHARDS=1`) | 20 | 20, at a median of 600 candidates |
   | Adaptive after `image_size` | 20 | 20, the same searches |
   | MAB-Malware | 20 | 1 |
   | Toolkit, main and `image_size` | 12 | 5 in each, all by `gamma_api` |

   One file (`00ea5241`) breaks `format_exploit`, as it does against PAD.

3. **Run the attacks**, with `TAG=density`: the adaptive attack (full; additions only, with
   `THREAT_MODEL=M_add`; and after `cert_entry`, `debug_entry` and `image_size`), MAB-Malware, the
   toolkit, and the toolkit after `image_size`. The shards of the plain search must add up to 956
   detected malware of 1,000, as here (an escape leaves out the files it does not apply to).
4. **Expect** nearly all files to evade the adaptive attack, and the runs after `image_size` to
   match the plain ones almost exactly: the write usually adds 4,096 bytes, less than a level of
   the compressed feature. If it keeps about as many files as Either flags (771 of 948), that
   counts against our claim and is reported.
5. Add the numbers to `docs/literature-defenses.md`.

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
4. **Bring the results together.** PAD's adaptive results (`5-attacks/adaptive/**/shard-*-pad/`) are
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
4. **Build, pilot, train and attack**, as for Tian et al.: vendor the authors' code (pristine
   commit, then marked patches), a model module with `PADDetector`'s interface hooked in where PAD
   is (`grep -rn "is_pad\|PADDetector" src pipeline`), a pilot at the authors' size with the rule
   fixed before it, the full run rescaled by the number of updates, and the attacks with
   `TAG=<name>`. Smoke-test each step on a small slice, and ask before any run much longer than 10
   minutes.

## What we know about each

**Chen et al.** was replaced by PAD (decision 28); notes in `docs/literature-defenses.md`.

**Tian et al.** (`papers/tian2025density.pdf`): trained, attacks above; notes in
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
  `pad.json`, `density.json`, `smoothing.json`).
- Smoothing has branches of its own in the adaptive attack and in MAB-Malware, and the toolkit
  cannot attack it.

A natural target is one loader and one small interface (`predict`, `num_feature`, and a ranking of
features for the attack), which `EitherDetector` already nearly follows. Tian et al. was hooked in
as PAD is, so the same edits now exist twice. Names and descriptions are in
`src/provexp/registry.py`.

## Limits on this work

- **The limits track is closed** (decision 27), and its tigris jobs are done. Leave sections 5.2,
  5.4, 6.3 and Appendix D.3 alone.
- **No final numbers yet.** Table 3 is rerun once, with the improved training settings (decision
  26). The limits jobs left our direction table unchanged. The published defenses do not
  use that table. This track gets them ready for that rerun.
- **Every defense gets a fair chance:** tuned as ours are, and attacked as hard, with the attack
  adapted to it. One paper's negative result does not rule out a class of defenses.
- Other candidates considered, with reasons to cite only: `docs/literature-defenses.md`.
  Stripping gets no row: it is the limit of smoothing (Bostani et al., section 6.2.2).

## Start here

On tigris: the smoke test of density boosting, then its attacks and PAD's, submitted together. After
them: Gimenez et al. (ERDALT).

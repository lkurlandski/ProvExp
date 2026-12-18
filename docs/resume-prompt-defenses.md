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

## Start here (on tigris)

Check PAD's jobs: `sacct -X -j 1452993,1452994 -o JobID,JobName%20,State,Elapsed`.

- **All done:** finish PAD ("PAD's last three attacks", from step 3), then density boosting.
- **Not done:** smoke-test density boosting in the interactive session and submit its attacks with
  `sbatch` (next section). Finish PAD when its jobs are done.

After both: Gimenez et al. (ERDALT).

## Tian et al. (density boosting): smoke test, then all attacks

Implemented, tested and trained on the workstation: `src/provexp/models/density.py`,
`third_party/density_boosting`, `pipeline/4-detectors/density/`, registry name `density`. Our
training loop was checked against the authors'; that, the pilot and the settings are in
`docs/literature-defenses.md`. Test TPR 97.8% at 1% FPR, 90.4% at 0.1%. The trained model is already
on tigris, in `artifacts/scaleup/4-detectors/density/` (checksums compared).

1. **Smoke test** in the interactive session, not on the head node: density boosting has not run
   on aarch64. First `env/bin/pytest -q tests/test_density.py` (two tests need a GPU and are
   skipped without one). Then the attacks, in a separate `OUT_ROOT`, because a finished report
   makes the full run skip:

       export OUT_ROOT=artifacts/smoke-density NUM_WORKERS=14
       mkdir -p $OUT_ROOT
       ln -s /shared/rc/admalware/provexp/scaleup/{2-features,4-detectors} $OUT_ROOT/
       NUM_MALWARE=20 SHARDS=1 ESCAPES="none image_size" EXPERT=0 \
         DETECTORS=density ESCAPE_DETECTORS=density bash pipeline/5-attacks/adaptive/run.sh
       NUM_MALWARE=20 SETTINGS=ours DETECTORS=density TAG=density \
         bash pipeline/5-attacks/mab-malware/run.sh
       NUM_MALWARE=12 PARTS="main escape" DETECTORS=density ESCAPES=image_size \
         ESCAPE_DETECTORS=density TAG=density bash pipeline/5-attacks/toolkit/run.sh
       unset OUT_ROOT NUM_WORKERS

   The same runs on the workstation took about 20, 5 and 7 minutes (the first with 5 workers) and
   gave:

   | Attack | Files | Evaded |
   |---|---|---|
   | Adaptive, plain | 20 | 20, at a median of 600 candidates |
   | Adaptive after `image_size` | 20 | 20, the same searches |
   | MAB-Malware | 20 | 1 |
   | Toolkit, main and `image_size` | 12 | 5 in each, all by `gamma_api` |

   One file (`00ea5241`) breaks `format_exploit`, as it does against PAD. Randomized attacks may
   differ by a file (PAD's toolkit did).
2. **Submit** together, from the repository root, with `OUT_ROOT` and `NUM_WORKERS` unset. The
   resources are `pipeline/submit-evaluation.sh`'s for one detector:

       ESCAPES="none cert_entry debug_entry image_size" SHARDS=10 EXPERT=0 TAG=density \
         DETECTORS=density ESCAPE_DETECTORS=density sbatch \
         --job-name=adaptive-density \
         --array=0-39 \
         --cpus-per-task=8 \
         --mem=32G \
         --time=0-12:00:00 \
         pipeline/5-attacks/adaptive/run.sh
       THREAT_MODEL=M_add ESCAPES=none SHARDS=10 EXPERT=0 TAG=density DETECTORS=density sbatch \
         --job-name=additions-density \
         --array=0-9 \
         --cpus-per-task=8 \
         --mem=32G \
         --time=0-12:00:00 \
         pipeline/5-attacks/adaptive/run.sh
       SETTINGS=ours DETECTORS=density TAG=density sbatch \
         --job-name=mab-density \
         --array=0 \
         --cpus-per-task=2 \
         --mem=24G \
         --time=1-00:00:00 \
         pipeline/5-attacks/mab-malware/run.sh
       PARTS="main escape" DETECTORS=density ESCAPES=image_size ESCAPE_DETECTORS=density \
         TAG=density sbatch \
         --job-name=toolkit-density \
         --array=0-1 \
         pipeline/5-attacks/toolkit/run.sh

   The shards of the plain search must add up to 956 detected malware of 1,000, as on the
   workstation (an escape leaves out the files it does not apply to).
3. **Expect** nearly all files to evade the adaptive attack, and the runs after `image_size` to
   match the plain ones almost exactly: the write usually adds 4,096 bytes, less than a level of
   the compressed feature. If it keeps about as many files as Either flags (771 of 948), that
   counts against our claim and is reported.
4. Add the numbers to `docs/literature-defenses.md`.

## PAD's last three attacks

PAD is implemented and trained (`src/provexp/models/pad.py`, `third_party/pad4amd`,
`pipeline/4-detectors/pad/`, registry `pad`): rank scaling, binary move rule, no rounding; test TPR
94.7% at 1% FPR, 83.9% at 0.1%. The adaptive attack is finished, on the workstation. Files that
evade, of those detected:

| Full threat model | Additions only | `cert_entry` | `debug_entry` | `image_size` |
|---|---|---|---|---|
| 893/906 (98.6%) | 649/906 (71.6%) | 883/895 (98.7%) | 881/895 (98.4%) | 893/906 (98.6%) |

**Left:** MAB-Malware, the toolkit, and the toolkit after the image-size write (Either flags and
adversarial retraining have that third run too).

1. **Smoke test on tigris: passed** (2026-12-18; `artifacts/smoke-pad`). PAD's scores equal the
   workstation's to 1e-15 and its 21 tests pass. MAB-Malware evaded 2 of 20, as there. The toolkit
   evaded 3 of 12, against 4 there: not explained. One file ended at 0.5018 against a threshold of
   0.5, so a randomized attack falling on either side of it is the likely cause.
2. **Running** (submitted 2026-12-18; check with `sacct -j 1452993,1452994`): 1452993_0
   (`mab-pad`), 1452994_0 (toolkit) and 1452994_1 (toolkit after the image-size write). Each log
   says PAD detects 906 of 1,000, as here, and by 12:12 every attack that failed had failed on the
   same file against Either flags and adversarial retraining.
3. **When all three say COMPLETED**, each directory under `5-attacks/` has a `table.json`:
   `mab-malware/ours-pad/`, `toolkit/main/pad/`, `toolkit/escape/image_size-pad/`.
4. **Bring the results together.** PAD's adaptive results (`5-attacks/adaptive/**/shard-*-pad/`) are
   only on the workstation, so copy tigris's three directories here (leave out
   `mab-malware/ours-pad/work/`, several GB of malware). Then `6-results` reads PAD beside the
   rest, and its Table 3 cells follow. Add the numbers to `docs/literature-defenses.md`.
   `artifacts/smoke-pad` on tigris can then be deleted: its `2-features` and `4-detectors` are
   links, so remove the links, not what they point to.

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

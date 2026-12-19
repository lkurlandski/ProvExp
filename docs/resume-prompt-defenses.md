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

## Start here: one attack left, then report

The results of PAD, Tian et al. and ERDALT are in `docs/literature-defenses.md` ("Results: PAD,
density boosting and ERDALT against every attack"). None of the three holds: under the full threat
model they keep 14, 15 and 6 files of 1,000. All attacks are done and copied to the workstation with
matching checksums, except MAB-Malware on Tian et al. (tigris job 1454259_0, running on 2026-12-18;
the others took 2.3 to 2.9 h).

1. Check it: `sacct -M tigris -X -j 1454259 -o JobID,State,Elapsed`. If it failed, read
   `artifacts/scaleup/5-attacks/mab-malware/logs/mab-ours-density.log` before resubmitting.
2. On tigris, copy `results.parquet`, `table.json` and `unreadable.parquet` from
   `artifacts/scaleup/5-attacks/mab-malware/ours-density/` to the same place on the workstation
   (`gcis-mkwics-rl.gccis.rit.edu`, `/scratch/lk3591/provexp/scaleup/`). Leave out `work/`, which
   holds malware. Compare checksums.
3. On the workstation: `PARTS=tables bash pipeline/6-results/run.sh`. So far the tables were only
   made in a temporary folder there (`/tmp/provexp-tables-partial`), so `6-results/tables/` is still
   the one of 2026-12-14. Check that no row already in Table 3 changes (none did in the temporary
   one), and that `ran` lists the same attacks for all three.
4. Fill in Tian et al.'s two missing cells in `docs/literature-defenses.md`: MAB-Malware and Beyond
   (at most 15).
5. Show the user the three final rows. Nothing enters the manuscript before the runs finish (user,
   2026-12-18), and the numbers stay provisional until the Table 3 rerun (decision 26), so confirm
   with the user before adding the rows. Text proposed, not yet approved: one short paragraph saying
   that each defense helps against the edits it was built for or trained on, and that an attack
   using other edits gets past it.

Compare toolkit results only within one machine: GAMMA's donor order depends on it. All three
defenses' toolkit runs are tigris's.

## The three defenses

**PAD** (Li et al.): `src/provexp/models/pad.py`, `third_party/pad4amd`,
`pipeline/4-detectors/pad/`, registry `pad`. All of its results are on the workstation; tigris lacks
the adaptive ones.

**Tian et al.**, density boosting (`papers/tian2025density.pdf`): `src/provexp/models/density.py`,
`third_party/density_boosting`, `pipeline/4-detectors/density/`, registry `density`. In the smoke
test the toolkit evaded 7 of 12 on tigris against 5 on the workstation, not explained.

**ERDALT** (Gimenez et al., `papers/gimenez2025certifiably.pdf`): `src/provexp/models/erdalt.py`,
`pipeline/4-detectors/learned/run.sh` (6.7 h on a GH200), registry `erdalt`.
- Our changes and rescaling are in Appendix E and `docs/evidence/erdalt-diagnosis.md`. The settings
  were fixed before the run and are not retuned (user, session 100).
- Attacked as it is today (user, 2026-12-18): it learns from attacks on the unconstrained detector,
  which will itself be retrained (decision 26), so it is retrained then.
- It is shown because it is the method they propose. Their PV keeps more malware under attack (53
  of 1,000, against 5), and the text says so. PV stays in Appendix E.

Chen et al. was replaced by PAD (decision 28). Notes on PAD, Tian et al. and Chen et al. are in
`docs/literature-defenses.md`.

`artifacts/smoke-pad`, `smoke-density` and `smoke-erdalt` on tigris can be deleted. Their
`2-features` and `4-detectors` are links: remove the links, not what they point to.

The user's terms, still in force: take the released code as correct, and be careful only where our
setting forces a change to the method. On the workstation, no more than 2 GPUs and 16 CPUs. Push
only when asked.

## For each further defense, in this order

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

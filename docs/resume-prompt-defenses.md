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

## Start here: analyze PAD, Tian et al. and ERDALT together

Every attack on the three is finished (PAD) or submitted (2026-12-18). The next task is to collect
the results, get their Table 3 cells, and tell the user what they mean.

**1. Check the jobs** (on tigris):

    sacct -X -j 1454257,1454258,1454259,1454260,1454396,1454397,1454398 \
      -o JobID,JobName%20,State,Elapsed

| Job | Attack | Output, under `artifacts/scaleup/5-attacks/` |
|---|---|---|
| 1454257_0-39 | Tian, adaptive: plain and after the 3 writes | `adaptive/<escape>/shard-*-density/` |
| 1454258_0-9 | Tian, adaptive, additions only | `adaptive/M_add/none/shard-*-density/` |
| 1454259_0 | Tian, MAB-Malware | `mab-malware/ours-density/` |
| 1454260_0-1 | Tian, toolkit: plain, after `image_size` | `toolkit/main/density/`, `toolkit/escape/image_size-density/` |
| 1454396_0-29 | ERDALT, adaptive after the 3 writes | `adaptive/<escape>/shard-*-erdalt/` |
| 1454397_0-9 | ERDALT, adaptive, additions only | `adaptive/M_add/none/shard-*-erdalt/` |
| 1454398_0 | ERDALT, toolkit after `image_size` | `toolkit/escape/image_size-erdalt/` |

The 3 writes are `cert_entry`, `debug_entry` and `image_size`. If jobs are still waiting, say so and
stop. If one failed, read its log before resubmitting: finished shards are skipped.

**2. Check the results.** Every task says COMPLETED. `lost.parquet` is empty, or its files are
reported. Detected files: 956 for Tian (plain shards) and 598 for ERDALT (additions shards); an
escape leaves out the files it does not apply to.

**3. Bring them together on the workstation** (`gcis-mkwics-rl.gccis.rit.edu`), which alone has
PAD's adaptive results. Copy the directories above to `/scratch/lk3591/provexp/scaleup/5-attacks/`,
without `mab-malware/ours-density/work/`, which holds malware. Compare checksums. ERDALT's three
earlier attacks (plain adaptive, toolkit, MAB-Malware) must be there too: they sit beside the other
detectors' in the untagged directories.

**4. Make the cells:** `PARTS=tables bash pipeline/6-results/run.sh`. They are in
`6-results/tables/main_table.csv`, and each attack's in `still_detected.csv`. Check that `ran` lists
the same attacks for all three, and that the rows already in Table 3 have not changed. The column
`other_edits` (Beyond) reads `image_size` only: report the runs after `cert_entry` and `debug_entry`
from `still_detected.csv`.

**5. Analyze.** Files that evade, of those detected at 1% FPR (known so far):

| | PAD | Tian et al. | ERDALT |
|---|---|---|---|
| Detected, of 1,000 | 906 | 956 | 598 |
| Adaptive, full threat model | 893 (98.6%) | 188 of the first 193 | 592 (99.0%) |
| Adaptive, additions only | 649 (71.6%) | ? | ? |
| Adaptive after `cert_entry` | 883 of 895 | ? | ? |
| Adaptive after `debug_entry` | 881 of 895 | ? | ? |
| Adaptive after `image_size` | 893 (98.6%) | ? | ? |
| MAB-Malware | 107 (11.8%) | ? | 426 (71.2%) |
| Toolkit | 319 (35.2%) | ? | 3 (0.5%) |
| Toolkit after `image_size` | 319, the same files | ? | ? |

Questions to answer, in plain words:
- *Does any of them hold?* Compare files kept, out of 1,000, with Derived-Sums (817 under every
  attack), Either flags (771) and adversarial retraining (387 under full). If one keeps about as
  many as Either flags, that counts against our claim and is reported.
- *Does any hold against additions only?* Compare with Derived-Additions (917 of 917) and the
  unconstrained detector (349 kept). Expected for ERDALT before its smoke test: 150 to 400 kept.
  The smoke test (13 of 14 evade) suggests far fewer.
- *Do the writes matter?* Expected: almost the same as the plain runs, for all three. Raising
  the image size barely moves Tian's scores.
- *Which attack evades which defense, and why?* PAD falls to the toolkit more than to MAB-Malware,
  ERDALT the other way round: it learned from the toolkit's outputs.
- *What does each cost in detection?* Test TPR, 1% and 0.1% FPR: PAD 94.7 and 83.9, Tian 97.8 and
  90.4, ERDALT 72.4 at 1% (Appendix E).

Compare toolkit results only within one machine (GAMMA's donor order depends on it; see
`docs/literature-defenses.md`). All of the toolkit runs to compare here are tigris's.

**6. Report and record.** Show the user the three rows, what they mean, and what goes in the text.
Put the numbers in `docs/literature-defenses.md`. They are provisional until the Table 3 rerun, so
ask before anything enters the manuscript.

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

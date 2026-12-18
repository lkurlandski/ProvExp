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

Both defenses' attacks are queued. Check them once at the start:

    sacct -X -j 1454257,1454258,1454259,1454260,1454396,1454397,1454398 \
      -o JobID,JobName%20,State,Elapsed

Collect each defense when all of its jobs have finished (the next two sections).

## Gimenez et al. (ERDALT): last attacks submitted

`papers/gimenez2025certifiably.pdf`. Steps 1 and 2 of the procedure below are done: the paper and
the code were read, and ERDALT is implemented and trained. Its last five attacks bring it up to the
other rows of Table 3.

- **Code:** `src/provexp/models/erdalt.py`, trained by `pipeline/4-detectors/learned/run.sh` (about
  6.7 h on a GH200), registry name `erdalt`. Our changes and rescaling are in Appendix E and
  `docs/evidence/erdalt-diagnosis.md`. The settings were fixed before the run and are not retuned
  (user, session 100).
- **Result so far** (1% FPR; 598 of the 1,000 files detected). Files that evade:

  | Adaptive, full threat model | Toolkit | MAB-Malware |
  |---|---|---|
  | 592/598 (99.0%) | 3/598 (0.5%) | 426/598 (71.2%) |

- **Submitted 2026-12-18** (user), on today's model, not a retrained one: ERDALT learns from attacks
  on the unconstrained detector, which will itself be retrained (decision 26). The numbers are
  provisional until that rerun. Output under `artifacts/scaleup/5-attacks/`:

  | Job | Attack | Output |
  |---|---|---|
  | 1454396_0-29 | Adaptive: `cert_entry`, `debug_entry`, `image_size` | `adaptive/<escape>/shard-*-erdalt/` |
  | 1454397_0-9 | Adaptive, additions only | `adaptive/M_add/none/shard-*-erdalt/` |
  | 1454398_0 | Toolkit after `image_size` | `toolkit/escape/image_size-erdalt/` |

- **Smoke test passed** (`artifacts/smoke-erdalt`, deletable like the other two): scores equal
  November's exactly. The adaptive attack evades 13 of 14 detected files in each of its four
  settings, additions only included; the toolkit evades 0 of 10.
- **When done:** the additions shards must add up to 598 detected files (an escape leaves out the
  files it does not apply to). Add the numbers to `docs/literature-defenses.md`, and copy them to
  the workstation with density boosting's.
- **Expected before the smoke test:** 150 to 400 files kept under additions only, and at most 5
  after the writes. The smoke test suggests fewer under additions. If ERDALT keeps nearly all, it
  is a real defense against additions, and the text must say so.
- **In the text:** ERDALT is shown because it is the method they propose. Their PV keeps more
  malware under attack (53 of 1,000, against 5), and the text says so. PV stays in Appendix E.

## Tian et al. (density boosting): all attacks submitted

Trained: `src/provexp/models/density.py`, `third_party/density_boosting`,
`pipeline/4-detectors/density/`, registry `density`. Test TPR 97.8% at 1% FPR, 90.4% at 0.1%. The
smoke test on tigris is done; its results, and the toolkit's unexplained 7 of 12 against 5 on the
workstation, are in `docs/literature-defenses.md`.

Submitted 2026-12-18, writing to `artifacts/scaleup/5-attacks/`:

| Job | Attack | Output |
|---|---|---|
| 1454257_0-39 | Adaptive: plain, `cert_entry`, `debug_entry`, `image_size` | `adaptive/<escape>/shard-*-density/` |
| 1454258_0-9 | Adaptive, additions only | `adaptive/M_add/none/shard-*-density/` |
| 1454259_0 | MAB-Malware | `mab-malware/ours-density/` |
| 1454260_0-1 | Toolkit, and after `image_size` | `toolkit/main/density/`, `toolkit/escape/image_size-density/` |

1. Check that every task completed, and that the plain shards add up to 956 detected malware of
   1,000, as on the workstation (an escape leaves out the files it does not apply to).
2. **Expect** nearly all files to evade the adaptive attack, and the runs after `image_size` to
   match the plain ones almost exactly. If it keeps about as many files as Either flags (771 of
   948), that counts against our claim and is reported.
3. Add the numbers to `docs/literature-defenses.md`.
4. Copy the results to the workstation (`gcis-mkwics-rl.gccis.rit.edu`, under
   `/scratch/lk3591/provexp/scaleup/5-attacks/`), without `mab-malware/ours-density/work/`, which
   holds malware.

The first two plain shards: 188 of 193 detected files evade (97.4%), half of them within 420
candidates.

## PAD: attacks finished

Trained (`src/provexp/models/pad.py`, `third_party/pad4amd`, `pipeline/4-detectors/pad/`, registry
`pad`); test TPR 94.7% at 1% FPR, 83.9% at 0.1%. Files that evade, of the 906 detected (895 for the
two entry writes):

| Adaptive | Additions only | `cert_entry` | `debug_entry` | `image_size` |
|---|---|---|---|---|
| 893 (98.6%) | 649 (71.6%) | 883 (98.7%) | 881 (98.4%) | 893 (98.6%) |

| MAB-Malware | Toolkit | Toolkit after `image_size` |
|---|---|---|
| 107 (11.8%) | 319 (35.2%) | 319 (35.2%), the same files |

All of PAD's results are on the workstation (copied 2026-12-18, checksums compared). tigris lacks
the adaptive ones. **Left:** run `6-results` on the workstation, which reads PAD beside the rest and
gives its Table 3 cells.

`artifacts/smoke-pad` and `artifacts/smoke-density` on tigris can be deleted. Their `2-features` and
`4-detectors` are links: remove the links, not what they point to.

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

**Tian et al.** (`papers/tian2025density.pdf`): attacks running, above; notes in
`docs/literature-defenses.md`.

**Gimenez et al.** (`papers/gimenez2025certifiably.pdf`): last attacks queued, above.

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

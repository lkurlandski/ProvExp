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
too. Moving ERDALT up changes part of decision 17. None of this is in `docs/decisions.md` yet:
record it there first, and add this file to `docs/README.md` and `docs/status.md`.

## Next task: PAD benchmarked on our data by the evening of 2026-12-18 (user)

The user wants speed. Take PAD's released code as correct; be careful only where our setting forces
a change. No more exploration: build, train, attack.

**Code.** https://github.com/deqangss/pad4amd at `79a900a` (GPL 2). Trainer:
`core/defense/amd_pad_ma.py` (`AMalwareDetectionPAD.fit`), networks `core/defense/{md_dnn,amd_icnn}.py`,
inner attack `core/attack/stepwise_max.py`. Malscan settings (`run-malscan.sh`): beta_1 0.01,
beta_2 1, lambda 1, 80 epochs, batch 128, lr 1e-3, layers 200-200, dropout 0.6, 50 steps.
`docs/evidence/pad/pad_asis.py` runs it unmodified on our features (stubs for captum and the
Android parser; `np.float`/`np.bool` shims; paths in `conf`). `pad_eval.py` and `pad_ref.py` are
scratch measures (clean TPR at 1% FPR, edited rows, Mimicry x30), not the benchmark.

**Measured (2026-12-17, one L40S).** 13,900 rows, batch 128: ~77 s per epoch of training. Their
per-epoch validation attack tries 11 lambdas and took >6 min on 4,639 rows; 512 rows take ~35 s
and leave training identical (losses equal to 4 decimals). Single precision is no faster. Two runs
share a GPU with <10% slowdown. **Use one GPU only (user).**

**The four adjustments, and nothing else.**
1. Inputs to [0, 1] by rank (share of training rows below; smallest 0, largest 1). Their attack
   treats <= 0.5 as absent; min-max leaves 70% of values at 0 and 8% above 0.5.
2. Movable features from our past attacks (material + retraining rows against their originals):
   2,177 raised, 1,037 lowered, 324 never. Patch the raise/lower rule in `stepwise_max.py`
   (`one_iteration`), marked `# PATCH (ProvExp)`.
3. No rounding to 0/1 (`round_x` in `tools/utils.py`, imported by name in `stepwise_max.py`).
4. The 1% FPR shared equally by the detector and the adversary detector, as Either does
   (`provexp.models.either.equal_share_rate`); score = sigmoid of the larger margin.

**Scale.** Full training split, batch 4,096, 20 epochs (about their 8,700 updates), lr 1e-3,
validation attack on 512 rows. Expect ~2.5 h on GPU 0.

**Steps.**
1. Vendor into `third_party/pad4amd` (pristine commit, then patches; README row).
2. `src/provexp/models/pad.py`: scaler, and `PADDetector` with `predict`, `num_feature`,
   `sensitivity` (as `ERDALTDetector`); a directory with `pad.json` is PAD. Hook it where ERDALT
   is recognized: `padded_booster` and `target_buckets` (`attacks/adaptive.py`), `_load`
   (`attacks/toolkit.py`), `load_detector` (`models/erdalt.py`, used by MAB-Malware). Tests.
3. `pipeline/4-detectors/pad/`: train, write `vl_predictions`/`ts_predictions`; registry name `pad`.
4. Table 3's attacks on PAD on the workstation: adaptive first, then toolkit, MAB-Malware.

Do not push: the limits jobs on tigris use `attacks/adaptive.py`. The loader cleanup waits until
after the benchmark.

**Tian et al. and ERDALT** come after PAD (see below).

## What we know about each

**Chen et al.** was replaced by PAD (decision 27); notes in `docs/literature-defenses.md`.

**Tian et al.**, density boosting, NDSS 2025 |
| 3. Monotone model | only our own | **Gimenez et al.**, ERDALT, IFIP SEC 2025 (now in Appendix E) |
| 4. Combine detectors | Either flags (Incer et al. 2018) | - |

The papers were weighed by venue, impact and date; the user wants that balance for later additions
too. Moving ERDALT up changes part of decision 17. None of this is in `docs/decisions.md` yet:
record it there first, and add this file to `docs/README.md` and `docs/status.md`.

## Next task: PAD benchmarked on our data by the evening of 2026-12-18 (user)

The user wants speed. Take PAD's released code as correct; be careful only where our setting forces
a change. No more exploration: build, train, attack.

**Code.** https://github.com/deqangss/pad4amd at `79a900a` (GPL 2). Trainer:
`core/defense/amd_pad_ma.py` (`AMalwareDetectionPAD.fit`), networks `core/defense/{md_dnn,amd_icnn}.py`,
inner attack `core/attack/stepwise_max.py`. Malscan settings (`run-malscan.sh`): beta_1 0.01,
beta_2 1, lambda 1, 80 epochs, batch 128, lr 1e-3, layers 200-200, dropout 0.6, 50 steps.
`docs/evidence/pad/pad_asis.py` runs it unmodified on our features (stubs for captum and the
Android parser; `np.float`/`np.bool` shims; paths in `conf`). `pad_eval.py` and `pad_ref.py` are
scratch measures (clean TPR at 1% FPR, edited rows, Mimicry x30), not the benchmark.

**Measured (2026-12-17, one L40S).** 13,900 rows, batch 128: ~77 s per epoch of training. Their
per-epoch validation attack tries 11 lambdas and took >6 min on 4,639 rows; 512 rows take ~35 s
and leave training identical (losses equal to 4 decimals). Single precision is no faster. Two runs
share a GPU with <10% slowdown. **Use one GPU only (user).**

**The four adjustments, and nothing else.**
1. Inputs to [0, 1] by rank (share of training rows below; smallest 0, largest 1). Their attack
   treats <= 0.5 as absent; min-max leaves 70% of values at 0 and 8% above 0.5.
2. Movable features from our past attacks (material + retraining rows against their originals):
   2,177 raised, 1,037 lowered, 324 never. Patch the raise/lower rule in `stepwise_max.py`
   (`one_iteration`), marked `# PATCH (ProvExp)`.
3. No rounding to 0/1 (`round_x` in `tools/utils.py`, imported by name in `stepwise_max.py`).
4. The 1% FPR shared equally by the detector and the adversary detector, as Either does
   (`provexp.models.either.equal_share_rate`); score = sigmoid of the larger margin.

**Scale.** Full training split, batch 4,096, 20 epochs (about their 8,700 updates), lr 1e-3,
validation attack on 512 rows. Expect ~2.5 h on GPU 0.

**Steps.**
1. Vendor into `third_party/pad4amd` (pristine commit, then patches; README row).
2. `src/provexp/models/pad.py`: scaler, and `PADDetector` with `predict`, `num_feature`,
   `sensitivity` (as `ERDALTDetector`); a directory with `pad.json` is PAD. Hook it where ERDALT
   is recognized: `padded_booster` and `target_buckets` (`attacks/adaptive.py`), `_load`
   (`attacks/toolkit.py`), `load_detector` (`models/erdalt.py`, used by MAB-Malware). Tests.
3. `pipeline/4-detectors/pad/`: train, write `vl_predictions`/`ts_predictions`; registry name `pad`.
4. Table 3's attacks on PAD on the workstation: adaptive first, then toolkit, MAB-Malware.

Do not push: the limits jobs on tigris use `attacks/adaptive.py`. The loader cleanup waits until
after the benchmark.

**Tian et al. and ERDALT** come after PAD (see below).

## What we know about each

**Chen et al.** (`papers/chen2021cost.pdf`; sections 3.1, 4.1 and the scalability remark read)
- The defender gives each feature an interval that the attacker may move it in, with separate
  bounds for down and up. Tree splits are then chosen against the worst case in that box. Features
  are normalized to [0, 1].
- Authors' code: https://github.com/surrealyz/growtrees (from the paper; not opened). It modifies
  XGBoost and scikit-learn. We use LightGBM, and XGBoost is not in `env/`.
- *Main risk: scale.* Their largest training set has about 296,000 samples, and their benchmarks at
  most 784 features. We have 1.76 million training files and thousands of features. Time it on
  growing slices before anything else.
- *Open question for the user: where the intervals come from.* Set badly, they make a weak rival.
  Taken from our derived table, they make the rival partly our method.
- *Fallback if it does not scale:* Tong et al.'s feature-space retraining
  (`papers/tong2019improving.pdf`, sections 4.4 to 6). Its search needs no gradients, and our
  retraining loop could be reused. They found the features an attacker cannot change with a sandbox,
  so we would need a substitute.

**Tian et al.** (`papers/tian2025density.pdf`; abstract and parts of sections 5 and 6 read)
- Two parts: merge rarely seen values of each feature until every bin is dense, and, in training,
  add copies of each sample with some features set to rare values. Their model is a neural network
  (SCBNN-DB). They compare it with LightGBM, and evaluate on EMBER, with GAMMA and MAB-Malware.
- No code link found in the paper's text; search for one, and for their earlier work that the
  compression extends.
- They report that MAB-Malware evades their models more than 90% of the time at large query
  budgets. Expect a weak rival, and make sure that our version is not weaker than theirs.
- Binning is a step function, so its gradient is zero. The adaptive attack ranks a neural model's
  features by gradient (`target_buckets`), so it needs another ranking here.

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
  `smoothing.json`).
- Smoothing has branches of its own in the adaptive attack and in MAB-Malware, and the toolkit
  cannot attack it.

A natural target is one loader and one small interface (`predict`, `num_feature`, and a ranking of
features for the attack), which `EitherDetector` already nearly follows. Do this before adding
Chen's and Tian's detectors. Names and descriptions are in `src/provexp/registry.py`.

## Limits on this work

- **Do not disturb the limits track** (`docs/resume-prompt-limits.md`). Its three tigris jobs use
  `attacks/adaptive.py`, and its instructions say to push and pull first. Ask the user where those
  jobs stand before pushing any code, and never pull on tigris while they run. Leave sections 5.2,
  5.4, 6.3 and Appendix D.3 alone.
- **No final numbers yet.** Table 3 is rerun once, with the improved training settings (decision
  26), after the limits jobs, which may change our direction table. The published defenses do not
  use that table. This track gets them ready for that rerun.
- **Every defense gets a fair chance:** tuned as ours are, and attacked as hard, with the attack
  adapted to it. One paper's negative result does not rule out a class of defenses.
- Other candidates considered, with reasons to cite only: `docs/literature-defenses.md`. Runner-up
  for 1b: PAD (`papers/li2023pad.pdf`). Stripping gets no row: it is the limit of smoothing
  (Bostani et al., section 6.2.2).

## Start here

Step 1 of the next task above.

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

## Next task: finish PAD's attacks, then Tian et al.

PAD is implemented and benchmarked (decision 27; `src/provexp/models/pad.py`,
`third_party/pad4amd`, `pipeline/4-detectors/pad/`, registry `pad`). The model is trained on the
full split (rank scaling, binary move rule, no rounding; test TPR 94.7% at 1% FPR, 83.9% at 0.1%).
The adaptive attack is done for the full threat model (893/906 evade, 98.6%), M_add (649/906,
71.6%), and the cert_entry (883/895, 98.7%) and debug_entry (881/895, 98.4%) escapes. Notes and
numbers in `docs/literature-defenses.md` (section "Read: Li et al. 2023 (PAD)"). Committed;
nothing pushed.

**Left for PAD**, in order:
1. The **image_size escape** against PAD (`ESCAPE_DETECTORS=pad ESCAPES=image_size`); it was
   stopped before running (user, 2026-12-18). The driver that ran the escapes concurrently is
   `/tmp/.../esc_driver.sh` (scratch, gone); re-run it for image_size alone, 4 shards at a time at
   `NUM_WORKERS=4` to stay within 16 CPUs, `SLURM_ARRAY_TASK_ID` pinning each shard. Other
   detectors' `image_size/shard-*` are already there; do not touch them.
2. The **toolkit attack** against PAD, then **MAB-Malware**, both via the scaleup protocol. Smoke-
   test each on a small slice and size it before the full run. The toolkit and MAB-Malware load a
   PAD directory through `models/erdalt.load_detector` (already wired).
3. Then `6-results` reads `shard-*-pad` beside the rest (TAG=pad), and the Table 3 cells follow.

The user's terms, still in force: take the released code as correct, and be careful only where our
setting forces a change to the method. No more than 2 GPUs and 16 CPUs. Do not push (the limits
jobs on tigris). The full adaptive run took the night; M_add and the escapes are the slow parts
because their searches run to the query budget.

## For each defense, in this order

1. **Read the paper** in `papers/`: method, what it assumes about the edits, training setup, and
   what it claims. Add notes to `docs/literature-defenses.md`.
2. **Look for code**, ideally the authors'. Record the URL, commit and license. Read it before
   running it. Vendored code goes in `third_party/`, by the conventions in its `README.md`.
3. **Plan the integration and show the user** before building: what we keep, what we change and why,
   how the settings are rescaled to our data (CLAUDE.md), and the cost. Say what result we expect
   and what would count against us.
4. **Build and smoke-test** on a small slice on the workstation, with tests. Then hand over the
   cluster script.

## What we know about each

**Chen et al.** was replaced by PAD (decision 27); notes in `docs/literature-defenses.md`.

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

Finish PAD's attacks (the next task above): the image_size escape, then the toolkit and
MAB-Malware. Then Tian et al.

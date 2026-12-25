# Resume: a critical review of the evaluation plan (before the Table 3 rerun)

**The task (user, 2026-12-25).** Analyze the current plan carefully, assess critically whether it is
valid, and find where its quality can improve. This is a review session: the output is an assessment
and proposed changes to discuss with the user. No training or attack at scale starts from it.

Finish with an assessment and a prioritized list of proposed changes.

**The project.** ProvExp (`/home/lk3591/Documents/code/ProvExp`, on the workstation) is defensive
security research for a dissertation. From an instrumented feature extractor we compute how an
attacker's edits change the features, and from that build monotone malware detectors that no edit in
a stated threat model can evade. The instance is Windows PE malware with EMBER 2024's features.

## The plan in brief

Table 3 asks what each guarantee costs in detection, and what it buys next to defenses that promise
less.
- *Four nested threat models:* Tier I additions; II + shifts; III + header overwrites; IV + content
  overwrites and code edits.
- *Our detectors:* one per tier, attacked at its own tier and every deeper one, and a combined one
  (flags a file if the unconstrained, the Tier II or the Tier IV detector does).
- *Compared with:* the unconstrained detector, adversarial training, ERDALT, PAD, density boosting
  and smoothing.
- *One attack,* our own adaptive search: 5,000 candidates per file, 1,000 evaluation malware, 1%
  false-positive rate. Each cell gives the malware still detected next to the number guaranteed.
  The published attacks are an appendix check.

**Decided** (reopen only with evidence, and with the user): rivals that learn from attacks learn
from ours, not from the published toolkit's (decision 50). Adversarial training gets one detector
per tier; tiers go to other defenses only where they make sense for the method, which is open for
ERDALT and PAD (decision 51). This is probably not the final run, but is done with the same care.

## How to work

- The user expects the reasoning about each detail to be done before it reaches them. For every
  design choice, ask what it is for, whether it fits *this* method, and what a skeptical reviewer
  would say. Do not apply one pattern to all defenses.
- Read the paper behind each rival (`papers/`) before judging how it is set up. Say what is
  measured, what the paper states, and what is judgment. Give the case against each recommendation.
- Form your own view of the plan first. Only then read "Raised, not settled" in
  `docs/evaluation-plan.md`, which holds the last session's open questions.
- The review covers the whole experiment: the question it answers, the detectors, how each rival is
  trained, the attack and its budget, the evaluation files, the metrics, what would count against
  us, and whether code and settings do what the plan says. Not only the rivals.
- Bring reasoned answers, or say exactly what is unknown and how to find out. Explain plainly.
- Checks of a few minutes are fine; ask before anything longer. At most 16 CPUs and one or two GPUs
  on the workstation.

## Read, in this order

1. `docs/status.md`, then the paper's evaluation: `manuscript/`, section 6 and the threat model.
2. `docs/evaluation-plan.md`, A3 and "The evaluation reviewed as a whole".
3. `docs/decisions.md`, 40-51.
4. As needed: `docs/literature-defenses.md`; `pipeline/README.md`; `pipeline/submit-table3.sh` and
   the step scripts it calls, whose defaults are what would actually run.

## State

- **Nothing of the rerun has started.** Approved: training our five detectors (decision 49).
  Not approved: training the rivals, the attacks.
- **Built:** the submission script, by stage; the per-tier results table; the rivals' chain,
  slice-tested on the old store. The script still trains *one* adversarially trained detector;
  decision 51 asks for one per tier, which is not built.
- **The new stores** wait for two jobs on tigris (1471086, 1471088). Their state was last seen on
  2026-12-24, both pending; on 2026-12-25 the connection hung after the login banner (perhaps Duo), so
  ask the user before trying again.
  Change no code in tigris's checkout until they end. Reading them: `docs/resume-prompt-tigris.md`.
- `main` has commits that are not pushed. Push only when the user asks.

## After the review

1. Agree the changes with the user, record them in `docs/decisions.md`, rewrite A3 with new costs.
2. Build and slice-test them. Repeat the slice test on tigris, on the new store, with smoothing.
3. A bug-hunting session on the attack and results code, and on each rival's settings against what
   was decided (user, 2026-12-25: at our discretion). Not the parsers (decision 38).
4. Then, in order: our five detectors; the rivals; the attacks; each approved by the user.
5. Decide which of the 48 seed and breakdown models to train again on the new stores.

## What the rerun replaces

Every number of Table 3, and everything trained or attacked on the old stores. PV, trial and the
leave-one-out table (appendix) still need the toolkit's outputs on training malware, made again.

## Running things

- Toolkit results compare only within one machine: GAMMA's donor order depends on it.
- GitHub is unreachable from compute nodes; the workstation's checkout is separate from tigris's,
  and only the workstation has TeX and `papers/`. Its four GPUs are shared with other users.
- `source pipeline/common.sh` sets the hash seed and one thread per process. The head node is for
  light work only. With an interactive job: `srun -M tigris --jobid=<id> --overlap --cpu-bind=none
  -n1 -c<cores> bash -c "cd $PWD && ..."`.
- Read a job's log within minutes of its start. Tell the user before every `scancel` or
  resubmission, and check the queue once, not repeatedly.
- No number enters the paper that was not read from an output.
- `provexp.models.loader` loads every detector. How to add one: `docs/literature-defenses.md`.

## Known loose ends

- `pipeline/setup/identity_check.sh` compares with the pilot's baseline, which later changes break.
  With a new `OUT_ROOT` it hangs at the catalogue step, which finds no file store.
- `adaptive.py --save_rows` crashes when a detector has no valid row at all.
- Still serial: extraction in `toolkit.py` and `mab.py`, `6-results`, `expert_adaptive.py`.
- `trial_audit.py`'s replay was not run with the shared loader.

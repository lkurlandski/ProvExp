#!/bin/bash
# Submits the evaluation plan's batch (docs/evaluation-plan.md) as SLURM jobs chained by
# dependencies, as pipeline/submit.sh does: a job starts only after the jobs it reads from finished
# without error (afterok; --kill-on-invalid-dep cancels what is downstream of a failure). Run on
# tigris's head node, from the repository root, after the scale-up (pipeline/submit.sh) is done:
#
#     bash pipeline/submit-evaluation.sh
#
# The jobs (each one's knobs are in its run.sh):
#   certified    1-audit/population with DETECTOR=monotone-sums: certified detection on the whole
#                test set (the ~177,000 test malware Derived-Sums detects at 1% FPR)
#   retraining   4-detectors/iterated with its defaults (Tong et al.: all 14 operations, ten
#                rounds, each round's rows six times), then on retraining-10: the adaptive attack
#                (M_full, plain and the image_size escape), the toolkit (main and the image_size
#                escape), MAB-Malware
#   smoothing    4-detectors/smoothing, then the adaptive attack (M_full; it scores 10 copies of its
#                own, adaptive.py's default --smooth_copies) and MAB-Malware; no toolkit (the
#                toolkit scores feature vectors, which a smoothed detector does not take)
#   either       4-detectors/either, then the same attacks as retraining
#   additions    THREAT_MODEL=M_add: the adaptive attack on unconstrained, monotone-sums and
#                additions-only at once, and on retraining-10, smoothing and either after them
#   doubled      QUERIES=10000: the adaptive attack on monotone-sums, and on retraining-10 after
#                it, under adaptive/queries-10000/
# Every attack on a new detector runs apart from the earlier ones (TAG), so 6-results reads it
# beside them: adaptive/<escape>/shard-<k>-<TAG>/, toolkit/main/<detector>/ and
# toolkit/escape/<escape>-<TAG>/, mab-malware/ours-<TAG>/.
# Knobs: SKIP (job names to leave out, e.g. SKIP="certified retraining"; downstream jobs then
# wait for nothing), DRY=1 (print, submit nothing). The job IDs go to logs/submit-<date>.txt.
set -euo pipefail
cd "$(dirname "$0")/.."
SKIP="${SKIP:-}"
DRY="${DRY:-0}"
mkdir -p logs
RECORD=logs/submit-evaluation-$(date +%Y%m%d-%H%M%S).txt

if [[ $DRY != 1 ]] && ! command -v sbatch &> /dev/null; then
  echo "No sbatch here: run this on the cluster (or DRY=1)." >&2
  exit 1
fi

submit() {  # job name, step, "deps" (job IDs, may be empty), then sbatch's arguments; prints the ID
  local name=$1 step=$2 deps=$3 id; shift 3
  if [[ " $SKIP " == *" $name "* ]]; then echo "  (skipped: $name)" >&2; echo ""; return; fi
  if [[ $DRY != 1 ]]; then
    id=$(squeue -h -u "$USER" -n "$name" -t PENDING,RUNNING,CONFIGURING -o %F | sort -u | head -1)
    if [[ -n $id ]]; then
      echo "$id  $name  (already queued; reused)" | tee -a "$RECORD" >&2
      echo "$id"
      return
    fi
  fi
  local args=(--parsable --kill-on-invalid-dep=yes "--job-name=$name")
  deps=$(echo "$deps" | xargs)
  if [[ -n $deps ]]; then args+=("--dependency=afterok:${deps// /:}"); fi
  if [[ $DRY == 1 ]]; then
    id="[$name]"
  else
    id=$(sbatch "${args[@]}" "$@" "pipeline/$step/run.sh" | cut -d";" -f1)
  fi
  echo "$id  $name  $step  $*  after: ${deps:-none}" | tee -a "$RECORD" >&2
  echo "$id"
}

# The resources (cores per task x tasks, memory per task, walltime), from the smoke tests and the
# scale-up's measurements (each run.sh's header has the details):
#   certified       36 x 1,   128G, 1 h    5 CPU-h; ran in 10 min, peak 100.5 GiB (session 130)
#   retraining      48 x 1,   192G, 2 d    session 130: 625 CPU-h in 19.9 h (~65% of cores busy),
#                                          peak 141 GiB; a resubmission resumes at the unfinished
#                                          round
#   adaptive, one   8 x 10,   32G,  12 h   up to ~100 CPU-h per detector and escape (~370 s per
#     GBDT detector                        file at the full budget), ~10 CPU-h per shard; a search
#                                          costs what its file costs: 30-140 s for most held files,
#                                          ~1,350 s for a slow one (session 129's rehearsal), so the
#                                          walltime allows ~4x; 9.6 GiB at 8 workers. Session 130,
#                                          Either: 181 CPU-h, at most 1.7 h and 16.2 GiB a shard;
#                                          retraining-10: 127 CPU-h, 1.3 h, 17.5 GiB
#   adaptive,       16 x 20,  48G,  10 h   ~0.4 CPU-s per candidate at 10 copies (session 128): up
#     smoothing                            to ~0.6 CPU-h per file that holds, 200-1,500 CPU-h.
#                                          Session 130: 69 CPU-h (it held 47 files), at most 1.6 h
#                                          and 24.2 GiB a shard
#   toolkit         36 x 2,   96G,  12 h   the header's: one detector's main job, one escape job.
#                                          Session 130, Either: 1.9 h, 63.5 GiB, 113 CPU-h for both;
#                                          retraining-10: 1.9 h, 121 CPU-h
#   MAB-Malware     2 x 1,    24G,  1 d    one single-threaded run (session 85: 2 h 10 min, 12 GiB;
#                                          session 130, Either: 2 h 24 min, 11.2 GiB;
#                                          retraining-10: 2.9 h, 11.6 GiB)
#   MAB-Malware,    32 x 1,   64G,  1 d    each query's 100 copies over the pool; ~60 queries per
#     smoothing                            file at ~7 CPU-s each. Session 130: 90 CPU-h in 9.1 h,
#                                          29.9 GiB
#   smoothing       48 x 1,   128G, 8 h    the header's: 52 CPU-h in 68 min, peak 96.5 GiB (s130)
#   either          1 x 1,    8G,   20 min the header's: seconds
#   M_add, three    16 x 20,  48G,  8 h    as the scale-up's plain search with three detectors.
#                                          Session 130: 250 CPU-h, at most 2.4 h and 25.0 GiB a
#                                          shard; on smoothing 208 CPU-h, 2.6 h, 22.7 GiB; on
#                                          Either 85 CPU-h, 1.6 h, 13.1 GiB. On retraining-10
#                                          (16 x 10): 99 CPU-h, 2.6 h, 17.3 GiB
#   doubled budget  8 x 10,   32G,  8 h    ~200 CPU-h per detector that holds every file, ~2.5 h
#                                          per shard plus the slowest search (~2,500 s here).
#                                          Session 130: 176 CPU-h, at most 3.2 h, 16.5 GiB a shard;
#                                          retraining-10: 111 CPU-h, 2.2 h, 20.2 GiB
ONE=(--cpus-per-task=8 --mem=32G --time=0-12:00:00)
SMOOTH=(--cpus-per-task=16 --mem=48G --time=0-10:00:00)
MAB=(--array=0 --cpus-per-task=2 --mem=24G --time=1-00:00:00)

echo "Submitting the evaluation batch (record: $RECORD)."

C=$(DETECTOR=monotone-sums submit certified 1-audit/population "" \
  --cpus-per-task=36 --mem=128G --time=0-01:00:00)

# Retraining and its attacks.
# NOTE: ten rounds, as this batch was run; the step's default is now 20 (docs/evaluation-plan.md, A3).
RT=$(NAME=retraining ROUNDS=10 submit retraining 4-detectors/iterated "" --mem=192G --time=2-00:00:00)
D=retraining-10
A_RT=$(EXPERT=0 DETECTORS=$D ESCAPE_DETECTORS=$D ESCAPES="none image_size" SHARDS=10 TAG=$D \
  submit adaptive-$D 5-attacks/adaptive "$RT" --array=0-19 "${ONE[@]}")
K_RT=$(PARTS="main escape" DETECTORS=$D ESCAPES=image_size ESCAPE_DETECTORS=$D TAG=$D \
  submit toolkit-$D 5-attacks/toolkit "$RT" --array=0-1)
M_RT=$(SETTINGS=ours DETECTORS=$D TAG=$D submit mab-$D 5-attacks/mab-malware "$RT" "${MAB[@]}")

# Smoothing and its attacks.
SM=$(submit smoothing 4-detectors/smoothing "")
A_SM=$(ESCAPES=none EXPERT=0 DETECTORS=smoothing SHARDS=20 TAG=smoothing \
  submit adaptive-smoothing 5-attacks/adaptive "$SM" --array=0-19 "${SMOOTH[@]}")
M_SM=$(SETTINGS=ours DETECTORS=smoothing TAG=smoothing \
  submit mab-smoothing 5-attacks/mab-malware "$SM" --array=0 --cpus-per-task=32 --mem=64G \
  --time=1-00:00:00)

# Either flags and its attacks.
E=$(submit either 4-detectors/either "")
A_E=$(EXPERT=0 DETECTORS=either ESCAPE_DETECTORS=either ESCAPES="none image_size" \
  SHARDS=10 TAG=either submit adaptive-either 5-attacks/adaptive "$E" --array=0-19 "${ONE[@]}")
K_E=$(PARTS="main escape" DETECTORS=either ESCAPES=image_size ESCAPE_DETECTORS=either TAG=either \
  submit toolkit-either 5-attacks/toolkit "$E" --array=0-1)
M_E=$(SETTINGS=ours DETECTORS=either TAG=either submit mab-either 5-attacks/mab-malware "$E" \
  "${MAB[@]}")

# The additions column: the three adding operations only (adaptive/M_add/).
ADD=$(ESCAPES=none EXPERT=0 THREAT_MODEL=M_add \
  DETECTORS="unconstrained monotone-sums additions-only" SHARDS=20 \
  submit additions 5-attacks/adaptive "" --array=0-19 --cpus-per-task=16 --mem=48G \
  --time=0-08:00:00)
ADD_RT=$(ESCAPES=none EXPERT=0 THREAT_MODEL=M_add DETECTORS=$D SHARDS=10 TAG=$D \
  submit additions-$D 5-attacks/adaptive "$RT" --array=0-9 "${ONE[@]}")
ADD_SM=$(ESCAPES=none EXPERT=0 THREAT_MODEL=M_add DETECTORS=smoothing SHARDS=20 TAG=smoothing \
  submit additions-smoothing 5-attacks/adaptive "$SM" --array=0-19 "${SMOOTH[@]}")
ADD_E=$(ESCAPES=none EXPERT=0 THREAT_MODEL=M_add DETECTORS=either SHARDS=10 TAG=either \
  submit additions-either 5-attacks/adaptive "$E" --array=0-9 "${ONE[@]}")

# The doubled budget (adaptive/queries-10000/), checkpoints at the usual budget too.
Q=$(ESCAPES=none EXPERT=0 QUERIES=10000 CHECKPOINTS="200 1000 2000 5000 10000" \
  DETECTORS=monotone-sums SHARDS=10 \
  submit doubled 5-attacks/adaptive "" --array=0-9 --cpus-per-task=8 --mem=32G --time=0-08:00:00)
Q_RT=$(ESCAPES=none EXPERT=0 QUERIES=10000 CHECKPOINTS="200 1000 2000 5000 10000" \
  DETECTORS=$D SHARDS=10 TAG=$D \
  submit doubled-$D 5-attacks/adaptive "$RT" --array=0-9 --cpus-per-task=8 --mem=32G \
  --time=0-08:00:00)

echo "Submitted: $C $RT $A_RT $K_RT $M_RT $SM $A_SM $M_SM $E $A_E $K_E $M_E" \
  "$ADD $ADD_RT $ADD_SM $ADD_E $Q $Q_RT"
echo "Watch with: squeue -u $USER   (logs: logs/<name>_<array id>_<task>.out)"

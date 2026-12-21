#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=recut-body
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-01:00:00
#SBATCH --mem=80G
#
# Bring a sums store made before decisions 31 and 32 up to date in place: the 687 body columns of the files whose section
# data starts below SizeOfHeaders, or at no multiple of 512. Every other row is checked to have the same body regions as before, and a sample of them
# is extracted again. A store featurized with the current code does not need this step.
# Output: the changed rows of $OUT_ROOT/2-features/sums/{tr,vl,ts}/X.npy, and their previous values in
# $OUT_ROOT/2-features/sums/patches/.
# Knobs: APPLY (1 writes the store; default 0: only the checks), MAX_SHARDS (smoke test; not with APPLY=1).
# Cost: about 5 CPU-h (estimated from 8 shards on the workstation, 2026-12-21: 8,190 files in 13 s on 4 workers).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

STORE=$OUT_ROOT/2-features/sums
LOG=$OUT_ROOT/2-features/logs/recut-body.log
mkdir -p "$(dirname "$LOG")"
EXTRA=()
if [[ "${APPLY:-0}" == "1" ]]; then EXTRA+=(--apply); fi
if [[ -n "${MAX_SHARDS:-}" ]]; then EXTRA+=(--max_shards "$MAX_SHARDS"); fi

echo "Recomputing the body sums of the files decisions 31 and 32 affect, in $STORE (APPLY=${APPLY:-0}). Log: $LOG"
python pipeline/2-features/recut-body/recut_body.py \
  --store "$STORE" \
  --num_workers "$NUM_WORKERS" \
  "${EXTRA[@]}" \
  &> "$LOG"
tail -n 1 "$LOG"

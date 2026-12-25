#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gh
#SBATCH --gpus-per-node=1
#SBATCH --job-name=density
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --time=0-04:00:00
#SBATCH --mem=160G
#
# Density boosting (Tian et al., NDSS 2025; decision 28) on the full training split's complete
# files: the compression at H = 8%, as in the paper, then their training loop on the GPU. Rescaled by
# the number of updates: theirs is 600,000 files for 300 epochs at batch 2,048 (87,900 updates), ours
# 1.76M files for 102 epochs at the same batch (87,924). Nothing else changes.
# The compression takes ~6 min (one process for most of it) and ~35 GB of memory.
# Input: 2-features/$SUMS_STORE.
# Output: $OUT_ROOT/4-detectors/density/ (the registry's `density`). A finished one is skipped.
# Knobs: EPOCHS (102), H (0.08), LOOP (gpu, or theirs), ROWS (0: all), SEED (0), OUT_NAME (density).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

EPOCHS="${EPOCHS:-102}"
H="${H:-0.08}"
LOOP="${LOOP:-gpu}"
IFS=, read -r -a GPUS <<< "${CUDA_VISIBLE_DEVICES:-0}"
OUT=$OUT_ROOT/4-detectors/${OUT_NAME:-density}
mkdir -p "$OUT"
# report.json is written last.
if [[ -f $OUT/report.json ]]; then echo "$OUT exists; skipping."; exit 0; fi

echo "Training density boosting (H = $H, $LOOP loop, $EPOCHS epochs) on GPU ${GPUS[0]}." \
  "Log: $OUT/train.log"
CUDA_VISIBLE_DEVICES=${GPUS[0]} python pipeline/4-detectors/density/train_density.py \
  --features "$OUT_ROOT/2-features/$SUMS_STORE" \
  --out "$OUT" \
  --h "$H" \
  --loop "$LOOP" \
  --rows "${ROWS:-0}" \
  --epochs "$EPOCHS" \
  --seed "${SEED:-0}" \
  --num_workers "$NUM_WORKERS" \
  &> "$OUT/train.log"
grep "^Compression\|^vl\|^ts\|^Done" "$OUT/train.log"
echo "Done. Density boosting: $OUT/"

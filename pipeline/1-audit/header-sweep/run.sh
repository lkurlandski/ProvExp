#!/bin/bash
# One header field written at a time, on files an option B detector certifies: which writes leave
# the population, break the direction table, lower the score, or evade (header_sweep.py).
# Needs 1-audit/population with ALL=1. Pilot only, on the workstation.
# Output: $OUT_ROOT/1-audit/header-sweep/ (writes.parquet, fields.csv).
# Knobs: N (files, half of them incomplete; default 100), SEED, DETECTOR, OUT.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DETECTOR="${DETECTOR:-seeds/fill-exports-image-seed0}"
OUT="${OUT:-$OUT_ROOT/1-audit/header-sweep}"
mkdir -p "$OUT/logs"

echo "Header writes on ${N:-100} certified files ($DETECTOR). Log: $OUT/logs/sweep.log"
python pipeline/1-audit/header-sweep/header_sweep.py \
  --population "$OUT_ROOT/1-audit/population/all/files.parquet" \
  --model_dir "$OUT_ROOT/4-detectors/$DETECTOR" \
  --directions "$OUT_ROOT/3-directions/fill-exports-image/directions_sums.csv" \
  --features "$OUT_ROOT/2-features/sums" \
  --feature_table "$OUT_ROOT/3-directions/loose/directions_sums.csv" \
  --db "$EMBER2024_DATA/ts" \
  --outdir "$OUT" \
  --n "${N:-100}" \
  --seed "${SEED:-0}" \
  --workers "$NUM_WORKERS" \
  &> "$OUT/logs/sweep.log"
tail -1 "$OUT/logs/sweep.log"
echo "Done. Table: $OUT/fields.csv"

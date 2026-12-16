#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=fill-sequences
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-04:00:00
#SBATCH --mem=300G
#
# The sequence check (docs/evaluation-plan.md): from incomplete files the detector certifies, sequences of edits that
# fill the missing content in parts, each edited file compared with the original (Proposition 3, Net changes) and, as
# the control, with the file before it.
# Needs 1-audit/population with DETECTOR=monotone-sums-fill and 3-directions/derived with VARIANTS=fill-exports.
# Output: $OUT_ROOT/1-audit/fill-sequences/ (files.parquet and files.sqlite, the sample; check/, the results).
# Cost (smoke tests, 2026-12-16): the time goes with the filled size. Files under 1 MB take 10 to 70 s; a file filled to
# 64 MB takes over an hour. Estimate for the 1,347 files: 60 to 90 min on 72 cores.
# Knobs: NUM_RANDOM (files drawn besides every file with an export directory past the end; default 1000), NUM_FILES
# (only the first N of the sample; smoke tests), CHECK_OUT (the results' directory), DETECTOR, DB.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DETECTOR="${DETECTOR:-monotone-sums-fill}"
DB="${DB:-$EMBER2024_DATA/ts}"
OUT=$OUT_ROOT/1-audit/fill-sequences
CHECK_OUT="${CHECK_OUT:-$OUT/check}"
mkdir -p "$OUT/logs" "$CHECK_OUT"

if [[ -f $OUT/files.parquet ]]; then
  echo "The sample exists ($OUT/files.parquet); skipping."
else
  echo "Drawing the files and copying them into a store. Log: $OUT/logs/sample.log"
  python pipeline/1-audit/fill-sequences/sample.py \
    --clauses "$OUT_ROOT/1-audit/population/detected-$DETECTOR/clauses/files.parquet" \
    --db "$DB" \
    --outdir "$OUT" \
    --num_random "${NUM_RANDOM:-1000}" \
    --workers 16 \
    &> "$OUT/logs/sample.log"
fi

echo "Sequences of edits. Log: $CHECK_OUT/fill-sequences.log"
python pipeline/1-audit/fill-sequences/fill_sequences.py \
  --files "$OUT/files.parquet" \
  --store "$OUT/files.sqlite" \
  --directions "$OUT_ROOT/3-directions/fill-exports/directions_sums.csv" \
  --outdir "$CHECK_OUT" \
  --num_files "${NUM_FILES:-0}" \
  --workers "$NUM_WORKERS" \
  &> "$CHECK_OUT/fill-sequences.log"
echo "Done. Report: $CHECK_OUT/report.json"

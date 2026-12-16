#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=fill-sequences
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-01:30:00
#SBATCH --mem=120G
#
# The sequence check (docs/evaluation-plan.md): from incomplete files the detector certifies, sequences of edits that
# fill the missing content in parts, each edited file compared with the original (Proposition 3, Net changes) and, as
# the control, with the file before it.
# Needs 1-audit/population with DETECTOR=monotone-sums-fill and 3-directions/derived with VARIANTS=fill-exports.
# Output: $OUT_ROOT/1-audit/fill-sequences/ (files.parquet and files.sqlite, the sample; check/, the results).
# Cost (job 1432195, 2026-12-16, 1,347 files): 45 min on 72 cores, 53 CPU-h, peak 76.3 GiB. The time goes with the filled
# size: a median of 68 s per file, at most 32 min.
# Knobs: NUM_RANDOM (files drawn besides every file with an export directory past the end; default 1000), NUM_FILES
# (only the first N of the sample; smoke tests), CHECK_OUT (the results' directory), DETECTOR, DB.
# IMAGE=1: too large an image admitted, against the fill-exports-image table, with SizeOfImage written alone among the
# operations (docs/limitations-analysis.md, element 1, option B); the results go to check-image/.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DETECTOR="${DETECTOR:-monotone-sums-fill}"
DB="${DB:-$EMBER2024_DATA/ts}"
OUT=$OUT_ROOT/1-audit/fill-sequences
TABLE=fill-exports
IMAGE_ARG=()
if [[ "${IMAGE:-0}" == "1" ]]; then
  TABLE=fill-exports-image
  IMAGE_ARG=(--image)
  CHECK_OUT="${CHECK_OUT:-$OUT/check-image}"
fi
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
  --directions "$OUT_ROOT/3-directions/$TABLE/directions_sums.csv" \
  --outdir "$CHECK_OUT" \
  --num_files "${NUM_FILES:-0}" \
  "${IMAGE_ARG[@]}" \
  --workers "$NUM_WORKERS" \
  &> "$CHECK_OUT/fill-sequences.log"
echo "Done. Report: $CHECK_OUT/report.json"

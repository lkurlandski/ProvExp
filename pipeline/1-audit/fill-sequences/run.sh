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
#SBATCH --mem=160G
#
# The sequence check (docs/evaluation-plan.md): from incomplete files the detector certifies, sequences of edits that
# fill the missing content in parts, each edited file compared with the original (Proposition 3, Net changes) and, as
# the control, with the file before it.
# Needs 1-audit/population with DETECTOR=monotone-sums-fill and 3-directions/derived with VARIANTS=fill-exports.
# Output: $OUT_ROOT/1-audit/fill-sequences/ (files.parquet and files.sqlite, the sample; check/, the results).
# Cost (job 1432195, 2026-12-16, 1,347 files): 45 min on 72 cores, 53 CPU-h, peak 76.3 GiB. The time goes with the filled
# size: a median of 68 s per file, at most 32 min.
# With IMAGE=1 (job 1432589, 1,431 files): 51 min, 59 CPU-h, peak 120.5 GiB as sampled: ask for 160 GB.
# Knobs: NUM_RANDOM (files drawn besides every file with an export directory past the end; default 1000), NUM_FILES
# (only the first N of the sample; smoke tests), CHECK_OUT (the results' directory), DETECTOR, DB.
# IMAGE=1: too large an image admitted, against the fill-exports-image table, with SizeOfImage written alone among the
# operations (docs/limitations-analysis.md, element 1, option B); the results go to check-image/. The
# sample (image/) adds the incomplete files option B admits: it needs 1-audit/population with ALL=1.
# PAST=N (-1: all): N random files whose table points past the last section (decision 34) and that an added section can
# reach, against the fill-exports-image table; the results go to check-past/, the sample to past/. It needs
# 1-audit/population with ALL=1. Cost (workstation, 2026-12-22, all 592 files): 59 min on 16 workers, 14 CPU-h.
# Every mode also runs the additions-only sequences since 2026-12-22 (about a tenth more): ask for 3 hours and 200 GB.
# Tiers II and IV (decision 47): KINDS="shifts content content_pairs" runs the sequences of shifts alone, held to the
# M_shift column, and those with the content overwrites and code edits, held to M_unused. Knobs for it: DIRECTIONS (a
# directions_sums.csv derived with the code edits; the older tables have no such columns), SAMPLE (a directory with
# files.parquet and files.sqlite, instead of the sample above), CHECK_OUT. Cost (100 files, 2026-12-24): a mean of 76 s
# per file, at most 8.5 min, so ~30 CPU-h for 1,366 files.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DETECTOR="${DETECTOR:-monotone-sums-fill}"
DB="${DB:-$EMBER2024_DATA/ts}"
OUT=$OUT_ROOT/1-audit/fill-sequences
TABLE=fill-exports
IMAGE_ARG=()
SAMPLE_ARG="${SAMPLE:-}"
SAMPLE=$OUT
if [[ "${IMAGE:-0}" == "1" ]]; then
  TABLE=fill-exports-image
  IMAGE_ARG=(--image)
  CHECK_OUT="${CHECK_OUT:-$OUT/check-image}"
  SAMPLE=$OUT/image
fi
if [[ "${PAST:-0}" != "0" ]]; then
  TABLE=fill-exports-image
  IMAGE_ARG=(--image)
  CHECK_OUT="${CHECK_OUT:-$OUT/check-past}"
  SAMPLE=$OUT/past
fi
CHECK_OUT="${CHECK_OUT:-$OUT/check}"
SAMPLE="${SAMPLE_ARG:-$SAMPLE}"
DIRECTIONS="${DIRECTIONS:-$OUT_ROOT/3-directions/$TABLE/directions_sums.csv}"
KINDS_ARG=()
if [[ -n "${KINDS:-}" ]]; then read -ra KINDS_ARG <<< "--kinds $KINDS"; fi
mkdir -p "$OUT/logs" "$CHECK_OUT"

if [[ -f $SAMPLE/files.parquet ]]; then
  echo "The sample exists ($SAMPLE/files.parquet); skipping."
elif [[ "${PAST:-0}" != "0" ]]; then
  echo "Drawing $PAST files with a table past the last section. Log: $OUT/logs/sample-past.log"
  python pipeline/1-audit/fill-sequences/sample.py \
    --clauses "$OUT_ROOT/1-audit/population/all/files.parquet" \
    --past_sections "$PAST" \
    --db "$DB" \
    --outdir "$SAMPLE" \
    --workers 16 \
    &> "$OUT/logs/sample-past.log"
elif [[ "${IMAGE:-0}" == "1" ]]; then
  echo "Extending the sample with the files option B admits. Log: $OUT/logs/sample-image.log"
  python pipeline/1-audit/fill-sequences/sample.py \
    --clauses "$OUT_ROOT/1-audit/population/all/files.parquet" \
    --base "$OUT/files.parquet" \
    --db "$DB" \
    --outdir "$SAMPLE" \
    --workers 16 \
    &> "$OUT/logs/sample-image.log"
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
  --files "$SAMPLE/files.parquet" \
  --store "$SAMPLE/files.sqlite" \
  --directions "$DIRECTIONS" \
  --outdir "$CHECK_OUT" \
  --num_files "${NUM_FILES:-0}" \
  "${IMAGE_ARG[@]}" \
  "${KINDS_ARG[@]}" \
  --workers "$NUM_WORKERS" \
  &> "$CHECK_OUT/fill-sequences.log"
echo "Done. Report: $CHECK_OUT/report.json"

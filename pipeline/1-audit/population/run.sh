#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=population
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-00:45:00
#SBATCH --mem=200G
#
# Which clause of the population check each file fails (incomplete, unusual layout), and whether it is in the
# population. Pilot: run 136, ~3 min on 2,000 files at 16 workers.
# Output: $OUT_ROOT/1-audit/population/ (files.parquet with `in_population`, report.json).
# Knobs: FILES (the audit's file list, a parquet with name, label, truncated; default: the evaluation set of
# 2-features/files, 1,000 malware and 1,000 benign files), DB (the SimpleDB split, default the test split).
# DETECTOR (e.g. monotone-sums): certified detection on the whole test set (docs/evaluation-plan.md).
# The list is the test malware the detector detects at FPR (default 0.01; detected.py), and the
# output goes to $OUT_ROOT/1-audit/population/detected-<DETECTOR>/ (files.parquet is the list,
# clauses/ the check). NUM_FILES: the first N of that list in the binaries' order (smoke tests).
# ALL=1: every complete test malware, detected or not, so that any detector's certified files can be
# counted without reading the binaries again (4-detectors/seeds). Output: population/all/. Cost (job
# 1432587): 7 min on 72 cores, 7 CPU-h, sampled peak at its 300 GB limit, much of it file cache.
# Cost (DETECTOR=monotone-sums, 177,159 files in 528 shards): a shard of ~250 listed files took
# 27 s in the smoke test (session 129). Measured (jobs 1432080, 1432165): 5 CPU-h, 10 min on 36
# cores, peak 162.7 GiB (128 GB is too little).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

FILES="${FILES:-$OUT_ROOT/2-features/files/ts.parquet}"
DB="${DB:-$EMBER2024_DATA/ts}"
OUT=$OUT_ROOT/1-audit/population
DETECTOR="${DETECTOR:-}"
if [[ -n $DETECTOR ]]; then
  LIST=$OUT/detected-$DETECTOR
  mkdir -p "$LIST/logs"
  NUM=()
  if [[ -n "${NUM_FILES:-}" ]]; then NUM=(--num_files "$NUM_FILES"); fi
  echo "The test malware $DETECTOR detects. Log: $LIST/logs/detected.log"
  python pipeline/1-audit/population/detected.py \
    --model_dir "$OUT_ROOT/4-detectors/$DETECTOR" \
    --meta "$OUT_ROOT/2-features/sums/ts/meta.parquet" \
    --fpr "${FPR:-0.01}" \
    "${NUM[@]}" \
    --out "$LIST/files.parquet" \
    &> "$LIST/logs/detected.log"
  FILES=$LIST/files.parquet
  OUT=$LIST/clauses
fi
if [[ "${ALL:-0}" == "1" ]]; then
  OUT=$OUT/all
  mkdir -p "$OUT"
  FILES=$OUT/list.parquet
  echo "Every complete test malware. List: $FILES"
  python -c "import polars as pl, sys; pl.read_parquet(sys.argv[1]).filter((pl.col('label') == 1) & ~pl.col('truncated')).select('name', 'label', 'truncated').write_parquet(sys.argv[2])" \
    "$OUT_ROOT/2-features/sums/ts/meta.parquet" \
    "$FILES"
fi
mkdir -p "$OUT/logs"

echo "Population clauses on $FILES. Log: $OUT/logs/population.log"
python pipeline/1-audit/population/population_clauses.py \
  --files "$FILES" \
  --db "$DB" \
  --outdir "$OUT" \
  --workers "$NUM_WORKERS" \
  &> "$OUT/logs/population.log"
echo "Done. Report: $OUT/report.json"

#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=layout-search
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-02:00:00
#SBATCH --mem=60G
#
# The search for layouts that break the guarantee (decision 38), in four parts: random files, more of the two shapes
# whose values change most rarely, altered real files, and the switches (each earlier fix taken out in turn: the search must find its bug again).
# Needs 3-directions/derived with VARIANTS=fill-exports-image, and the file store.
# Output: $OUT_ROOT/1-audit/layout-search/{generated,at-the-end,in-the-stub,real,switches/<name>}/ (finds.parquet, hits.parquet, report.json).
# Knobs: PARTS (default: all), COUNT, RARE_COUNT and REAL_COUNT (files per part), SWITCH_SECONDS (per switch, at most), SEED (the first seed: a new one for every final run), DIRECTIONS (the table), MAX_SIZE (of the
# real files, in bytes).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

OUT=$OUT_ROOT/1-audit/layout-search
DIRECTIONS="${DIRECTIONS:-$OUT_ROOT/3-directions/fill-exports-image/directions_sums.csv}"
FILES="${FILES:-$OUT_ROOT/2-features/files/ts.parquet}"
SEED="${SEED:-0}"
mkdir -p "$OUT/logs"

for part in ${PARTS:-generated at-the-end in-the-stub real switches}; do
  case $part in
    generated) ARGS=(--count "${COUNT:-1000000}") ;;
    at-the-end | in-the-stub) ARGS=(--count "${RARE_COUNT:-100000}" --trait "${part//-/ }") ;;
    real) ARGS=(--count "${REAL_COUNT:-20000}" --files "$FILES" --max_size "${MAX_SIZE:-200000}") ;;
    switches) ARGS=(--count 1000000 --seconds "${SWITCH_SECONDS:-300}" --switch all --stop) ;;
    *) echo "No part $part." >&2; exit 1 ;;
  esac
  echo "Layout search, $part, from seed $SEED. Log: $OUT/logs/$part.log"
  python pipeline/1-audit/layout-search/layout_search.py \
    --directions "$DIRECTIONS" \
    --outdir "$OUT/$part" \
    --seed "$SEED" \
    "${ARGS[@]}" \
    --workers "$NUM_WORKERS" \
    &> "$OUT/logs/$part.log"
  grep " files, " "$OUT/logs/$part.log"
done

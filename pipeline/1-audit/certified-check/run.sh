#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=certified-check
#SBATCH --output=./logs/%x_%A_%a.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=32
#SBATCH --time=0-02:00:00
#SBATCH --mem=120G
#SBATCH --array=0-7
#
# One edit of each kind on every file a detector certifies (certified_check.py): layouts too rare to
# be among the catalogue check's 2,000 files. Every edited file is compared with its original against
# the M_full column, and scored. Operations that insert bytes are also applied after an append.
# Needs 1-audit/population with ALL=1.
# Output: $OUT_ROOT/1-audit/certified-check/<detector>/ (files-<k>.parquet, shard-<k>.parquet).
# Knobs: DETECTOR and TABLE (default the fill population's: monotone-sums-fill, fill-exports),
# IMAGE=1 (option B's population, and SizeOfImage raised among the edits), LIMIT (files per shard;
# smoke tests), SHARDS (default 8, the array's size).
# Cost (job 1432620, 2026-12-16, 174,424 files): 4 tasks of 75 min, 27 CPU-h each on 72 cores (one
# process reads the shards, so the workers wait: 30% busy; 32 cores should do), peak 101 GiB. The
# pairs, added since, take 38% longer (smoke test, 240 files), hence 8 tasks: expect about an hour.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DETECTOR="${DETECTOR:-monotone-sums-fill}"
TABLE="${TABLE:-fill-exports}"
SHARDS="${SHARDS:-8}"
OUT=$OUT_ROOT/1-audit/certified-check/${DETECTOR//\//-}
mkdir -p "$OUT/logs"
EXTRA=()
if [[ "${IMAGE:-0}" == "1" ]]; then EXTRA=(--image); fi

for k in $(tasks "$SHARDS"); do
  echo "Certified files, task $k of $SHARDS. Log: $OUT/logs/check-$k.log"
  python pipeline/1-audit/certified-check/certified_check.py \
    --population "$OUT_ROOT/1-audit/population/all/files.parquet" \
    --model_dir "$OUT_ROOT/4-detectors/$DETECTOR" \
    --directions "$OUT_ROOT/3-directions/$TABLE/directions_sums.csv" \
    --db "$EMBER2024_DATA/ts" \
    --outdir "$OUT" \
    --task "$k" \
    --tasks "$SHARDS" \
    --limit "${LIMIT:-0}" \
    --workers "$NUM_WORKERS" \
    "${EXTRA[@]}" \
    &> "$OUT/logs/check-$k.log"
  tail -1 "$OUT/logs/check-$k.log"
done
echo "Done. Results: $OUT"

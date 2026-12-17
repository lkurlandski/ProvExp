#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=seeds
#SBATCH --output=./logs/%x_%A_%a.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-01:00:00
#SBATCH --mem=128G
#SBATCH --array=0-9
#
# Derived-Sums trained with five seeds on each of two direction tables, to tell a table's effect on
# detection from a training run's noise (docs/limitations-analysis.md, element 1, option B):
#   0-4  fill-exports         the fill population's table, seeds 0-4
#   5-9  fill-exports-image   the same with SizeOfImage free to move both ways (so it is dropped)
# The setting is the sweep's choice for Derived-Sums (4-detectors/sweep): up to 10,000 trees,
# stopping after 200 without a gain in validation AUC, LightGBM's intermediate constraint method,
# feature fractions 1. The seed then moves only the bagging and the bins' sample.
# Then: STEP=count bash pipeline/4-detectors/seeds/run.sh, which needs the population of all the
# test malware (ALL=1 in 1-audit/population).
# Inputs: 2-features/sums-exports, 3-directions/{fill-exports,fill-exports-image}.
# Output: $OUT_ROOT/4-detectors/seeds/<table>-seed<k>/ (as train_classic.py), and seeds/table.json.
# Cost (job 1432595, 2026-12-16): 18-20 min and 7-8 CPU-h per model on 72 cores, peak 54-95 GiB.
# A model that exists is skipped.
# Knobs: TASKS (indices to run without an array, e.g. "0 5"), LIMIT (files per split; smoke tests),
# MAX_TREES and PATIENCE (defaults 10000 and 200).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

S=$OUT_ROOT/4-detectors/seeds
mkdir -p "$S/logs"
TABLES=(fill-exports fill-exports-image)
SEEDS=5

if [[ "${STEP:-train}" == count ]]; then
  echo "Detected and certified test malware per model. Table: $S/table.json"
  python pipeline/4-detectors/seeds/count_certified.py \
    --models "$S" \
    --population "$OUT_ROOT/1-audit/population/all/files.parquet" \
    --out "$S/table.json"
  exit 0
fi

LIMIT_ARG=()
if [[ -n "${LIMIT:-}" ]]; then LIMIT_ARG=(--limit "$LIMIT"); fi
params="{\"num_iterations\": ${MAX_TREES:-10000}, \"early_stopping_round\": ${PATIENCE:-200}"
params+=", \"monotone_constraints_method\": \"intermediate\""
params+=", \"feature_fraction\": 1.0, \"feature_fraction_bynode\": 1.0}"

for i in ${TASKS:-${SLURM_ARRAY_TASK_ID:-0 1 2 3 4 5 6 7 8 9}}; do
  table=${TABLES[$((i / SEEDS))]}
  seed=$((i % SEEDS))
  name=$table-seed$seed
  log=$S/logs/train-$name.log
  if [[ -f $S/$name/model.txt ]]; then
    echo "$name exists ($S/$name); skipping."
    continue
  fi
  echo "Training $name with $params. Log: $log"
  python pipeline/4-detectors/train/train_classic.py \
    --learner gbdt \
    --seed "$seed" \
    --complete_only \
    --features "$OUT_ROOT/2-features/sums-exports" \
    --model_dir "$S/$name" \
    --num_threads "$NUM_WORKERS" \
    --lgb_params "$params" \
    --neutralize "$OUT_ROOT/3-directions/$table/M_full-pre.neutralize.txt" \
    --monotone "$OUT_ROOT/3-directions/$table/M_full-pre.monotone.tsv" \
    "${LIMIT_ARG[@]}" \
    &> "$log"
  tail -2 "$log"
done
echo "Done. Models: $S/<table>-seed<k>/"

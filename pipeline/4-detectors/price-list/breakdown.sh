#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=breakdown
#SBATCH --output=./logs/%x_%A_%a.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=36
#SBATCH --time=0-01:30:00
#SBATCH --mem=128G
#SBATCH --array=0-38
#
# Where Derived-Sums' cost lies, on the table that covers incomplete files (3-directions/
# fill-exports-image) and with the sweep's settings: 13 variants, three seeds each. It replaces the
# breakdown of run.sh, whose table covers complete files only. The variants (price_list.py):
#   M_full-no-<op>    one operation left out (those that change the table), and the three overwrites
#   free-<group>      the monotone constraints on a group of features lifted (accounting, not sound)
#   droponly          the two-sided features dropped, nothing constrained
# In order:
#   STEP=derive   the variants' training inputs (seconds); first
#   STEP=train    one array task per variant and seed: task = 3 * variant + seed (the default)
#   STEP=table    the mean and the standard deviation per variant: table.json
# Inputs: 2-features/sums-exports, 3-directions/fill-exports-image, 4-detectors/{sweep,seeds} (the
# table's reference rows: the unconstrained detector and Derived-Sums, five seeds each).
# Output: $OUT_ROOT/4-detectors/breakdown/. A model that exists is skipped.
# Cost: not measured; a close variant took 18-20 min and 7-8 CPU-h on 72 cores, peak 95 GiB. The
# unconstrained detector took 19 CPU-h, so droponly may take close to 1 h on 36 cores.
# Knobs: TASKS (indices to run without an array, e.g. "0 5"), LIMIT (files per split; smoke tests),
# MAX_TREES and PATIENCE (defaults 10000 and 200), BREAKDOWN_OUT (default 4-detectors/breakdown).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DIR=$OUT_ROOT/3-directions/fill-exports-image
DET=$OUT_ROOT/4-detectors
P=${BREAKDOWN_OUT:-$DET/breakdown}
SEEDS=3
mkdir -p "$P/logs"

if [[ "${STEP:-train}" == derive ]]; then
  echo "The variants' training inputs into $P. Log: $P/logs/derive.log"
  python pipeline/4-detectors/price-list/price_list.py derive \
    --directions "$DIR/directions_sums.csv" \
    --reference "$DIR" \
    --outdir "$P" \
    --breakdown \
    &> "$P/logs/derive.log"
  cat "$P/logs/derive.log"
  exit 0
fi

mapfile -t VARIANTS < <(grep -vx M_full "$P/variants.txt")

if [[ "${STEP:-train}" == table ]]; then
  args=(--model "unconstrained=$DET/sweep/unconstrained-allfeatures-trees10000")
  for k in 1 2 3 4; do args+=(--model "unconstrained=$DET/seeds/unconstrained-seed$k"); done
  for k in 0 1 2 3 4; do args+=(--model "M_full=$DET/seeds/fill-exports-image-seed$k"); done
  for v in "${VARIANTS[@]}"; do
    for ((k = 0; k < SEEDS; k++)); do args+=(--model "$v=$P/models/$v-seed$k"); done
  done
  echo "The table: $P/table.json"
  python pipeline/4-detectors/price-list/price_list.py table \
    "${args[@]}" \
    --protocol scaleup \
    --out "$P/table.json"
  exit 0
fi

LIMIT_ARG=()
if [[ -n "${LIMIT:-}" ]]; then LIMIT_ARG=(--limit "$LIMIT"); fi
base="{\"num_iterations\": ${MAX_TREES:-10000}, \"early_stopping_round\": ${PATIENCE:-200}"
base+=", \"feature_fraction\": 1.0, \"feature_fraction_bynode\": 1.0"

for i in ${TASKS:-${SLURM_ARRAY_TASK_ID:-$(seq 0 $((${#VARIANTS[@]} * SEEDS - 1)))}}; do
  v=${VARIANTS[$((i / SEEDS))]}
  seed=$((i % SEEDS))
  name=$v-seed$seed
  log=$P/logs/train-$name.log
  if [[ -f $P/models/$name/model.txt ]]; then
    echo "$name exists; skipping."
    continue
  fi
  params=$base
  inputs=(--neutralize "$P/$v.neutralize.txt")
  if [[ -s $P/$v.monotone.tsv ]]; then
    params+=", \"monotone_constraints_method\": \"intermediate\""
    inputs+=(--monotone "$P/$v.monotone.tsv")
  fi
  params+="}"
  echo "Training $name with $params. Log: $log"
  python pipeline/4-detectors/train/train_classic.py \
    --learner gbdt \
    --seed "$seed" \
    --complete_only \
    --features "$OUT_ROOT/2-features/sums-exports" \
    --model_dir "$P/models/$name" \
    --num_threads "$NUM_WORKERS" \
    --lgb_params "$params" \
    "${inputs[@]}" \
    "${LIMIT_ARG[@]}" \
    &> "$log"
  tail -2 "$log"
done
echo "Done. Models: $P/models/<variant>-seed<k>/"

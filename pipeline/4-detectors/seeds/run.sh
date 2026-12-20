#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=seeds
#SBATCH --output=./logs/%x_%A_%a.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=36
#SBATCH --time=0-01:30:00
#SBATCH --mem=128G
#SBATCH --array=0-9
#
# Table 3's LightGBM detectors trained with several seeds, to tell an effect on detection from a
# training run's noise, and with larger trees. One array task per model:
#   0-4    fill-exports-seed<k>              Derived-Sums, the fill population's table
#   5-9    fill-exports-image-seed<k>        the same with SizeOfImage dropped (the paper's table)
#   10-14  unconstrained-seed<k>             task 10 (seed 0) is the sweep's model: skipped
#   15-19  additions-only-seed<k>            Derived-Additions on the paper's table
#   20-21  {unconstrained,fill-exports-image}-leaves256-seed0   256 leaves per tree instead of 64
# The setting is the sweep's choice (4-detectors/sweep): up to 10,000 trees, stopping after 200
# without a gain in validation AUC, feature fractions 1, and LightGBM's intermediate method where
# there are constraints. The seed then moves only the bagging and the bins' sample.
# Afterwards:
#   STEP=count   detected and certified test malware of tasks 0-9 (needs ALL=1 in 1-audit/population)
#   STEP=leaves  64 against 256 leaves, validation and test: seeds/leaves.json
# Inputs: 2-features/{sums,sums-exports}, 3-directions/{loose,fill-exports,fill-exports-image}.
# Output: $OUT_ROOT/4-detectors/seeds/<name>/ (as train_classic.py), and seeds/table.json.
# Cost (job 1432595, 2026-12-16): 18-20 min and 7-8 CPU-h per model on 72 cores, peak 54-95 GiB; the
# unconstrained detector 30 min and 19 CPU-h (the sweep). 256 leaves on 36 cores (job 1459884):
# unconstrained 44 min and 15.6 CPU-h, Derived-Sums 15 min and 3 CPU-h, peak 93-96 GiB. 64 leaves
# on 36 cores: not measured; from the CPU-hours, the unconstrained detector may take close to 1 h.
# A model that exists is skipped.
# Knobs: TASKS (indices to run without an array, e.g. "0 5"), LIMIT (files per split; smoke tests),
# MAX_TREES and PATIENCE (defaults 10000 and 200), SEEDS_OUT (default 4-detectors/seeds).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DET=$OUT_ROOT/4-detectors
S=${SEEDS_OUT:-$DET/seeds}
mkdir -p "$S/logs"

if [[ "${STEP:-train}" == count ]]; then
  echo "Detected and certified test malware per model. Table: $S/table.json"
  python pipeline/4-detectors/seeds/count_certified.py \
    --models "$S" \
    --population "$OUT_ROOT/1-audit/population/all/files.parquet" \
    --out "$S/table.json"
  exit 0
fi

if [[ "${STEP:-train}" == leaves ]]; then
  echo "64 against 256 leaves per tree. Table: $S/leaves.json"
  python pipeline/4-detectors/sweep/select_config.py \
    --model "unconstrained:leaves64=$DET/sweep/unconstrained-allfeatures-trees10000" \
    --model "unconstrained:leaves256=$S/unconstrained-leaves256-seed0" \
    --model "derived-sums:leaves64=$S/fill-exports-image-seed0" \
    --model "derived-sums:leaves256=$S/fill-exports-image-leaves256-seed0" \
    --out "$S/leaves.json"
  exit 0
fi

LIMIT_ARG=()
if [[ -n "${LIMIT:-}" ]]; then LIMIT_ARG=(--limit "$LIMIT"); fi

NAMES=()
for d in fill-exports fill-exports-image unconstrained additions-only; do
  for k in 0 1 2 3 4; do NAMES+=("$d-seed$k"); done
done
NAMES+=(unconstrained-leaves256-seed0 fill-exports-image-leaves256-seed0)

for i in ${TASKS:-${SLURM_ARRAY_TASK_ID:-${!NAMES[@]}}}; do
  name=${NAMES[$i]}
  seed=${name##*-seed}
  log=$S/logs/train-$name.log
  if [[ -f $S/$name/model.txt ]]; then
    echo "$name exists ($S/$name); skipping."
    continue
  fi
  if [[ $name == unconstrained-seed0 ]]; then
    echo "$name is $DET/sweep/unconstrained-allfeatures-trees10000; skipping."
    continue
  fi
  params="{\"num_iterations\": ${MAX_TREES:-10000}, \"early_stopping_round\": ${PATIENCE:-200}"
  params+=", \"feature_fraction\": 1.0, \"feature_fraction_bynode\": 1.0"
  if [[ $name == *-leaves256-* ]]; then params+=", \"num_leaves\": 256"; fi
  DIR=$OUT_ROOT/3-directions/fill-exports-image
  features=sums-exports
  case $name in
    unconstrained-*)
      # As the sweep's model, seed 0: the same 2,568 features are kept in either layout.
      features=sums
      inputs=(--neutralize "$OUT_ROOT/3-directions/loose/reencoded.neutralize.txt") ;;
    additions-only-*)
      params+=", \"monotone_constraints_method\": \"intermediate\""
      inputs=(--neutralize "$DIR/M_add-pre.neutralize.txt"
              --monotone "$DIR/M_add-pre.monotone.tsv") ;;
    *)
      if [[ $name != fill-exports-image-* ]]; then DIR=$OUT_ROOT/3-directions/fill-exports; fi
      params+=", \"monotone_constraints_method\": \"intermediate\""
      inputs=(--neutralize "$DIR/M_full-pre.neutralize.txt"
              --monotone "$DIR/M_full-pre.monotone.tsv") ;;
  esac
  params+="}"
  echo "Training $name with $params. Log: $log"
  python pipeline/4-detectors/train/train_classic.py \
    --learner gbdt \
    --seed "$seed" \
    --complete_only \
    --features "$OUT_ROOT/2-features/$features" \
    --model_dir "$S/$name" \
    --num_threads "$NUM_WORKERS" \
    --lgb_params "$params" \
    "${inputs[@]}" \
    "${LIMIT_ARG[@]}" \
    &> "$log"
  tail -2 "$log"
done
echo "Done. Models: $S/<name>/"

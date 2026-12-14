#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=sweep
#SBATCH --output=./logs/%x_%A_%a.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-03:00:00
#SBATCH --mem=128G
#SBATCH --array=0-7
#
# Model selection for the LightGBM detectors of Table 3 (next round, item A1). EMBER's settings stop
# at 500 trees, and every detector was still improving there. Each configuration trains up to
# 10,000 trees and stops once validation AUC has not improved for 200; the monotone detectors also
# try LightGBM's three constraint methods. LightGBM runs intermediate and advanced only when every
# tree and split sees every feature (it falls back to basic, with a warning, otherwise), so those
# configurations set EMBER's feature fractions (0.9) to 1; the unconstrained detector gets the same
# option, so that no detector is tuned more than another. One array task per configuration:
#   0-1 unconstrained              EMBER's fractions; fractions 1
#   2-4 monotone-sums              basic; intermediate, advanced (fractions 1)
#   5-7 additions-only             basic; intermediate, advanced (fractions 1)
# Then, once every task is done, choose one configuration per detector on validation alone:
#   STEP=select bash pipeline/4-detectors/sweep/run.sh
# The choice also weighs today's 500-tree models (4-detectors/<name>), as the simplest candidates.
# Inputs: 2-features/sums, 3-directions/loose (as train/run.sh).
# Output: $OUT_ROOT/4-detectors/sweep/<detector>-<config>/ (as train_classic.py), and
# sweep/table.json. A configuration whose model.txt exists is skipped.
# Knobs: TASKS (indices to run without an array, e.g. "0 1"), LIMIT (files per split; smoke tests),
# MAX_TREES and PATIENCE (defaults 10000 and 200).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

SUMS=$OUT_ROOT/2-features/sums
DIR=$OUT_ROOT/3-directions/loose
DET=$OUT_ROOT/4-detectors
S=$DET/sweep
mkdir -p "$S/logs"
MAX_TREES="${MAX_TREES:-10000}"
PATIENCE="${PATIENCE:-200}"
LIMIT_ARG=()
if [[ -n "${LIMIT:-}" ]]; then LIMIT_ARG=(--limit "$LIMIT"); fi

DETECTOR=(unconstrained unconstrained monotone-sums monotone-sums monotone-sums
          additions-only additions-only additions-only)
METHOD=(none allfeatures basic intermediate advanced basic intermediate advanced)

inputs() {  # detector: train_classic's feature arguments, as train/run.sh gives them
  case $1 in
    unconstrained)  echo --neutralize "$DIR/reencoded.neutralize.txt" ;;
    monotone-sums)  echo --neutralize "$DIR/M_full-pre.neutralize.txt" \
                         --monotone "$DIR/M_full-pre.monotone.tsv" ;;
    additions-only) echo --neutralize "$DIR/M_add-pre.neutralize.txt" \
                         --monotone "$DIR/M_add-pre.monotone.tsv" ;;
  esac
}

config() {  # method: the configuration's name
  if [[ $1 == none ]]; then echo "trees$MAX_TREES"; else echo "$1-trees$MAX_TREES"; fi
}

params() {  # method: the LightGBM parameters that override EMBER's
  local p="\"num_iterations\": $MAX_TREES, \"early_stopping_round\": $PATIENCE"
  case $1 in
    none) ;;
    basic) p+=", \"monotone_constraints_method\": \"basic\"" ;;
    allfeatures) p+=", \"feature_fraction\": 1.0, \"feature_fraction_bynode\": 1.0" ;;
    *) p+=", \"monotone_constraints_method\": \"$1\""
       p+=", \"feature_fraction\": 1.0, \"feature_fraction_bynode\": 1.0" ;;
  esac
  echo "{$p}"
}

if [[ "${STEP:-train}" == select ]]; then
  args=()
  for d in unconstrained monotone-sums additions-only; do
    args+=(--model "$d:ember-500=$DET/$d")
    for i in "${!DETECTOR[@]}"; do
      [[ ${DETECTOR[$i]} == "$d" ]] || continue
      c=$(config "${METHOD[$i]}")
      args+=(--model "$d:$c=$S/$d-$c")
    done
  done
  echo "Choosing one configuration per detector on validation. Table: $S/table.json"
  python pipeline/4-detectors/sweep/select_config.py \
    "${args[@]}" \
    --out "$S/table.json"
  exit 0
fi

TASKS="${TASKS:-${SLURM_ARRAY_TASK_ID:-0 1 2 3 4 5 6 7}}"
for i in $TASKS; do
  d=${DETECTOR[$i]}
  m=${METHOD[$i]}
  c=$(config "$m")
  out=$S/$d-$c
  log=$S/logs/train-$d-$c.log
  if [[ -f $out/model.txt ]]; then
    echo "$d $c exists ($out); skipping."
    continue
  fi
  params=$(params "$m")
  echo "Training $d with $params. Log: $log"
  # shellcheck disable=SC2046
  python pipeline/4-detectors/train/train_classic.py \
    --learner gbdt \
    --seed 0 \
    --complete_only \
    --features "$SUMS" \
    --model_dir "$out" \
    --num_threads "$NUM_WORKERS" \
    --lgb_params "$params" \
    "${LIMIT_ARG[@]}" \
    $(inputs "$d") \
    &> "$log"
  tail -2 "$log"
done
echo "Done. Models: $S/<detector>-<config>/"

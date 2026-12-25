#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=train
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-04:00:00
#SBATCH --mem=128G
#
# The detectors of Table 5 and the expert set (§5.2), on the full training split's complete files (--complete_only; the
# protocol of session 67), each written to $OUT_ROOT/4-detectors/<name>/ (the registry's `scaleup` set) with its
# test and validation predictions (the thresholds come from the validation split's goodware):
#   unconstrained       every EMBER feature, no constraint (the re-encoding's sums dropped)
#   monotone-features   monotone in the derived directions of EMBER's features (the loose table, M_full)
#   monotone-sums       monotone in the derived directions of the re-encoding over sums (the loose table, M_full)
#   additions-only      monotone-sums for the threat model of additions only (the loose table, M_add)
#   shifts-only         monotone-sums for additions and shifts (Tier II; M_shift; not in the default list)
#   content             monotone-sums for the content threat model, code edits included (Tier IV; M_unused; needs a
#                       table derived with the code edits; not in the default list)
#   expert-set          Gimenez et al.'s 40 expert features, monotone increasing in all of them (their model)
#   trial               monotone in the directions learned by trying the operations (3-directions/trial)
#   monotone-sums-fill  monotone-sums for the fill population, incomplete files included (the fill-exports table, M_full,
#                       on the sums-exports store; not in the default list)
#   hand-overlay        monotone-sums with the hand table's overlay rule: the overlay size nondecreasing instead of
#                       dropped (§5.2's hand-table detector; not in the default list, session 114)
#   pv-free             PV with the features no toolkit attack moved left free instead of monotone (§5.3's "what PV
#                       pays"; needs 4-detectors/adversarial-training's pv-selection; not in the default list, session 114)
#   trial-toolkit       trial widened with the toolkit attacks' outputs on training malware (3-directions/trial's
#                       trial-toolkit table; not in the default list, session 114)
# The learned defenses (adversarial training, PV, ERDALT, the leave-one-out folds, iterated adversarial training) read
# the attacks' outputs and train in 4-detectors/adversarial-training.
# Inputs: the stores $OUT_ROOT/2-features/{sums,expert} (2-features/featurize), the direction tables
# $OUT_ROOT/3-directions/loose/ (3-directions/derived), the trial table $OUT_ROOT/3-directions/trial/ (3-directions/trial;
# `trial` is skipped with a note while it is missing). A detector whose model.txt exists is skipped (rerun to resume).
# Output: $OUT_ROOT/4-detectors/<name>/ (model.txt, metrics.json, {ts,vl}_predictions.parquet).
# The learner's settings are 4-detectors/gbdt.sh's, the same for every LightGBM detector.
# Knobs: DETECTORS (default all six), LIMIT (at most this many files per split; smoke tests). Resources: one GBDT at a time on NUM_WORKERS threads; the full split's sums
# store is ~25-30 GB in memory. With these settings a model took 18 to 30 min and 8 to 19 CPU-h on 72
# cores, peak 54 to 95 GiB (4-detectors/{sweep,seeds}); the first round's 500 trees, 9 min for five.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh
source pipeline/4-detectors/gbdt.sh

DETECTORS="${DETECTORS:-unconstrained monotone-features monotone-sums additions-only expert-set trial}"
SUMS=$OUT_ROOT/2-features/$SUMS_STORE
EXPERT=$OUT_ROOT/2-features/expert
DIR=$OUT_ROOT/3-directions/$TABLE
TRIAL=$OUT_ROOT/3-directions/trial
OUT=$OUT_ROOT/4-detectors
mkdir -p "$OUT/logs"
EXTRA=()
if [[ -n "${LIMIT:-}" ]]; then EXTRA+=(--limit "$LIMIT"); fi

train() {  # name, store, then train_classic's constraint arguments
  local name=$1 store=$2; shift 2
  local log=$OUT/logs/train-$name.log
  # vl_predictions.parquet is written last: a model alone is a training that was cut off.
  if [[ -f $OUT/$name/vl_predictions.parquet ]]; then
    echo "$name exists ($OUT/$name); skipping."
    return
  fi
  local params=$GBDT_PARAMS
  if [[ " $* " == *" --monotone "* ]]; then params=$MONOTONE_PARAMS; fi
  echo "Training $name on $store with $params. Log: $log"
  python pipeline/4-detectors/train/train_classic.py \
    --learner gbdt \
    --seed 0 \
    --complete_only \
    --features "$store" \
    --model_dir "$OUT/$name" \
    --num_threads "$NUM_WORKERS" \
    --lgb_params "$params" \
    "${EXTRA[@]}" \
    "$@" \
    &> "$log"
  tail -2 "$log"
}

for name in $DETECTORS; do
  case $name in
    unconstrained)
      train unconstrained "$SUMS" \
        --neutralize "$DIR/reencoded.neutralize.txt" ;;
    monotone-features)
      train monotone-features "$SUMS" \
        --neutralize "$DIR/M_full-pre-control.neutralize.txt" \
        --monotone "$DIR/M_full-pre-control.monotone.tsv" ;;
    monotone-sums)
      train monotone-sums "$SUMS" \
        --neutralize "$DIR/M_full-pre.neutralize.txt" \
        --monotone "$DIR/M_full-pre.monotone.tsv" ;;
    additions-only)
      train additions-only "$SUMS" \
        --neutralize "$DIR/M_add-pre.neutralize.txt" \
        --monotone "$DIR/M_add-pre.monotone.tsv" ;;
    shifts-only)
      train shifts-only "$SUMS" \
        --neutralize "$DIR/M_shift-pre.neutralize.txt" \
        --monotone "$DIR/M_shift-pre.monotone.tsv" ;;
    content)
      # A table from before the code edits has no op_cod_pre column, or no M_unused at all.
      if [[ ! -f $DIR/M_unused-pre.monotone.tsv ]] \
        || ! head -1 "$DIR/directions_sums.csv" | tr ',' '\n' | grep -qx op_cod_pre; then
        echo "content: the table in $DIR lacks the code edits (3-directions/derived); derive it again." >&2
        exit 1
      fi
      train content "$SUMS" \
        --neutralize "$DIR/M_unused-pre.neutralize.txt" \
        --monotone "$DIR/M_unused-pre.monotone.tsv" ;;
    expert-set)
      # Gimenez et al.'s expert model: monotone increasing in every one of its 40 features.
      python -c "import json, sys; print(''.join(f'{n}\t1\n' for n in json.load(open(sys.argv[1]))['feature_names']), end='')" \
        "$EXPERT/manifest.json" > "$OUT/expert-set.monotone.tsv"
      train expert-set "$EXPERT" \
        --monotone "$OUT/expert-set.monotone.tsv" ;;
    trial)
      if [[ ! -f $TRIAL/trial.monotone.tsv ]]; then
        echo "trial: no trial table in $TRIAL yet (3-directions/trial/run.sh); skipping."
        continue
      fi
      train trial "$SUMS" \
        --neutralize "$TRIAL/trial.neutralize.txt" \
        --monotone "$TRIAL/trial.monotone.tsv" ;;
    monotone-sums-fill)
      train monotone-sums-fill "$OUT_ROOT/2-features/sums-exports" \
        --neutralize "$OUT_ROOT/3-directions/fill-exports/M_full-pre.neutralize.txt" \
        --monotone "$OUT_ROOT/3-directions/fill-exports/M_full-pre.monotone.tsv" ;;
    hand-overlay)
      # The pilot's hand detector (session 7, item 9): the derived table's inputs with section:overlay_size moved from
      # dropped to nondecreasing, as the hand table has it (add a section: fixed; append: up).
      grep -v -x 'section:overlay_size' "$DIR/M_full-pre.neutralize.txt" > "$OUT/hand-overlay.neutralize.txt"
      { cat "$DIR/M_full-pre.monotone.tsv"; printf 'section:overlay_size\t1\n'; } > "$OUT/hand-overlay.monotone.tsv"
      if cmp -s "$DIR/M_full-pre.neutralize.txt" "$OUT/hand-overlay.neutralize.txt"; then
        echo "hand-overlay: section:overlay_size is not dropped in $DIR/M_full-pre.neutralize.txt." >&2
        exit 1
      fi
      train hand-overlay "$SUMS" \
        --neutralize "$OUT/hand-overlay.neutralize.txt" \
        --monotone "$OUT/hand-overlay.monotone.tsv" ;;
    pv-free)
      SEL=$OUT/pv-selection
      if [[ ! -f $SEL/pv-free.monotone.tsv ]]; then
        echo "pv-free: no PV selection in $SEL yet (4-detectors/adversarial-training); skipping."
        continue
      fi
      train pv-free "$SUMS" \
        --neutralize "$SEL/pv-sums.neutralize.txt" \
        --monotone "$SEL/pv-free.monotone.tsv" ;;
    trial-toolkit)
      if [[ ! -f $TRIAL/trial-toolkit.monotone.tsv ]]; then
        echo "trial-toolkit: no table in $TRIAL yet (3-directions/trial/run.sh with TOOLKIT=1); skipping."
        continue
      fi
      train trial-toolkit "$SUMS" \
        --neutralize "$TRIAL/trial-toolkit.neutralize.txt" \
        --monotone "$TRIAL/trial-toolkit.monotone.tsv" ;;
    *)
      echo "Unknown detector $name (this step trains: unconstrained monotone-features monotone-sums additions-only" \
        "shifts-only content expert-set trial monotone-sums-fill hand-overlay pv-free trial-toolkit)." >&2
      exit 1 ;;
  esac
done
echo "Done. Models: $OUT/<name>/"

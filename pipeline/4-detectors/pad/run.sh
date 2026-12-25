#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gh
#SBATCH --gpus-per-node=1
#SBATCH --job-name=pad
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=4
#SBATCH --time=0-08:00:00
#SBATCH --mem=160G
#
# PAD (Li et al., TDSC 2023; decision 28) on the full training split's complete files, with the
# version the pilot kept (pilot.sh, pilot_eval.py). Their Malscan settings, rescaled to our data:
# theirs is ~13,900 files at batch 128 for 80 epochs (~8,700 updates); ours is 1.76M files, so
# batch 4,096 and 20 epochs (~8,600 updates), lr 1e-3 as theirs. Their model selection every epoch
# on 512 validation files. f and g then share the 1% FPR equally (provexp.models.pad).
# Single precision (theirs: double; ~3x faster at this batch, the same losses in a 200,000-row
# smoke test). One process on the first GPU of CUDA_VISIBLE_DEVICES (~5.5 min per epoch on an
# L40S, ~2 h; the smoke test of 2026-12-17: ~0.75 s per batch of 4,096, against ~2.1 s in double).
# Input: 2-features/$SUMS_STORE, 4-detectors/pad-moves/moves.json (pilot.sh or moves.py).
# Output: $OUT_ROOT/4-detectors/pad/ (the registry's `pad`). A finished one is skipped.
# Knobs: SCALE (rank), MOVE_RULE (binary, the version chosen on 2026-12-17; until 2026-12-25 the
# default was box, which the pilot had rejected), ROUNDING (0), EPOCHS (20), BATCH (4096), ROWS (0:
# all; a draw for smoke tests), PRECISION (float32), OUT_NAME (pad), RETRAINING (retraining-t4: the
# retraining run whose rounds' single edits say which features may fall).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

SCALE="${SCALE:-rank}"
MOVE_RULE="${MOVE_RULE:-binary}"
ROUNDING="${ROUNDING:-0}"
EPOCHS="${EPOCHS:-20}"
BATCH="${BATCH:-4096}"
ROWS="${ROWS:-0}"
OUT_NAME="${OUT_NAME:-pad}"
IFS=, read -r -a GPUS <<< "${CUDA_VISIBLE_DEVICES:-0}"
OUT=$OUT_ROOT/4-detectors/$OUT_NAME
MOVES=$OUT_ROOT/4-detectors/pad-moves/moves.json
mkdir -p "$OUT"
# report.json is written last.
if [[ -f $OUT/report.json ]]; then echo "$OUT exists; skipping."; exit 0; fi
if [[ ! -f $MOVES ]]; then
  mkdir -p "$(dirname "$MOVES")"
  echo "Finding the features observed edits lowered. Log: $(dirname "$MOVES")/moves.log"
  python pipeline/4-detectors/pad/moves.py \
    --features "$OUT_ROOT/2-features/$SUMS_STORE" \
    --detectors "$OUT_ROOT/4-detectors" \
    --retraining "${RETRAINING:-retraining-t4}" \
    --out "$(dirname "$MOVES")" \
    &> "$(dirname "$MOVES")/moves.log"
fi
ROUND_ARG=()
if [[ $ROUNDING == 1 ]]; then ROUND_ARG=(--rounding); fi

echo "Training PAD ($SCALE scale, $MOVE_RULE rule, rounding $ROUNDING; $EPOCHS epochs at batch" \
  "$BATCH) on GPU ${GPUS[0]}. Log: $OUT/train.log"
CUDA_VISIBLE_DEVICES=${GPUS[0]} python pipeline/4-detectors/pad/train.py \
  --features "$OUT_ROOT/2-features/$SUMS_STORE" \
  --moves "$MOVES" \
  --out "$OUT" \
  --rows "$ROWS" \
  --val_rows 512 \
  --epochs "$EPOCHS" \
  --batch_size "$BATCH" \
  --scale "$SCALE" \
  --move_rule "$MOVE_RULE" \
  --precision "${PRECISION:-float32}" \
  "${ROUND_ARG[@]}" \
  &> "$OUT/train.log"
grep "^FPR budget\|^Done" "$OUT/train.log"
echo "Done. PAD: $OUT/"

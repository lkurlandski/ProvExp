#!/bin/bash
#
# PAD's pilot (decision 28; docs/literature-defenses.md): their Malscan settings on a slice of
# our training split the size of their Malscan training set (13,918 files; 80 epochs, batch 128,
# lr 1e-3), so nothing is rescaled. Each version adds one change to the one before:
#   A  literal: min-max scale, their move rule, rounding
#   B  A with the rank scale
#   C  B without rounding
#   D  C with the box rule
#   dnn  their f alone (no PAD), rank scale: the reference for PAD's cost in clean detection
# The five train at once, spread round-robin over the GPUs of CUDA_VISIBLE_DEVICES (default 0).
# Then pilot_eval.py compares them, on the first GPU.
# Input: 2-features/sums, 4-detectors/pad-moves/moves.json (moves.py; run here if missing).
# Output: $OUT_ROOT/4-detectors/pad-pilot/<version>/, and pilot.json there.
# Knobs: VERSIONS (default "A B C D dnn"), EPOCHS (80), ROWS (13918), VAL_ROWS (512).
set -euo pipefail
cd "$(dirname "$0")/../../.."
source pipeline/common.sh

VERSIONS="${VERSIONS:-A B C D dnn}"
EPOCHS="${EPOCHS:-80}"
ROWS="${ROWS:-13918}"
VAL_ROWS="${VAL_ROWS:-512}"
SUMS=$OUT_ROOT/2-features/sums
MOVES=$OUT_ROOT/4-detectors/pad-moves
OUT=$OUT_ROOT/4-detectors/pad-pilot
IFS=, read -r -a GPUS <<< "${CUDA_VISIBLE_DEVICES:-0}"
GPU=${GPUS[0]}
mkdir -p "$OUT" "$MOVES"

if [[ ! -f $MOVES/moves.json ]]; then
  echo "Finding the features observed edits lowered. Log: $MOVES/moves.log"
  python pipeline/4-detectors/pad/moves.py \
    --features "$SUMS" \
    --detectors "$OUT_ROOT/4-detectors" \
    --out "$MOVES" \
    --toolkit \
    &> "$MOVES/moves.log"
fi

flags() {
  case $1 in
    A) echo "--scale minmax --move_rule binary --rounding" ;;
    B) echo "--scale rank --move_rule binary --rounding" ;;
    C) echo "--scale rank --move_rule binary" ;;
    D) echo "--scale rank --move_rule box" ;;
    dnn) echo "--scale rank --undefended" ;;
    *) echo "Unknown version $1" >&2; exit 1 ;;
  esac
}

pids=()
k=0
for v in $VERSIONS; do
  g=${GPUS[$((k % ${#GPUS[@]}))]}
  k=$((k + 1))
  echo "Training version $v on GPU $g ($(flags "$v")). Log: $OUT/$v.log"
  # shellcheck disable=SC2046
  CUDA_VISIBLE_DEVICES=$g python pipeline/4-detectors/pad/train.py \
    --features "$SUMS" \
    --moves "$MOVES/moves.json" \
    --out "$OUT/$v" \
    --rows "$ROWS" \
    --val_rows "$VAL_ROWS" \
    --epochs "$EPOCHS" \
    --batch_size 128 \
    $(flags "$v") \
    &> "$OUT/$v.log" &
  pids+=($!)
done
fail=0
for p in "${pids[@]}"; do wait "$p" || fail=1; done
if [[ $fail -ne 0 ]]; then echo "A version failed; see the logs in $OUT." >&2; exit 1; fi

echo "Comparing the versions. Log: $OUT/pilot_eval.log"
CUDA_VISIBLE_DEVICES=$GPU python pipeline/4-detectors/pad/pilot_eval.py \
  --features "$SUMS" \
  --detectors "$OUT_ROOT/4-detectors" \
  --moves "$MOVES/moves.json" \
  --pilot "$OUT" \
  --versions $VERSIONS \
  &> "$OUT/pilot_eval.log"
tail -20 "$OUT/pilot_eval.log"
echo "Done. Pilot: $OUT/pilot.json"

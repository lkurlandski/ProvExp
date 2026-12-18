#!/bin/bash
#
# Density boosting's pilot (Tian et al., NDSS 2025; decision 28) at the authors' own size, so that
# nothing is rescaled: 600,000 of our training files, batch 2,048, lr 0.01, 300 epochs, H = 8%.
#   theirs-<seed>   the authors' training loop (third_party/density_boosting)
#   gpu-<seed>      the same loop with the data and the draws on the GPU (provexp.models.density)
#   compressed      gpu, without boosting
#   plain           gpu, their network on the raw features
# Every run uses the same files; the first fits the compression and the others reuse it. At most
# JOBS runs at once, spread round-robin over the GPUs of CUDA_VISIBLE_DEVICES (default 0). Then
# density_eval.py compares them.
# Input: 2-features/sums; for the comparison, 4-detectors/material and 4-detectors/retraining.
# Output: $OUT_ROOT/4-detectors/density-pilot/<run>/, and pilot.json there.
# Knobs: RUNS, EPOCHS (300), ROWS (600000), JOBS (4).
set -euo pipefail
cd "$(dirname "$0")/../../.."
source pipeline/common.sh

RUNS="${RUNS:-gpu-0 theirs-0 theirs-1 gpu-1 gpu-2 gpu-3 gpu-4 compressed plain}"
EPOCHS="${EPOCHS:-300}"
ROWS="${ROWS:-600000}"
JOBS="${JOBS:-4}"
SUMS=$OUT_ROOT/2-features/sums
OUT=$OUT_ROOT/4-detectors/density-pilot
FIT=$OUT/compression.npz
IFS=, read -r -a GPUS <<< "${CUDA_VISIBLE_DEVICES:-0}"
mkdir -p "$OUT"

if [[ ! -f $FIT ]]; then
  echo "Fitting the compression on $ROWS files, with one epoch. Log: $OUT/fit.log"
  CUDA_VISIBLE_DEVICES=${GPUS[0]} python pipeline/4-detectors/density/train_density.py \
    --features "$SUMS" \
    --out "$OUT/fit" \
    --rows "$ROWS" \
    --epochs 1 \
    --num_workers "$NUM_WORKERS" \
    &> "$OUT/fit.log"
  cp "$OUT/fit/compression.npz" "$FIT"
fi

flags() {
  case $1 in
    theirs-*) echo "--loop theirs --seed ${1#theirs-} --compression $FIT" ;;
    gpu-*) echo "--seed ${1#gpu-} --compression $FIT" ;;
    compressed) echo "--version compressed --compression $FIT" ;;
    plain) echo "--version plain" ;;
    *) echo "Unknown run $1" >&2; exit 1 ;;
  esac
}

k=0
for r in $RUNS; do
  if [[ -f $OUT/$r/report.json ]]; then echo "$OUT/$r exists; skipping."; continue; fi
  while (( $(jobs -rp | wc -l) >= JOBS )); do wait -n || true; done
  g=${GPUS[$((k % ${#GPUS[@]}))]}
  k=$((k + 1))
  echo "Training $r on GPU $g ($(flags "$r")). Log: $OUT/$r.log"
  # shellcheck disable=SC2046
  CUDA_VISIBLE_DEVICES=$g python pipeline/4-detectors/density/train_density.py \
    --features "$SUMS" \
    --out "$OUT/$r" \
    --rows "$ROWS" \
    --epochs "$EPOCHS" \
    $(flags "$r") \
    &> "$OUT/$r.log" &
done
wait
for r in $RUNS; do
  if [[ ! -f $OUT/$r/report.json ]]; then echo "$r failed; see $OUT/$r.log." >&2; exit 1; fi
done

echo "Comparing the runs. Log: $OUT/density_eval.log"
# shellcheck disable=SC2086
CUDA_VISIBLE_DEVICES=${GPUS[0]} python pipeline/4-detectors/density/density_eval.py \
  --features "$SUMS" \
  --detectors "$OUT_ROOT/4-detectors" \
  --pilot "$OUT" \
  --runs $RUNS \
  &> "$OUT/density_eval.log"
cat "$OUT/density_eval.log"
echo "Done. Pilot: $OUT/pilot.json"

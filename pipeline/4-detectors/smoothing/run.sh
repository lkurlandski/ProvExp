#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=smoothing
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=48
#SBATCH --time=0-08:00:00
#SBATCH --mem=128G
#
# The smoothed detector (Bostani et al., 2026; docs/evaluation-plan.md): the unconstrained detector,
# not retrained, scored as the mean of its probabilities over COPIES copies of each file with a
# random share P of the last section's slack and the overlay deleted. It scores seeded samples of
# the splits (smooth.py): NUM_VL benign validation files, for the thresholds; NUM_TS test malware
# and as many test goodware, for the detection rates; and the audit set's 1,000 malware, which the
# attacks start from. The attacks read the directory as a smoothed detector (smoothing.json).
# Input: 4-detectors/unconstrained, 2-features/$SUMS_STORE (the metadata), 2-features/files/ts.parquet,
# and the SimpleDB (EMBER2024_DATA), from which the sampled files are copied into a store.
# Output: $OUT_ROOT/4-detectors/smoothing/ (see smooth.py). A finished directory is skipped.
# Knobs: COPIES (default 100), P (0.99, the setting Bostani et al. attack), NUM_VL (10000), NUM_TS
# (10000), SEED (1, the detector's deletions).
# Cost (profile, session 128): one extraction takes 0.04 s (median) to 0.22 s (90th percentile),
# and a quarter of the audit malware has an empty region (one extraction); ~31,000 files x 100
# copies, roughly 30-70 CPU-h, plus the store (~20 GB; 22,000 files took 13 min on 8 readers).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

OUT=$OUT_ROOT/4-detectors/smoothing
mkdir -p "$OUT"
if [[ -f $OUT/smoothing.json ]]; then echo "$OUT exists; skipping."; exit 0; fi
echo "Smoothing the unconstrained detector on samples of the splits. Log: $OUT/smooth.log"
python pipeline/4-detectors/smoothing/smooth.py \
  --base "$OUT_ROOT/4-detectors/unconstrained" \
  --model_dir "$OUT" \
  --features "$OUT_ROOT/2-features/$SUMS_STORE" \
  --audit "$OUT_ROOT/2-features/files/ts.parquet" \
  --copies "${COPIES:-100}" \
  --p "${P:-0.99}" \
  --seed "${SEED:-1}" \
  --num_vl_benign "${NUM_VL:-10000}" \
  --num_ts "${NUM_TS:-10000}" \
  --num_workers "$NUM_WORKERS" \
  &> "$OUT/smooth.log"
tail -3 "$OUT/smooth.log"
echo "Done. The smoothed detector: $OUT/"

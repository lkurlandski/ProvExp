#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=either
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --time=0-00:20:00
#SBATCH --mem=8G
#
# Either flags (Incer et al., 2018; docs/evaluation-plan.md): the unconstrained detector or
# Derived-Sums (monotone-sums), the two sharing the false-positive budget equally on the benign
# validation files. Built from their stored predictions in seconds (either.py); the attacks then
# load it as one detector (provexp.models.either).
# Input: 4-detectors/{unconstrained,monotone-sums}. Output: $OUT_ROOT/4-detectors/either/.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

OUT=$OUT_ROOT/4-detectors
mkdir -p "$OUT/either"
echo "Building Either flags. Log: $OUT/either/either.log"
python pipeline/4-detectors/either/either.py \
  --detectors "$OUT" \
  --members unconstrained monotone-sums \
  --model_dir "$OUT/either" \
  &> "$OUT/either/either.log"
tail -3 "$OUT/either/either.log"
echo "Done. Either flags: $OUT/either/"

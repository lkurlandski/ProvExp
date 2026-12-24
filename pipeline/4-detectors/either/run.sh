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
# With NAME=combined (decision 47a), the members are the unconstrained, the Tier II (shifts-only)
# and the Tier IV (content) detectors, three equal shares.
# Input: the members' directories in 4-detectors/. Output: $OUT_ROOT/4-detectors/$NAME/.
# Knobs: NAME (either, the default, or combined).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

NAME="${NAME:-either}"
case $NAME in
  either) MEMBERS="unconstrained monotone-sums" ;;
  combined) MEMBERS="unconstrained shifts-only content" ;;
  *) echo "Unknown NAME $NAME (either combined)." >&2; exit 1 ;;
esac
OUT=$OUT_ROOT/4-detectors
mkdir -p "$OUT/$NAME"
echo "Building $NAME from $MEMBERS. Log: $OUT/$NAME/either.log"
# shellcheck disable=SC2086
python pipeline/4-detectors/either/either.py \
  --detectors "$OUT" \
  --members $MEMBERS \
  --model_dir "$OUT/$NAME" \
  &> "$OUT/$NAME/either.log"
tail -3 "$OUT/$NAME/either.log"
echo "Done: $OUT/$NAME/"

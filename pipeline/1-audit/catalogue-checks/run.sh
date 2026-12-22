#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=catalogue-checks
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=72
#SBATCH --time=0-02:00:00
#SBATCH --mem=80G
#
# The catalogue check on the widened population: every operation applied by our own byte-level edits, with ordinary
# and adversarial parameters, re-extracted and compared with the derived directions (sound), the population (closed)
# and the declared changes (exact). Needs the loose direction table of 3-directions/derived.
# Output: $OUT_ROOT/1-audit/catalogue/ (edits.parquet, report.json: the verdicts `pass`, `closed`).
# A second pass (CHAINED=1, the default) runs the chained edits: three added sections then an append, the item table
# carried forward one edit at a time (Appendix D's combined edits). Output: $OUT_ROOT/1-audit/catalogue/chains.json.
# Knobs: FILES (default: the evaluation set of 2-features/files), NUM_FILES (first N files; 0, the default: all),
# DIRECTIONS, CHAINED (0 skips the chains), DB (read the files from this SimpleDB instead of the file store).
# FILL=1 runs instead the check on the fill population (docs/evaluation-plan.md, The population hole): the incomplete
# files of the audit's population check, read from the SimpleDB (DB), against the fill table, with the section fills.
# Output: $OUT_ROOT/1-audit/catalogue-fill/. Cost (2026-12-14): 123 files in about a minute on 16 workers.
# IMAGE=1 runs the check with too large an image admitted (docs/limitations-analysis.md, element 1, option B), against
# the fill-exports-image table, on the evaluation set (or FILES, read from FILE_STORE), twice: `loose`, the complete
# files, which must be closed; `fill`, the incomplete ones too, which are not (option (c)).
# Output: $OUT_ROOT/1-audit/catalogue-image/{loose,fill}/ (TAG names another directory than catalogue-image).
# Cost (job 1432588, 2026-12-16, loose, 2,000 files): 2 h 49 min on 72 cores, 116 CPU-h, peak 66 GiB;
# the last two files took 50 min. Ask for 4 hours.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

if [[ "${FILL:-0}" == "1" ]]; then
  OUT=$OUT_ROOT/1-audit/catalogue-fill
  mkdir -p "$OUT/logs"
  echo "Catalogue check, fill population (incomplete audit files). Log: $OUT/logs/catalogue.log"
  python pipeline/1-audit/catalogue-checks/catalogue_checks.py \
    --fill \
    --db "${DB:-$EMBER2024_DATA/ts}" \
    --category incomplete \
    --directions "$OUT_ROOT/3-directions/fill/directions_sums.csv" \
    --files "$OUT_ROOT/1-audit/population/files.parquet" \
    --num_files "${NUM_FILES:-0}" \
    --outdir "$OUT" \
    --workers "$NUM_WORKERS" \
    &> "$OUT/logs/catalogue.log"
  echo "Done. Report: $OUT/report.json"
  exit 0
fi

if [[ "${IMAGE:-0}" == "1" ]]; then
  OUT=$OUT_ROOT/1-audit/${TAG:-catalogue-image}
  for population in ${POPULATIONS:-loose fill}; do
    mkdir -p "$OUT/$population/logs"
    echo "Catalogue check, image admitted, $population. Log: $OUT/$population/logs/catalogue.log"
    python pipeline/1-audit/catalogue-checks/catalogue_checks.py \
      --image \
      "--$population" \
      --directions "$OUT_ROOT/3-directions/fill-exports-image/directions_sums.csv" \
      --files "${FILES:-$OUT_ROOT/2-features/files/ts.parquet}" \
      --num_files "${NUM_FILES:-0}" \
      --outdir "$OUT/$population" \
      --workers "$NUM_WORKERS" \
      &> "$OUT/$population/logs/catalogue.log"
    echo "Done. Report: $OUT/$population/report.json"
  done
  exit 0
fi

DIRECTIONS="${DIRECTIONS:-$OUT_ROOT/3-directions/loose/directions_sums.csv}"
OUT=$OUT_ROOT/1-audit/catalogue
mkdir -p "$OUT/logs"
FILES="${FILES:-$OUT_ROOT/2-features/files/ts.parquet}"
SOURCE=()
if [[ -n "${DB:-}" ]]; then
  SOURCE=(--db "$DB")
fi

echo "Catalogue check, loose, against $DIRECTIONS. Log: $OUT/logs/catalogue.log"
python pipeline/1-audit/catalogue-checks/catalogue_checks.py \
  --loose \
  --directions "$DIRECTIONS" \
  --files "$FILES" \
  "${SOURCE[@]}" \
  --num_files "${NUM_FILES:-0}" \
  --outdir "$OUT" \
  --workers "$NUM_WORKERS" \
  &> "$OUT/logs/catalogue.log"
echo "Done. Report: $OUT/report.json"

if [[ "${CHAINED:-1}" == "1" ]]; then
  echo "Chained edits, loose. Log: $OUT/logs/chains.log"
  python pipeline/1-audit/catalogue-checks/catalogue_checks.py \
    --chained \
    --loose \
    --directions "$DIRECTIONS" \
    --files "$FILES" \
    "${SOURCE[@]}" \
    --num_files "${NUM_FILES:-0}" \
    --outdir "$OUT" \
    --workers "$NUM_WORKERS" \
    &> "$OUT/logs/chains.log"
  echo "Done. Report: $OUT/chains.json"
fi

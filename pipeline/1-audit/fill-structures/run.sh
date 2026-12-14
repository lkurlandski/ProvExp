#!/bin/bash
#
# The fill model's soundness check (docs/evaluation-plan.md, The population hole, step 3): on the
# incomplete audit files of the fill population, appends that write valid import tables, export
# tables and relocation blocks where the headers locate them past the end, compared with the fill
# table's append column (and the loose table's, for contrast); and closure of the append.
# Needs 1-audit/population (the audit's population check) and 3-directions (VARIANTS="loose fill").
# Output: $OUT_ROOT/1-audit/fill-structures/ (fills.parquet, report.json).
# Cost (2026-12-14, smoke): 6 files in 16 s on 3 workers; the 123 incomplete files in a few
# minutes on 8 (reading each file decompresses one SimpleDB shard).
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DB="${DB:-$EMBER2024_DATA/ts}"
DIRECTIONS=$OUT_ROOT/3-directions
OUT=$OUT_ROOT/1-audit/fill-structures
mkdir -p "$OUT/logs"

echo "Fills with valid structures on the incomplete audit files. Log: $OUT/logs/fill-structures.log"
python pipeline/1-audit/fill-structures/fill_structures.py \
  --files "$OUT_ROOT/1-audit/population/files.parquet" \
  --db "$DB" \
  --fill "$DIRECTIONS/fill/directions_sums.csv" \
  --loose "$DIRECTIONS/loose/directions_sums.csv" \
  --outdir "$OUT" \
  --workers "$NUM_WORKERS" \
  &> "$OUT/logs/fill-structures.log"
echo "Done. Report: $OUT/report.json"

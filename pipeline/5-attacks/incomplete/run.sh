#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=incomplete
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=36
#SBATCH --time=0-03:00:00
#SBATCH --mem=96G
#
# The adaptive attack on incomplete malware (files whose headers locate content past their end),
# with the edits only such files admit: a valid import or export table appended, whole or in two
# steps, or held by an added section, exactly where the headers expect it; and SizeOfImage raised.
# FOR ACADEMIC SECURITY RESEARCH ONLY: our own search against our own detectors, to evaluate
# defenses.
# Two detectors, one after the other: DETECTOR, which covers these files (expected: no evasion,
# and no candidate below the original's score), and CONTROL, which does not (expected: the new
# edits lower it; if they never do, finding nothing on DETECTOR says little).
# Steps: the files (incomplete_sample.py), their file store with the donors, the two searches.
# Each is skipped if its output exists.
# Output: $OUT_ROOT/5-attacks/incomplete/<detector>/ (files.parquet, files.sqlite, then <attacked
# detector>/adaptive.{parquet,json}).
# Knobs: DETECTOR (a directory under 4-detectors), FEATURES (its store, under 2-features),
# LEVEL (the threat model DETECTOR covers; M_add for an additions detector),
# POPULATION (fill-image, or fill for a table without option B), CONTROL (a detector of the sums
# store; "none" leaves it out), NUM_FILES (added to the audit set's), QUERIES, NUM_MALWARE (smoke
# tests).
# Cost (estimate, from the 91 audit files' past searches, ~200 s each): ~22 CPU-h per detector on
# 391 files; the longest search took 30 min. Expect about 1.5 h on 36 cores.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DETECTOR="${DETECTOR:-seeds/fill-exports-image-seed0}"
FEATURES="${FEATURES:-sums-exports}"
POPULATION="${POPULATION:-fill-image}"
LEVEL="${LEVEL:-M_full}"
CONTROL="${CONTROL:-monotone-sums}"
QUERIES="${QUERIES:-5000}"
DONORS="${DONORS:-$OUT_ROOT/2-features/files/tr-donors-1.parquet}"
OUT=$OUT_ROOT/5-attacks/incomplete/${DETECTOR//\//-}
mkdir -p "$OUT/logs"
EXTRA=()
if [[ -n "${NUM_MALWARE:-}" ]]; then EXTRA=(--num_malware "$NUM_MALWARE"); fi

if [[ ! -f $OUT/files.parquet ]]; then
  echo "The files to attack. Log: $OUT/logs/sample.log"
  python pipeline/5-attacks/incomplete/incomplete_sample.py \
    --model_dir "$OUT_ROOT/4-detectors/$DETECTOR" \
    --population "$OUT_ROOT/1-audit/population/all/files.parquet" \
    --meta "$OUT_ROOT/2-features/sums/ts/meta.parquet" \
    --audit "$OUT_ROOT/2-features/files/ts.parquet" \
    --db "$EMBER2024_DATA/ts" \
    --out "$OUT/files.parquet" \
    --num_files "${NUM_FILES:-300}" \
    --workers "$NUM_WORKERS" \
    &> "$OUT/logs/sample.log"
  tail -1 "$OUT/logs/sample.log"
fi
if [[ ! -f $OUT/files.sqlite ]]; then
  echo "Their file store, with the donors. Log: $OUT/logs/file-store.log"
  python pipeline/2-features/file-store/build_store.py \
    --out "$OUT/files.sqlite" \
    --list "$OUT/files.parquet=ts" \
    --list "$DONORS=tr" \
    --data "$EMBER2024_DATA" \
    --num_workers 8 \
    &> "$OUT/logs/file-store.log"
  tail -1 "$OUT/logs/file-store.log"
fi
export FILE_STORE=$OUT/files.sqlite

attack() {  # detector, its feature store, its population, whether it carries the guarantee here
  local name=${1//\//-}
  if [[ -f $OUT/$name/adaptive.json ]]; then echo "$OUT/$name exists; skipping."; return; fi
  local sound=()
  if [[ $4 == sound ]]; then sound=(--sound "$name=$LEVEL"); fi
  echo "Adaptive search against $1. Log: $OUT/logs/$name.log"
  python pipeline/5-attacks/adaptive/adaptive.py \
    --outdir "$OUT/$name" \
    --protocol scaleup \
    --pilot_files "$OUT/files.parquet" \
    --donors "$DONORS" \
    --score real \
    --search beam \
    --queries "$QUERIES" \
    --checkpoints 200 1000 2000 5000 \
    --beam 3 \
    --draws 2 \
    --patience 3 \
    --seed 0 \
    --threat_model M_full_fill \
    --population "$3" \
    --features "$OUT_ROOT/2-features/$2" \
    --defense "$name=$OUT_ROOT/4-detectors/$1" \
    "${sound[@]}" \
    "${EXTRA[@]}" \
    --num_workers "$NUM_WORKERS" \
    &> "$OUT/logs/$name.log"
  grep -E "^$name +detected" "$OUT/logs/$name.log"
}

attack "$DETECTOR" "$FEATURES" "$POPULATION" sound
if [[ $CONTROL != none ]]; then attack "$CONTROL" sums loose control; fi
echo "Done. Reports: $OUT/<detector>/adaptive.json"

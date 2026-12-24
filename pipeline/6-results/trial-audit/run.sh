#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=trial-audit
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=16
#SBATCH --time=0-01:30:00
#SBATCH --mem=40G
#
# The trial audit at scale (§5.3; the pilot's was run 144's replay, trial_audit.py): why the trial detectors are evaded.
# For each detector in DETECTORS, a seeded sample of SAMPLE of its adaptive-search evasions (5-attacks/adaptive, plain
# search, every shard and tagged shard) is searched again with --save_rows (each search's seed does not depend on its
# position, so it reproduces; the step reports how many did), and trial_audit.py --rows explains each evasion by the
# features whose contribution fell most, marked dropped / monotone / free in the detector's table. MAB-Malware's
# evasions are explained from its stored minimal files (trial_audit.py --mab_rows; seconds per file, no search).
# FOR ACADEMIC SECURITY RESEARCH ONLY: our own searches against our own detectors.
# Inputs: 5-attacks/adaptive/none/shard-*/adaptive.parquet, 5-attacks/mab-malware/, 4-detectors/<name>/, the tables
# 3-directions/trial/{trial,trial-toolkit}.*.
# Output: $OUT_ROOT/6-results/trial-audit/ (search/<name>/ with rows/, sample-<name>.parquet, audit-<name>.json,
# audit-mab.json).
# Knobs: DETECTORS (default "trial"; also trial-toolkit, and pv: PV's table is its selection, every kept feature
# monotone), SAMPLE (default 100), QUERIES (default 5000, the run's budget), MAB_OUT (default audit-mab.json; set it
# when DETECTORS differs from the run whose MAB-Malware audit it would overwrite).
# PV (session 116, §5.3's open check: which features PV's add-a-section evasions lower): DETECTORS=pv SAMPLE=400
# MAB_OUT=audit-mab-pv.json sbatch --time=0-04:00:00 pipeline/6-results/trial-audit/run.sh (all 368 evasions; the
# leading features are then matched against 4-detectors/pv-selection/hole.csv).
# Cost (job 1340983, session 114): 39 min and 27.7 GB on 16 cores for trial and trial-toolkit (100 searches each, all
# reproduced) and MAB's 277 minimal files.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh

DETECTORS="${DETECTORS:-trial}"
SAMPLE="${SAMPLE:-100}"
QUERIES="${QUERIES:-5000}"
MAB_OUT="${MAB_OUT:-audit-mab.json}"
ADAPTIVE=$OUT_ROOT/5-attacks/adaptive/none
OUT=$OUT_ROOT/6-results/trial-audit
mkdir -p "$OUT/logs"

table() {  # the stem of a detector's table inputs
  case $1 in
    trial) echo "$OUT_ROOT/3-directions/trial/trial" ;;
    trial-toolkit) echo "$OUT_ROOT/3-directions/trial/trial-toolkit" ;;
    pv) echo "$OUT_ROOT/4-detectors/pv-selection/pv" ;;
    *) echo "No table known for $1." >&2; exit 1 ;;
  esac
}

for name in $DETECTORS; do
  sample=$OUT/sample-$name.parquet
  echo "Sampling $SAMPLE of $name's adaptive evasions into $sample."
  python - "$ADAPTIVE" "$name" "$SAMPLE" "$OUT_ROOT/2-features/files/ts.parquet" "$sample" <<'EOF'
import glob
import sys

import polars as pl

adaptive, name, k, ts, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
res = pl.read_parquet(glob.glob(f"{adaptive}/shard-*/adaptive.parquet"), columns=["defense", "name", "evaded", "valid"])
ev = res.filter((pl.col("defense") == name) & pl.col("evaded") & pl.col("valid"))["name"].unique().sort()
if ev.is_empty():
    sys.exit(f"{name}: no adaptive evasions in {adaptive}.")
pick = ev.sample(min(k, ev.len()), seed=0)
pl.read_parquet(ts).filter(pl.col("name").is_in(pick.implode())).write_parquet(out)
print(f"{name}: {pick.len()} of {ev.len()} evasions sampled.")
EOF
  dir=$OUT/search/$name
  if [[ ! -f $dir/adaptive.json ]]; then
    echo "Searching the sample again against $name with saved rows. Log: $OUT/logs/search-$name.log"
    python pipeline/5-attacks/adaptive/adaptive.py \
      --outdir "$dir" \
      --score real \
      --search beam \
      --queries "$QUERIES" \
      --checkpoints 200 1000 2000 5000 \
      --beam 3 \
      --draws 2 \
      --patience 3 \
      --seed 0 \
      --threat_model M_full \
      --features "$(python -m provexp.registry features --set scaleup "$name")" \
      $(python -m provexp.registry defenses --set scaleup "$name") \
      --protocol scaleup \
      --pilot_files "$sample" \
      --donors "$OUT_ROOT/2-features/files/tr-donors-1.parquet" \
      --save_rows \
      --num_workers "$NUM_WORKERS" \
      &> "$OUT/logs/search-$name.log"
  fi
  python - "$dir" "$name" <<'EOF'
import sys

import polars as pl

d, name = sys.argv[1], sys.argv[2]
r = pl.read_parquet(f"{d}/adaptive.parquet").filter(pl.col("defense") == name)
print(f"{name}: {int(r['evaded'].sum())} of {r.height} sampled searches evaded again (all of them did originally).")
EOF
  echo "Explaining $name's evasions. Log: $OUT/logs/audit-$name.log"
  python pipeline/6-results/trial_audit.py \
    --rows "$dir" \
    --store "$OUT_ROOT/2-features/$SUMS_STORE" \
    --models "$OUT_ROOT/4-detectors" \
    --table "$name=$(table "$name")" \
    --out "$OUT/audit-$name.json" \
    &> "$OUT/logs/audit-$name.log"
  tail -1 "$OUT/logs/audit-$name.log"
done

TABLES=()
for name in $DETECTORS; do TABLES+=("$name=$(table "$name")"); done
echo "Explaining MAB-Malware's evasions of $DETECTORS. Log: $OUT/logs/audit-mab.log"
# shellcheck disable=SC2086
python pipeline/6-results/trial_audit.py \
  --mab_rows "$OUT_ROOT/5-attacks/mab-malware" \
  --defense $DETECTORS \
  --store "$OUT_ROOT/2-features/$SUMS_STORE" \
  --models "$OUT_ROOT/4-detectors" \
  --table "${TABLES[@]}" \
  --out "$OUT/$MAB_OUT" \
  &> "$OUT/logs/audit-mab.log"
tail -2 "$OUT/logs/audit-mab.log"
echo "Done. Summaries: $OUT/audit-*.json"

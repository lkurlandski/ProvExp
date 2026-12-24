#!/bin/bash
# Submits the Table 3 rerun (docs/evaluation-plan.md, A3) as SLURM jobs chained by dependencies, as
# pipeline/submit.sh does: a job starts only after the jobs it reads from finished without error.
# Run on tigris's head node, from the repository root:
#
#     DRY=1 bash pipeline/submit-table3.sh own     # print, submit nothing
#     bash pipeline/submit-table3.sh own
#
# Name the stages to submit; there is no default, since each costs what A3's table says and the user
# approves them apart. A stage finds its inputs finished on disk or still in the queue, and stops
# otherwise.
#   own        step 1: the unconstrained detector, Tiers I-IV, and combined (40-95 CPU-h)
#   rivals     steps 2-6: the toolkit's attacks on training malware, adversarial training,
#              retraining (20 rounds), ERDALT, PAD, density boosting, smoothing (2,500-2,900 CPU-h
#              and about 10 GPU-h)
#   attacks    step 7: our attack, 38 runs, one array per detector and tier (1,800-2,600 CPU-h),
#              then Table 3 (6-results, PARTS=tiers)
#   published  step 8: the toolkit's attacks and MAB-Malware on seven detectors (470 CPU-h)
# Output: OUT_ROOT (default artifacts/table3), a root of its own, so that the first round's
# detectors and results stay as they are. It links to the lists, the store, the table and the code exports of
# BASE (default artifacts/scaleup); this script makes the links.
# Every step skips what is done, so after a failure: fix it, then run the same stage again. A job
# still queued under the same name is reused.
# Knobs: OUT_ROOT, BASE, SUMS_STORE, TABLE, DRY=1. The job IDs go to logs/submit-table3-<date>.txt.
set -euo pipefail
cd "$(dirname "$0")/.."
DRY="${DRY:-0}"
BASE="${BASE:-artifacts/scaleup}"
export OUT_ROOT="${OUT_ROOT:-artifacts/table3}"
export SUMS_STORE="${SUMS_STORE:-sums-exports}"
export TABLE="${TABLE:-fill-exports-image}"
ROUNDS=20
DET=$OUT_ROOT/4-detectors
OWN="unconstrained additions-only shifts-only monotone-sums content"
RIVALS="retraining-$ROUNDS smoothing pad density erdalt"
RECORD=logs/submit-table3-$(date +%Y%m%d-%H%M%S).txt
if [[ $DRY == 1 ]]; then RECORD=/dev/null; fi

stop() { echo "$*" >&2; exit 1; }
if (( $# == 0 )); then stop "Name the stages to submit: own rivals attacks published."; fi
for stage in "$@"; do
  case $stage in
    own | rivals | attacks | published) ;;
    *) stop "Unknown stage $stage (own rivals attacks published)." ;;
  esac
done
if [[ $DRY != 1 ]] && ! command -v sbatch &> /dev/null; then
  stop "No sbatch here: run this on the cluster (or DRY=1)."
fi

# A whole dry pass first: a missing input must not leave half a chain queued.
if [[ $DRY != 1 ]]; then
  DRY=1 bash "$0" "$@" > /dev/null || stop "Nothing was submitted."
fi

queued() {  # job name; the ID of a job of that name still in the queue, if any
  command -v squeue &> /dev/null || return 0
  squeue -h -u "$USER" -n "$1" -t PENDING,RUNNING,CONFIGURING -o %F | sort -u | head -1
}

# The jobs submitted by this call, by name (in a file: `submit` runs in a subshell).
JOBS=$(mktemp)
trap 'rm -f "$JOBS"' EXIT

# Job name, step, "dependencies" (job IDs), knobs (NAME=value ...), --, sbatch's arguments.
submit() {
  local name=$1 step=$2 deps=$3 id; shift 3
  local knobs=()
  while [[ $1 != -- ]]; do knobs+=("$1"); shift; done
  shift
  id=$(queued "$name")
  if [[ -n $id ]]; then
    echo "$id  $name  (already queued; reused)" | tee -a "$RECORD"
    echo "$name $id" >> "$JOBS"
    return
  fi
  local args=(--parsable --kill-on-invalid-dep=yes "--job-name=$name")
  deps=$(echo "$deps" | xargs)
  if [[ -n $deps ]]; then args+=("--dependency=afterok:${deps// /:}"); fi
  if [[ $DRY == 1 ]]; then
    id="[$name]"
  else
    id=$(env "${knobs[@]}" sbatch "${args[@]}" "$@" "pipeline/$step/run.sh" | cut -d";" -f1)
  fi
  if [[ -z $id ]]; then stop "sbatch gave no job ID for $name."; fi
  echo "$id  $name  $step  ${knobs[*]}  $*  after: ${deps:-none}" | tee -a "$RECORD"
  echo "$name $id" >> "$JOBS"
}

after() {  # job name, the file it writes last; the ID to wait for, or nothing if it is done
  local id
  id=$(awk -v n="$1" '$1 == n {print $2}' "$JOBS" | tail -1)
  if [[ -z $id ]]; then id=$(queued "$1"); fi
  if [[ -n $id ]]; then echo "$id"; return; fi
  if [[ -f $2 ]]; then return; fi
  echo "$1 is neither queued nor done ($2 is missing); submit its stage first." >&2
  return 1
}

trained() {  # detector; the ID to wait for, or nothing
  local job
  case $1 in
    unconstrained | additions-only | shifts-only | monotone-sums | content) job=t3-train ;;
    retraining-*) job=t3-retraining ;;
    *) job=t3-$1 ;;
  esac
  after "$job" "$DET/$1/ts_predictions.parquet"
}

################################################################################
# The inputs, linked into the new root and checked before anything is submitted
################################################################################

link() {  # path under both roots
  if [[ ! -e $BASE/$1 ]]; then stop "$BASE/$1 is missing."; fi
  mkdir -p "$(dirname "$OUT_ROOT/$1")"
  if [[ ! -e $OUT_ROOT/$1 ]]; then ln -s "$(realpath "$BASE/$1")" "$OUT_ROOT/$1"; fi
}

mkdir -p logs
link 2-features/files
link "2-features/$SUMS_STORE"
link "3-directions/$TABLE"
LISTS=$OUT_ROOT/2-features/files
for f in "$LISTS"/{ts,tr,tr-donors-0,tr-donors-1}.parquet "$LISTS/files.sqlite" \
  "$OUT_ROOT/2-features/$SUMS_STORE/manifest.json"; do
  if [[ ! -f $f ]]; then stop "$f is missing."; fi
done
# A table from before the code edits has no op_cod_pre column: its Tier IV would be too weak.
if ! head -1 "$OUT_ROOT/3-directions/$TABLE/directions_sums.csv" | tr ',' '\n' \
  | grep -qx op_cod_pre; then
  stop "The table $OUT_ROOT/3-directions/$TABLE lacks the code edits (3-directions/derived)."
fi

echo "The Table 3 rerun: $*. Outputs under $OUT_ROOT (record: $RECORD)."

################################################################################
# The stages
################################################################################

GPU=(--constraint=gh --gpus-per-node=1 --nodes=1 --ntasks-per-node=1)

own() {
  local t
  # Measured: 20-30 min per detector on 72 cores, one after the other.
  submit t3-train 4-detectors/train "" "DETECTORS=$OWN" -- --time=0-06:00:00
  t=$(trained content)
  submit t3-combined 4-detectors/either "$t" NAME=combined --
}

rivals() {
  local u a t r
  env/bin/python - "$LISTS" "$ROUNDS" <<'PY' || exit 1
import sqlite3
import sys

import polars as pl

lists, need = sys.argv[1], int(sys.argv[2]) * 1000
names = pl.read_parquet(f"{lists}/tr-rounds.parquet").filter(pl.col("label") == 1)["name"].to_list()
db = sqlite3.connect(f"file:{lists}/files.sqlite?mode=ro", uri=True)
stored = {r[0] for r in db.execute("SELECT name FROM files")}
missing = sum(n not in stored for n in names)
if len(names) < need or missing:
    sys.exit(f"The retraining rounds need {need} malware: tr-rounds.parquet lists {len(names)}, "
             f"and {missing} are not in the file store (2-features/file-store).")
PY
  u=$(trained unconstrained)
  # The expert set is not in the rerun: rows for our store only.
  submit t3-material 4-detectors/adversarial-training "$u" "ROWS=$OUT_ROOT/2-features/$SUMS_STORE" \
    -- --array=0-9 --time=0-08:00:00
  a=$(after t3-material "$DET/material/$SUMS_STORE/X.npy")
  submit t3-adversarial-training 4-detectors/learned "$a" PART=gbdt DEFENSES=adversarial-training \
    -- --cpus-per-task=72 --time=0-03:00:00
  t=$(trained adversarial-training)
  # 50-60 h by A3's estimate; a round of the first run peaked at 141 GiB.
  submit t3-retraining 4-detectors/iterated "$t" "ROUNDS=$ROUNDS" -- --time=4-00:00:00
  r=$(trained "retraining-$ROUNDS")
  submit t3-erdalt 4-detectors/learned "$r" PART=erdalt DEFENSES=erdalt "ROUNDS=$ROUNDS" \
    -- "${GPU[@]}" --cpus-per-task=2 --mem=160G --time=0-16:00:00
  submit t3-pad 4-detectors/pad "$r" --
  submit t3-density 4-detectors/density "" --
  submit t3-smoothing 4-detectors/smoothing "$u" --
}

attack() {  # detector, tiers: our attack, one array of shards per tier
  local d=$1 tier t size shards knobs; shift
  t=$(trained "$d")
  shards=10; size=(--cpus-per-task=8 --mem=32G --time=0-12:00:00)
  if [[ $d == smoothing ]]; then
    shards=20; size=(--cpus-per-task=16 --mem=48G --time=0-10:00:00)
  fi
  for tier in "$@"; do
    knobs=("DETECTORS=$d" "TAG=$d" "THREAT_MODEL=$tier" "SHARDS=$shards" POPULATION=fill-image
      ESCAPES=none EXPERT=0)
    if [[ $tier == M_unused ]]; then knobs+=("DISASM_DIR=$OUT_ROOT/setup/disasm"); fi
    submit "t3-$tier-$d" 5-attacks/adaptive "$t" "${knobs[@]}" \
      -- "--array=0-$((shards - 1))" "${size[@]}"
  done
}

attacks() {
  local d n ids
  link setup/disasm
  n=$(find -L "$OUT_ROOT/setup/disasm" -name "*.txt" | wc -l)
  # 978 of the 1,000 evaluation malware were exported; without its export a file gets no code edit.
  if (( n < 978 )); then stop "$OUT_ROOT/setup/disasm has $n exports; 978 are expected."; fi
  for d in unconstrained $RIVALS combined; do attack "$d" M_add M_shift M_full M_unused; done
  attack additions-only M_add M_shift M_full M_unused
  attack shifts-only M_shift M_full M_unused
  attack monotone-sums M_full M_unused
  attack content M_unused
  ids=$(awk '$1 ~ /^t3-M_/ {print $2}' "$JOBS" | xargs)
  submit t3-results 6-results "$ids" PARTS=tiers --
}

published() {
  local d t
  for d in $OWN "retraining-$ROUNDS" combined; do
    t=$(trained "$d")
    submit "t3-toolkit-$d" 5-attacks/toolkit "$t" PARTS=main "DETECTORS=$d" -- --array=0
    submit "t3-mab-$d" 5-attacks/mab-malware "$t" SETTINGS=ours "DETECTORS=$d" "TAG=$d" \
      -- --array=0 --cpus-per-task=2 --mem=24G --time=1-00:00:00
  done
}

for stage in "$@"; do
  echo "Stage $stage:"
  "$stage"
done
echo "$(wc -l < "$JOBS") jobs. Watch with: squeue -u $USER   (logs: logs/<name>_<id>.out)"

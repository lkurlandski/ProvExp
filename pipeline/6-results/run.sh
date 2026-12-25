#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=results
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=4
#SBATCH --time=0-01:00:00
#SBATCH --mem=48G
#
# The scale-up's tables from the stored models and attack outputs (runs no attack). FOR ACADEMIC SECURITY RESEARCH
# ONLY: reads outputs of attacks run against our own detectors.
#   tables     (scaleup_tables.py) per detector: AUC and test TPR at the validation split's 1% and 0.1% FPR thresholds;
#              the share of ALL the evaluation set's malware still detected after each attack and after any attack, at
#              both thresholds, files outside the population counted (Tables 4, 5 and 11; escapes per escape); the
#              detected malware within the hand table's 0.56-logit maximum drop (R3); the monotone detectors' split-gain
#              share on features no edit moves (R15)
#   tiers      (tier_table.py) Table 3 of the rerun: per detector and threat model, the malware guaranteed to stay
#              detected next to the malware still detected after our attack, at 1% FPR; DETECTORS names other rows,
#              VARIANT another run of the search (no-clone, queries-10000; output in tiers-<VARIANT>/)
#   coverage   (coverage.py) the lowerable features the toolkit's outputs on the training malware lowered, by class,
#              `modeled` without pefile's warnings (§5.3; R12); PV's hole by class and witnessed by our edits
#   erdalt     (erdalt_hole.py) ERDALT's first layer against the derived table, with the share without the warnings (R12)
#   pv-size    (pv_sample_size.py; not in the default PARTS) PV's kept features against the number of attacked
#              training malware observed, with the model of the curve (register 4.2, protocol item (17)); one core,
#              a few minutes
# Inputs: everything upstream (2-features, 3-directions/loose, 4-detectors, 5-attacks, 1-audit/catalogue); a missing
# detector or attack output is left out of the tables, not an error.
# Output: $OUT_ROOT/6-results/{tables,tiers,coverage,erdalt}/. Knobs: PARTS (default "tables tiers coverage erdalt").
# Cost: minutes, plus coverage's population check of the 10,000 training malware (~10-20 min on 36 cores, so ~30-45 min
# on the header's 16). Only coverage.py runs a pool; tables and erdalt run on one core, so more cores would sit idle.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../..}"
source pipeline/common.sh

PARTS="${PARTS:-tables tiers coverage erdalt}"
DIR=$OUT_ROOT/3-directions/$TABLE
DET=$OUT_ROOT/4-detectors
OUT=$OUT_ROOT/6-results
mkdir -p "$OUT/logs"

for part in $PARTS; do
  case $part in
    tables)
      echo "The detection and attack tables. Log: $OUT/logs/tables.log"
      python pipeline/6-results/scaleup_tables.py \
        --root "$OUT_ROOT" \
        --outdir "$OUT/tables" \
        &> "$OUT/logs/tables.log"
      grep -E "^\S+ +AUC" "$OUT/logs/tables.log" || tail -3 "$OUT/logs/tables.log" ;;
    tiers)
      echo "Table 3, per threat model. Log: $OUT/logs/$TIERS.log"
      ROWS=()
      TIERS=tiers
      if [[ -n "${VARIANT:-}" ]]; then TIERS=tiers-$VARIANT; ROWS+=(--variant "$VARIANT"); fi
      if [[ -n "${DETECTORS:-}" ]]; then read -ra NAMES <<< "$DETECTORS"; ROWS+=(--detectors "${NAMES[@]}"); fi
      python pipeline/6-results/tier_table.py \
        --root "$OUT_ROOT" \
        --outdir "$OUT/$TIERS" \
        --num_workers "$NUM_WORKERS" \
        "${ROWS[@]}" \
        &> "$OUT/logs/$TIERS.log" || { tail -5 "$OUT/logs/$TIERS.log" >&2; exit 1; }
      grep " detected " "$OUT/logs/$TIERS.log" ;;
    coverage)
      echo "Coverage of the lowerable features by the toolkit's outputs. Log: $OUT/logs/coverage.log"
      python pipeline/6-results/coverage.py \
        --outdir "$OUT/coverage" \
        --directions_dir "$DIR" \
        --stem M_full-pre-control \
        --adv_dir "$DET/material/$SUMS_STORE" \
        --adv_features "$OUT_ROOT/2-features/$SUMS_STORE" \
        --holes "$DET/pv-selection/hole.csv" \
        --edits "$OUT_ROOT/1-audit/catalogue/edits.parquet" \
        --sizes 100 1000 10000 \
        --num_workers "$NUM_WORKERS" \
        &> "$OUT/logs/coverage.log"
      tail -2 "$OUT/logs/coverage.log" | cut -c1-300 ;;
    erdalt)
      echo "ERDALT's first layer against the derived table. Log: $OUT/logs/erdalt.log"
      python pipeline/6-results/erdalt_hole.py \
        --model "$DET/erdalt" \
        --directions "$DIR/M_full-pre-control" \
        --features "$OUT_ROOT/2-features/$SUMS_STORE" \
        --protocol scaleup \
        --pilot_files "$OUT_ROOT/2-features/files/ts.parquet" \
        --outdir "$OUT/erdalt" \
        &> "$OUT/logs/erdalt.log"
      grep -E "weight_share_violating" "$OUT/logs/erdalt.log" ;;
    pv-size)
      echo "PV's kept features against sample size. Log: $OUT/logs/pv-size.log"
      python pipeline/6-results/pv_sample_size.py \
        --adv_dir "$DET/material/$SUMS_STORE" \
        --adv_features "$OUT_ROOT/2-features/$SUMS_STORE" \
        --exclude "$DIR/reencoded.neutralize.txt" \
        --outdir "$OUT/pv-size" \
        &> "$OUT/logs/pv-size.log"
      tail -3 "$OUT/logs/pv-size.log" ;;
    *) echo "Unknown part $part (tables tiers coverage erdalt pv-size)." >&2; exit 1 ;;
  esac
done
echo "Done. Outputs: $OUT/{tables,tiers,coverage,erdalt,pv-size}/"

#!/bin/bash
#SBATCH --account=admalware
#SBATCH --partition=tigris
#SBATCH --constraint=gg
#SBATCH --job-name=retraining
#SBATCH --output=./logs/%x_%j.out
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=48
#SBATCH --time=2-00:00:00
#SBATCH --mem=192G
#
# Adversarial retraining (Tong et al., USENIX Security 2019; docs/evaluation-plan.md): the
# unconstrained detector retrained, round after round, on what our adaptive search makes of
# training malware it has not seen: the attack it is then evaluated against. One run per tier
# (THREAT_MODEL; decision 51), trained on that tier's edits. FOR ACADEMIC SECURITY RESEARCH ONLY:
# our own search against our own detectors, on training malware, to build a defense.
#   round k (1..ROUNDS): the beam (QUERIES extraction-scored candidates, the operations OPERATIONS)
#   against the previous round's detector (round 1: START) on PER_ROUND training
#   malware of 2-features/files/tr-rounds.parquet (round k takes the list's malware (k-1)*PER_ROUND to
#   k*PER_ROUND by name order, so the rounds are disjoint), with the round's own 100 donors (donor
#   set k+1) and its own seed (k); each attacked
#   file's best candidate saved as a feature row (--save_rows: every valid end file, evasive or
#   not, as Tong et al. add every attack output), and what each single edit changed (steps/, for
#   ERDALT and PAD); then NAME-k: the unconstrained detector's setup
#   trained with the rows of rounds 1..k appended, each round's rows REPEAT times.
# The defaults are the plan's: the operations of Tier IV but `cod` (it needs each training file
# disassembled; decision 47b), the fills of incomplete files and the image size included, as the
# attack that tests it has them; 20 rounds; and REPEAT=6, so that a round
# adds about 0.7% of the 877,832 training malware (~965 rows x 6), as Tong et al.'s 40 of 5,586 do.
# Until 2026-12-25 every round took its donors from set 0, with seed 0. The detector then learned
# those 100 files' material rather than the edit: a certificate cloned from them lowered round 10's
# score by 0.38 in logit, one from the evaluation's donors by 1.12, where the unconstrained
# detector's fell more on the former (2.93 against 2.48). Hence new donors every round, none of them
# in the evaluation's set (set 1). DONORS and SEED restore the old setting.
# Until 2026-12-25 it started from the detector trained on the toolkit's outputs, kept in every
# round (START=adversarial-training, MATERIAL=its rows). Those outputs did not help against our
# search: that detector kept 12 of 1,000 malware, the unconstrained one 21.
# Until 2026-12-24: ten rounds, OPERATIONS="app sec imp ext shf hgr slk dos hdr chk ren rdb rsg ent".
# Session 85's iterated detector (the paper's former iterated-2) is NAME=iterated ROUNDS=2 REPEAT=1
# OPERATIONS="app sec imp ext shf hgr slk dos hdr chk ren rdb rsg" (`ent` held out of the loop),
# with the START and MATERIAL above.
# Inputs: 4-detectors/<START> (4-detectors/train), 2-features/$SUMS_STORE,
# 3-directions/$TABLE, donor sets 2 to ROUNDS+1 (2-features/files), and the file store (FILE_STORE,
# which holds the training malware and the donors; 2-features/file-store).
# Output: $OUT_ROOT/4-detectors/<NAME>/round-<k>/ (the search: adaptive.{parquet,json},
# rows/<detector>/, steps/<detector>/), and the models $OUT_ROOT/4-detectors/<NAME>-<k>/. A finished search or model
# is skipped, so resubmitting resumes.
# The Tier IV run's edits are also what ERDALT (4-detectors/learned) and PAD (4-detectors/pad) learn
# from, which therefore train after it.
# Knobs: THREAT_MODEL (M_add, M_shift, M_full, or M_unused, the default: Tiers I-IV), NAME (default
# retraining-t<tier>), DONORS (one donor list for every round; default a new set per round), SEED
# (one seed for every round; default the round's number), START (the first round's detector, default unconstrained),
# MATERIAL (a directory of rows appended in every round, default none), ROUNDS (20), PER_ROUND (1000), REPEAT (6), QUERIES (5000),
# OPERATIONS (default the tier's, without `cod`), FILES (the training malware, default
# 2-features/files/tr-rounds.parquet; it must hold
# ROUNDS x PER_ROUND malware, or the step stops before the first round), LIMIT (training rows per split; smoke tests).
# Cost: session 85's two rounds (13 operations, against weaker detectors) took 42 and 61 CPU-h; a
# round against a detector that holds can approach ~100 CPU-h (~370 s per file at the full
# budget). Retraining takes ~5 min on 48 threads. Session 85 (72 cores): 282 GiB of 300 GB, ~45%
# of the cores busy (each round ends on a long tail); hence 48 cores.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")/../../..}"
source pipeline/common.sh
source pipeline/4-detectors/gbdt.sh

THREAT_MODEL="${THREAT_MODEL:-M_unused}"
case $THREAT_MODEL in
  M_add) TIER=1 ;;
  M_shift) TIER=2 ;;
  M_full) TIER=3 ;;
  M_unused) TIER=4 ;;
  *) echo "Unknown THREAT_MODEL $THREAT_MODEL (M_add M_shift M_full M_unused)." >&2; exit 1 ;;
esac
NAME="${NAME:-retraining-t$TIER}"
ROUNDS="${ROUNDS:-20}"
PER_ROUND="${PER_ROUND:-1000}"
QUERIES="${QUERIES:-5000}"
REPEAT="${REPEAT:-6}"
OPERATIONS="${OPERATIONS:-$(python -c "import sys; from provexp.attacks.adaptive import THREAT; \
print(*(op for op in THREAT[sys.argv[1]] if op != 'cod'))" "$THREAT_MODEL")}"
START="${START:-unconstrained}"
MATERIAL="${MATERIAL:-}"
LISTS=$OUT_ROOT/2-features/files
FILES="${FILES:-$LISTS/tr-rounds.parquet}"
SUMS=$OUT_ROOT/2-features/$SUMS_STORE
DIR=$OUT_ROOT/3-directions/$TABLE
OUT=$OUT_ROOT/4-detectors
IT=$OUT/$NAME
mkdir -p "$IT/logs"
LIMIT_ARG=()
if [[ -n "${LIMIT:-}" ]]; then LIMIT_ARG=(--limit "$LIMIT"); fi

python -c "import polars as pl, sys; need = int(sys.argv[2]) * int(sys.argv[3]); \
have = pl.read_parquet(sys.argv[1]).filter(pl.col('label') == 1).height; \
sys.exit(f'{sys.argv[1]} has {have} malware; {need} are needed (ROUNDS x PER_ROUND).' if have < need else 0)" \
  "$FILES" "$ROUNDS" "$PER_ROUND"

donors() {  # round; its donor list
  echo "${DONORS:-$LISTS/tr-donors-$(($1 + 1)).parquet}"
}
for ((k = 1; k <= ROUNDS; k++)); do
  if [[ ! -f $(donors "$k") ]]; then
    echo "Round $k's donors, $(donors "$k"), are missing (2-features/files)." >&2
    exit 1
  fi
done

previous=$START
augment=()
if [[ -n $MATERIAL ]]; then augment=("$MATERIAL"); fi
for ((k = 1; k <= ROUNDS; k++)); do
  R=$IT/round-$k
  mkdir -p "$R"
  if [[ ! -f $R/adaptive.json ]]; then
    python -c "import polars as pl, sys; k, n = int(sys.argv[3]), int(sys.argv[4]); \
pl.read_parquet(sys.argv[1]).filter(pl.col('label') == 1).sort('name')[(k - 1) * n:k * n].write_parquet(sys.argv[2])" \
      "$FILES" "$R/files.parquet" "$k" "$PER_ROUND"
    echo "Round $k: the beam ($OPERATIONS) against $previous on $PER_ROUND training malware." \
      "Log: $IT/logs/round-$k.log"
    python pipeline/5-attacks/adaptive/adaptive.py \
      --outdir "$R" \
      --score real \
      --search beam \
      --queries "$QUERIES" \
      --checkpoints 200 1000 2000 "$QUERIES" \
      --beam 3 \
      --draws 2 \
      --patience 3 \
      --seed "${SEED:-$k}" \
      --threat_model "$THREAT_MODEL" \
      --population fill-image \
      --operations $OPERATIONS \
      --features "$SUMS" \
      --defense "$previous=$OUT/$previous" \
      --protocol scaleup \
      --pilot_files "$R/files.parquet" \
      --donors "$(donors "$k")" \
      --save_rows \
      --num_workers "$NUM_WORKERS" \
      &> "$IT/logs/round-$k.log"
    tail -2 "$IT/logs/round-$k.log"
  else
    echo "Round $k's search exists ($R); skipping."
  fi
  for ((j = 0; j < REPEAT; j++)); do augment+=("$R/rows/$previous"); done
  name=$NAME-$k
  # vl_predictions.parquet is written last: a model alone is a training that was cut off.
  if [[ -f $OUT/$name/vl_predictions.parquet ]]; then
    echo "$name exists; skipping."
  else
    echo "Training $name (rounds 1-$k appended, each $REPEAT times)." \
      "Log: $IT/logs/train-$name.log"
    python pipeline/4-detectors/train/train_classic.py \
      --learner gbdt \
      --seed 0 \
      --complete_only \
      --features "$SUMS" \
      --model_dir "$OUT/$name" \
      --num_threads "$NUM_WORKERS" \
      --lgb_params "$GBDT_PARAMS" \
      --neutralize "$DIR/reencoded.neutralize.txt" \
      --augment "${augment[@]}" \
      "${LIMIT_ARG[@]}" \
      &> "$IT/logs/train-$name.log"
    tail -1 "$IT/logs/train-$name.log"
  fi
  previous=$name
done
echo "Done. Models: $OUT/$NAME-{1..$ROUNDS}/"

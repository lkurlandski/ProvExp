# Sourced by every step that trains a LightGBM detector of the scale-up (train, learned, iterated),
# after pipeline/common.sh: the settings the sweep chose (4-detectors/sweep; decision 29). Up to
# 10,000 trees, stopping after 200 without a gain in validation AUC, feature fractions 1, and
# LightGBM's intermediate method where there are constraints. The rivals get the same training as
# our detectors, so that the price of the guarantee is not a difference in training.
#   GBDT_PARAMS       without constraints
#   MONOTONE_PARAMS   with monotone constraints
# Knobs: MAX_TREES and PATIENCE (defaults 10000 and 200; for smoke tests). The first round's models
# had 500 trees, EMBER's feature fractions and the basic method.
_params="\"num_iterations\": ${MAX_TREES:-10000}, \"early_stopping_round\": ${PATIENCE:-200}"
_params+=", \"feature_fraction\": 1.0, \"feature_fraction_bynode\": 1.0"
GBDT_PARAMS="{$_params}"
# shellcheck disable=SC2034
MONOTONE_PARAMS="{$_params, \"monotone_constraints_method\": \"intermediate\"}"
unset _params

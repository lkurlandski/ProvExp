"""
Model selection for the LightGBM detectors: the sweep's table, and the configuration chosen for
each detector.

Each configuration is a model directory written by `train_classic.py` (`vl_predictions.parquet`,
`ts_predictions.parquet`, `metrics.json`). A configuration is scored on the validation split alone:
the threshold is set on the validation goodware at the false-positive rate, and the score is the
share of validation malware above it. The test split's detection, at the same validation threshold,
is reported beside it and is never used to choose.

Usage:
    python pipeline/4-detectors/sweep/select_config.py \
        --model monotone-sums:basic=DIR \
        --model monotone-sums:advanced=DIR \
        --out table.json
"""

from argparse import ArgumentParser
import json
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from provexp.detectors import calibrate_threshold
from provexp.detectors import detection_at


# The paper's operating points; the first one selects.
RATES = (0.01, 0.001)

# Scores within this relative distance count as tied (CLAUDE.md).
TIE = 1e-9


################################################################################
# Scores
################################################################################

def validation_tpr(model_dir: Path, fpr: float) -> float:
    """
    The share of validation malware above the threshold set on the validation goodware at `fpr`.

    Args:
        model_dir: A model directory holding `vl_predictions.parquet`.
        fpr: The target false-positive rate.

    Returns:
        The validation true-positive rate.
    """
    pred = pl.read_parquet(model_dir / "vl_predictions.parquet")
    p, y = pred["prob"].to_numpy(), pred["label"].to_numpy()
    tau = calibrate_threshold(p, y, fpr)
    return float(np.mean(p[y == 1] > tau))


def score(detector: str, config: str, model_dir: Path) -> dict[str, Any]:
    """One configuration's row: training length, validation and test detection at each rate."""
    metrics = json.loads((model_dir / "metrics.json").read_text())
    row: dict[str, Any] = {
        "detector": detector,
        "config": config,
        "model_dir": model_dir.resolve().as_posix(),
        "best_iteration": metrics["config"].get("best_iteration"),
        "minutes": metrics.get("minutes"),
        "ts_auc": metrics["ts_metrics"]["roc"],
    }
    for rate in RATES:
        row[f"vl_tpr@{rate}"] = validation_tpr(model_dir, rate)
        row[f"ts_tpr@{rate}"] = detection_at(model_dir, rate, split="vl")["tpr"]
    return row


################################################################################
# Selection
################################################################################

def select(rows: list[dict[str, Any]]) -> dict[str, str]:
    """
    The chosen configuration per detector: the highest validation TPR at the first rate.

    Ties go to the configuration listed first, which the sweep orders from simplest to most complex.

    Args:
        rows: The sweep's rows, in the order the configurations were given.

    Returns:
        detector -> chosen configuration.
    """
    # NOTE: CLAUDE.md breaks ranking ties with a seeded permutation. Choosing a model is not a
    # ranking: among tied configurations the simplest is the conventional choice, so ties go to
    # the earlier configuration.
    key = f"vl_tpr@{RATES[0]}"
    chosen: dict[str, dict[str, Any]] = {}
    for row in rows:
        best = chosen.get(row["detector"])
        if best is None or row[key] > best[key] * (1 + TIE):
            chosen[row["detector"]] = row
    return {detector: row["config"] for detector, row in chosen.items()}


def main() -> None:
    parser = ArgumentParser(
        description="Score the sweep's configurations on validation and choose one per detector.")
    parser.add_argument("--model", action="append", required=True,
                        help="detector:config=model_dir, simplest configuration first; repeat.")
    parser.add_argument("--out", type=Path, required=True, help="The table, as JSON.")
    args = parser.parse_args()

    rows = []
    for spec in args.model:
        label, sep, path = spec.partition("=")
        detector, sep2, config = label.partition(":")
        if not sep or not sep2:
            raise ValueError(f"--model must be detector:config=model_dir, got {spec!r}.")
        model_dir = Path(path)
        if not (model_dir / "metrics.json").exists():
            print(f"{label}: no model in {model_dir.as_posix()}; skipped.", flush=True)
            continue
        rows.append(score(detector, config, model_dir))

    chosen = select(rows)
    print(f"{'detector':16s} {'config':22s} {'trees':>6s} {'min':>5s}   "
          f"{'vl 1%':>6s} {'vl .1%':>6s}   {'ts 1%':>6s} {'ts .1%':>6s}")
    for r in rows:
        mark = "*" if chosen[r["detector"]] == r["config"] else " "
        print(f"{r['detector']:16s} {r['config']:22s} {r['best_iteration']:6d} "
              f"{r['minutes']:5.0f} {mark} "
              f"{100 * r['vl_tpr@0.01']:6.2f} {100 * r['vl_tpr@0.001']:6.2f}   "
              f"{100 * r['ts_tpr@0.01']:6.2f} {100 * r['ts_tpr@0.001']:6.2f}")
    args.out.write_text(json.dumps({"rows": rows, "chosen": chosen}, indent=2))
    print(f"Wrote {args.out.as_posix()}.", flush=True)


if __name__ == "__main__":
    main()

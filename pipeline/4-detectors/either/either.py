"""
Either flags (Incer et al., 2018, section 6; docs/evaluation-plan.md): a file is flagged when any
of its members flags it (by default the unconstrained detector and Derived-Sums), the members sharing the false-positive budget equally
on the benign validation files (provexp.models.either). Built from the members' stored scores; no
training.

The attacks run at the budget of `--fpr`. The thresholds at the other rates of `--report_fprs` are
computed the same way, and their detection rates go to report.json.

Outputs, in `{model_dir}/`:
    either.json                                      the members and the logits of their thresholds
    vl_predictions.parquet, ts_predictions.parquet   name, label, prob (the combination's score)
    report.json                                      per rate: the members' rate, test TPR and FPR,
                                                     the TPR of each member alone at its share

Usage:
    python pipeline/4-detectors/either/either.py \
        --detectors artifacts/scaleup/4-detectors --model_dir artifacts/scaleup/4-detectors/either
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
import polars as pl

from provexp.models.either import CONFIG_NAME
from provexp.models.either import EitherDetector
from provexp.models.either import equal_share_rate
from provexp.models.either import member_threshold

__all__: list[str] = []


class _Stored:
    """A member's stored probabilities, as a detector over row indices."""

    def __init__(self, probs: np.ndarray) -> None:
        self.probs = probs

    def predict(self, rows: np.ndarray) -> np.ndarray:
        return np.asarray(self.probs[rows])


def _logit(p: float) -> float:
    q = min(max(p, 1e-15), 1 - 1e-15)
    return float(np.log(q / (1 - q)))


def main() -> None:
    parser = ArgumentParser(description="Build Either flags from its members' stored scores.")
    parser.add_argument("--detectors", type=Path, required=True, help="4-detectors/.")
    parser.add_argument("--members", nargs="+", default=["unconstrained", "monotone-sums"])
    parser.add_argument("--model_dir", type=Path, required=True)
    parser.add_argument("--fpr", type=float, default=0.01)
    parser.add_argument("--report_fprs", type=float, nargs="+", default=[0.01, 0.001])
    args = parser.parse_args()
    args.model_dir.mkdir(parents=True, exist_ok=True)
    if args.model_dir.resolve().parent != args.detectors.resolve():
        raise ValueError(f"{args.model_dir} must lie in {args.detectors}: its members are its "
                         "siblings.")

    splits = {}
    for split in ("vl", "ts"):
        frames = [pl.read_parquet(args.detectors / m / f"{split}_predictions.parquet")
                  .rename({"prob": m}) for m in args.members]
        joined = frames[0]
        for f in frames[1:]:
            joined = joined.join(f.select("name", f.columns[-1]), on="name", how="inner")
        if any(f.height != joined.height for f in frames):
            raise RuntimeError(f"The members' {split} predictions cover different files.")
        splits[split] = joined
    vl, ts = splits["vl"], splits["ts"]
    benign = [vl.filter(pl.col("label") == 0)[m].to_numpy() for m in args.members]
    y = ts["label"].to_numpy() == 1

    report: dict[str, object] = {"members": args.members, "fpr": args.fpr, "rates": {}}
    for fpr in sorted(set(args.report_fprs) | {args.fpr}, reverse=True):
        rate = equal_share_rate(benign, fpr)
        taus = [member_threshold(b, rate) for b in benign]
        flags = [ts[m].to_numpy() > t for m, t in zip(args.members, taus)]
        union = np.logical_or.reduce(flags)
        report["rates"][str(fpr)] = {  # type: ignore[index]
            "member_rate": rate, "thresholds": taus,
            "test_tpr": float(union[y].mean()), "test_fpr": float(union[~y].mean()),
            "member_tpr": {m: float(f[y].mean()) for m, f in zip(args.members, flags)}}
        if fpr == args.fpr:
            offsets = [_logit(t) for t in taus]

    detector = EitherDetector([_Stored(splits["vl"][m].to_numpy()) for m in args.members], offsets)
    for split, frame in splits.items():
        detector.members = [_Stored(frame[m].to_numpy()) for m in args.members]
        prob = detector.predict(np.arange(frame.height))
        frame.select("name", "label").with_columns(pl.Series("prob", prob)).write_parquet(
            args.model_dir / f"{split}_predictions.parquet")
    (args.model_dir / CONFIG_NAME).write_text(json.dumps(
        {"members": args.members, "offsets": offsets, "fpr": args.fpr}, indent=2))
    (args.model_dir / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()

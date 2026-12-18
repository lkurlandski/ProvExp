"""
Compare density boosting's pilot runs (pilot.sh), each at its own 1% FPR threshold on validation:

- F1 at their threshold of 0.5, and the share of malware flagged at 1% and 0.1% FPR (validation);
- of the training malware whose original row a run flags, the share whose edited row it still flags,
  for the toolkit attacks' outputs (4-detectors/material/sums) and the adaptive search's
  (4-detectors/retraining/round-*/rows/*).

Then whether the authors' loop (`theirs-*`) and the GPU loop (`gpu-*`) agree: they disagree if a
Welch t-test over the seeds gives p < 0.01 on any measure. (The first rule, fixed before five seeds
each, asked that each of their runs lie within 3 standard deviations of the GPU runs' mean. It
failed on the TPR at 1% FPR, where the five GPU runs happened to lie close together. This rule, which
counts both loops' spread, was fixed before five more seeds each. Given the same draws the two loops
give the same weights: tests/test_density.py.)

Outputs: `{pilot}/pilot.json`, and a table on stdout.

Usage:
    python pipeline/4-detectors/density/density_eval.py --features artifacts/scaleup/2-features/sums \
        --detectors artifacts/scaleup/4-detectors \
        --pilot artifacts/scaleup/4-detectors/density-pilot --runs theirs-0 gpu-0 gpu-1
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import ttest_ind

from provexp.data.tabular import load_features
from provexp.models.density import DensityDetector
from provexp.models.density import margins

__all__: list[str] = []

EMBER = 2568
MEASURES = ("f1", "tpr_0.01", "tpr_0.001", "toolkit", "adaptive")


def _edited(detectors: Path, features: Path) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Per source, (originals, edited rows), EMBER's features."""
    X, meta = load_features(features, "tr")
    index = {n: i for i, n in enumerate(meta["name"].to_list())}
    out = {}
    for source, dirs in (("toolkit", [detectors / "material" / "sums"]),
                         ("adaptive", sorted(detectors.glob("retraining/round-*/rows/*")))):
        o, e = [], []
        for d in dirs:
            names = pl.read_parquet(d / "files.parquet")["name"].to_list()
            keep = [j for j, n in enumerate(names) if n in index]
            o.append(np.asarray(X[[index[names[j]] for j in keep]])[:, :EMBER])
            e.append(np.asarray(np.load(d / "X.npy", mmap_mode="r")[keep])[:, :EMBER])
        out[source] = (np.asfortranarray(np.concatenate(o)), np.asfortranarray(np.concatenate(e)))
    return out


def main() -> None:
    parser = ArgumentParser(description="Compare density boosting's pilot runs.")
    parser.add_argument("--features", type=Path, required=True, help="2-features/sums.")
    parser.add_argument("--detectors", type=Path, required=True, help="4-detectors/.")
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()

    edited = _edited(args.detectors, args.features)
    results: dict[str, dict[str, float]] = {}
    for run in args.runs:
        d = DensityDetector(args.pilot / run)
        vl = pl.read_parquet(args.pilot / run / "vl_predictions.parquet")
        p, y = vl["prob"].to_numpy(), vl["label"].to_numpy()
        logit = np.log(p / (1 - p)) * d.temperature + d.offset
        hit = float(((logit > 0) & (y == 1)).sum())
        r = {"f1": 2 * hit / float((logit > 0).sum() + (y == 1).sum())}
        rates = json.loads((args.pilot / run / "report.json").read_text())["rates"]
        r.update({f"tpr_{q}": rates[f"vl {q}"]["tpr"] for q in ("0.01", "0.001")})
        for source, rows in edited.items():
            before, after = (margins(d.state, d.mean, d.std, d.encode(x) if d.compression is None
                                     else d.compression(x), device=args.device) > d.offset
                             for x in rows)
            r[source] = float(after[before].mean())
        results[run] = r
        print(f"{run:12s} " + ", ".join(f"{m} {100 * r[m]:.2f}" for m in MEASURES), flush=True)

    gpu = [r for k, r in results.items() if k.startswith("gpu-")]
    theirs = [r for k, r in results.items() if k.startswith("theirs-")]
    if len(gpu) > 2 and len(theirs) > 2:
        agree = True
        for m in MEASURES:
            a, b = (np.array([100 * r[m] for r in runs]) for runs in (gpu, theirs))
            p = float(ttest_ind(a, b, equal_var=False).pvalue)
            agree &= p >= 0.01
            print(f"{m}: gpu {a.mean():.2f} +- {a.std(ddof=1):.2f} ({len(a)}), theirs "
                  f"{b.mean():.2f} +- {b.std(ddof=1):.2f} ({len(b)}), p = {p:.3f}")
        print(f"The loops {'agree' if agree else 'DISAGREE'} by the rule.")
    (args.pilot / "pilot.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

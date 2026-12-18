"""
Train density boosting (Tian et al., NDSS 2025) on our features (provexp.models.density), set its
threshold, and write its predictions.

Rows are the complete files of each split, EMBER's 2,568 features (as ERDALT and PAD). The
compression is fitted on the training rows: the whole split, or a seeded draw of `--rows`. The epoch
is the one with the best F1 on the validation split, where the threshold is set as well.

Versions (`--version`): `boosted` (their SCBNN-DB), `compressed` (SCBNN: no boosting), `plain`
(their network on the raw features). Loops (`--loop`): `gpu`, or `theirs`, the authors' trainer.

Outputs, in `--out`:
    model.pt, compression.npz, density.json          the detector (provexp.models.density)
    vl_predictions.parquet, ts_predictions.parquet   name, label, prob
    report.json                                      settings, times, the training log, and TPR and
                                                     FPR on each split at each rate of
                                                     `--report_fprs` (thresholds on validation)

Usage:
    python pipeline/4-detectors/density/train_density.py --features artifacts/scaleup/2-features/sums \
        --out artifacts/scaleup/4-detectors/density --epochs 102
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
import time
from typing import Any
from typing import Optional

import numpy as np
import polars as pl

from provexp.data.tabular import load_features
from provexp.models.density import BATCH
from provexp.models.density import Compression
from provexp.models.density import DensityDetector
from provexp.models.density import fit_compression
from provexp.models.density import load_compression
from provexp.models.density import margins
from provexp.models.density import train_gpu
from provexp.models.density import train_theirs
from provexp.models.density import write_density

__all__: list[str] = []

EMBER = 2568


def _rows(root: Path, split: str, n: int, seed: int) -> tuple[np.ndarray, pl.DataFrame]:
    """EMBER's features of the split's complete files, all (n = 0) or a sorted seeded draw."""
    X, meta = load_features(root, split)  # memory-mapped; only the selected rows are read
    idx = np.flatnonzero(((meta["status"] == "ok") & ~meta["truncated"]).to_numpy())
    if 0 < n < idx.size:
        idx = np.sort(np.random.default_rng(seed).choice(idx, n, replace=False))
    return np.asfortranarray(X[idx][:, :EMBER], dtype=np.float32), meta[idx]


def main() -> None:
    parser = ArgumentParser(description="Train density boosting on our features.")
    parser.add_argument("--features", type=Path, required=True, help="2-features/sums.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--version", choices=["boosted", "compressed", "plain"], default="boosted")
    parser.add_argument("--loop", choices=["gpu", "theirs"], default="gpu")
    parser.add_argument("--h", type=float, default=0.08, help="Density threshold (theirs: 0.08).")
    parser.add_argument("--compression", type=Path, default=None,
                        help="A compression.npz fitted on the same rows, reused.")
    parser.add_argument("--rows", type=int, default=0, help="Training rows; 0: all.")
    parser.add_argument("--rows_seed", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=300)
    parser.add_argument("--batch_size", type=int, default=BATCH, help="gpu loop only.")
    parser.add_argument("--seed", type=int, default=0, help="Seeds the training.")
    parser.add_argument("--fpr", type=float, default=0.01)
    parser.add_argument("--report_fprs", type=float, nargs="+", default=[0.01, 0.001])
    parser.add_argument("--num_workers", type=int, default=1)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    if args.loop == "theirs" and (args.version == "plain" or args.batch_size != BATCH):
        raise ValueError(f"Their loop takes the compressed rows and batches of {BATCH}.")
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.time()

    names = json.loads((args.features / "manifest.json").read_text())["feature_names"][:EMBER]
    X, m_tr = _rows(args.features, "tr", args.rows, args.rows_seed)
    y = m_tr["label"].to_numpy().astype(np.int64)
    X_vl, m_vl = _rows(args.features, "vl", 0, 0)
    y_vl = m_vl["label"].to_numpy().astype(np.int64)
    print(f"{len(X)} training files ({int(y.sum())} malware), {len(X_vl)} validation files; loaded "
          f"in {time.time() - start:.0f} s.", flush=True)

    compression: Optional[Compression] = None
    A: np.ndarray = X
    V: np.ndarray = X_vl
    t = time.time()
    if args.version != "plain":
        if args.compression is not None:
            compression = load_compression(args.compression)
            if compression.h != args.h:
                raise ValueError(f"{args.compression} has h = {compression.h}, not {args.h}.")
            A = compression(X)
        else:
            compression, A = fit_compression(X, args.h, args.num_workers)
        V = compression(X_vl)
        left = sum(len(np.unique(A[:, j])) > 1 for j in range(EMBER))
        print(f"Compression at h = {args.h}: {int(compression.binary.sum())} features made "
              f"two-valued, {len(compression.rules)} bundled, {left} left; "
              f"{time.time() - t:.0f} s.", flush=True)
    del X, X_vl
    compressed = time.time() - t

    t = time.time()
    boost = args.version == "boosted"
    if args.loop == "theirs":
        assert compression is not None
        state, mean, std, log = train_theirs(A, y, V, y_vl, compression.sizes, args.epochs, boost,
                                             args.seed)
    else:
        state, mean, std, log = train_gpu(A, y, V, y_vl, args.epochs, boost, args.seed,
                                          args.batch_size, device=args.device)
    trained = time.time() - t
    del A

    f_vl = margins(state, mean, std, V, device=args.device)
    benign = np.sort(f_vl[y_vl == 0])[::-1]
    thresholds = {r: float(benign[int(r * len(benign))]) for r in (args.fpr, *args.report_fprs)}
    offset = thresholds[args.fpr]
    summary: dict[str, Any] = {
        "version": args.version, "loop": args.loop, "h": args.h, "rows": len(y),
        "rows_seed": args.rows_seed, "epochs": args.epochs, "batch_size": args.batch_size,
        "seed": args.seed, "fpr": args.fpr, "minutes_compression": compressed / 60,
        "minutes_training": trained / 60}
    temperature = write_density(args.out, state, mean, std, compression, names, offset, f_vl,
                                summary)

    X_ts, m_ts = _rows(args.features, "ts", 0, 0)
    f_ts = margins(state, mean, std, X_ts if compression is None else compression(X_ts),
                   device=args.device)
    # The stored detector scores files one by one on the CPU: it must agree with the batch scores.
    gap = float(np.abs(DensityDetector(args.out).logit(X_ts[:200]) + offset - f_ts[:200]).max())
    if gap > 1e-3:
        raise RuntimeError(f"The stored detector's margins differ from the batch ones by {gap}.")
    rates: dict[str, dict[str, float]] = {}
    for split, meta, f in (("vl", m_vl, f_vl), ("ts", m_ts, f_ts)):
        prob = 1.0 / (1.0 + np.exp(-(f - offset) / temperature))
        meta.select("name", "label").with_columns(prob=pl.Series(prob)).write_parquet(
            args.out / f"{split}_predictions.parquet")
        label = meta["label"].to_numpy()
        for r in args.report_fprs:
            rates[f"{split} {r}"] = {"tpr": float((f[label == 1] > thresholds[r]).mean()),
                                     "fpr": float((f[label == 0] > thresholds[r]).mean())}
    for k, v in rates.items():
        print(f"{k}: TPR {v['tpr']:.4f}, FPR {v['fpr']:.4f}", flush=True)
    report = {"settings": summary, "rates": rates, "offset": offset, "temperature": temperature,
              "log": log, "minutes": (time.time() - start) / 60}
    (args.out / "report.json").write_text(json.dumps(report, indent=2))
    print(f"Done in {(time.time() - start) / 60:.1f} min ({trained / 60:.1f} training): {args.out}")


if __name__ == "__main__":
    main()

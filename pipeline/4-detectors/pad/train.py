"""
Train PAD (Li et al., TDSC 2023) with the authors' trainer on our features
(provexp.models.pad), then set its thresholds and write its predictions.

Rows are the complete files of each split, EMBER's 2,568 features (as ERDALT). The training rows
are the whole split or a seeded draw of `--rows`; the scale is fitted on them (at most
`--scale_rows`, drawn). Their model selection, every epoch, uses `--val_rows` validation files.
After training, f and g share `--fpr` equally on the benign validation files.

Outputs, in `--out`:
    model.pt, scale.npz, pad.json                    the detector (provexp.models.pad.PADDetector)
    vl_predictions.parquet, ts_predictions.parquet   name, label, prob
    report.json                                      settings, times, TPR and FPR on the test
                                                     split at each rate of `--report_fprs`, and
                                                     each member's TPR alone at its share
    checkpoints/                                     their trainer's checkpoints

Usage:
    python pipeline/4-detectors/pad/train.py --features artifacts/scaleup/2-features/sums \
        --moves artifacts/scaleup/4-detectors/pad-moves/moves.json \
        --out artifacts/scaleup/4-detectors/pad --batch_size 4096 --epochs 20
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
import time

import numpy as np
import polars as pl

from provexp.data.tabular import load_features
from provexp.models.pad import PADSettings
from provexp.models.pad import fit_offsets
from provexp.models.pad import fit_scale
from provexp.models.pad import margins
from provexp.models.pad import temperature_for
from provexp.models.pad import train_pad
from provexp.models.pad import write_pad

__all__: list[str] = []

EMBER = 2568


def _rows(root: Path, split: str, n: int, rng: np.random.Generator
          ) -> tuple[np.ndarray, pl.DataFrame]:
    """EMBER's features of the split's complete files, all (n = 0) or a sorted seeded draw."""
    X, meta = load_features(root, split)  # memory-mapped; only the selected rows are read
    ok = ((meta["status"] == "ok") & ~meta["truncated"]).to_numpy()
    idx = np.flatnonzero(ok)
    if 0 < n < idx.size:
        idx = np.sort(rng.choice(idx, n, replace=False))
    return np.asarray(X[idx][:, :EMBER], dtype=np.float32), meta[idx]


def main() -> None:
    parser = ArgumentParser(description="Train PAD on our features.")
    parser.add_argument("--features", type=Path, required=True, help="2-features/sums.")
    parser.add_argument("--moves", type=Path, required=True, help="moves.json (moves.py).")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", choices=["minmax", "rank"], default="rank")
    parser.add_argument("--move_rule", choices=["binary", "box"], default="box")
    parser.add_argument("--rounding", action="store_true", help="Theirs: round to {0, 1}.")
    parser.add_argument("--undefended", action="store_true", help="Their f alone (DNN).")
    parser.add_argument("--rows", type=int, default=0, help="Training rows; 0: all.")
    parser.add_argument("--scale_rows", type=int, default=200_000)
    parser.add_argument("--val_rows", type=int, default=512)
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--batch_size", type=int, default=128)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--fpr", type=float, default=0.01)
    parser.add_argument("--report_fprs", type=float, nargs="+", default=[0.01, 0.001])
    parser.add_argument("--precision", choices=["float64", "float32"], default="float64",
                        help="Theirs: float64.")
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.time()

    names = json.loads((args.features / "manifest.json").read_text())["feature_names"][:EMBER]
    moves = json.loads(args.moves.read_text())
    lowered = set(moves["lowered"])
    removable = np.array([n in lowered for n in names], dtype=bool)
    rng = np.random.default_rng(args.seed)
    X_tr, m_tr = _rows(args.features, "tr", args.rows, rng)
    y_tr = m_tr["label"].to_numpy().astype(np.int64)
    ref = X_tr if len(X_tr) <= args.scale_rows else \
        X_tr[np.sort(rng.choice(len(X_tr), args.scale_rows, replace=False))]
    scale = fit_scale(ref, args.scale)
    Z_tr = scale(X_tr).astype(np.float32)
    del X_tr
    X_vl, m_vl = _rows(args.features, "vl", 0, rng)
    pick = np.sort(rng.choice(len(X_vl), args.val_rows, replace=False))
    Z_sel = scale(X_vl[pick]).astype(np.float32)
    y_sel = m_vl["label"].to_numpy()[pick].astype(np.int64)
    loaded = time.time() - start
    print(f"{len(Z_tr)} training rows ({int(y_tr.sum())} malware), {removable.sum()} removable "
          f"features, scale {args.scale}; share of scaled values in (0, 1): "
          f"{((Z_tr > 0) & (Z_tr < 1)).mean():.3f}, above 0.5: {(Z_tr > 0.5).mean():.3f}; "
          f"loaded in {loaded / 60:.1f} min.", flush=True)

    settings = PADSettings(scale=args.scale, move_rule=args.move_rule, rounding=args.rounding,
                           epochs=args.epochs, batch_size=args.batch_size, lr=args.lr,
                           seed=args.seed, precision=args.precision)
    state = train_pad(Z_tr, y_tr, Z_sel, y_sel, removable, settings, args.out / "checkpoints",
                      device=args.device, undefended=args.undefended)
    trained = time.time() - start - loaded
    del Z_tr

    f_vl, g_vl = margins(state, scale(X_vl), device=args.device)
    y_vl = m_vl["label"].to_numpy()
    del X_vl
    ben = y_vl == 0
    if args.undefended:
        a_f = float(np.sort(f_vl[ben])[::-1][min(int(args.fpr * ben.sum()), ben.sum() - 1)])
        offsets, rate = (a_f, 0.0), args.fpr
    else:
        a_f, a_g, rate = fit_offsets(f_vl[ben], g_vl[ben], args.fpr)
        offsets = (a_f, a_g)
    temperature = temperature_for(f_vl, g_vl, offsets, args.undefended)

    X_ts, m_ts = _rows(args.features, "ts", 0, rng)
    f_ts, g_ts = margins(state, scale(X_ts), device=args.device)
    y_ts = m_ts["label"].to_numpy()
    del X_ts

    def score(f: np.ndarray, g: np.ndarray) -> np.ndarray:
        m = f - offsets[0] if args.undefended else np.maximum(f - offsets[0], g - offsets[1])
        return np.asarray(1.0 / (1.0 + np.exp(-m / temperature)))

    for split, meta, f, g in (("vl", m_vl, f_vl, g_vl), ("ts", m_ts, f_ts, g_ts)):
        meta.select("name", "label").with_columns(prob=pl.Series(score(f, g))).write_parquet(
            args.out / f"{split}_predictions.parquet")

    rates: dict[str, dict[str, float]] = {}
    for fpr in args.report_fprs:
        if args.undefended:
            t = float(np.sort(f_vl[ben])[::-1][min(int(fpr * ben.sum()), ben.sum() - 1)])
            flag_ts, alone = f_ts > t, {"f": float((f_ts[y_ts == 1] > t).mean())}
            r = fpr
        else:
            tf, tg, r = fit_offsets(f_vl[ben], g_vl[ben], fpr)
            flag_ts = (f_ts > tf) | (g_ts > tg)
            alone = {"f": float((f_ts[y_ts == 1] > tf).mean()),
                     "g": float((g_ts[y_ts == 1] > tg).mean())}
        rates[str(fpr)] = {"member_rate": r, "tpr": float(flag_ts[y_ts == 1].mean()),
                           "fpr": float(flag_ts[y_ts == 0].mean()),
                           **{f"tpr_{k}_alone": v for k, v in alone.items()}}
        print(f"FPR budget {fpr}: test TPR {rates[str(fpr)]['tpr']:.4f}, FPR "
              f"{rates[str(fpr)]['fpr']:.4f}; alone {alone}", flush=True)

    summary = {**settings.as_dict(), "rows": int(len(y_tr)), "val_rows": args.val_rows,
               "scale_rows": int(len(ref)), "num_removable": int(removable.sum()),
               "fpr": args.fpr, "member_rate": rate, "undefended": args.undefended,
               "minutes_loading": loaded / 60, "minutes_training": trained / 60}
    write_pad(args.out, state, scale, names, offsets, temperature, summary, args.undefended)
    report = {"settings": summary, "rates": rates, "offsets": offsets,
              "temperature": temperature, "minutes": (time.time() - start) / 60}
    (args.out / "report.json").write_text(json.dumps(report, indent=2))
    print(f"Done in {(time.time() - start) / 60:.1f} min: {args.out}")


if __name__ == "__main__":
    main()

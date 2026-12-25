"""
The features PAD's inner attack may lower: those that some edit we observed on training malware
lowered (provexp.models.pad.observed_moves). The edits are the adaptive search's in the retraining
rounds (4-detectors/<--retraining>/round-*/steps/*), i.e. of the attack that evaluates PAD, each
taken by itself: a feature that one edit lowers and a later one raises again may be lowered.
With --toolkit (the first round's version, until 2026-12-25), also the toolkit attacks' outputs on
the unconstrained detector (4-detectors/material/<store>), each compared with its file's row in the
training split. Only EMBER's features (the first 2,568 columns of the sums store, as ERDALT) are
kept.

Outputs, in `--out`:
    moves.json   the features raised and lowered, their counts, and the rows compared per source

Usage:
    python pipeline/4-detectors/pad/moves.py \
        --features artifacts/scaleup/2-features/sums --detectors artifacts/scaleup/4-detectors \
        --out artifacts/scaleup/4-detectors/pad-moves
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
import polars as pl

from provexp.attacks.toolkit import step_deltas
from provexp.data.tabular import load_features
from provexp.models.pad import observed_moves

__all__: list[str] = []

EMBER = 2568


def _pairs(rows: Path, tr_index: dict[str, int], X_tr: np.ndarray
           ) -> tuple[np.ndarray, np.ndarray, int]:
    """The stored edited rows of a directory (X.npy, files.parquet) and their originals."""
    names = pl.read_parquet(rows / "files.parquet")["name"].to_list()
    X = np.load(rows / "X.npy", mmap_mode="r")
    keep = np.array([j for j, n in enumerate(names) if n in tr_index], dtype=np.int64)
    orig = np.array([tr_index[names[j]] for j in keep], dtype=np.int64)
    return (np.asarray(X_tr[orig])[:, :EMBER], np.asarray(X[keep])[:, :EMBER],
            len(names) - len(keep))


def main() -> None:
    parser = ArgumentParser(description="The features observed edits raised and lowered.")
    parser.add_argument("--features", type=Path, required=True, help="2-features/sums.")
    parser.add_argument("--detectors", type=Path, required=True, help="4-detectors/.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--retraining", default="retraining-t4",
                        help="The retraining run whose rounds' edits are read.")
    parser.add_argument("--toolkit", action="store_true", help="Also the toolkit's outputs.")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    names = json.loads((args.features / "manifest.json").read_text())["feature_names"][:EMBER]
    dirs = sorted(args.detectors.glob(f"{args.retraining}/round-*/steps/*"))
    if not dirs:
        raise RuntimeError(f"No stored edits under {args.detectors}/{args.retraining}.")
    raised = np.zeros(EMBER, dtype=bool)
    lowered = np.zeros(EMBER, dtype=bool)
    counts: dict[str, dict[str, int]] = {"adaptive": {"edits": 0, "directories": len(dirs)}}
    for d in dirs:
        D = step_deltas(d, args.features, names)
        r, low = observed_moves(np.zeros_like(D), D)
        raised |= r
        lowered |= low
        counts["adaptive"]["edits"] += len(D)
    print(f"adaptive: {counts['adaptive']['edits']} edits of {len(dirs)} rounds; "
          f"{raised.sum()} raised, {lowered.sum()} lowered", flush=True)
    if args.toolkit:
        X_tr, meta = load_features(args.features, "tr")
        tr_index = {n: i for i, n in enumerate(meta["name"].to_list())}
        o, e, missing = _pairs(args.detectors / "material" / args.features.name, tr_index, X_tr)
        r, low = observed_moves(o, e)
        raised |= r
        lowered |= low
        counts["toolkit"] = {"rows": len(o), "not_in_training_split": missing}
        print(f"toolkit: {len(o)} rows ({missing} without an original); so far {raised.sum()} "
              f"raised, {lowered.sum()} lowered", flush=True)
    report = {"raised": [names[j] for j in np.flatnonzero(raised)],
              "lowered": [names[j] for j in np.flatnonzero(lowered)],
              "num_raised": int(raised.sum()), "num_lowered": int(lowered.sum()),
              "num_never": int((~raised & ~lowered).sum()), "sources": counts}
    (args.out / "moves.json").write_text(json.dumps(report, indent=2))
    print(f"{report['num_raised']} raised, {report['num_lowered']} lowered, "
          f"{report['num_never']} never moved, of {EMBER}.")


if __name__ == "__main__":
    main()

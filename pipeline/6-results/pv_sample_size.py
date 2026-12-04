"""
PV's kept features against the number of attacked training malware it observes (register 4.2, protocol item (17)).

FOR ACADEMIC SECURITY RESEARCH ONLY. Reads the stored outputs of the toolkit attacks on our own training malware.

Gimenez et al.'s perturbation-vector (PV) selection drops a feature once any observed attack output lowers it and keeps
the rest. This step measures how many features it keeps as the sample grows, on the material the defenses learn from
(4-detectors/material/sums: valid outputs only), with the same feature set and tolerance as pv_hole.py:

    (1) the curve: n training malware drawn at random (without replacement), every output of each drawn file observed,
        `--draws` draws per size; and the same over n outputs drawn at random, to place Gimenez et al.'s ~1,033 vectors
        and the pilot's ~3,183 on the axis;
    (2) a model of the curve: a feature lowered by the outputs of m_j of the N files survives a draw of n files with
        probability C(N - m_j, n) / C(N, n), so the expected kept count is the sum of these over the features;
    (3) per feature group, the mean kept count at each size (which groups go first).

Outputs, in `{outdir}/`:
    curve.csv     unit (files or outputs), n, draws, mean, sd, min, max, q05, q95 of the kept count; and, for files,
                  the model's expected kept count
    groups.csv    unit "files": group, n, mean kept count of the group's features (and the group's size)
    report.json   N, outputs, features, kept on everything, per-size summaries, the largest gap between curve and model
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import polars as pl

from provexp.attacks.toolkit import adv_deltas
from provexp.data.tabular import load_manifest

__all__ = ["expected_kept", "kept_counts"]

FILE_SIZES = (10, 25, 50, 100, 200, 400, 700, 1000, 1500, 2000, 3000, 5000, 7000, 10000)
OUTPUT_SIZES = (50, 100, 250, 500, 1033, 2000, 3183, 5000, 10000, 20000, 40000)


################################################################################
# The curve and its model
################################################################################


def kept_counts(lowered: npt.NDArray[np.bool_], n: int, draws: int, rng: np.random.Generator) -> npt.NDArray[np.int64]:
    """Features no row of a random n-row subset lowers, for `draws` subsets drawn without replacement.

    Args:
        lowered: (rows, features) whether each row (a file or an output) lowers each feature.
        n: Rows per draw; at most the number of rows.
        draws: Number of draws; a single draw when n is all the rows.
        rng: The random generator.

    Returns:
        The kept count of each draw.
    """
    rows = lowered.shape[0]
    if not 0 < n <= rows:
        raise ValueError(f"n must lie in [1, {rows}], got {n}.")
    if n == rows:
        return np.array([int((~lowered.any(axis=0)).sum())], dtype=np.int64)
    out = np.empty(draws, dtype=np.int64)
    for d in range(draws):
        pick = rng.choice(rows, size=n, replace=False)
        out[d] = int((~lowered[pick].any(axis=0)).sum())
    return out


def expected_kept(m: npt.NDArray[np.int64], total: int, n: int) -> float:
    """Expected kept count over a draw of n of `total` files, feature j lowered by m[j] of them: sum C(N-m, n)/C(N, n)."""
    if not 0 < n <= total:
        raise ValueError(f"n must lie in [1, {total}], got {n}.")

    def log_choose(a: int, b: int) -> float:
        return math.lgamma(a + 1) - math.lgamma(b + 1) - math.lgamma(a - b + 1)

    base = log_choose(total, n)
    return float(sum(math.exp(log_choose(total - int(mj), n) - base) for mj in m if total - int(mj) >= n))


################################################################################
# Main
################################################################################


def _summary(unit: str, n: int, kept: npt.NDArray[np.int64]) -> dict[str, Any]:
    """One row of curve.csv."""
    return {"unit": unit, "n": n, "draws": int(kept.size), "mean": float(kept.mean()),
            "sd": float(kept.std(ddof=1)) if kept.size > 1 else 0.0, "min": int(kept.min()), "max": int(kept.max()),
            "q05": float(np.quantile(kept, 0.05)), "q95": float(np.quantile(kept, 0.95))}


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--adv_dir", type=Path, required=True, help="The defenses' material (4-detectors/material/sums).")
    parser.add_argument("--adv_features", type=Path, required=True, help="The sums feature store (2-features/sums).")
    parser.add_argument("--exclude", type=Path, required=True,
                        help="Feature names left out, one per line (3-directions/loose/reencoded.neutralize.txt): "
                             "PV selects among EMBER's features, as pv_hole.py does.")
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--draws", type=int, default=200, help="Random draws per size.")
    parser.add_argument("--tol", type=float, default=1e-6, help="A change below -tol counts as lowering (pv_hole.py).")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    if args.draws < 2:
        raise ValueError(f"--draws must be at least 2, got {args.draws}.")
    args.outdir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    excluded = set(args.exclude.read_text().splitlines()) - {""}
    names = [n for n in load_manifest(args.adv_features)["feature_names"] if n not in excluded]
    files = pl.read_parquet(args.adv_dir / "files.parquet")
    attacks = sorted(files["attack"].unique().to_list())
    # adv_deltas keeps files.parquet's row order, filtered to `attacks` (all of them here).
    deltas = adv_deltas(args.adv_dir, args.adv_features, attacks, names)
    lowered_out = deltas < -args.tol
    del deltas
    file_of = files["name"].to_numpy()
    uniq, inverse = np.unique(file_of, return_inverse=True)
    lowered_file = np.zeros((uniq.size, len(names)), dtype=bool)
    np.logical_or.at(lowered_file, inverse, lowered_out)
    total = int(uniq.size)
    m = lowered_file.sum(axis=0).astype(np.int64)
    kept_all = int((m == 0).sum())
    if kept_all != int((~lowered_out.any(axis=0)).sum()):
        raise RuntimeError("The per-file union disagrees with the per-output selection.")
    print(f"{lowered_out.shape[0]} outputs of {total} files, {len(names)} features; PV keeps {kept_all} on all of them",
          flush=True)

    rows: list[dict[str, Any]] = []
    group_rows: list[dict[str, Any]] = []
    group = np.array([n.split(":", 1)[0] for n in names])
    groups = sorted(set(group.tolist()))
    # NOTE: some training malware have no valid output, so the largest size is every file that has one.
    for n in [k for k in FILE_SIZES if k < total] + [total]:
        kept = np.empty(args.draws if n < total else 1, dtype=np.int64)
        per_group = np.zeros((kept.size, len(groups)), dtype=np.int64)
        for d in range(kept.size):
            pick = rng.choice(total, size=n, replace=False) if n < total else np.arange(total)
            survives = ~lowered_file[pick].any(axis=0)
            kept[d] = int(survives.sum())
            for g, name in enumerate(groups):
                per_group[d, g] = int(survives[group == name].sum())
        row = _summary("files", n, kept)
        row["model"] = expected_kept(m, total, n)
        rows.append(row)
        for g, name in enumerate(groups):
            group_rows.append({"group": name, "size": int((group == name).sum()), "n": n,
                               "mean_kept": float(per_group[:, g].mean())})
        print(f"files {n:>6}: kept {row['mean']:.1f} (sd {row['sd']:.1f}), model {row['model']:.1f}", flush=True)
    for n in [k for k in OUTPUT_SIZES if k < lowered_out.shape[0]] + [int(lowered_out.shape[0])]:
        kept = kept_counts(lowered_out, n, args.draws, rng)
        rows.append(_summary("outputs", n, kept))
        print(f"outputs {n:>6}: kept {rows[-1]['mean']:.1f} (sd {rows[-1]['sd']:.1f})", flush=True)

    curve = pl.DataFrame(rows)
    curve.write_csv(args.outdir / "curve.csv")
    pl.DataFrame(group_rows).write_csv(args.outdir / "groups.csv")
    by_files = curve.filter(pl.col("unit") == "files")
    report = {"files": total, "outputs": int(lowered_out.shape[0]), "features": len(names), "kept_all": kept_all,
              "attacks": attacks, "draws": args.draws, "seed": args.seed, "tol": args.tol,
              "max_abs_gap_curve_model": float(np.abs(by_files["mean"].to_numpy() - by_files["model"].to_numpy()).max()),
              "never_lowered": kept_all, "lowered_by_one_file": int((m == 1).sum()),
              "lowered_by_at_most_10_files": int(((m >= 1) & (m <= 10)).sum()),
              "curve": rows}
    (args.outdir / "report.json").write_text(json.dumps(report, indent=1))
    print(f"Done. Outputs: {args.outdir.as_posix()}/", flush=True)


if __name__ == "__main__":
    main()

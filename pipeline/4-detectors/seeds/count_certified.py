"""
Detected and certified test malware for each model of 4-detectors/seeds, per table: the mean and
the standard deviation over the seeds, at 1% and 0.1% FPR.

A file is certified when the detector detects it and it is in the population of the detector's
table: `in_population_fill` for `fill-exports`, `in_population_fill_image` (too large an image
admitted) for `fill-exports-image`. Thresholds come from the validation goodware.

Output, `{out}` (json): one row per model and rate, and the summary per table and rate.

Usage:
    python pipeline/4-detectors/seeds/count_certified.py \
        --models artifacts/scaleup/4-detectors/seeds \
        --population artifacts/scaleup/1-audit/population/all/files.parquet \
        --out artifacts/scaleup/4-detectors/seeds/table.json
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
from typing import Any

import polars as pl

from provexp.detectors import model_threshold

POPULATIONS = {
    "fill-exports": "in_population_fill",
    "fill-exports-image": "in_population_fill_image",
}
RATES = (0.01, 0.001)


################################################################################
# Main
################################################################################


def count(model_dir: Path, population: pl.DataFrame, column: str) -> list[dict[str, Any]]:
    """One model's counts at each false-positive rate."""
    malware = pl.read_parquet(model_dir / "ts_predictions.parquet").filter(pl.col("label") == 1)
    joined = malware.join(population.select("name", column), on="name", how="left")
    if joined[column].null_count():
        raise RuntimeError(f"{joined[column].null_count()} test malware have no population check.")
    rows = []
    for fpr in RATES:
        detected = joined.filter(pl.col("prob") > model_threshold(model_dir, fpr, "vl"))
        rows.append({"model": model_dir.name, "fpr": fpr, "malware": joined.height,
                     "detected": detected.height, "certified": int(detected[column].sum())})
    return rows


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--population", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    population = pl.read_parquet(args.population)
    rows: list[dict[str, Any]] = []
    for table, column in POPULATIONS.items():
        for model_dir in sorted(args.models.glob(f"{table}-seed*")):
            rows += [{"table": table, **r} for r in count(model_dir, population, column)]
    share = [(100 * pl.col(c) / pl.col("malware")).alias(f"{c}_pct") for c in ("detected", "certified")]
    frame = pl.DataFrame(rows).with_columns(share)
    values = ("detected", "certified", "detected_pct", "certified_pct")
    summary = frame.group_by("table", "fpr", maintain_order=True).agg(
        pl.len().alias("models"),
        *[pl.col(v).mean().alias(f"{v}_mean") for v in values],
        *[pl.col(v).std().alias(f"{v}_sd") for v in values],
    )
    args.out.write_text(json.dumps({"rows": frame.to_dicts(), "summary": summary.to_dicts()}, indent=1))
    print(json.dumps(summary.to_dicts(), indent=1))


if __name__ == "__main__":
    main()

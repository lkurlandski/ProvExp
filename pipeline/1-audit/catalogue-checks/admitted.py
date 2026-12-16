"""
The test malware that only dropping the clause on too large an image admits to the fill population
(`in_population_fill_image` and not `in_population_fill`), copied into a file store of their own,
so that the catalogue check (`--image`) can run on them.

Outputs, in `{outdir}/`: files.parquet (the clauses of population_clauses.py), files.sqlite.

Usage:
    python pipeline/1-audit/catalogue-checks/admitted.py \
        --clauses artifacts/scaleup/1-audit/population/all/files.parquet \
        --db $EMBER2024_DATA/ts --outdir artifacts/scaleup/1-audit/catalogue-image/admitted
"""

from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path

import polars as pl

from provexp.data.filestore import build_store


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--clauses", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()
    files = pl.read_parquet(args.clauses).filter(
        pl.col("in_population_fill_image") & ~pl.col("in_population_fill"))
    # In random order, so that the first N files are a sample.
    files = files.sort("name").sample(fraction=1.0, shuffle=True, seed=0)
    args.outdir.mkdir(parents=True, exist_ok=True)
    names = files["name"].to_list()
    n = build_store(args.outdir / "files.sqlite", [(names, args.db)], args.workers)
    if n != files.height:
        raise RuntimeError(f"The store holds {n} files, the list {files.height}.")
    files.write_parquet(args.outdir / "files.parquet")
    print(f"{n} files in {args.outdir}/files.sqlite")
    print(files["category_loose"].value_counts().rows())


if __name__ == "__main__":
    main()

"""
The files of the sequence check (docs/evaluation-plan.md, The sequence check), copied into a file store of their own:
from the incomplete test malware a detector certifies, every file whose export directory ends past the end of the file,
and a random sample of the others. The list is in random order, so its first N files are a sample of it.

Outputs, in `{outdir}/`:
    files.parquet   name, group ("export" or "random"), length, missing (the section data past the end, in bytes)
    files.sqlite    the files (provexp.data.filestore)

With `--base` (option B for the image size): an earlier sample's files that are still in the population, and every
incomplete file that only admitting too large an image brings in (group "admitted").

With `--past_sections N` (decision 34): instead, N random incomplete malware whose table points past the last section,
the parser dropping it, near enough for an added section to supply it (`instances.MAX_SPAN`; group "past"). -1: all.

Usage:
    python pipeline/1-audit/fill-sequences/sample.py \
        --clauses artifacts/scaleup/1-audit/population/detected-monotone-sums-fill/clauses/files.parquet \
        --db $EMBER2024_DATA/ts --outdir artifacts/scaleup/1-audit/fill-sequences
"""

from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path

import polars as pl

from provexp.data.filestore import build_store
from provexp.featuresets.ember2024.instances import MAX_SPAN


def draw(clauses: pl.DataFrame, num_random: int, seed: int) -> pl.DataFrame:
    """
    The check's files.

    Args:
        clauses: The population check of the detected malware (population_clauses.py's files.parquet).
        num_random: The number of files drawn from those without an export directory past the end.
        seed: The seed of the draw and of the order.

    Returns:
        The columns name, group, length and missing, in random order.
    """
    d = clauses.filter((pl.col("category_loose") == "incomplete") & pl.col("in_population_fill")).sort("name")
    export = pl.col("directories_past_end").fill_null("").str.split(",").list.contains("EXPORT")
    d = d.with_columns((pl.col("max_section_end") - pl.col("length")).clip(0).alias("missing"))
    d = d.with_columns(pl.when(export).then(pl.lit("export")).otherwise(pl.lit("random")).alias("group"))
    others = d.filter(pl.col("group") == "random")
    if others.height < num_random:
        raise ValueError(f"Only {others.height} files to draw {num_random} from.")
    both = pl.concat([d.filter(pl.col("group") == "export"), others.sample(num_random, seed=seed)])
    return both.sample(fraction=1.0, shuffle=True, seed=seed).select("name", "group", "length", "missing")


def extend(base: pl.DataFrame, clauses: pl.DataFrame, seed: int) -> pl.DataFrame:
    """The files of an earlier sample still in the population with too large an image admitted, and those it admits."""
    d = clauses.filter((pl.col("category_loose") == "incomplete") & pl.col("in_population_fill_image")).sort("name")
    d = d.with_columns((pl.col("max_section_end") - pl.col("length")).clip(0).alias("missing"))
    kept = base.join(d.select("name"), on="name", how="semi")
    admitted = d.filter(~pl.col("in_population_fill")).with_columns(pl.lit("admitted").alias("group"))
    both = pl.concat([kept, admitted.select("name", "group", "length", "missing")])
    return both.sample(fraction=1.0, shuffle=True, seed=seed)


def draw_past(clauses: pl.DataFrame, num: int, seed: int) -> pl.DataFrame:
    """`num` random incomplete files (-1: all) with a table past the last section, in reach, as `draw` returns them."""
    d = clauses.filter((pl.col("category_loose") == "incomplete") & pl.col("in_population_fill_image")
                       & pl.col("table_past_sections") & (pl.col("missing_table_distance") <= MAX_SPAN)).sort("name")
    num = d.height if num < 0 else num
    if d.height < num:
        raise ValueError(f"Only {d.height} files to draw {num} from.")
    d = d.with_columns((pl.col("max_section_end") - pl.col("length")).clip(0).alias("missing"), pl.lit("past").alias("group"))
    return d.sample(num, shuffle=True, seed=seed).select("name", "group", "length", "missing")


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--clauses", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--num_random", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--base", type=Path, default=None, help="An earlier sample to extend (option B).")
    parser.add_argument("--past_sections", type=int, default=0, help="Draw N files with a table past the last section (-1: all).")
    args = parser.parse_args()
    clauses = pl.read_parquet(args.clauses)
    if args.past_sections:
        files = draw_past(clauses, args.past_sections, args.seed)
    elif args.base is None:
        files = draw(clauses, args.num_random, args.seed)
    else:
        files = extend(pl.read_parquet(args.base), clauses, args.seed)
    print(files["group"].value_counts(sort=True).rows(), flush=True)
    args.outdir.mkdir(parents=True, exist_ok=True)
    n = build_store(args.outdir / "files.sqlite", [(files["name"].to_list(), args.db)], args.workers)
    if n != files.height:
        raise RuntimeError(f"The store holds {n} files, the list {files.height}.")
    files.write_parquet(args.outdir / "files.parquet")
    print(f"{n} files in {args.outdir}/files.sqlite")


if __name__ == "__main__":
    main()

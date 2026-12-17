"""
How varied the incomplete test malware is (section 5.4): every incomplete file against equal-sized random samples of
the complete ones, whatever any detector says of them. TLSH does not recognize files that share their start and then
differ, so the files are also grouped by their first 1,024 bytes.

Output: `{out}`, a JSON report: per group, the files, the families (and the share of files with one), the largest
family's share of those, the files left after removing TLSH near-duplicates (distance below 30), the distinct starts,
and the share of the files in the largest group with one start.

Usage (about a minute on 16 workers):
    python pipeline/1-audit/population/variety.py \
        --population artifacts/scaleup/1-audit/population/all/files.parquet \
        --meta artifacts/scaleup/2-features/sums/ts/meta.parquet \
        --metadata artifacts/metadata/ember2024.parquet \
        --db $EMBER2024_DATA/ts --out artifacts/scaleup/1-audit/population/all/variety.json
"""

from __future__ import annotations

from argparse import ArgumentParser
import hashlib
import json
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import polars as pl

from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBIterator
from provexp.data.tlsh import greedy_dedup
from provexp.data.tlsh import parse_tlsh

__all__: list[str] = []

HEAD = 1024
THRESHOLD = 30


def _shard(task: tuple[Path, int, list[str]]) -> list[tuple[str, str]]:
    """The hash of the first bytes of the listed files of one shard."""
    db, shard, names = task
    wanted = set(names)
    return [(s.name, hashlib.sha256(bytes(s.data[:HEAD])).hexdigest())
            for s in SimpleDBIterator(SimpleDB(db, check=False)).iter(shard) if s.name in wanted]


def describe(files: pl.DataFrame, seed: int) -> dict[str, Any]:
    """The report's counts for one group (columns name, family, tlsh, head)."""
    families = files["family"].drop_nulls().value_counts(sort=True)
    labelled = int(families["count"].sum())
    heads = files["head"].value_counts(sort=True)
    hashed = files.sample(fraction=1.0, shuffle=True, seed=seed).filter(pl.col("tlsh") != "")
    kept = int(greedy_dedup(parse_tlsh(hashed["tlsh"].to_list()), THRESHOLD).sum())
    return {"files": files.height, "labelled": labelled / files.height, "families": families.height,
            "largest_family": families["family"][0], "largest_family_share": families["count"][0] / labelled,
            "without_near_duplicates": kept + files.height - hashed.height,
            "starts": heads.height, "largest_start_share": heads["count"][0] / files.height}


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--population", type=Path, required=True, help="population/all/files.parquet (ALL=1).")
    parser.add_argument("--meta", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, required=True, help="The release's metadata (family).")
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=5, help="Random samples of the complete files.")
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    files = (pl.read_parquet(args.population).select("name", "category_loose")
             .filter(pl.col("category_loose").is_in(["incomplete", "population"]))
             .join(pl.read_parquet(args.meta).select("name", "tlsh", "shard"), on="name", how="left")
             .join(pl.read_parquet(args.metadata).select("name", "family"), on="name", how="left").sort("name"))
    shards = {int(k[0]): g["name"].to_list() for k, g in files.group_by("shard")}
    with get_context("spawn").Pool(args.workers) as pool:
        heads = [r for part in pool.imap_unordered(_shard, [(args.db, k, v) for k, v in shards.items()]) for r in part]
    files = files.join(pl.DataFrame(heads, schema=["name", "head"], orient="row"), on="name").sort("name")
    incomplete = files.filter(pl.col("category_loose") == "incomplete")
    complete = files.filter(pl.col("category_loose") == "population")
    report = {"incomplete": describe(incomplete, 0), "complete_files": complete.height,
              "complete": [describe(complete.sample(incomplete.height, seed=s), s) for s in range(args.samples)]}
    args.out.write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()

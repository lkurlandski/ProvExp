"""
Exploratory: the population variants of the closure options, per file.

    fill      precondition(..., fill=True)
    fill_a    the same with the declared extent (RVA + Size) of the import and export directories
              not counted as locating (option a)
    imp_past, exp_past        the directory's data starts at or past the end (FILL_APPEAR's case)
    imp_head_cut, exp_head_cut the directory starts inside but its first descriptor (20 bytes) or
              header (40 bytes) runs past the end
    outside / outside_a       the kinds that keep the file out under each

Exploratory (docs/evidence/closure-options.md), not a pipeline step. Run from the repository root
(2026-12-14: the 15,546 incomplete detected test malware, 528 shards, 3 min on 16 workers):
    PYTHONHASHSEED=0 env/bin/python docs/evidence/closure-options/variants.py \
        --files artifacts/scaleup/1-audit/population/detected-monotone-sums/clauses/files.parquet \
        --out artifacts/scaleup/1-audit/closure-options/variants-detected.parquet
"""

from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
from multiprocessing import get_context
from pathlib import Path
import sys
from typing import Any
import warnings

import pefile
import polars as pl
from tqdm import tqdm

from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBIterator
from provexp.featuresets.ember2024.catalogue import FILL_PAST_END
from provexp.featuresets.ember2024.catalogue import LOOSE_PAST_END_KINDS
from provexp.featuresets.ember2024.catalogue import plain_layout
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.features import rva_ranges

ALLOWED = set(FILL_PAST_END) | set(LOOSE_PAST_END_KINDS)
HEAD = {0: 40, 1: 20}


def row(z: bytes, extractor: PEFeatureExtractor) -> dict[str, Any]:
    n = len(z)
    try:
        pe = pefile.PE(data=z)
    except (pefile.PEFormatError, AttributeError):
        return {"parses": False}
    table = extractor.item_table(z)
    dirs = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    extent: dict[int, tuple[tuple[int, int], ...]] = {}
    out: dict[str, Any] = {"parses": True, "plain": plain_layout(pe), "length": n}
    for i, tag in ((0, "exp"), (1, "imp")):
        d = dirs[i] if len(dirs) > i else None
        r = rva_ranges(pe, d.VirtualAddress, d.Size) if d is not None and d.VirtualAddress else ()
        extent[i] = r
        lo = r[0][0] if r else None
        out[f"{tag}_past"] = lo is not None and lo >= n
        out[f"{tag}_head_cut"] = lo is not None and lo < n < lo + HEAD[i]
        out[f"{tag}_extent_past"] = bool(r) and r[0][1] > n
    outside, outside_a = set(), set()
    for item in table.items:
        if (item.group, item.kind) in ALLOWED:
            continue
        key = f"{item.group}:{item.kind}"
        if any(hi > n for _, hi in item.locating):
            outside.add(key)
            skip = {"imports": set(extent[1]), "exports": set(extent[0])}.get(item.group, set())
            if any(hi > n for lo, hi in item.locating if (lo, hi) not in skip):
                outside_a.add(key)
    out["outside"] = sorted(outside)
    out["outside_a"] = sorted(outside_a)
    out["fill"] = out["plain"] and not outside
    out["fill_a"] = out["plain"] and not outside_a
    return out


def _shard(args: tuple[Path, int, list[str]]) -> list[dict[str, Any]]:
    warnings.filterwarnings("ignore")
    db, shard, names = args
    wanted = set(names)
    extractor = fix_quirks(PEFeatureExtractor())
    rows = []
    for sample in SimpleDBIterator(SimpleDB(db, check=False)).iter(shard):
        if sample.name in wanted:
            rows.append({"name": sample.name, **row(bytes(sample.data), extractor)})
    return rows


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--db", type=Path, default=Path("/shared/datasets/EMBER-2024/data/ts"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--category", default="incomplete")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()
    files = pl.read_parquet(args.files).filter(pl.col("category_loose") == args.category)
    wanted = set(files["name"].to_list())
    db = SimpleDB(args.db, check=False)
    by_shard: dict[int, list[str]] = defaultdict(list)
    for shard in range(db.num_shards):
        for name in db.get_size_df(shard)["name"].tolist():
            if name in wanted:
                by_shard[shard].append(name)
    tasks = [(args.db, s, v) for s, v in sorted(by_shard.items())]
    if args.limit:
        tasks = tasks[: args.limit]
    print(f"{len(wanted)} files in {len(by_shard)} shards; running {len(tasks)} shards", flush=True)
    rows: list[dict[str, Any]] = []
    with get_context("forkserver").Pool(args.workers) as pool:
        for r in tqdm(pool.imap_unordered(_shard, tasks), total=len(tasks), mininterval=30,
                      file=sys.stdout):
            rows += r
    pl.DataFrame(rows, infer_schema_length=None).write_parquet(args.out)
    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()

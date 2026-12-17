"""
The incomplete malware the adaptive attack runs on: files a detector certifies whose headers locate content past their
end.

The audit set's certified incomplete files, all of them, and `--num_files` more from the rest of the test malware,
chosen so that the attack's fills apply and the files differ from each other: an import or export table lies past the
end where a file of at most 4 MB reaches it; no two files share their first 1,024 bytes (many incomplete files do and
then differ, and TLSH does not recognize them); and no two are TLSH near-duplicates (distance below 30).

Outputs: `{out}`, a parquet with name, label, group ("audit" or "added"), in random order.

Usage:
    python pipeline/5-attacks/incomplete/incomplete_sample.py \
        --model_dir artifacts/scaleup/4-detectors/seeds/fill-exports-image-seed0 \
        --population artifacts/scaleup/1-audit/population/all/files.parquet \
        --meta artifacts/scaleup/2-features/sums/ts/meta.parquet \
        --audit artifacts/scaleup/2-features/files/ts.parquet \
        --db $EMBER2024_DATA/ts --out artifacts/scaleup/5-attacks/incomplete/files.parquet
"""

from __future__ import annotations

from argparse import ArgumentParser
import hashlib
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import pefile
import polars as pl

from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBIterator
from provexp.data.tlsh import greedy_dedup
from provexp.data.tlsh import parse_tlsh
from provexp.detectors import MAX_LENGTH
from provexp.detectors import model_threshold
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY
from provexp.featuresets.ember2024.fill import past_end_slots

__all__: list[str] = []

HEAD = 1024


################################################################################
# Reading the files
################################################################################


def _shard(task: tuple[Path, int, list[str]]) -> list[dict[str, Any]]:
    """The first bytes' hash of the listed files of one shard, and whether a fill can reach a table of theirs."""
    db, shard, names = task
    wanted = set(names)
    rows = []
    for sample in SimpleDBIterator(SimpleDB(db, check=False)).iter(shard):
        if sample.name not in wanted:
            continue
        data = bytes(sample.data)
        slots = past_end_slots(pefile.PE(data=data, fast_load=True), len(data), (EXPORT_ENTRY, IMPORT_ENTRY),
                               outside_sections=True)
        rows.append({"name": sample.name, "head": hashlib.sha256(data[:HEAD]).hexdigest(),
                     "reachable": any(s.offset < MAX_LENGTH - HEAD for s in slots)})
    return rows


################################################################################
# Main
################################################################################


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--model_dir", type=Path, required=True, help="The detector that certifies the files.")
    parser.add_argument("--population", type=Path, required=True, help="1-audit/population/all/files.parquet.")
    parser.add_argument("--meta", type=Path, required=True, help="The test split's metadata (tlsh, shard).")
    parser.add_argument("--audit", type=Path, required=True, help="The evaluation set's list.")
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--num_files", type=int, default=300, help="Files added to the audit set's.")
    parser.add_argument("--fpr", type=float, default=0.01)
    parser.add_argument("--threshold", type=int, default=30)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    tau = model_threshold(args.model_dir, args.fpr, "vl")
    detected = (pl.read_parquet(args.model_dir / "ts_predictions.parquet")
                .filter((pl.col("label") == 1) & (pl.col("prob") > tau)).select("name"))
    files = (pl.read_parquet(args.population)
             .filter((pl.col("category_loose") == "incomplete") & pl.col("in_population_fill_image"))
             .select("name").join(detected, on="name", how="semi")
             .join(pl.read_parquet(args.meta).select("name", "tlsh", "shard"), on="name", how="left").sort("name"))
    shards = {int(k[0]): g["name"].to_list() for k, g in files.group_by("shard")}
    with get_context("spawn").Pool(args.workers) as pool:
        rows = [r for part in pool.imap_unordered(_shard, [(args.db, k, v) for k, v in shards.items()]) for r in part]
    if len(rows) != files.height:
        raise RuntimeError(f"Read {len(rows)} of the {files.height} certified incomplete files.")
    audit = pl.read_parquet(args.audit)["name"].to_list()
    files = files.join(pl.DataFrame(rows), on="name").sort("name").sample(fraction=1.0, shuffle=True, seed=args.seed)
    files = files.with_columns(pl.when(pl.col("name").is_in(audit)).then(pl.lit("audit")).otherwise(pl.lit("added"))
                               .alias("group"))

    base = files.filter(pl.col("group") == "audit")
    rest = files.filter((pl.col("group") == "added") & pl.col("reachable") & ~pl.col("head").is_in(base["head"].implode()))
    rest = rest.unique("head", keep="first", maintain_order=True)
    both = pl.concat([base, rest])
    kept = pl.Series(greedy_dedup(parse_tlsh(both["tlsh"].to_list()), args.threshold))
    rest = both.filter(kept & (pl.col("group") == "added"))
    if rest.height < args.num_files:
        raise ValueError(f"Only {rest.height} files to draw {args.num_files} from.")
    out = pl.concat([base, rest.head(args.num_files)]).sample(fraction=1.0, shuffle=True, seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out.select("name", pl.lit(1, pl.Int64).alias("label"), "group").write_parquet(args.out)
    print(f"{files.height} certified incomplete files; {rest.height} others qualify. Kept {base.height} of the audit set "
          f"({int(base['reachable'].sum())} with a table a fill reaches) and {args.num_files} more: {args.out}")


if __name__ == "__main__":
    main()

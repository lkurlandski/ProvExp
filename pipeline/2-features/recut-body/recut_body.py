"""
Bring a sums store made before decisions 31 and 32 up to date, in place: recompute the body columns (`body_histogram`,
`body_byteentropy`, `body_strings`) of the files whose body regions the decisions moved (`sums.body_layout`). Those are
files whose section data starts below SizeOfHeaders (UPX's output): it used to be cut at SizeOfHeaders, and is now cut
where the section table ends (31). And files with a section that starts at no multiple of 512, which now claims and
counts its data from there and not from the multiple below (32).

A store that already had the first version of this update (`EARLIER_PATCH`) is compared with that version's layout.

Every file of the store is read, and each row is checked:
    - its body regions under the old layout (kept here) and the package's. Where they are equal the body sums are too, so
      the row is left alone. One such row in `--sample` is extracted again and must equal the store;
    - where they differ, the row is extracted again. Its other columns must equal the store, and its body columns are
      the update.
A mismatch stops the step before anything is written. Without `--apply`, nothing is written.

Outputs: the changed rows of `{split}/X.npy`; `{store}/patches/body_declared_start.parquet` (split, row, name, label) and
`body_declared_start.old.npy`, the rows' previous body columns in the same order, so the patch can be undone; an entry under
`patches` in the manifest.

Usage:
    python pipeline/2-features/recut-body/recut_body.py --store artifacts/scaleup/2-features/sums --max_shards 32
"""

from __future__ import annotations

from argparse import ArgumentParser
import datetime
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any
from typing import Optional
import warnings

import numpy as np
import pefile
import polars as pl

from provexp.data.paths import EMBER2024_DATA
from provexp.data.paths import ROOT
from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBIterator
from provexp.data.tabular import FEATURES_FILE
from provexp.data.tabular import MANIFEST_FILE
from provexp.data.tabular import META_FILE
from provexp.featuresets.ember2024 import sums as sums_module
from provexp.featuresets.ember2024.features import section_data_range
from provexp.featuresets.ember2024.features import section_table_end
from provexp.featuresets.ember2024.sums import SumsFeatureExtractor
from provexp.featuresets.ember2024.sums import body_regions
from provexp.items import Range

__all__ = ["earlier_body_regions", "main", "old_body_regions"]

PATCH = "body_declared_start"
EARLIER_PATCH = "body_recut"  # the update for decisions 31 and 32 as first implemented (2026-12-21)
BODY_GROUPS = ("body_histogram", "body_byteentropy", "body_strings")

_EXTRACTOR: Optional[SumsFeatureExtractor] = None


################################################################################
# Workers
################################################################################


def old_body_regions(bytez: bytes, pe: pefile.PE) -> list[Range]:
    """The body regions before decisions 31 and 32: section data and unclaimed runs alike start at SizeOfHeaders."""
    n = len(bytez)
    floor = min(int(pe.OPTIONAL_HEADER.SizeOfHeaders), n)
    regions: list[Range] = []
    claimed: list[Range] = []
    for section in pe.sections:
        lo, hi = section_data_range(section)
        if hi > lo:
            claimed.append((lo, hi))
        if section.Misc_VirtualSize > 0:
            hi = min(hi, lo + section.Misc_VirtualSize)
        lo, hi = max(lo, floor), min(hi, n)
        if hi > lo:
            regions.append((lo, hi))
    at = floor
    for lo, hi in sorted(claimed) + [(n, n)]:
        if lo > at:
            regions.append((at, min(lo, n)))
        at = max(at, hi)
        if at >= n:
            break
    return regions


def earlier_body_regions(bytez: bytes, pe: pefile.PE) -> list[Range]:
    """The body regions after `EARLIER_PATCH`: an unaligned section's data counted from the multiple of 512 below it."""
    n = len(bytez)
    headers = min(int(pe.OPTIONAL_HEADER.SizeOfHeaders), n)
    table_end = min(section_table_end(pe), headers)
    regions: list[Range] = []
    claimed: list[Range] = []
    for section in pe.sections:
        lo, hi = section_data_range(section)
        if hi > lo:
            claimed.append((int(section.PointerToRawData), int(section.PointerToRawData + section.SizeOfRawData)))
        if section.Misc_VirtualSize > 0:
            hi = min(hi, lo + section.Misc_VirtualSize)
        lo, hi = max(lo, table_end), min(hi, n)
        if hi > lo:
            regions.append((lo, hi))
    at = min([headers] + [max(lo, table_end) for lo, _ in claimed])
    for lo, hi in sorted(claimed) + [(n, n)]:
        if lo > at:
            regions.append((at, min(lo, n)))
        at = max(at, hi)
        if at >= n:
            break
    return regions


def _init_worker() -> None:
    global _EXTRACTOR
    _EXTRACTOR = SumsFeatureExtractor()
    # thrember prints unknown pefile warnings to stdout.
    sys.stdout = open(os.devnull, "w")
    warnings.filterwarnings("ignore")


def _check_shard(task: tuple[Path, Path, int, list[tuple[int, int, str, str]], np.ndarray, int, bool]) -> dict[str, Any]:
    """
    One shard: the rows whose body regions moved, with their new body columns, and the rows that fail a check.

    Args:
        task: The split's SimpleDB and store directory, the shard, its rows (position, row, name, status), the body
            columns, `--sample`, and whether the store already has `EARLIER_PATCH`.
    """
    if _EXTRACTOR is None:
        raise RuntimeError("The worker was not initialized.")
    dbdir, store, shard, listed, body, sample, patched = task
    before = earlier_body_regions if patched else old_body_regions
    X = np.load(store / FEATURES_FILE, mmap_mode="r")
    rows = {position: (row, name, status) for position, row, name, status in listed}
    out: dict[str, Any] = {"rows": [], "body": [], "bad": [], "files": 0, "unparsed": 0, "sampled": 0}
    for position, s in enumerate(SimpleDBIterator(SimpleDB(dbdir, check=False)).iter(shard)):
        row, name, status = rows[position]
        if s.name != name:
            raise RuntimeError(f"Shard {shard}, position {position}: the store lists {name}, the database {s.name}.")
        out["files"] += 1
        if status != "ok":
            continue
        data = bytes(s.data)
        try:
            pe = pefile.PE(data=data, fast_load=True)
        except (pefile.PEFormatError, AttributeError):
            out["unparsed"] += 1  # no body regions, before or after
            continue
        moved = before(data, pe) != body_regions(data, pe)
        sampled = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16) % sample == 0
        if not moved and not sampled:
            continue
        x = np.asarray(_EXTRACTOR.feature_vector(data), dtype=np.float32)  # type: ignore[no-untyped-call]
        differs = np.flatnonzero((x != X[row]) & ~(np.isnan(x) & np.isnan(X[row])))
        if moved:
            differs = np.setdiff1d(differs, body)
            out["rows"].append(row)
            out["body"].append(x[body])
        else:
            out["sampled"] += 1
        if differs.size:
            out["bad"].append((row, name, moved, [_EXTRACTOR.feature_names[j] for j in differs[:5]]))
    return out


################################################################################
# Main
################################################################################


def _write_patch(store: Path, new: dict[str, tuple[np.ndarray, np.ndarray]], body: np.ndarray,
                 counts: dict[str, dict[str, int]]) -> None:
    """Save the rows' previous body columns, write the new ones, and record the patch in the manifest."""
    out = store / "patches"
    out.mkdir(exist_ok=True)
    listed, old = [], []
    for split, (rows, _) in new.items():
        X = np.load(store / split / FEATURES_FILE, mmap_mode="r")
        meta = pl.read_parquet(store / split / META_FILE).sort("row")[rows.tolist()]
        listed.append(meta.select(pl.lit(split).alias("split"), "row", "name", "label"))
        old.append(np.asarray(X[rows][:, body]))
    # The previous values are on disk before the first row changes.
    pl.concat(listed).write_parquet(out / f"{PATCH}.parquet")
    np.save(out / f"{PATCH}.old.npy", np.concatenate(old))
    for split, (rows, values) in new.items():
        X = np.load(store / split / FEATURES_FILE, mmap_mode="r+")
        X[np.ix_(rows, body)] = values
        X.flush()
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    manifest = json.loads((store / MANIFEST_FILE).read_text())
    manifest["sums_sha256"] = hashlib.sha256(Path(sums_module.__file__).read_bytes()).hexdigest()
    manifest.setdefault("patches", []).append({
        "name": PATCH,
        "date": datetime.datetime.now(datetime.UTC).isoformat(),
        "git_commit": commit,
        "splits": counts,
    })
    (store / MANIFEST_FILE).write_text(json.dumps(manifest, indent=2))


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--store", type=Path, required=True, help="The sums store (contains {split}/X.npy).")
    parser.add_argument("--db", type=Path, default=EMBER2024_DATA, help="Contains one SimpleDB per split.")
    parser.add_argument("--splits", type=str, nargs="+", default=["tr", "vl", "ts"])
    parser.add_argument("--sample", type=int, default=200, help="Extract one in this many unmoved rows again.")
    parser.add_argument("--max_shards", type=int, default=None, help="Only the first shards of each split (smoke test).")
    parser.add_argument("--apply", action="store_true", help="Write the store; otherwise only check.")
    parser.add_argument("--num_workers", type=int, default=16)
    args = parser.parse_args()
    if args.apply and args.max_shards is not None:
        raise ValueError("--apply needs every shard: a store patched in part mixes the two layouts.")

    manifest = json.loads((args.store / MANIFEST_FILE).read_text())
    names = SumsFeatureExtractor().feature_names
    if manifest["feature_names"] != names:
        raise RuntimeError(f"{args.store} does not hold the sums extractor's features.")
    if any(p["name"] == PATCH for p in manifest.get("patches", [])):
        raise RuntimeError(f"{args.store} already has the patch {PATCH!r}.")
    patched = any(p["name"] == EARLIER_PATCH for p in manifest.get("patches", []))
    body = np.array([j for j, n in enumerate(names) if n.split(":", 1)[0] in BODY_GROUPS])

    t0 = time.perf_counter()
    new: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    counts: dict[str, dict[str, int]] = {}
    failed = 0
    with mp.get_context("forkserver").Pool(args.num_workers, initializer=_init_worker) as pool:
        for split in args.splits:
            meta = pl.read_parquet(args.store / split / META_FILE).sort("shard", "position")
            tasks = [(args.db / split, args.store / split, int(shard), list(g.select("position", "row", "name", "status").iter_rows()), body, args.sample, patched)
                     for (shard,), g in meta.group_by("shard", maintain_order=True)][: args.max_shards]
            print(f"{split}: {len(tasks)} shards, {args.num_workers} workers", flush=True)
            results = []
            for i, r in enumerate(pool.imap_unordered(_check_shard, tasks), 1):
                results.append(r)
                for row, name, moved, columns in r["bad"]:
                    print(f"  MISMATCH {split} row {row} {name[:12]} ({'moved' if moved else 'unmoved'}): {columns}", flush=True)
                if i % 100 == 0:
                    print(f"  {i}/{len(tasks)} shards, {time.perf_counter() - t0:.0f} s", flush=True)
            rows = np.array([row for r in results for row in r["rows"]], dtype=np.int64)
            values = np.array([v for r in results for v in r["body"]], dtype=np.float32).reshape(rows.size, body.size)
            order = np.argsort(rows)
            new[split] = (rows[order], values[order])
            counts[split] = {"files": sum(r["files"] for r in results), "moved": int(rows.size),
                             "sampled_unmoved": sum(r["sampled"] for r in results),
                             "unparsed": sum(r["unparsed"] for r in results), "mismatches": sum(len(r["bad"]) for r in results)}
            failed += counts[split]["mismatches"]
            print(f"{split}: {counts[split]}", flush=True)
    if failed:
        raise RuntimeError(f"{failed} rows fail a check (above); nothing was written.")
    if args.apply:
        _write_patch(args.store, new, body, counts)
    print(f"{'Wrote' if args.apply else 'Would write'} {sum(r.size for r, _ in new.values())} rows, {body.size} columns "
          f"each, in {time.perf_counter() - t0:.0f} s.")


if __name__ == "__main__":
    main()

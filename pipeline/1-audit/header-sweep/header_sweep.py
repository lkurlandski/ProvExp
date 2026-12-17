"""
One header field written at a time, on files a detector certifies (docs/limitations-analysis.md,
element 1, part (b)): which writes leave the population, break the direction table, lower the score,
or evade?

The fields: all of the file header and the optional header, both halves of every data directory
entry, and the section headers of the first and last section (the name, which `ren` writes, aside).
The values: zero, the maximum, one unit up and one down (a unit is the alignment for sizes and
addresses that follow one), the most common value among benign training files, and, for flags, each
bit flipped. The fields that the threat model's operations already write are marked `modeled`: they
are the control, since on them the table must hold and the score must not fall.

Nothing is executed: whether a written file still runs is not tested.

Outputs, in `{outdir}/`:
    writes.parquet   one row per file and write
    fields.csv       per field: the share of the files where at least one value did each thing

Usage:
    bash pipeline/1-audit/header-sweep/run.sh
"""

from __future__ import annotations

from argparse import ArgumentParser
from multiprocessing import get_context
from pathlib import Path
import sys
import time
from typing import Any
import warnings

import lightgbm as lgb
import numpy as np
import pefile
import polars as pl
from tqdm import tqdm

from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBReader
from provexp.detectors import model_threshold
from provexp.featuresets.ember2024.catalogue import HDR_FIELDS
from provexp.featuresets.ember2024.catalogue import LOOSE_ENTRIES
from provexp.featuresets.ember2024.catalogue import passes_precondition
from provexp.featuresets.ember2024.features import HeaderFileInfo
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import field_range
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.instances import observed_signs
from provexp.featuresets.ember2024.instances import parse_pe
from provexp.featuresets.ember2024.instances import violations
from provexp.featuresets.ember2024.sums import extractor_for_table

SIGNS = {"both": "+-", "up": "+", "down": "-", "fixed": ""}
FLAGS = ("Characteristics", "DllCharacteristics")
SECTION_UNITS = {"VirtualAddress": "SectionAlignment", "SizeOfRawData": "FileAlignment",
                 "PointerToRawData": "FileAlignment"}
OPTIONAL_UNITS = {"SizeOfImage": "SectionAlignment", "AddressOfEntryPoint": "", "BaseOfCode": "SectionAlignment",
                  "SizeOfHeaders": "FileAlignment", "SizeOfCode": "FileAlignment",
                  "SizeOfInitializedData": "FileAlignment", "SizeOfUninitializedData": "FileAlignment"}
CATEGORICAL = ("Machine", "Subsystem")  # the feature is the category's index, not the field's value
EVASION_FPR = 0.01


################################################################################
# The writes
################################################################################


def _fields(structure: pefile.Structure) -> list[str]:
    """The names of a structure's fields, in order."""
    # The virtual size has three names, the last of them its own.
    return [names[-1] for names in structure.__keys__ if names]


def header_writes(z: bytes, pe: pefile.PE, typical: dict[str, int]) -> list[tuple[str, str, bool, bytes]]:
    """Every write on one file: (field, value's label, whether the threat model writes it, the file)."""
    oh = pe.OPTIONAL_HEADER
    out: list[tuple[str, str, bool, bytes]] = []

    def put(where: str, structure: pefile.Structure, field: str, unit: int, modeled: bool) -> None:
        lo, hi = field_range(structure, field)
        if hi > len(z):
            return
        bits = 8 * (hi - lo)
        now = int.from_bytes(z[lo:hi], "little")
        values = {"zero": 0, "max": (1 << bits) - 1, "up": now + unit, "down": now - unit}
        if f"{where}.{field}" in typical:
            values["benign"] = typical[f"{where}.{field}"]
        if field in FLAGS:
            values |= {f"bit{b}": now ^ (1 << b) for b in range(bits)}
        for label, value in values.items():
            if 0 <= value < 1 << bits and value != now:
                name = f"{where}.{field}" + (f".{label}" if label.startswith("bit") else "")
                out.append((name, label, modeled, z[:lo] + value.to_bytes(hi - lo, "little") + z[hi:]))

    for field in _fields(pe.FILE_HEADER):
        put("FILE_HEADER", pe.FILE_HEADER, field, 1, ("FILE_HEADER", field) in HDR_FIELDS)
    for field in _fields(oh):
        unit = int(getattr(oh, OPTIONAL_UNITS.get(field) or "", 1)) or 1
        # NOTE: the image size is modeled under option B only when it is raised (`image_instances`).
        put("OPTIONAL_HEADER", oh, field, unit,
            ("OPTIONAL_HEADER", field) in HDR_FIELDS or field == "CheckSum")
    for i, d in enumerate(oh.DATA_DIRECTORY):
        for field in ("VirtualAddress", "Size"):
            put(str(d.name).replace("IMAGE_DIRECTORY_ENTRY_", "DIRECTORY."), d, field, 1, i in LOOSE_ENTRIES)
    ends = {"SECTION.first": pe.sections[0], "SECTION.last": pe.sections[-1]} if pe.sections else {}
    for where, section in ends.items():
        for field in _fields(section):
            if field != "Name":
                unit = int(getattr(oh, SECTION_UNITS.get(field, ""), 1)) or 1
                put(where, section, field, unit, False)
    return out


def typical_values(features: Path, rows: int, seed: int) -> dict[str, int]:
    """The most common value of each header field among `rows` benign training files, from their features."""
    x = np.load(features / "tr" / "X.npy", mmap_mode="r")
    meta = pl.read_parquet(features / "tr" / "meta.parquet")
    benign = np.flatnonzero((meta["label"] == 0).to_numpy() & (meta["status"] == "ok").to_numpy())
    chosen = np.sort(np.random.default_rng(seed).choice(benign, min(rows, benign.size), replace=False))
    names = pl.read_csv(TABLE_COLUMNS["path"], infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    columns = [(i, f) for i, (g, f) in enumerate(zip(names["group"], names["name"], strict=True)) if g == "header"]
    out: dict[str, int] = {}
    for header, field in HeaderFileInfo._fields:
        if field in CATEGORICAL:
            continue
        column = next(i for i, f in columns if f == f"{header.lower()}_{field}")
        values, counts = np.unique(x[chosen, column], return_counts=True)
        out[f"{header}.{field}"] = int(values[counts.argmax()])
    return out


TABLE_COLUMNS: dict[str, Path] = {}


################################################################################
# One file
################################################################################

_W: dict[str, Any] = {}


def _init(directions: Path, model: Path, db: Path, typical: dict[str, int]) -> None:
    warnings.filterwarnings("ignore")
    d = pl.read_csv(directions, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    _W.update(sums=extractor_for_table(d["group"].to_list()), full=[SIGNS[s] for s in d["M_full_pre"].to_list()],
              merged=fix_quirks(PEFeatureExtractor()), booster=lgb.Booster(model_file=str(model)),
              reader=SimpleDBReader(SimpleDB(db, check=False)), typical=typical)


def sweep_file(name: str) -> list[dict[str, Any]]:
    """The rows of one file, the unwritten file's score in each."""
    z = bytes(_W["reader"].get(name).data)
    pe = parse_pe(z)
    if pe is None:
        raise RuntimeError(f"{name} does not parse.")
    x0 = np.asarray(_W["sums"].feature_vector(z))
    before = float(_W["booster"].predict(x0[None], num_threads=1)[0])
    rows = []
    for field, value, modeled, y in header_writes(z, pe, _W["typical"]):
        row = {"name": name, "field": field, "value": value, "modeled": modeled, "before": before}
        if parse_pe(y, fast=True) is None:
            rows.append(row | {"parses": False, "stays": False, "violations": [], "score": None})
            continue
        x = np.asarray(_W["sums"].feature_vector(y))
        bad = violations(observed_signs(x0, x), _W["full"])
        rows.append(row | {
            "parses": True, "stays": passes_precondition(_W["merged"], y, fill=True, image=True),
            "violations": [_W["sums"].feature_names[i] + s for i, s, _ in bad],
            "score": float(_W["booster"].predict(x[None], num_threads=1)[0])})
    return rows


################################################################################
# Main
################################################################################


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--population", type=Path, required=True, help="population_clauses.py's files.parquet.")
    parser.add_argument("--model_dir", type=Path, required=True)
    parser.add_argument("--directions", type=Path, required=True)
    parser.add_argument("--features", type=Path, required=True, help="The sums features (tr: the benign values).")
    parser.add_argument("--feature_table", type=Path, required=True, help="A table listing those features' columns.")
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--n", type=int, default=100, help="Files, half of them incomplete.")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    tau = model_threshold(args.model_dir, EVASION_FPR, "vl")
    scores = pl.read_parquet(args.model_dir / "ts_predictions.parquet")
    detected = scores.filter((pl.col("label") == 1) & (pl.col("prob") > tau))
    files = pl.read_parquet(args.population).filter(pl.col("in_population_fill_image"))
    files = files.join(detected.select("name"), on="name", how="semi").sort("name")
    incomplete = pl.col("category_loose") == "incomplete"
    names: list[str] = []
    for part, k in ((files.filter(incomplete), args.n // 2), (files.filter(~incomplete), args.n - args.n // 2)):
        names += part.sample(k, seed=args.seed)["name"].to_list()
    TABLE_COLUMNS["path"] = args.feature_table
    typical = typical_values(args.features, 50_000, args.seed)
    print(f"{files.height} certified files, {len(names)} drawn; threshold {tau:.4f}; benign values {typical}", flush=True)

    t0 = time.perf_counter()
    rows: list[dict[str, Any]] = []
    initargs = (args.directions, args.model_dir / "model.txt", args.db, typical)
    with get_context("forkserver").Pool(args.workers, _init, initargs) as pool:
        for r in tqdm(pool.imap_unordered(sweep_file, names), total=len(names), mininterval=10, file=sys.stdout):
            rows += r
    args.outdir.mkdir(parents=True, exist_ok=True)
    out = pl.DataFrame(rows, infer_schema_length=None, schema_overrides={"violations": pl.List(pl.String)})
    ok = pl.col("parses")
    out = out.with_columns(
        broke=ok & (pl.col("violations").list.len() > 0),
        fell=ok & (pl.col("score") < pl.col("before") * (1 - 1e-9)),
        evaded=ok & (pl.col("score") <= tau),
    )
    out.write_parquet(args.outdir / "writes.parquet")
    per_file = out.group_by("field", "modeled", "name").agg(
        no_parse=(~ok).any(), left=(ok & ~pl.col("stays")).any(), broke=pl.col("broke").any(),
        fell=pl.col("fell").any(), evaded=pl.col("evaded").any(), drop=(pl.col("before") - pl.col("score")).max())
    flags = ("no_parse", "left", "broke", "fell", "evaded")
    fields = per_file.group_by("field", "modeled").agg(
        pl.len().alias("files"), *[(pl.col(c).mean() * 100).round(1) for c in flags],
        pl.col("drop").max().round(4).alias("largest_drop")).sort("evaded", "fell", "field", descending=[True, True, False])
    fields.write_csv(args.outdir / "fields.csv")
    control = out.filter(pl.col("modeled"))
    print(f"{out.height} writes on {len(names)} files in {time.perf_counter() - t0:.0f} s. Control (modeled fields): "
          f"{control.height} writes, {control['broke'].sum()} broke the table, {control['fell'].sum()} scored lower, "
          f"{(control['parses'] & ~control['stays']).sum()} left.")


if __name__ == "__main__":
    main()

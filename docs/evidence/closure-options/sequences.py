"""
Exploratory: option (c)'s claim on two-step sequences through intermediates outside the fill
population. From each incomplete fill-population file z, a first step that leaves the population
(an append of an import or export table cut inside its last string, or of the whole table; an added
section holding a cut table), then every catalogue operation on the intermediate y, plus an append
that completes the cut table. Compared:
    per-step: y -> w against the second operation's column (closure failing shows here)
    net:      z -> w against the union of both operations' columns ((c)'s claim)

Exploratory (docs/evidence/closure-options.md), not a pipeline step: it imports the catalogue
check's script. Run from the repository root (2026-12-14: 123 files, 3 min on 16 workers):
    PYTHONHASHSEED=0 env/bin/python docs/evidence/closure-options/sequences.py \
        --files artifacts/scaleup/1-audit/population/files.parquet \
        --table artifacts/scaleup/3-directions/fill/directions_sums.csv \
        --out artifacts/scaleup/1-audit/closure-options/sequences.parquet
"""

from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import json
from multiprocessing import get_context
from pathlib import Path
import sys
from typing import Any
import warnings

import numpy as np
import pefile
import polars as pl
from tqdm import tqdm

sys.path.insert(0, "pipeline/1-audit/catalogue-checks")
import provexp.featuresets.ember2024.instances as cc  # noqa: E402

from provexp.data.simpledb import SimpleDB  # noqa: E402
from provexp.data.simpledb import SimpleDBReader  # noqa: E402
from provexp.featuresets.ember2024.catalogue import passes_precondition  # noqa: E402
from provexp.featuresets.ember2024.edits import DATA_CHARACTERISTICS  # noqa: E402
from provexp.featuresets.ember2024.edits import add_section  # noqa: E402
from provexp.featuresets.ember2024.catalogue import write_section  # noqa: E402
from provexp.featuresets.ember2024.features import PEFeatureExtractor  # noqa: E402
from provexp.featuresets.ember2024.features import fix_quirks  # noqa: E402
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY  # noqa: E402
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY  # noqa: E402
from provexp.featuresets.ember2024.fill import append_fill  # noqa: E402
from provexp.featuresets.ember2024.fill import export_blob  # noqa: E402
from provexp.featuresets.ember2024.fill import import_blob  # noqa: E402
from provexp.featuresets.ember2024.fill import past_end_slots  # noqa: E402
from provexp.featuresets.ember2024.sums import SumsFeatureExtractor  # noqa: E402
from provexp.featuresets.ember2024.sums import extractor_for_table  # noqa: E402

MAX = 64 << 20
_W: dict[str, Any] = {}


def _init(db: str, table: str) -> None:
    warnings.filterwarnings("ignore")
    reader = SimpleDBReader(SimpleDB(Path(db), check=False))
    d = pl.read_csv(table, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    sums = extractor_for_table(d["group"].to_list())
    cols = {op: [s or "" for s in d[f"op_{op}_pre"].to_list()] for op in cc.LOOSE_OPS}
    _W.update(read=lambda n: bytes(reader.get(n).data), sums=sums, cols=cols,
              merged=fix_quirks(PEFeatureExtractor()))


def first_steps(z: bytes, pe: pefile.PE) -> list[tuple[str, str, bytes, bytes]]:
    """(op, label, y, the rest of the blob that completes it) for each reachable slot."""
    out = []
    thunk = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
    target = pe.sections[0].VirtualAddress if pe.sections else 0x1000
    fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
    probe = write_section(z, b".pvf", b"\x00", DATA_CHARACTERISTICS, False)
    for slot in past_end_slots(pe, len(z), (EXPORT_ENTRY, IMPORT_ENTRY)):
        name = "imports" if slot.entry == IMPORT_ENTRY else "exports"
        if slot.entry == IMPORT_ENTRY:
            functions: list[bytes | int] = [b"GetProcAddress", b"LoadLibraryA"]
            blob = import_blob(slot.rva, [(b"kernel32.dll", functions)], thunk)
            last = b"kernel32.dll"
        else:
            blob = export_blob(slot.rva, b"module.dll", [b"Run", b"Zlast"], [], target)
            last = b"Zlast"
        if slot.offset - len(z) > MAX or len(blob) > slot.room:
            continue
        cut = len(blob) - len(last) // 2 - 1  # inside the last string
        out.append(("app", f"app_cut_{name}",
                    append_fill(z, [(slot.offset, blob)], slot.offset + cut, b"\x00"), blob[cut:]))
        out.append(("app", f"app_whole_{name}",
                    append_fill(z, [(slot.offset, blob)], slot.offset + len(blob), b"\x00"), b""))
        if probe is not None:
            lead = slot.offset - probe.layout["offset"]

            def build(l1: int, l2: int, s: Any = slot) -> tuple[bytes, bytes]:
                if s.entry == IMPORT_ENTRY:
                    fs: list[bytes | int] = [b"GetProcAddress", b"A" * l1, b"B" * l2]
                    return import_blob(s.rva, [(b"kernel32.dll", fs)], thunk), b"kernel32.dll"
                names = [b"A" * l1, b"B" * l2, b"Zlast"]
                return export_blob(s.rva, b"module.dll", names, [], target), b"Zlast"

            cutting = None if lead < 0 or lead > MAX else cc.cut_structure(build, lead, fa)
            if cutting is not None:
                full, k = cutting
                r = add_section(z, b".pvf", b"\x00" * lead + full[:k], DATA_CHARACTERISTICS, False)
                if r is not None:
                    out.append(("sec", f"sec_cut_{name}", r[0], full[k:]))
    return out


def signs(a: np.ndarray, b: np.ndarray) -> dict[int, str]:
    return cc.observed_signs(a, b)


def bad(moves: dict[int, str], allowed: list[str]) -> list[int]:
    return [i for i, s in moves.items()
            if (s == "?" and allowed[i] != "+-") or (s != "?" and s not in allowed[i])]


def _check(task: tuple[str, int]) -> list[dict[str, Any]]:
    name, seed = task
    sums: SumsFeatureExtractor = _W["sums"]
    merged = _W["merged"]
    names = sums.feature_names
    cols = _W["cols"]
    z = _W["read"](name)
    pe = cc.parse_pe(z)
    if pe is None or not passes_precondition(merged, z, fill=True):
        return []
    rng = np.random.default_rng([seed, int(name[:8], 16)])
    fz = np.asarray(sums.feature_vector(z))
    rows = []
    for op1, label1, y, rest in first_steps(z, pe):
        q = cc.parse_pe(y)
        if q is None:
            continue
        fy = np.asarray(sums.feature_vector(y))
        first_bad = bad(signs(fz, fy), cols[op1])
        y_in = passes_precondition(merged, y, fill=True)
        table = merged.item_table(y)
        todo = cc.instances(y, q, table, rng) + cc.ent_instances(y, q, rng)
        todo += cc.fill_instances(y, q)
        if rest:
            todo.append(("app", "complete", y + rest, None, None))
            noise = rng.integers(0, 256, 4096, dtype=np.uint8).tobytes()
            todo.append(("app", "complete_random", y + rest + noise, None, None))
        for op2, label2, w, _, _ in todo:
            if w is None:
                continue
            fw = np.asarray(sums.feature_vector(w))
            step = bad(signs(fy, fw), cols[op2])
            union = ["".join(c for c in "+-" if c in a + b)
                     for a, b in zip(cols[op1], cols[op2])]
            net = bad(signs(fz, fw), union)
            rows.append({"name": name, "first": label1, "y_in": y_in, "first_bad": len(first_bad),
                         "op2": op2, "second": label2,
                         "step_bad": [names[i] for i in step], "net_bad": [names[i] for i in net]})
    return rows


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--db", default="/shared/datasets/EMBER-2024/data/ts")
    parser.add_argument("--table", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--num_files", type=int, default=0)
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()
    df = pl.read_parquet(args.files).filter(pl.col("category_loose") == "incomplete").sort("name")
    tasks = [(n, 0) for n in df["name"]]
    if args.num_files:
        tasks = tasks[: args.num_files]
    rows: list[dict[str, Any]] = []
    pool = get_context("forkserver").Pool(args.workers, initializer=_init,
                                          initargs=(args.db, args.table))
    with pool:
        for r in tqdm(pool.imap_unordered(_check, tasks), total=len(tasks), mininterval=30,
                      file=sys.stdout):
            rows += r
    d = pl.DataFrame(rows, infer_schema_length=None)
    d.write_parquet(args.out)
    firsts = d.select("name", "first", "y_in", "first_bad").unique()
    step = d.filter(pl.col("step_bad").list.len() > 0)
    net = d.filter(pl.col("net_bad").list.len() > 0)
    print("files", d["name"].n_unique(), "intermediates", firsts.height,
          "left population", firsts.filter(~pl.col("y_in")).height,
          "first-step violations", firsts["first_bad"].sum())
    print("second steps", d.height, "from outside", d.filter(~pl.col("y_in")).height)
    print("per-step violating", step.height,
          Counter(f for x in step["step_bad"] for f in x).most_common(8))
    print("net violating", net.height, Counter(f for x in net["net_bad"] for f in x).most_common(8))
    print("per-step violating by second step",
          Counter(f"{r['op2']}/{r['second']}" for r in step.to_dicts()).most_common(10))
    print(json.dumps({"net_violations_by_step": Counter(
        f"{r['first']} -> {r['second']}" for r in net.to_dicts()).most_common(10)}))

if __name__ == "__main__":
    main()

"""
One edit of each kind on every certified file (docs/limitations-analysis.md, element 1): does any
edited file break the direction table against its original, leave the population, or score lower?

The catalogue check applies every instance of every operation to the 2,000 evaluation files. A
layout that occurs in one of several thousand files can be missing from them: sections off the
512-byte grid (70 of 160,219 certified files) were. This check trades instances for files: for each
operation and each place it can write (before or after the overlay), one instance, on all the files.

Some layouts break only on a longer file (docs/evidence/closure-options/header_tail.py), so each
operation that inserts bytes is also applied after an append (`pairs`). The result is compared with
the original, and with the appended file: on a complete file the table must hold at every step.

Outputs, in `{outdir}/`:
    shard-<k>.parquet   one row per edited file that broke the table (against the original, or, for
                        a pair, against the appended file), left the population, or scored lower
                        than the original
    files-<k>.parquet   one row per file: the edits applied, the original's score, the lowest score

Usage (a smoke test on 16 files of each of two shards):
    PYTHONHASHSEED=0 python pipeline/1-audit/certified-check/certified_check.py \
        --population artifacts/scaleup/1-audit/population/all/files.parquet \
        --model_dir artifacts/scaleup/4-detectors/monotone-sums-fill \
        --directions artifacts/scaleup/3-directions/fill-exports/directions_sums.csv \
        --db $EMBER2024_DATA/ts --outdir artifacts/smoke-certified --task 0 --tasks 264 --limit 16
"""

from __future__ import annotations

from argparse import ArgumentParser
from multiprocessing import get_context
from pathlib import Path
import sys
import time
import traceback
from typing import Any
import warnings

import lightgbm as lgb
import numpy as np
import polars as pl
from tqdm import tqdm

from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBIterator
from provexp.detectors import model_threshold
from provexp.featuresets.ember2024.catalogue import passes_precondition
from provexp.featuresets.ember2024.edits import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.edits import add_imports
from provexp.featuresets.ember2024.edits import add_section
from provexp.featuresets.ember2024.edits import grow_headers
from provexp.featuresets.ember2024.edits import insert_gap
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.instances import Instance
from provexp.featuresets.ember2024.instances import ent_instances
from provexp.featuresets.ember2024.instances import image_instances
from provexp.featuresets.ember2024.instances import instances
from provexp.featuresets.ember2024.instances import observed_signs
from provexp.featuresets.ember2024.instances import parse_pe
from provexp.featuresets.ember2024.instances import violations
from provexp.featuresets.ember2024.sums import extractor_for_table

SIGNS = {"both": "+-", "up": "+", "down": "-", "fixed": ""}
# One instance per operation (and per place it writes to), the most disruptive of the catalogue's.
KEEP = {
    ("app", "printable_64"), ("sec", "data_random"), ("sec", "data_random_before_overlay"),
    ("imp", "new_library"), ("imp", "new_library_before_overlay"), ("ext", "random"),
    ("shf", "random"), ("shf", "random_later"), ("shf", "random_last"), ("hgr", "random"), ("slk", "random"), ("dos", "random"), ("hdr", "max"),
    ("chk", "max"), ("ren", "empty"), ("rdb", "zero_entry"), ("rsg", "zero_entry"),
    ("ent", "cert_past_end"), ("ent", "debug_into_overlay"), ("img", "up_max"),
}
# NOTE: as in the sequence check, operations that pad to a FileAlignment past this are skipped.
MAX_ALIGNMENT = 1 << 20
# The bytes a pair appends, in runs of one value: any shift of the windows over them changes counts.
APPEND = 20_000


################################################################################
# One file
################################################################################

_W: dict[str, Any] = {}


def _init(directions: Path, model: Path, image: bool) -> None:
    warnings.filterwarnings("ignore")
    d = pl.read_csv(directions, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    sums = extractor_for_table(d["group"].to_list())
    if d["name"].to_list() != [n.split(":", 1)[1] for n in sums.feature_names]:
        raise RuntimeError(f"{directions} does not list the extractor's features in order.")
    _W.update(sums=sums, full=[SIGNS[s] for s in d["M_full_pre"].to_list()], image=image,
              merged=fix_quirks(PEFeatureExtractor()), booster=lgb.Booster(model_file=str(model)))


def pairs(z: bytes, fa: int, rng: np.random.Generator) -> list[tuple[str, str, bytes]]:
    """
    An append, then each operation that inserts bytes: (operations, label, edited file), with the
    appended file first. The sections hold one byte, so one FileAlignment is inserted: a multiple of
    the windows' 1,024-byte step would leave them in place and test nothing.
    """
    lengths = rng.integers(50, 900, APPEND // 50)
    runs = (bytes([int(v)]) * int(n) for v, n in zip(rng.integers(0, 256, lengths.size), lengths))
    y = z + b"".join(runs)[:APPEND]
    gap = b"\x00" * fa
    out: list[tuple[str, str, bytes | None]] = [("app", "runs", y)]
    for place, before in (("before_overlay", True), ("at_end", False)):
        section = add_section(y, b".pv0", b"\x01", DATA_CHARACTERISTICS, before)
        out.append(("app>sec", place, section[0] if section else None))
    out.append(("app>imp", "before_overlay", add_imports(y, b"pvext.dll", [b"PvFunctionOne"], True)))
    out.append(("app>ext", "zeros", insert_gap(y, True, gap)))
    out.append(("app>shf", "zeros", insert_gap(y, False, gap)))
    out.append(("app>hgr", "zeros", grow_headers(y, gap)))
    return [(op, label, new) for op, label, new in out if new is not None]


def check_file(task: tuple[str, bytes]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """One file's row, and the rows of its edited files that went wrong."""
    name, z = task
    info: dict[str, Any] = {"name": name, "edits": 0, "complete": None, "score": None, "lowest": None, "error": None}
    rows: list[dict[str, Any]] = []
    try:
        pe = parse_pe(z)
        if pe is None or not passes_precondition(_W["merged"], z, fill=True, image=_W["image"]):
            raise RuntimeError("The file is not in the population.")
        rng = np.random.default_rng(int(name[:8], 16))
        padded = int(pe.OPTIONAL_HEADER.FileAlignment) <= MAX_ALIGNMENT
        todo: list[Instance] = instances(z, pe, _W["merged"].item_table(z), rng, padded=padded)
        todo += ent_instances(z, pe, rng) + (image_instances(z, pe) if _W["image"] else [])
        new = [(op, label, y) for op, label, y, _, _ in todo
               if (op, label) in KEEP and y is not None and y != z]
        single = len(new)
        if padded:
            new += pairs(z, int(pe.OPTIONAL_HEADER.FileAlignment) or 0x200, rng)
        complete = passes_precondition(_W["merged"], z, loose=True, image=_W["image"])
        x = [np.asarray(_W["sums"].feature_vector(y)) for y in (z, *(y for _, _, y in new))]
        scores = _W["booster"].predict(np.stack(x), num_threads=1)
        info |= {"edits": len(new), "complete": complete, "score": scores[0], "lowest": min(scores)}
        for i, ((op, label, y), features, score) in enumerate(zip(new, x[1:], scores[1:])):
            bad = violations(observed_signs(x[0], features), _W["full"])
            # A pair's second step, from the appended file. An incomplete file has no such guarantee.
            step = violations(observed_signs(x[1 + single], features), _W["full"]) if i > single and complete else []
            stays = passes_precondition(_W["merged"], y, fill=True, image=_W["image"])
            # The scores are sums over the trees: a difference within rounding is none.
            lower = score < scores[0] * (1 - 1e-9)
            if bad or step or lower or not stays:
                names, step_names = ([_W["sums"].feature_names[j] + s for j, s, _ in b] for b in (bad, step))
                rows.append({"name": name, "op": op, "label": label, "violations": names,
                             "step_violations": step_names, "complete": complete, "stays": stays, "score_before": scores[0], "score": score})
    except Exception:  # noqa: BLE001
        info["error"] = traceback.format_exc()[-1000:]
    return info, rows


################################################################################
# Main
################################################################################


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--population", type=Path, required=True,
                        help="population_clauses.py's files.parquet.")
    parser.add_argument("--model_dir", type=Path, required=True)
    parser.add_argument("--directions", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--image", action="store_true", help="Option B: too large an image admitted.")
    parser.add_argument("--fpr", type=float, default=0.01)
    parser.add_argument("--task", type=int, default=0)
    parser.add_argument("--tasks", type=int, default=1, help="The shards are dealt to this many tasks.")
    parser.add_argument("--limit", type=int, default=0, help="Files per shard (0: all); smoke tests.")
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    column = "in_population_fill_image" if args.image else "in_population_fill"
    inside = pl.read_parquet(args.population).filter(pl.col(column)).select("name")
    scores = pl.read_parquet(args.model_dir / "ts_predictions.parquet")
    tau = model_threshold(args.model_dir, args.fpr, "vl")
    detected = scores.filter((pl.col("label") == 1) & (pl.col("prob") > tau))
    wanted = set(detected.join(inside, on="name", how="semi")["name"].to_list())
    db = SimpleDB(args.db, check=False)
    shards = list(range(db.num_shards))[args.task::args.tasks]
    print(f"{len(wanted)} certified files; {len(shards)} shards, {args.workers} workers", flush=True)

    files: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    t0 = time.perf_counter()
    args.outdir.mkdir(parents=True, exist_ok=True)
    initargs = (args.directions, args.model_dir / "model.txt", args.image)
    with get_context("forkserver").Pool(args.workers, _init, initargs) as pool:
        for shard in tqdm(shards, mininterval=30, file=sys.stdout):
            # One shard's files at a time, read here, so that each worker holds only its own.
            samples = SimpleDBIterator(db).iter(shard)
            tasks = [(s.name, bytes(s.data)) for s in samples if s.name in wanted]
            for info, bad in pool.imap_unordered(check_file, tasks[: args.limit or None]):
                files.append(info)
                rows += bad
    schema: dict[str, Any] = {"name": pl.String, "op": pl.String, "label": pl.String,
                              "violations": pl.List(pl.String),
                              "step_violations": pl.List(pl.String), "complete": pl.Boolean,
                              "stays": pl.Boolean, "score_before": pl.Float64, "score": pl.Float64}
    out = pl.DataFrame(files, infer_schema_length=None)
    out.write_parquet(args.outdir / f"files-{args.task}.parquet")
    pl.DataFrame(rows, schema=schema).write_parquet(args.outdir / f"shard-{args.task}.parquet")
    print(f"{len(files)} files, {sum(f['edits'] for f in files)} edits, "
          f"{sum(f['error'] is not None for f in files)} errors, {len(rows)} edits with a problem "
          f"({sum(bool(r['violations']) for r in rows)} violations, "
          f"{sum(bool(r['step_violations']) for r in rows)} at a pair's second step, {sum(not r['stays'] for r in rows)} left, "
          f"{sum(r['score'] < r['score_before'] * (1 - 1e-9) for r in rows)} scored lower) in "
          f"{time.perf_counter() - t0:.0f} s")


if __name__ == "__main__":
    main()

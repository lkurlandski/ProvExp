"""
Derivation step 6, the catalogue check G7 (docs/evidence/item-layer-design.md, "Validation and go/no-go checks"): do the
operations of the threat models change features only in the directions the C4 engine derived for them?

The derived directions (pipeline/3-directions/derived/directions.py --derive --extractor sums) rest on the edit catalogue
(`featuresets/ember2024/catalogue.py`): the structural operations are declared there as item changes, the in-place ones
derived from the bytes they write. This script applies every operation to real files with our own byte-level edit
functions, including adversarial parameter choices (a repeated DLL name, an empty or colliding section name, printable
bytes next to existing strings, a forged Rich header in an inserted gap), re-extracts the edited file with the sums
extractor (thrember's features with merged imports, plus the four re-encoded groups), and checks every feature that
moved against the derived signs of that operation: a move the derived table rules out is a violation. The strict
variant must hold on every file; the precondition variant on the files that pass the precondition check.

With `--loose` (the widened population, R7): the precondition is `precondition(..., loose=True)`, the operations
include `ent` (the certificate and debug entries set to any value: zeroed, past the end, into the overlay, at a
section, random), and every operation is also applied to two escaped copies of each file in the population, both
entries made to end far past the end of the file (`far`) and one byte past it (`near`, so that an append brings their
extents back inside), and, on files with an overlay, a third with the debug extent ending inside the overlay
(`inside`). The escaped copies are in the widened population; closure is checked on them as on the originals. Under
pefile's own overlay rule closure failed (run 141); under LIEF's, installed by `features`, it is checked by run 142.

With `--fill` (the fill population, docs/evaluation-plan.md, The population hole; implies `--loose`): the
precondition is `precondition(..., fill=True)`, which admits incomplete files, and the directions are the fill table's.
On an incomplete file an added section's content lies past the old end, where the headers may locate an import or
export directory; `fill_instances` adds sections whose content puts a valid structure exactly there, whole and cut
mid-name (a partial table). An edit that takes a file out of the fill population records the kinds that keep it out.

With `--image` (docs/limitations-analysis.md, element 1, option B): files whose SizeOfImage is larger than the
sections need are in the population; `img` writes the field alone, and every operation is also applied to each file so
written (`image_*` copies).

The edits do exactly the declared operation and nothing else, unlike LIEF's writer, which relays out the file
(assumption A4, pipeline/5-attacks/adaptive/adaptive.py): an added section's header goes into zero bytes after the section table, its
data at the end of the file or before the overlay (the attacker's choice; both layouts are tried on files with an
overlay); an import section holds a copy of the import descriptors plus the new ones, and the IMPORT entry points to
it; an insertion (`ext` at e_lfanew, `shf` before a section's data, `hgr` at SizeOfHeaders) adds a multiple of
FileAlignment and raises the pointers past it (e_lfanew for `ext`, SizeOfHeaders for `ext` and `hgr`, PointerToRawData,
the certificate table's offset). Fields the loader ignores (debug data pointers, PointerToSymbolTable) are left as they
are, as the toolkits leave them. An operation that does not apply to a file (no room for a section header, no debug entry, headers that cannot grow) is
recorded as such.

For the in-place operations and appends, the C1 engine (provexp.reach.predict, thrember's features with merged
imports) also predicts the edited file, which extends G6's random writes with the adversarial contents.

With `--chained` (Appendix D's combined edits), only chains are run: on each file, three added data sections and then
an append, each step predicted from the previous step's predicted item table (never re-extracted) and compared with
re-extraction of the file it writes; a step that does not apply or is flagged ends the chain.

Outputs, in `{outdir}/`:
    chains.parquet  (`--chained`) one row per (file, step): the operation, the result (exact, mismatch, flagged,
                    does_not_apply), the mismatched features, the population check before and after
    chains.json     (`--chained`) per step, the results on the population and outside it; `exact`
    edits.parquet   one row per (file, operation, instance): applies, parses, precondition, the precondition on the
                    edited file (P1, closure; for files that pass), features changed, violations under each
                    variant, the C1 result
    report.json     per operation: edits, violations by feature, observed (feature, sign) cells, edits that take a
                    passing file to a failing one; the verdicts (`pass`: G7; `closed`: P1)

Usage (smoke on three files):
    PYTHONHASHSEED=0 python pipeline/1-audit/catalogue-checks/catalogue_checks.py --outdir artifacts/experiments/catalogue_checks/smoke --num_files 3
"""

from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import json
from multiprocessing import get_context
from pathlib import Path
import sys
import time
from typing import Any
from typing import Callable
from typing import Optional
import warnings

import numpy as np
import pefile
import polars as pl
from tqdm import tqdm

from provexp.attacks.validity import output_invalid
from provexp.attacks.validity import structure
from provexp.data.files import FileReader
from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBReader
from provexp.featuresets.ember2024.catalogue import outside_fill
from provexp.featuresets.ember2024.catalogue import passes_precondition
from provexp.featuresets.ember2024.catalogue import predict_add_section
from provexp.featuresets.ember2024.edits import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.directions import CODE
from provexp.featuresets.ember2024.directions import UNUSED
from provexp.featuresets.ember2024.instances import LOOSE_OPS
from provexp.featuresets.ember2024.instances import OPS
from provexp.featuresets.ember2024.instances import code_instances
from provexp.featuresets.ember2024.instances import ent_instances
from provexp.featuresets.ember2024.instances import escaped
from provexp.featuresets.ember2024.instances import fill_instances
from provexp.featuresets.ember2024.instances import image_instances
from provexp.featuresets.ember2024.instances import unused_instances
from provexp.featuresets.ember2024.instances import instances
from provexp.featuresets.ember2024.instances import observed_signs
from provexp.featuresets.ember2024.instances import parse_pe
from provexp.featuresets.ember2024.instances import random_bytes
from provexp.featuresets.ember2024.instances import violations
from provexp.featuresets.ember2024.sums import SumsFeatureExtractor
from provexp.featuresets.ember2024.sums import extractor_for_table
from provexp.items import ItemTable
from provexp.reach import ByteEdit
from provexp.reach import Prediction
from provexp.reach import predict


_STATE: dict[str, Any] = {}


def _table_ops(directions: Path, loose: bool) -> tuple[str, ...]:
    """The operations to check: the loose ones (or the strict), and those on unused data and code if the table has them."""
    columns = pl.read_csv(directions, infer_schema=False, n_rows=1).columns
    return (*(LOOSE_OPS if loose else OPS), *(op for op in UNUSED + CODE if loose and f"op_{op}" in columns))


def _init_worker(directions: Path, loose: bool, fill: bool = False, db: Optional[Path] = None,
                 image: bool = False, only: tuple[str, ...] = (), copies: bool = True) -> None:
    warnings.filterwarnings("ignore")
    d = pl.read_csv(directions, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    sums = extractor_for_table(d["group"].to_list())
    if d["name"].to_list() != [n.split(":", 1)[1] for n in sums.feature_names]:
        raise RuntimeError(f"{directions} does not list the sums extractor's features in order.")
    ops = _table_ops(directions, loose)
    signs = {"both": "+-", "up": "+", "down": "-", "fixed": ""}
    if db is None:
        read: Callable[[str], bytes] = FileReader().get  # the scale-up's files come from the file store (FILE_STORE)
    else:
        db_reader = SimpleDBReader(SimpleDB(db, check=False))
        read = lambda name: bytes(db_reader.get(name).data)  # noqa: E731
    _STATE.update(
        read=read, sums=sums, fill=fill,
        merged=fix_quirks(PEFeatureExtractor()),
        strict={op: [s or "" for s in d[f"op_{op}"].to_list()] for op in ops},
        pre={op: [s or "" for s in d[f"op_{op}_pre"].to_list()] for op in ops},
        loose=loose, image=image, only=only, copies=copies,
    )
    if "cod" in ops:
        # Displacement is a sequence of operations: the content level's constraints must allow what it moves.
        _STATE["strict"]["dsp"] = [signs[s] for s in d["M_unused"].to_list()]
        _STATE["pre"]["dsp"] = [signs[s] for s in d["M_unused_pre"].to_list()]
    if image:
        # The write is no operation of the table: the detector's constraints (M_full) must allow what it moves.
        _STATE["strict"]["img"] = [signs[s] for s in d["M_full"].to_list()]
        _STATE["pre"]["img"] = [signs[s] for s in d["M_full_pre"].to_list()]


def _c1(merged: PEFeatureExtractor, table: ItemTable, z: bytes, edits: list[ByteEdit], edited: bytes) -> tuple[str, int]:
    """The C1 engine on a chain of in-place writes or an append: "exact", "mismatch" (with the count), or "flagged"."""
    old, t = z, table
    for e in edits:
        p = predict(t, old, e, merged.recognizers)
        if p.table is None:
            return "flagged", 0
        old, t = p.new, p.table
    modeled = ~np.array([n.startswith("pefilewarnings:") for n in merged.feature_names])
    x = np.asarray(merged.feature_vector(edited))  # type: ignore[no-untyped-call]
    y = np.asarray(p.features(merged.readouts))
    bad = modeled & ~((x == y) | (np.isnan(x) & np.isnan(y)))
    return ("exact", 0) if not bad.any() else ("mismatch", int(bad.sum()))


def _declared(merged: PEFeatureExtractor, declared: Callable[[PEFeatureExtractor], Optional[Prediction]], edited: bytes,
              modeled: np.ndarray, x: np.ndarray) -> tuple[str, list[str], float]:
    """
    The declared prediction of an item-stated instance against re-extraction (`x`, the merged extractor's features of
    the edited file): "exact", "mismatch" (with the features), "flagged", or "error"; and the prediction's seconds.
    """
    t0 = time.perf_counter()
    try:
        p = declared(merged)
    except Exception as e:  # noqa: BLE001
        return "error", [f"{type(e).__name__}: {e}"[:300]], time.perf_counter() - t0
    if p is None or p.new != edited:
        return "error", ["the declaration wrote another file"], time.perf_counter() - t0
    if p.table is None:
        return "flagged", [p.reason], time.perf_counter() - t0
    y = np.asarray(p.features(merged.readouts))
    seconds = time.perf_counter() - t0
    bad = modeled & ~((x == y) | (np.isnan(x) & np.isnan(y)))
    names = merged.feature_names
    return ("exact", [], seconds) if not bad.any() else ("mismatch", [f"{names[i]} {x[i]} != {y[i]}" for i in np.where(bad)[0]], seconds)


def _check_file(task: tuple[str, int]) -> list[dict[str, Any]]:
    """Every instance on one file (and, with `--loose`, on its escaped copies in the population)."""
    name, seed = task
    merged: PEFeatureExtractor = _STATE["merged"]
    loose: bool = _STATE["loose"]
    z = _STATE["read"](name)
    pe = parse_pe(z)
    if pe is None:
        return []
    rows = _check_base(name, "orig", z, pe, seed)
    if loose and _STATE["copies"] and passes_precondition(merged, z, loose=True, fill=_STATE["fill"], image=_STATE["image"]):
        copies = escaped(z, pe)
        if _STATE["image"]:
            copies += [(f"image_{label}", e) for _, label, e, _, _ in image_instances(z, pe) if e is not None]
        for base, e in copies:
            q = parse_pe(e)
            if q is not None:
                rows += _check_base(name, base, e, q, seed)
    return rows


def _check_base(name: str, base: str, z: bytes, pe: pefile.PE, seed: int) -> list[dict[str, Any]]:
    """Every instance on one file `z` (the original or an escaped copy, `base`)."""
    sums: SumsFeatureExtractor = _STATE["sums"]
    merged: PEFeatureExtractor = _STATE["merged"]
    loose: bool = _STATE["loose"]
    names = sums.feature_names
    table = merged.item_table(z)
    fill: bool = _STATE["fill"]
    image: bool = _STATE["image"]
    pre = passes_precondition(merged, z, loose=loose, fill=fill, image=image)
    before = np.asarray(sums.feature_vector(z))  # type: ignore[no-untyped-call]
    rows: list[dict[str, Any]] = []
    modeled = ~np.array([n.startswith("pefilewarnings:") for n in merged.feature_names])
    rng = np.random.default_rng([seed, int(name[:8], 16)])
    # The paper's validity rule (provexp.attacks.validity) decides whether an edit counts as evidence that a feature can
    # move (`valid`; the trial table, coverage). The soundness check counts every edit, valid or not.
    original, _ = structure(z)
    only: tuple[str, ...] = _STATE["only"]
    if only and set(only) <= {*CODE, "dsp"}:
        todo = []
    else:
        todo = instances(z, pe, table, rng) + (ent_instances(z, pe, rng) if loose else [])
        todo += fill_instances(z, pe) if fill else []
        todo += image_instances(z, pe) if image else []
        todo += unused_instances(z, pe, table, rng) if "dbg" in _STATE["pre"] else []
    todo += code_instances(z, pe, table, rng) if "cod" in _STATE["pre"] else []
    todo = [t for t in todo if not only or t[0] in only]
    for op, label, edited, edits, declared in todo:
        row: dict[str, Any] = {"name": name, "base": base, "op": op, "instance": label, "applies": edited is not None,
                               "precondition": pre, "parses": False, "valid": False, "changed": 0, "violations_strict": [],
                               "violations_pre": [], "c1": "", "c1_mismatches": 0, "precondition_after": None,
                               "declared": "", "declared_detail": [], "declared_seconds": 0.0, "extract_seconds": 0.0,
                               "seconds": 0.0, "outside_kinds": []}
        if edited is not None:
            t0 = time.perf_counter()
            row["parses"] = parse_pe(edited) is not None
            row["valid"] = original is not None and output_invalid(original, edited) is None
            # P1, closure: the edited file passes the precondition whenever the original did.
            row["precondition_after"] = passes_precondition(merged, edited, loose=loose, fill=fill, image=image) if pre else None
            if fill and row["precondition_after"] is False:
                row["outside_kinds"] = outside_fill(merged.item_table(edited), len(edited))
            moves = observed_signs(before, np.asarray(sums.feature_vector(edited)))  # type: ignore[no-untyped-call]
            row["changed"] = len(moves)
            row["moves"] = [f"{names[i]} {s}" for i, s in sorted(moves.items())]
            row["violations_strict"] = [f"{names[i]} {s} (allowed '{a}')" for i, s, a in violations(moves, _STATE["strict"][op])]
            if pre:
                row["violations_pre"] = [f"{names[i]} {s} (allowed '{a}')" for i, s, a in violations(moves, _STATE["pre"][op])]
            if edits is not None:
                row["c1"], row["c1_mismatches"] = _c1(merged, table, z, edits, edited)
            if declared is not None:
                # Table 5: the item-stated operations, declared, against re-extraction of the file our own edit wrote.
                t1 = time.perf_counter()
                x = np.asarray(merged.feature_vector(edited))  # type: ignore[no-untyped-call]
                row["extract_seconds"] = time.perf_counter() - t1
                row["declared"], row["declared_detail"], row["declared_seconds"] = _declared(merged, declared, edited, modeled, x)
            row["seconds"] = time.perf_counter() - t0
        rows.append(row)
    return rows


################################################################################
# Chained edits: the item table carried forward one edit at a time
################################################################################


def chain_steps(z: bytes, pe: pefile.PE, rng: np.random.Generator) -> list[tuple[str, bytes]]:
    """
    The chained instances (`--chained`): up to CHAIN_SECTIONS added data sections (random content, distinct names, at
    the end or, on files with an overlay, before it), then an append of random bytes. Each step's parameters as
    (op, label); the bytes are the section's content or the appended bytes.
    """
    before = pe.get_overlay_data_start_offset() is not None
    steps = [(f"sec{'_before_overlay' if before else ''}", random_bytes(4096, rng)) for _ in range(CHAIN_SECTIONS)]
    return steps + [("app", random_bytes(3000, rng))]


CHAIN_SECTIONS = 3


def _check_chain(task: tuple[str, int]) -> list[dict[str, Any]]:
    """
    One chain on one file: every step predicted from the previous step's predicted item table (never re-extracted),
    and each intermediate file re-extracted only to compare. A step that does not apply ends the chain.
    """
    name, seed = task
    merged: PEFeatureExtractor = _STATE["merged"]
    z = _STATE["read"](name)
    pe = parse_pe(z)
    if pe is None:
        return []
    pre = passes_precondition(merged, z, loose=_STATE["loose"], fill=_STATE["fill"], image=_STATE["image"])
    modeled = ~np.array([n.startswith("pefilewarnings:") for n in merged.feature_names])
    names = merged.feature_names
    rng = np.random.default_rng([seed, int(name[:8], 16), 1])
    rows: list[dict[str, Any]] = []
    old, table = z, merged.item_table(z)
    for k, (label, content) in enumerate(chain_steps(z, pe, rng)):
        row: dict[str, Any] = {"name": name, "precondition": pre, "step": k, "op": label, "applies": False,
                               "result": "", "detail": []}
        rows.append(row)
        if label.startswith("sec"):
            p = predict_add_section(merged, table, old, f".pv{k}".encode(), content, DATA_CHARACTERISTICS,
                                    label.endswith("before_overlay"))
            if p is None:
                row["result"] = "does_not_apply"
                break
        else:
            p = predict(table, old, ByteEdit(len(old), len(old), content), merged.recognizers)
        row["applies"] = True
        if p.table is None:
            row["result"], row["detail"] = "flagged", [p.reason]
            break
        x = np.asarray(merged.feature_vector(p.new))  # type: ignore[no-untyped-call]
        y = np.asarray(p.features(merged.readouts))
        bad = modeled & ~((x == y) | (np.isnan(x) & np.isnan(y)))
        row["result"] = "exact" if not bad.any() else "mismatch"
        row["detail"] = [f"{names[i]} {x[i]} != {y[i]}" for i in np.where(bad)[0]][:20]
        row["precondition_after"] = (passes_precondition(merged, p.new, loose=_STATE["loose"], fill=_STATE["fill"], image=_STATE["image"])
                                     if pre else None)
        old, table = p.new, p.table
    return rows


def chain_report(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Per step: chains reaching it, and results on the files in the population and outside it."""
    out: dict[str, Any] = {"files": len({r["name"] for r in rows})}
    for k in sorted({r["step"] for r in rows}):
        mine = [r for r in rows if r["step"] == k]
        out[f"step_{k}"] = {
            "op": Counter(r["op"] for r in mine).most_common(),
            "population": Counter(r["result"] for r in mine if r["precondition"]).most_common(),
            "outside": Counter(r["result"] for r in mine if not r["precondition"]).most_common(),
            "mismatched_features": Counter(d.split(" ")[0] for r in mine if r["precondition"] and r["result"] == "mismatch"
                                           for d in r["detail"]).most_common(20),
        }
    # Exact on the population: no chain step on a file in the population mispredicts (flags allowed, reported).
    out["exact"] = not any(r["precondition"] and r["result"] == "mismatch" for r in rows)
    return out


################################################################################
# Main
################################################################################


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[1])
    parser.add_argument("--files", type=Path, default=Path("artifacts/experiments/e1/seed-0/zeros/files.parquet"))
    parser.add_argument("--directions", type=Path,
                        default=Path("artifacts/experiments/a_directions_derived_sums_pilot/directions_sums.csv"))
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--num_files", type=int, default=0, help="Only the first N files (0: all).")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--loose", action="store_true",
                        help="The widened population (R7): loose precondition, `ent`, escaped copies of each file.")
    parser.add_argument("--fill", action="store_true",
                        help="The fill population (implies --loose): incomplete files admitted, section fills added.")
    parser.add_argument("--image", action="store_true",
                        help="Too large an image admitted (implies --loose): SizeOfImage written alone (`img`), "
                             "and every operation after each such write.")
    parser.add_argument("--ops", nargs="+", default=[], help="Only these operations (default: all).")
    parser.add_argument("--no_copies", action="store_true",
                        help="Only the original files, without their escaped and image copies.")
    parser.add_argument("--db", type=Path, default=None,
                        help="Read the files from this SimpleDB instead of the file store.")
    parser.add_argument("--category", default="",
                        help="Only the files of this `category_loose` (the audit's population check), e.g. incomplete.")
    parser.add_argument("--chained", action="store_true",
                        help="Only the chained edits (three added sections, then an append; the item table carried "
                             "forward): chains.parquet and chains.json.")
    args = parser.parse_args()
    args.loose = args.loose or args.fill or args.image
    ops = (*_table_ops(args.directions, args.loose), *(("img",) if args.image else ()))
    ops = (*ops, "dsp") if "cod" in ops else ops
    if set(args.ops) - set(ops):
        raise ValueError(f"The table has no operations {sorted(set(args.ops) - set(ops))}.")
    ops = tuple(op for op in ops if not args.ops or op in args.ops)

    df = pl.read_parquet(args.files)
    if "status" in df.columns:
        df = df.filter(pl.col("status") == "ok")
    if args.category:
        df = df.filter(pl.col("category_loose") == args.category)
    files = sorted(df["name"].to_list())
    if args.num_files:
        files = files[: args.num_files]
    if args.db is None:
        # Here and not in the workers: a pool replaces a worker whose initializer fails, for ever.
        FileReader().check(files)
    print(f"{len(files)} files, {args.workers} workers, directions {args.directions}", flush=True)

    if args.chained:
        t0 = time.perf_counter()
        chains: list[dict[str, Any]] = []
        with get_context("forkserver").Pool(args.workers, initializer=_init_worker, initargs=(args.directions, args.loose, args.fill, args.db, args.image)) as pool:
            for r in tqdm(pool.imap_unordered(_check_chain, [(f, args.seed) for f in files]), total=len(files),
                          mininterval=30, file=sys.stdout):
                chains += r
                for row in r:
                    if row["result"] == "mismatch":
                        print(f"chain {row['name'][:12]} step {row['step']} ({row['op']}): {row['detail'][:3]}", flush=True)
        chains.sort(key=lambda r: (r["name"], r["step"]))
        summary = chain_report(chains) | {"seconds": time.perf_counter() - t0}
        args.outdir.mkdir(parents=True, exist_ok=True)
        pl.DataFrame(chains, infer_schema_length=None).write_parquet(args.outdir / "chains.parquet")
        (args.outdir / "chains.json").write_text(json.dumps(summary, indent=2))
        print(json.dumps(summary, indent=1))
        return

    rows: list[dict[str, Any]] = []
    t0 = time.perf_counter()
    with get_context("forkserver").Pool(args.workers, initializer=_init_worker, initargs=(args.directions, args.loose, args.fill, args.db, args.image, tuple(args.ops), not args.no_copies)) as pool:
        # The largest files first, so that none of them is left for the end (the rows are sorted below).
        sizes = dict(df.select("name", "size").rows()) if "size" in df.columns else {}
        tasks = [(f, args.seed) for f in sorted(files, key=lambda f: -sizes.get(f, 0))]
        for r in tqdm(pool.imap_unordered(_check_file, tasks), total=len(files), mininterval=30, file=sys.stdout):
            rows += r
            for row in r:
                for v in row["violations_strict"][:3] + row["violations_pre"][:3]:
                    print(f"{row['op']}/{row['base']}/{row['instance']} {row['name'][:12]}: {v}", flush=True)
    rows.sort(key=lambda r: (ops.index(r["op"]), r["name"], r["base"], r["instance"]))

    report: dict[str, Any] = {"files": len(files), "seconds": time.perf_counter() - t0}
    for op in ops:
        mine = [r for r in rows if r["op"] == op]
        done = [r for r in mine if r["applies"]]
        # The item-stated guarantee (Table 5) is scoped to the population: a declaration may be wrong on a file that
        # fails the precondition (a structure past a truncated end), which the precondition exists to exclude. The
        # `declared` tally and `exact` are therefore counted on the passing files; `declared_all` keeps the full tally.
        passing = [r for r in done if r["precondition"]]
        cells = Counter(m for r in done for m in r.get("moves", []))
        report[op] = {
            "edits": len(mine),
            "applied": len(done),
            "not_parsing": sum(not r["parses"] for r in done),
            "edits_violating_strict": sum(bool(r["violations_strict"]) for r in done),
            "edits_violating_pre": sum(bool(r["violations_pre"]) for r in done),
            "violations_strict": Counter(v.split(" (")[0] for r in done for v in r["violations_strict"]).most_common(),
            "violations_pre": Counter(v.split(" (")[0] for r in done for v in r["violations_pre"]).most_common(),
            "instances": Counter(r["instance"] for r in done).most_common(),
            "c1": Counter(r["c1"] for r in done if r["c1"]).most_common(),
            "declared": Counter(r["declared"] for r in passing if r["declared"]).most_common(),
            "declared_all": Counter(r["declared"] for r in done if r["declared"]).most_common(),
            "declared_mismatches": Counter(d.split(" ")[0] for r in passing if r["declared"] == "mismatch" for d in r["declared_detail"]).most_common(),
            "declared_flags": Counter(r["declared_detail"][0] for r in passing if r["declared"] in ("flagged", "error")).most_common(),
            "declared_flags_outside": Counter(r["declared_detail"][0] for r in done if not r["precondition"] and r["declared"] in ("flagged", "error")).most_common(),
            "declared_wrong_outside": sum(not r["precondition"] and r["declared"] in ("mismatch", "error") for r in done),
            "declared_median_ms": float(np.median([1e3 * r["declared_seconds"] for r in passing if r["declared"] == "exact"] or [0.0])),
            "extract_median_ms": float(np.median([1e3 * r["extract_seconds"] for r in done if r["declared"]] or [0.0])),
            "applied_on_passing": len(passing),
            "leaving_population": sum(r["precondition_after"] is False for r in done),
            "leaving_population_instances": Counter(f"{r['base']}/{r['instance']}" for r in done if r["precondition_after"] is False).most_common(),
            "leaving_population_kinds": Counter(k for r in done if r["precondition_after"] is False for k in r["outside_kinds"]).most_common(),
            "observed_cells": len(cells),
        }
    report["pass"] = all(report[op]["edits_violating_strict"] == 0 and report[op]["edits_violating_pre"] == 0 for op in ops)
    report["closed"] = all(report[op]["leaving_population"] == 0 for op in ops)
    # Table 5: no declared prediction of an item-stated operation is wrong on the population (flagged allowed, reported).
    report["exact"] = all(dict(report[op]["declared"]).get("mismatch", 0) == 0 and dict(report[op]["declared"]).get("error", 0) == 0 for op in ops)
    report["exact_all_files"] = all(dict(report[op]["declared_all"]).get("mismatch", 0) == 0 and dict(report[op]["declared_all"]).get("error", 0) == 0 for op in ops)

    args.outdir.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, infer_schema_length=None).write_parquet(args.outdir / "edits.parquet")
    (args.outdir / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({op: {k: report[op][k] for k in ("applied", "not_parsing", "edits_violating_strict", "edits_violating_pre", "c1",
                                               "applied_on_passing", "leaving_population", "declared", "declared_mismatches",
                                               "declared_flags")} for op in ops}, indent=1))
    print(f"pass: {report['pass']}, closed: {report['closed']}, exact: {report['exact']}")


if __name__ == "__main__":
    main()

"""
The soundness check of the fill model (docs/evaluation-plan.md, The population hole, step 3): on the
incomplete files of the fill population, an append that writes valid structures (an import table,
an export table, relocation blocks) exactly where the headers locate them past the end. The features
that move are compared with the fill table's append column (`op_app_pre`); a move the column lacks
counts against the model. The same moves are compared with the loose table (the paper's population),
which does not model fills: violations there show the check can fail.

Per file, the fills vary the structures (each alone, and all at once), their size (one entry; many,
with ordinal imports, an ordinal-only export and forwarders, several relocation blocks and types),
the pad around them (zeros, random bytes), and the length (the end of the last structure; the end of
the last section's raw data; a random cut inside a structure). Closure of the append: a filled file
must stay in the fill population.

Outputs, in `{outdir}/`:
    fills.parquet   one row per fill: the spec, whether it parses, which structures pefile found,
                    the fill population after, the moves, violations under each table
    report.json     totals, violations by feature, files that leave the fill population

Usage (smoke on three files):
    PYTHONHASHSEED=0 python pipeline/1-audit/fill-structures/fill_structures.py \
        --files artifacts/scaleup/1-audit/population/files.parquet \
        --db /shared/datasets/EMBER-2024/data/ts \
        --fill artifacts/scaleup/3-directions/fill/directions_sums.csv \
        --loose artifacts/scaleup/3-directions/loose/directions_sums.csv \
        --outdir artifacts/scaleup/1-audit/fill-structures/smoke --num_files 3 --workers 2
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
from typing import Optional
import warnings

import numpy as np
import pefile
import polars as pl
from tqdm import tqdm

from provexp.data.simpledb import SimpleDB
from provexp.data.simpledb import SimpleDBReader
from provexp.featuresets.ember2024.catalogue import FILL_PAST_END
from provexp.featuresets.ember2024.catalogue import LOOSE_PAST_END_KINDS
from provexp.featuresets.ember2024.catalogue import passes_precondition
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY
from provexp.featuresets.ember2024.fill import RELOC_ENTRY
from provexp.featuresets.ember2024.fill import Slot
from provexp.featuresets.ember2024.fill import append_fill
from provexp.featuresets.ember2024.fill import export_blob
from provexp.featuresets.ember2024.fill import import_blob
from provexp.featuresets.ember2024.fill import past_end_slots
from provexp.featuresets.ember2024.fill import reloc_blob
from provexp.featuresets.ember2024.sums import SumsFeatureExtractor

# NOTE: a fill adds at most this many bytes; larger fills (headers declaring huge sections) are
# skipped and counted, not extracted (one such file took 51 GB in the first run).
MAX_ADDED = 64 << 20
NAMES = {EXPORT_ENTRY: "exports", IMPORT_ENTRY: "imports", RELOC_ENTRY: "relocs"}
COMMON = [b"GetProcAddress", b"LoadLibraryA", b"VirtualAlloc", b"CreateFileW", b"WriteFile",
          b"RegSetValueExA", b"InternetOpenA", b"CreateRemoteThread"]
LIBRARIES = [b"kernel32.dll", b"advapi32.dll", b"wininet.dll", b"user32.dll", b"ws2_32.dll"]


################################################################################
# The structures for one slot
################################################################################


def _word(rng: np.random.Generator) -> bytes:
    return bytes(rng.integers(ord("a"), ord("z") + 1, size=int(rng.integers(4, 12))).tolist())


def structure(pe: pefile.PE, slot: Slot, large: bool, rng: np.random.Generator) -> bytes:
    """
    A valid structure for `slot`: one entry (`large` False) or many.

    Args:
        pe: The parsed file.
        slot: Where the headers locate the directory.
        large: Many entries and every variant the structure has (ordinals, forwarders, types).
        rng: Names and pages.

    Returns:
        The structure's bytes.
    """
    if slot.entry == IMPORT_ENTRY:
        thunk = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
        if not large:
            return import_blob(slot.rva, [(b"kernel32.dll", [b"GetProcAddress"])], thunk)
        libraries: list[tuple[bytes, list[bytes | int]]] = []
        for library in rng.permutation(LIBRARIES)[:3]:
            functions: list[bytes | int] = [bytes(f) for f in rng.permutation(COMMON)[:3]]
            functions += [_word(rng), int(rng.integers(1, 500))]
            libraries.append((bytes(library), functions))
        return import_blob(slot.rva, libraries, thunk)
    if slot.entry == EXPORT_ENTRY:
        target = pe.sections[0].VirtualAddress
        if not large:
            return export_blob(slot.rva, b"module.dll", [b"Run"], [], target)
        exported: list[Optional[bytes]] = [bytes(f) for f in rng.permutation(COMMON)[:5]]
        exported += [_word(rng), None]
        forwarders = [(b"Fwd" + _word(rng), b"kernel32.Sleep"), (b"Fwd" + _word(rng), b"ntdll.#12")]
        return export_blob(slot.rva, _word(rng) + b".dll", exported, forwarders, target)
    if slot.entry == RELOC_ENTRY:
        pages = [s.VirtualAddress for s in pe.sections] or [0x1000]
        if not large:
            return reloc_blob([(pages[0], [(3, 0x10)])])
        x64 = pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS
        blocks = []
        for k in range(3):
            page = pages[k % len(pages)] + 0x1000 * k
            kinds = [10 if x64 else 3, 3, 0]
            blocks.append((page, [(kinds[int(rng.integers(0, 3))], int(rng.integers(0, 0x1000)))
                                  for _ in range(int(rng.integers(2, 9)))]))
        return reloc_blob(blocks)
    raise ValueError(f"No structure for directory {slot.entry}.")


def found(pe: Optional[pefile.PE]) -> dict[str, int]:
    """What pefile parsed of each structure: imported functions, exports, relocation entries."""
    if pe is None:
        return {"imports": 0, "exports": 0, "relocs": 0}
    imports = sum(len(e.imports) for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []))
    exports = getattr(pe, "DIRECTORY_ENTRY_EXPORT", None)
    relocs = sum(len(b.entries) for b in getattr(pe, "DIRECTORY_ENTRY_BASERELOC", []))
    return {"imports": imports, "exports": len(exports.symbols) if exports else 0,
            "relocs": relocs}


def fills(z: bytes, pe: pefile.PE, rng: np.random.Generator) -> list[tuple[dict[str, Any], bytes]]:
    """
    Every fill of one file: the spec and the filled bytes.

    Args:
        z: The file.
        pe: Its parse.
        rng: The file's generator.

    Returns:
        (spec, filled file) pairs; empty when no directory lies wholly past the end. A fill that
        would add more than `MAX_ADDED` bytes is listed with `skipped` and no bytes.
    """
    n = len(z)
    slots = past_end_slots(pe, n)
    if not slots:
        return []
    sets = [[s] for s in slots] + ([slots] if len(slots) > 1 else [])
    section_end = max(s.PointerToRawData + s.SizeOfRawData for s in pe.sections)
    out: list[tuple[dict[str, Any], bytes]] = []
    for chosen in sets:
        for large in (False, True):
            placements = []
            for slot in chosen:
                blob = structure(pe, slot, large, rng)[: slot.room]
                placements.append((slot.offset, blob))
            end = max(o + len(b) for o, b in placements)
            first, blob = placements[int(rng.integers(0, len(placements)))]
            cut = first + int(rng.integers(1, max(2, len(blob))))
            for pad_name in ("zeros", "random"):
                pad = (b"\x00" if pad_name == "zeros"
                       else rng.integers(0, 256, size=4096, dtype=np.uint8).tobytes())
                for length_name, length in (("end", end), ("section", max(end, section_end)),
                                            ("cut", cut)):
                    spec = {"structures": "+".join(NAMES[s.entry] for s in chosen),
                            "size": "large" if large else "small", "pad": pad_name,
                            "length": length_name, "added": length - n,
                            "skipped": length - n > MAX_ADDED, "section_end": section_end}
                    out.append((spec, b"" if spec["skipped"]
                                else append_fill(z, placements, length, pad)))
    return out


################################################################################
# The check
################################################################################


def observed_signs(before: np.ndarray, after: np.ndarray) -> dict[int, str]:
    """The features that moved and how: "+", "-", or "?" (a value appeared or vanished as NaN)."""
    out: dict[int, str] = {}
    nb, na = np.isnan(before), np.isnan(after)
    for i in np.where((before != after) & ~(nb & na))[0]:
        out[int(i)] = "?" if nb[i] or na[i] else ("+" if after[i] > before[i] else "-")
    return out


def violations(moves: dict[int, str], allowed: list[str]) -> list[tuple[int, str, str]]:
    """The moves outside the allowed signs ("?" needs both)."""
    return [(i, s, allowed[i]) for i, s in moves.items()
            if (s == "?" and allowed[i] != "+-") or (s != "?" and s not in allowed[i])]


_W: dict[str, Any] = {}


def outside_kinds(merged: PEFeatureExtractor, z: bytes) -> list[str]:
    """The (group, kind) of the items that keep `z` out of the fill population (located past its end)."""
    allowed = set(FILL_PAST_END) | set(LOOSE_PAST_END_KINDS)
    return sorted({f"{item.group}:{item.kind}" for item in merged.item_table(z).items
                   if (item.group, item.kind) not in allowed
                   and any(hi > len(z) for _, hi in item.locating)})


def second_append(filled: bytes, spec: dict[str, Any], rng: np.random.Generator) -> dict[str, Any]:
    """
    For a fill that ends at its structures (`end`): append random bytes up to the end of the last
    section's raw data (at least 4 KiB, at most `MAX_ADDED`), and record what that second append
    moves. Evidence for the closure question: if the import and export features never move, the
    bytes of a directory's declared extent past its terminator are never read.
    """
    if spec["length"] != "end":
        return {}
    sums: SumsFeatureExtractor = _W["sums"]
    names = sums.feature_names
    n = len(filled)
    length = min(max(spec["section_end"], n + 4096), n + MAX_ADDED)
    again = append_fill(filled, [], length, rng.integers(0, 256, size=4096, dtype=np.uint8).tobytes())
    moves = observed_signs(np.asarray(sums.feature_vector(filled)),  # type: ignore[no-untyped-call]
                           np.asarray(sums.feature_vector(again)))  # type: ignore[no-untyped-call]
    named = [f"{names[i]} {s}" for i, s in sorted(moves.items())]
    return {"second_moves": named,
            "second_import_export_moves": [m for m in named if m.startswith(("imports:", "exports:"))],
            "second_violations_fill": [f"{names[i]} {s} (allowed '{a}')"
                                       for i, s, a in violations(moves, _W["fill"])]}


def _column(path: Path, names: list[str]) -> list[str]:
    d = pl.read_csv(path, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    if d["name"].to_list() != [n.split(":", 1)[1] for n in names]:
        raise RuntimeError(f"{path} does not list the sums extractor's features in order.")
    return [s or "" for s in d["op_app_pre"].to_list()]


def _init(db: str, fill: str, loose: str) -> None:
    warnings.filterwarnings("ignore")
    reader = SimpleDBReader(SimpleDB(Path(db), check=False))
    sums = SumsFeatureExtractor()
    _W.update(read=lambda name: bytes(reader.get(name).data), sums=sums,
              merged=fix_quirks(PEFeatureExtractor()),
              fill=_column(Path(fill), sums.feature_names),
              loose=_column(Path(loose), sums.feature_names))


def _check(task: tuple[str, int, int]) -> list[dict[str, Any]]:
    name, label, seed = task
    sums: SumsFeatureExtractor = _W["sums"]
    merged: PEFeatureExtractor = _W["merged"]
    names = sums.feature_names
    z = _W["read"](name)
    try:
        pe = pefile.PE(data=z)
    except (pefile.PEFormatError, AttributeError):
        return [{"name": name, "label": label, "fill_population": False}]
    pre = passes_precondition(merged, z, fill=True)
    if not pre:
        return [{"name": name, "label": label, "fill_population": False}]
    rng = np.random.default_rng([seed, int(name[:8], 16)])
    todo = fills(z, pe, rng)
    if not todo:
        return [{"name": name, "label": label, "fill_population": True, "structures": ""}]
    before = np.asarray(sums.feature_vector(z))  # type: ignore[no-untyped-call]
    rows: list[dict[str, Any]] = []
    for spec, filled in todo:
        if spec["skipped"]:
            rows.append({"name": name, "label": label, "fill_population": True, **spec})
            continue
        try:
            q: Optional[pefile.PE] = pefile.PE(data=filled)
        except (pefile.PEFormatError, AttributeError):
            q = None
        moves = observed_signs(before, np.asarray(sums.feature_vector(filled)))  # type: ignore[no-untyped-call]
        row = {"name": name, "label": label, "fill_population": True, **spec,
               "parses": q is not None, **{f"found_{k}": v for k, v in found(q).items()},
               "population_after": passes_precondition(merged, filled, fill=True),
               "outside_kinds": outside_kinds(merged, filled),
               "changed": len(moves),
               "moves": [f"{names[i]} {s}" for i, s in sorted(moves.items())]}
        for table in ("fill", "loose"):
            row[f"violations_{table}"] = [f"{names[i]} {s} (allowed '{a}')"
                                          for i, s, a in violations(moves, _W[table])]
        row.update(second_append(filled, spec, rng))
        rows.append(row)
    return rows


def report(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Totals, violations by feature, and the fills that leave the fill population."""
    done = [r for r in rows if r.get("structures") and not r["skipped"]]

    def by_feature(key: str, subset: list[dict[str, Any]]) -> list[tuple[str, int]]:
        return Counter(v.split(" (")[0] for r in subset for v in r[key]).most_common()

    out: dict[str, Any] = {
        "files": len({r["name"] for r in rows}),
        "files_fill_population": len({r["name"] for r in rows if r["fill_population"]}),
        "files_filled": len({r["name"] for r in done}),
        "fills": len(done),
        "fills_skipped": sum(bool(r.get("skipped")) for r in rows),
        "fills_parsing": sum(r["parses"] for r in done),
        "by_structures": Counter(r["structures"] for r in done).most_common(),
        "built": {k: sum(r[f"found_{k}"] > 0 for r in done) for k in ("imports", "exports", "relocs")},
    }
    for table in ("fill", "loose"):
        bad = [r for r in done if r[f"violations_{table}"]]
        out[f"fills_violating_{table}"] = len(bad)
        out[f"violations_{table}_by_feature"] = by_feature(f"violations_{table}", bad)[:60]
    out["fills_violating_fill_by_spec"] = Counter(
        f"{r['structures']}/{r['size']}/{r['pad']}/{r['length']}" for r in done
        if r["violations_fill"]).most_common()
    out["leaving_population"] = sum(not r["population_after"] for r in done)
    out["leaving_population_by_spec"] = Counter(
        f"{r['structures']}/{r['length']}" for r in done if not r["population_after"]).most_common()
    out["leaving_population_by_kind"] = Counter(
        k for r in done if not r["population_after"] for k in r["outside_kinds"]).most_common()
    second = [r for r in done if r["length"] == "end"]
    out["second_appends"] = len(second)
    out["second_moving_imports_exports"] = sum(bool(r["second_import_export_moves"]) for r in second)
    out["second_moving_imports_exports_leaving"] = sum(
        bool(r["second_import_export_moves"]) for r in second if not r["population_after"])
    out["second_import_export_moves_by_feature"] = Counter(
        m for r in second for m in r["second_import_export_moves"]).most_common(30)
    out["second_violating_fill"] = sum(bool(r["second_violations_fill"]) for r in second)
    out["second_violations_fill_by_feature"] = Counter(
        v.split(" (")[0] for r in second for v in r["second_violations_fill"]).most_common(30)
    out["verdict_sound"] = out["fills_violating_fill"] == 0
    out["verdict_closed"] = out["leaving_population"] == 0
    return out


################################################################################
# Main
################################################################################


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--files", type=Path, required=True,
                        help="The audit's population check (files.parquet, with category_loose).")
    parser.add_argument("--db", type=Path, required=True, help="The SimpleDB holding the files.")
    parser.add_argument("--fill", type=Path, required=True, help="The fill table (directions_sums.csv).")
    parser.add_argument("--loose", type=Path, required=True, help="The loose table, for contrast.")
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--num_files", type=int, default=0, help="Only the first N files (0: all).")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    df = pl.read_parquet(args.files).filter(pl.col("category_loose") == "incomplete").sort("name")
    tasks = [(n, int(lab), args.seed) for n, lab in zip(df["name"], df["label"])]
    if args.num_files:
        tasks = tasks[: args.num_files]
    print(f"{len(tasks)} incomplete files, {args.workers} workers, fill table {args.fill}", flush=True)
    t0 = time.perf_counter()
    rows: list[dict[str, Any]] = []
    with get_context("forkserver").Pool(args.workers, initializer=_init,
                                         initargs=(str(args.db), str(args.fill), str(args.loose))) as pool:
        for r in tqdm(pool.imap_unordered(_check, tasks), total=len(tasks), mininterval=30,
                      file=sys.stdout):
            rows += r
            for row in r:
                if row.get("violations_fill"):
                    print(f"{row['name'][:12]} {row['structures']}/{row['size']}/{row['length']}: "
                          f"{row['violations_fill'][:3]}", flush=True)
    rows.sort(key=lambda r: (r["name"], r.get("structures", ""), r.get("size", ""),
                             r.get("pad", ""), r.get("length", "")))
    summary = report(rows) | {"seconds": time.perf_counter() - t0}
    args.outdir.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, infer_schema_length=None).write_parquet(args.outdir / "fills.parquet")
    (args.outdir / "report.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if not k.endswith("_by_feature")}))


if __name__ == "__main__":
    main()

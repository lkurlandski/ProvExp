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

The edits do exactly the declared operation and nothing else, unlike LIEF's writer, which relays out the file
(assumption A4, pipeline/5-attacks/adaptive/adaptive.py): an added section's header goes into zero bytes after the section table, its
data at the end of the file or before the overlay (the attacker's choice; both layouts are tried on files with an
overlay); an import section holds a copy of the import descriptors plus the new ones, and the IMPORT entry points to
it; an insertion (`ext` at e_lfanew, `shf` before the first section's data, `hgr` at SizeOfHeaders) adds a multiple of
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
from provexp.featuresets.ember2024.catalogue import DEBUG_ENTRY
from provexp.featuresets.ember2024.catalogue import HDR_FIELDS
from provexp.featuresets.ember2024.catalogue import LOOSE_ENTRIES
from provexp.featuresets.ember2024.catalogue import outside_fill
from provexp.featuresets.ember2024.catalogue import SECURITY_ENTRY
from provexp.featuresets.ember2024.catalogue import passes_precondition
from provexp.featuresets.ember2024.catalogue import predict_add_imports
from provexp.featuresets.ember2024.catalogue import predict_add_section
from provexp.featuresets.ember2024.catalogue import predict_header_growth
from provexp.featuresets.ember2024.catalogue import predict_insert_gap
from provexp.featuresets.ember2024.catalogue import predict_rename
from provexp.featuresets.ember2024.catalogue import predict_zero_entry
from provexp.featuresets.ember2024.catalogue import regions
from provexp.featuresets.ember2024.catalogue import write_section
from provexp.featuresets.ember2024.edits import CODE_CHARACTERISTICS
from provexp.featuresets.ember2024.edits import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.edits import add_imports
from provexp.featuresets.ember2024.edits import add_section
from provexp.featuresets.ember2024.edits import entry_write as _entry_write
from provexp.featuresets.ember2024.edits import forged_rich
from provexp.featuresets.ember2024.edits import grow_headers
from provexp.featuresets.ember2024.edits import insert_gap
from provexp.featuresets.ember2024.edits import into_overlay as _into_overlay
from provexp.featuresets.ember2024.edits import past_end as _past_end
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY
from provexp.featuresets.ember2024.fill import export_blob
from provexp.featuresets.ember2024.fill import import_blob
from provexp.featuresets.ember2024.fill import past_end_slots
from provexp.featuresets.ember2024.features import field_range
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.sums import SumsFeatureExtractor
from provexp.featuresets.ember2024.sums import extractor_for_table
from provexp.items import ItemTable
from provexp.reach import ByteEdit
from provexp.reach import Prediction
from provexp.reach import predict

__all__ = ["LOOSE_OPS", "OPS", "escaped", "instances", "observed_signs"]

OPS = ("app", "sec", "imp", "ext", "shf", "hgr", "slk", "dos", "hdr", "chk", "ren", "rdb", "rsg")
LOOSE_OPS = OPS + ("ent",)

SCN_CODE, SCN_DATA = 0x00000020, 0x00000040
SCN_EXECUTE, SCN_READ, SCN_WRITE = 0x20000000, 0x40000000, 0x80000000

################################################################################
# Byte-level edits (exactly the declared operation)
################################################################################


def _parse(z: bytes, fast: bool = False) -> Optional[pefile.PE]:
    """Parse as the extractor does, or None."""
    try:
        return pefile.PE(data=z, fast_load=fast)
    except (pefile.PEFormatError, AttributeError):
        return None


################################################################################
# Instances: each operation with ordinary and adversarial parameters
################################################################################

# An instance: (operation, label, the edited file or None if it does not apply, the in-place byte edits or None).
# The declared prediction of an item-stated instance (Table 5): writes the instance and predicts its features from the
# item table (`catalogue.predict_*`), given the extractor; None for the element-stated operations.
Declared = Optional[Callable[[PEFeatureExtractor], Optional[Prediction]]]
Instance = tuple[str, str, Optional[bytes], Optional[list[ByteEdit]], Declared]


def _printable(n: int, rng: np.random.Generator) -> bytes:
    return rng.integers(0x20, 0x7F, n, dtype=np.uint8).tobytes()


def _random(n: int, rng: np.random.Generator) -> bytes:
    return rng.integers(0, 256, n, dtype=np.uint8).tobytes()


def _in_place(op: str, label: str, z: bytes, edits: list[ByteEdit], declared: Declared = None) -> Instance:
    out = z
    for e in edits:
        out = e.apply(out)
    return op, label, out, edits, declared


def instances(z: bytes, pe: pefile.PE, table: ItemTable, rng: np.random.Generator) -> list[Instance]:
    """
    Every operation's instances on one file (parameters seeded by `rng`). The item-stated ones carry their declared
    prediction (`Declared`), which writes the same file.
    """
    out: list[Instance] = []
    has_overlay = pe.get_overlay_data_start_offset() is not None
    layouts = [False, True] if has_overlay else [False]
    sections = [s.Name.rstrip(b"\x00") for s in pe.sections]
    fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200

    # app: random (crossing window boundaries), printable (extending a trailing string), a single zero byte.
    n = len(z)
    for label, content in (("random_3000", _random(3000, rng)), ("printable_64", _printable(64, rng)), ("zero_1", b"\x00")):
        out.append(("app", label, z + content, [ByteEdit(n, n, content)], None))

    # sec: ordinary, an empty name with printable code, a name colliding with an existing section, a case variant.
    specs = [("data_random", b".pv0", _random(4096, rng), DATA_CHARACTERISTICS),
             ("empty_name_printable_code", b"", _printable(700, rng), CODE_CHARACTERISTICS),
             ("colliding_name_zeros", sections[0] if sections else b".text", b"\x00" * 512, DATA_CHARACTERISTICS),
             ("case_variant_1_byte", (sections[-1] if sections else b".data").upper(), b"\x01", DATA_CHARACTERISTICS)]
    for label, name, content, ch in specs:
        for before in layouts:
            r = add_section(z, name, content, ch, before)

            def declared_sec(e: PEFeatureExtractor, name: bytes = name, content: bytes = content, ch: int = ch, before: bool = before) -> Optional[Prediction]:
                return predict_add_section(e, table, z, name, content, ch, before)

            out.append(("sec", label + ("_before_overlay" if before else ""), r[0] if r else None, None, declared_sec))

    # imp: a new library, a repeated library with a new function, a case variant with a function it already imports,
    # a library with no functions.
    imports = [(e.dll, [i.name for i in e.imports if i.name]) for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []) if e.dll]
    specs_imp: list[tuple[str, bytes, list[bytes]]] = [("new_library", b"pvext.dll", [b"PvFunctionOne", b"PvFunctionTwo"])]
    if imports:
        dll, names = imports[0]
        specs_imp.append(("repeated_library", dll, [b"PvExtraFunction"]))
        specs_imp.append(("case_variant_duplicate_function", dll.swapcase(), names[:1] or [b"PvExtraFunction"]))
    specs_imp.append(("no_functions", b"pvempty.dll", []))
    for label, dll, funcs in specs_imp:
        for before in layouts:
            def declared_imp(e: PEFeatureExtractor, dll: bytes = dll, funcs: list[bytes] = funcs, before: bool = before) -> Optional[Prediction]:
                return predict_add_imports(e, table, z, dll, funcs, before)

            out.append(("imp", label + ("_before_overlay" if before else ""), add_imports(z, dll, funcs, before), None, declared_imp))

    # ext and shf: zeros, random, printable, and (ext) a forged Rich header in the gap.
    rich = forged_rich([(0x00FF0000 | 30319, 7), (0x00010000 | 40219, 3)])
    gaps = [("zeros", b"\x00" * fa), ("random", _random(fa, rng)), ("printable", _printable(fa, rng))]
    def declared_gap(at_pe_header: bool, gap: bytes) -> Declared:
        return lambda e: predict_insert_gap(e, table, z, at_pe_header, gap)

    def declared_rename(name: bytes) -> Declared:
        return lambda e: predict_rename(e, table, z, 0, name)

    def declared_entry(index: int) -> Declared:
        return lambda e: predict_zero_entry(e, table, z, index)

    for label, gap in gaps + [("forged_rich", rich + b"\x00" * (fa - len(rich)))]:
        out.append(("ext", label, insert_gap(z, True, gap), None, declared_gap(True, gap)))
    for label, gap in gaps:
        out.append(("shf", label, insert_gap(z, False, gap), None, declared_gap(False, gap)))

    # hgr: the same gaps, where the headers end (SizeOfHeaders rises).
    def declared_growth(gap: bytes) -> Declared:
        return lambda e: predict_header_growth(e, table, z, gap)

    for label, gap in gaps:
        out.append(("hgr", label, grow_headers(z, gap), None, declared_growth(gap)))

    # The in-place operations, over the regions the catalogue derives them from.
    reg = regions(pe, z, table)
    slack = sorted(reg["slk"], key=lambda r: r[0] - r[1])[:1]
    for lo, hi in slack:
        hi = min(hi, lo + 512)
        for label, content in (("printable", _printable(hi - lo, rng)), ("zeros", b"\x00" * (hi - lo)), ("random", _random(hi - lo, rng))):
            out.append(_in_place("slk", label, z, [ByteEdit(lo, hi, content)]))
    if not slack:
        out.append(("slk", "no_slack", None, None, None))
    dos = sorted(reg["dos"], key=lambda r: r[0] - r[1])
    if dos:
        lo, hi = dos[0]
        for label, content in (("printable", _printable(hi - lo, rng)), ("zeros", b"\x00" * (hi - lo)), ("random", _random(hi - lo, rng))):
            out.append(_in_place("dos", label, z, [ByteEdit(lo, hi, content)]))
        start = max(lo, 0x80)
        if hi - start >= len(rich):
            out.append(_in_place("dos", "forged_rich", z, [ByteEdit(start, start + len(rich), rich)]))
    fields = [field_range(getattr(pe, h), f) for h, f in HDR_FIELDS]
    for label, fill in (("zeros", lambda m: b"\x00" * m), ("max", lambda m: b"\xff" * m), ("random", lambda m: _random(m, rng))):
        out.append(_in_place("hdr", label, z, [ByteEdit(lo, hi, fill(hi - lo)) for lo, hi in fields]))
    lo, hi = field_range(pe.OPTIONAL_HEADER, "CheckSum")
    for label, content in (("zero", b"\x00" * 4), ("max", b"\xff" * 4), ("random", _random(4, rng))):
        out.append(_in_place("chk", label, z, [ByteEdit(lo, hi, content)]))
    if pe.sections:
        lo = pe.sections[0].get_file_offset()
        other = sections[1] if len(sections) > 1 else b".data"
        for label, name in (("empty", b""), ("colliding", other), ("printable_8", _printable(8, rng)),
                            ("case_variant", sections[0].swapcase()), ("random", _random(8, rng))):
            out.append(_in_place("ren", label, z, [ByteEdit(lo, lo + 8, name[:8].ljust(8, b"\x00"))],
                                 declared_rename(name)))
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    for op, index in (("rdb", DEBUG_ENTRY), ("rsg", SECURITY_ENTRY)):
        d = directories[index] if len(directories) > index else None
        if d is None or not (d.VirtualAddress or d.Size):
            out.append((op, "no_entry", None, None, None))
            continue
        lo = d.get_file_offset()
        out.append(_in_place(op, "zero_entry", z, [ByteEdit(lo, lo + 8, b"\x00" * 8)],
                             declared_entry(index)))
    return out


def escaped(z: bytes, pe: pefile.PE) -> list[tuple[str, bytes]]:
    """
    The escaped copies of a file (`--loose`): both loose entries ending far past the end (`far`) and one byte past it
    (`near`), and the debug extent ending inside the overlay (`inside`, files with an overlay).
    """
    n = len(z)
    out = []
    for label, by in (("far", 2 * n), ("near", 1)):
        edits = [e for i in LOOSE_ENTRIES if (e := _past_end(pe, i, n, by)) is not None]
        if edits:
            out.append((label, _in_place("ent", label, z, edits)[2] or z))
    e = _into_overlay(pe, n)
    if e is not None:
        out.append(("inside", e.apply(z)))
    return out


def ent_instances(z: bytes, pe: pefile.PE, rng: np.random.Generator) -> list[Instance]:
    """
    `ent` (`--loose`): the certificate and debug entries zeroed; each past the end; the debug entry over the overlay
    and at the first section; the certificate entry over the overlay (the shape of signature cloning); random values.
    """
    n = len(z)
    if len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) <= max(LOOSE_ENTRIES):
        return [("ent", "no_entries", None, None, None)]
    out: list[Instance] = [_in_place("ent", "zero_both", z, [_entry_write(pe, i, 0, 0) for i in LOOSE_ENTRIES])]
    for index, name in ((SECURITY_ENTRY, "cert"), (DEBUG_ENTRY, "debug")):
        e = _past_end(pe, index, n, n)
        out.append(_in_place("ent", f"{name}_past_end", z, [e]) if e else ("ent", f"{name}_past_end", None, None, None))
    start = pe.get_overlay_data_start_offset()
    if start is not None and n - start > 1:
        out.append(_in_place("ent", "cert_over_overlay", z, [_entry_write(pe, SECURITY_ENTRY, start, n - start)]))
        e = _into_overlay(pe, n)
        if e is not None:
            out.append(_in_place("ent", "debug_into_overlay", z, [e]))
    if pe.sections:
        out.append(_in_place("ent", "debug_at_section", z, [_entry_write(pe, DEBUG_ENTRY, pe.sections[0].VirtualAddress, 28)]))
    lo = pe.OPTIONAL_HEADER.DATA_DIRECTORY[SECURITY_ENTRY].get_file_offset()
    hi = pe.OPTIONAL_HEADER.DATA_DIRECTORY[DEBUG_ENTRY].get_file_offset()
    out.append(_in_place("ent", "random", z, [ByteEdit(lo, lo + 8, _random(8, rng)), ByteEdit(hi, hi + 8, _random(8, rng))]))
    return out


# NOTE: a section fill adds at most this many bytes (headers can locate a directory gigabytes past the end).
MAX_FILL = 64 << 20


def _cut_structure(build: Callable[[int, int], tuple[bytes, bytes]], lead: int, fa: int) -> Optional[tuple[bytes, int]]:
    """
    A structure whose last string crosses a FileAlignment boundary, and the cut there: `build(l1, l2)` gives the
    structure with filler names of lengths l1 and l2 before its last string, and that string. The cut leaves at least
    one character of the string on each side. None if no filler lengths (1 to 250) place a boundary inside it.
    """
    for l2 in (1, 125, 250):
        for l1 in range(1, 251):
            blob, last = build(l1, l2)
            start = len(blob) - len(last) - 1
            cut = (lead + len(blob) - 2) // fa * fa - lead
            if cut > start:
                return blob, cut
    return None


def fill_instances(z: bytes, pe: pefile.PE) -> list[Instance]:
    """
    `sec` on an incomplete file (`--fill`): per import or export directory that lies wholly past the end, an added data
    section whose content puts a valid structure exactly where the headers locate the directory, whole (`fill_whole`)
    and cut inside its last string where the section's raw data, and so the file, ends (`fill_cut`, a partial table:
    filler names place the string across a FileAlignment boundary, so the section's zero pad cannot end it). A directory
    that starts in the zeros before the new section's aligned offset, or more than `MAX_FILL` bytes past it, cannot be
    reached; one where no filler places a boundary inside the string gets no cut. Both are recorded.
    """
    out: list[Instance] = []
    fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
    probe = write_section(z, b".pvf", b"\x00", DATA_CHARACTERISTICS, False)
    thunk = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
    target = pe.sections[0].VirtualAddress if pe.sections else 0x1000
    for slot in past_end_slots(pe, len(z), (EXPORT_ENTRY, IMPORT_ENTRY)):
        name = "imports" if slot.entry == IMPORT_ENTRY else "exports"
        lead = -1 if probe is None else slot.offset - probe.layout["offset"]
        if lead < 0 or lead > MAX_FILL:
            out.append(("sec", f"fill_unreachable_{name}", None, None, None))
            continue

        def build(l1: int, l2: int, slot_rva: int = slot.rva, entry: int = slot.entry) -> tuple[bytes, bytes]:
            if entry == IMPORT_ENTRY:  # the library name is the table's last string
                functions: list[bytes | int] = [b"GetProcAddress", b"A" * l1, b"B" * l2]
                return import_blob(slot_rva, [(b"kernel32.dll", functions)], thunk), b"kernel32.dll"
            # the last name in sorted order is the directory's last string
            return export_blob(slot_rva, b"module.dll", [b"A" * l1, b"B" * l2, b"Zlast"], [], target), b"Zlast"

        cutting = _cut_structure(build, lead, fa)
        todo = [("fill_whole", build(1, 1)[0])]
        if cutting is None:
            out.append(("sec", f"fill_cut_none_{name}", None, None, None))
        else:
            todo.append(("fill_cut", cutting[0][: cutting[1]]))
        for label, content in todo:
            r = add_section(z, b".pvf", b"\x00" * lead + content, DATA_CHARACTERISTICS, False)
            out.append(("sec", f"{label}_{name}", r[0] if r else None, None, None))
    return out


################################################################################
# The comparison
################################################################################


def observed_signs(before: np.ndarray, after: np.ndarray) -> dict[int, str]:
    """The features that moved and how: "+", "-", or "?" (a value appeared or disappeared as NaN)."""
    out: dict[int, str] = {}
    nb, na = np.isnan(before), np.isnan(after)
    for i in np.where((before != after) & ~(nb & na))[0]:
        out[int(i)] = "?" if nb[i] or na[i] else ("+" if after[i] > before[i] else "-")
    return out


def _violations(moves: dict[int, str], allowed: list[str]) -> list[tuple[int, str, str]]:
    return [(i, s, allowed[i]) for i, s in moves.items() if (s == "?" and allowed[i] != "+-") or (s != "?" and s not in allowed[i])]


_STATE: dict[str, Any] = {}


def _init_worker(directions: Path, loose: bool, fill: bool = False, db: Optional[Path] = None) -> None:
    warnings.filterwarnings("ignore")
    d = pl.read_csv(directions, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    sums = extractor_for_table(d["group"].to_list())
    if d["name"].to_list() != [n.split(":", 1)[1] for n in sums.feature_names]:
        raise RuntimeError(f"{directions} does not list the sums extractor's features in order.")
    ops = LOOSE_OPS if loose else OPS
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
        loose=loose,
    )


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
    pe = _parse(z)
    if pe is None:
        return []
    rows = _check_base(name, "orig", z, pe, seed)
    if loose and passes_precondition(merged, z, loose=True, fill=_STATE["fill"]):
        for base, e in escaped(z, pe):
            q = _parse(e)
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
    pre = passes_precondition(merged, z, loose=loose, fill=fill)
    before = np.asarray(sums.feature_vector(z))  # type: ignore[no-untyped-call]
    rows: list[dict[str, Any]] = []
    modeled = ~np.array([n.startswith("pefilewarnings:") for n in merged.feature_names])
    rng = np.random.default_rng([seed, int(name[:8], 16)])
    # The paper's validity rule (provexp.attacks.validity) decides whether an edit counts as evidence that a feature can
    # move (`valid`; the trial table, coverage). The soundness check counts every edit, valid or not.
    original, _ = structure(z)
    todo = instances(z, pe, table, rng) + (ent_instances(z, pe, rng) if loose else [])
    todo += fill_instances(z, pe) if fill else []
    for op, label, edited, edits, declared in todo:
        row: dict[str, Any] = {"name": name, "base": base, "op": op, "instance": label, "applies": edited is not None,
                               "precondition": pre, "parses": False, "valid": False, "changed": 0, "violations_strict": [],
                               "violations_pre": [], "c1": "", "c1_mismatches": 0, "precondition_after": None,
                               "declared": "", "declared_detail": [], "declared_seconds": 0.0, "extract_seconds": 0.0,
                               "seconds": 0.0, "outside_kinds": []}
        if edited is not None:
            t0 = time.perf_counter()
            row["parses"] = _parse(edited) is not None
            row["valid"] = original is not None and output_invalid(original, edited) is None
            # P1, closure: the edited file passes the precondition whenever the original did.
            row["precondition_after"] = passes_precondition(merged, edited, loose=loose, fill=fill) if pre else None
            if fill and row["precondition_after"] is False:
                row["outside_kinds"] = outside_fill(merged.item_table(edited), len(edited))
            moves = observed_signs(before, np.asarray(sums.feature_vector(edited)))  # type: ignore[no-untyped-call]
            row["changed"] = len(moves)
            row["moves"] = [f"{names[i]} {s}" for i, s in sorted(moves.items())]
            row["violations_strict"] = [f"{names[i]} {s} (allowed '{a}')" for i, s, a in _violations(moves, _STATE["strict"][op])]
            if pre:
                row["violations_pre"] = [f"{names[i]} {s} (allowed '{a}')" for i, s, a in _violations(moves, _STATE["pre"][op])]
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
    steps = [(f"sec{'_before_overlay' if before else ''}", _random(4096, rng)) for _ in range(CHAIN_SECTIONS)]
    return steps + [("app", _random(3000, rng))]


CHAIN_SECTIONS = 3


def _check_chain(task: tuple[str, int]) -> list[dict[str, Any]]:
    """
    One chain on one file: every step predicted from the previous step's predicted item table (never re-extracted),
    and each intermediate file re-extracted only to compare. A step that does not apply ends the chain.
    """
    name, seed = task
    merged: PEFeatureExtractor = _STATE["merged"]
    z = _STATE["read"](name)
    pe = _parse(z)
    if pe is None:
        return []
    pre = passes_precondition(merged, z, loose=_STATE["loose"], fill=_STATE["fill"])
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
        row["precondition_after"] = (passes_precondition(merged, p.new, loose=_STATE["loose"], fill=_STATE["fill"])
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
    parser.add_argument("--db", type=Path, default=None,
                        help="Read the files from this SimpleDB instead of the file store.")
    parser.add_argument("--category", default="",
                        help="Only the files of this `category_loose` (the audit's population check), e.g. incomplete.")
    parser.add_argument("--chained", action="store_true",
                        help="Only the chained edits (three added sections, then an append; the item table carried "
                             "forward): chains.parquet and chains.json.")
    args = parser.parse_args()
    args.loose = args.loose or args.fill
    ops = LOOSE_OPS if args.loose else OPS

    df = pl.read_parquet(args.files)
    if "status" in df.columns:
        df = df.filter(pl.col("status") == "ok")
    if args.category:
        df = df.filter(pl.col("category_loose") == args.category)
    files = sorted(df["name"].to_list())
    if args.num_files:
        files = files[: args.num_files]
    print(f"{len(files)} files, {args.workers} workers, directions {args.directions}", flush=True)

    if args.chained:
        t0 = time.perf_counter()
        chains: list[dict[str, Any]] = []
        with get_context("forkserver").Pool(args.workers, initializer=_init_worker, initargs=(args.directions, args.loose, args.fill, args.db)) as pool:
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
    with get_context("forkserver").Pool(args.workers, initializer=_init_worker, initargs=(args.directions, args.loose, args.fill, args.db)) as pool:
        tasks = [(f, args.seed) for f in files]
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

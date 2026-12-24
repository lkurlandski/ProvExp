"""
The sequence check (docs/evaluation-plan.md, The sequence check): is the net change from a certified incomplete file,
after any sequence of edits, within the direction table? The fill population is not closed, so Proposition 2 does not
extend the table from one edit to a sequence; Proposition 3 (Net changes) asks this of the sequences themselves.

From each file z, the first steps fill content the headers locate past the end, partly (`cut`) or wholly (`whole`):
    imports, exports    an append of a valid table; an added section holding a table cut in its last string
    relocs              an append of valid relocation blocks, cut inside a block or whole
    section             an append of half of the missing section data (printable strings, or random bytes)
    data                an added section of random bytes, and a plain append of printable bytes
    past                an added section that supplies a table past the last section, which the parser drops: whole, with
                        pointers into the headers, in part, or random bytes (`instances.missing_table_fills`)
Then the kinds of sequences that `--kinds` names (by default the first four that were run: pairs, random, additions,
chunks):
    pairs    each first step, then every operation of the catalogue (provexp.featuresets.ember2024.instances), and the
             append that completes what the first step cut
    random   each first step, then 6 random steps: an operation drawn uniformly, then one of its instances; the
             appends and added sections include new fills of the current file, and the pending completion
    additions  the same as random, with the operations that only add (`ADDITIONS`); their union is the additions
             threat model, so `net_union` tests the constraints of a detector certified against additions
    shifts   the same as random, with the operations of the shifts threat model only, against its column (M_shift)
    content  the same as random, with every operation, the content overwrites and the code edits included, against the
             content level's column (M_unused); also once from z itself, so that a content edit can come before any fill
    content_pairs  each first step, then each content overwrite and code edit
    chunks   each whole table, and the missing section data, appended in 5 pieces with a random in-place edit between
Every file on the way is re-extracted and compared twice:
    net      with z, against the union of the columns of the operations used, and against the M_full column (the
             detector's constraints): a violation counts against the guarantee
             A kind of another threat model is held to that model's column instead (`net_level`), since its detector
             is; there the other two columns are reported, not judged.
    step     with the file before it, against the M_full column: the control, which must find violations, since
             completing a cut name moves an import or export from one bucket to another

Outputs, in `{outdir}/`:
    states.parquet   one row per edited file: the sequence, its depth, whether it is in the fill population, violations
    files.parquet    one row per file: its first steps, the fills skipped because they exceed the size limits, errors
    report.json      the counts per group and kind, the violations by feature, `pass`

Usage (smoke on three files):
    PYTHONHASHSEED=0 python pipeline/1-audit/fill-sequences/fill_sequences.py \
        --files artifacts/scaleup/1-audit/fill-sequences/files.parquet \
        --store artifacts/scaleup/1-audit/fill-sequences/files.sqlite \
        --directions artifacts/scaleup/3-directions/fill-exports/directions_sums.csv \
        --outdir artifacts/smoke-fill/1-audit/fill-sequences --num_files 3 --workers 3
"""

from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
import json
from multiprocessing import get_context
from pathlib import Path
import sys
import time
import traceback
from typing import Any
from typing import Optional
import warnings

import numpy as np
import pefile
import polars as pl
from tqdm import tqdm

from provexp.data.filestore import FileStore
from provexp.featuresets.ember2024.catalogue import passes_precondition
from provexp.featuresets.ember2024.catalogue import table_past_sections
from provexp.featuresets.ember2024.catalogue import write_section
from provexp.featuresets.ember2024.directions import CODE
from provexp.featuresets.ember2024.directions import THREAT_MODELS
from provexp.featuresets.ember2024.directions import UNUSED
from provexp.featuresets.ember2024.edits import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.edits import add_section
from provexp.featuresets.ember2024.edits import grow_headers
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY
from provexp.featuresets.ember2024.fill import RELOC_ENTRY
from provexp.featuresets.ember2024.fill import append_fill
from provexp.featuresets.ember2024.fill import export_blob
from provexp.featuresets.ember2024.fill import import_blob
from provexp.featuresets.ember2024.fill import past_end_slots
from provexp.featuresets.ember2024.fill import reloc_blob
from provexp.featuresets.ember2024.instances import LOOSE_OPS
from provexp.featuresets.ember2024.instances import MAX_FILL
from provexp.featuresets.ember2024.instances import code_instances
from provexp.featuresets.ember2024.instances import cut_structure
from provexp.featuresets.ember2024.instances import ent_instances
from provexp.featuresets.ember2024.instances import fill_instances
from provexp.featuresets.ember2024.instances import image_instances
from provexp.featuresets.ember2024.instances import instances
from provexp.featuresets.ember2024.instances import missing_table_fills
from provexp.featuresets.ember2024.instances import observed_signs
from provexp.featuresets.ember2024.instances import parse_pe
from provexp.featuresets.ember2024.instances import random_bytes
from provexp.featuresets.ember2024.instances import unused_instances
from provexp.featuresets.ember2024.instances import violations
from provexp.featuresets.ember2024.sums import extractor_for_table

# The signs a threat model's direction allows.
SIGNS = {"both": "+-", "up": "+", "down": "-", "fixed": ""}
# NOTE: at most this much missing section data is written (it can be gigabytes); longer gaps are filled in part.
MAX_DATA = 1 << 20
# A random sequence ends before a file this long.
MAX_FILE = 128 << 20
# NOTE: on a file whose header declares a larger FileAlignment (6 of the sample's 1,347 files; up to 3.8 GB, which every
# added section or gap is padded to), the operations that pad to it (instances.PADDED_OPS) are skipped, and reported.
MAX_ALIGNMENT = 1 << 20
RANDOM_STEPS = 6
# The operations of the additions threat model.
ADDITIONS = ("app", "sec", "imp")
# The kinds of sequences, and the threat model whose column judges each.
LEVELS = {"first": "M_full", "pairs": "M_full", "random": "M_full", "additions": "M_add", "chunks": "M_full",
          "shifts": "M_shift", "content": "M_unused", "content_pairs": "M_unused"}
DEFAULT_KINDS = ("pairs", "random", "additions", "chunks")
CONTENT = UNUSED + CODE
REPEATS = 2
CHUNKS = 5
# Strings the pattern counts look for, so that a cut falls inside one and the completion changes what it reads as.
TEXT = b"http://example.com/a.exe C:\\Windows\\cmd.exe HKEY_LOCAL_MACHINE\\Software kernel32.dll 10.0.0.1 user@example.com\x00"


################################################################################
# The first steps
################################################################################


def pads(pe: pefile.PE) -> bool:
    """Whether the operations that pad to the file's FileAlignment are tried on it (`MAX_ALIGNMENT`)."""
    return int(pe.OPTIONAL_HEADER.FileAlignment) <= MAX_ALIGNMENT


@dataclass(frozen=True)
class Step:
    """
    One edit.

    Attributes:
        op: The operation (a column of the direction table), or two joined by "+".
        label: What it does.
        new: The edited file.
        rest: The bytes whose append completes what this edit cut (empty: nothing pending).
        whole: For an append that fills, the fill is not cut, and the bytes from `start` on can be split into chunks.
        start: See `whole`.
    """

    op: str
    label: str
    new: bytes
    rest: bytes = b""
    whole: bool = False
    start: int = 0

    @property
    def ops(self) -> frozenset[str]:
        """The operations of the step."""
        return frozenset(self.op.split("+")) if self.op else frozenset()


def missing_data(pe: pefile.PE, n: int) -> int:
    """The bytes of section data the section table locates past the end of the file."""
    return int(max([s.PointerToRawData + s.SizeOfRawData for s in pe.sections if s.SizeOfRawData] + [n])) - n


def fills(z: bytes, pe: pefile.PE, rng: np.random.Generator) -> tuple[list[Step], list[str]]:
    """
    The steps that fill content past the end of `z` (module docstring), and the fills skipped for their size.

    Args:
        z: The file.
        pe: Its parse.
        rng: Draws the random contents and the cuts in section data.

    Returns:
        (steps, the labels skipped).
    """
    out: list[Step] = []
    skipped: list[str] = []
    n = len(z)
    thunk = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
    target = pe.sections[0].VirtualAddress if pe.sections else 0x1000
    fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
    if not pads(pe):
        skipped.append("padded operations: FileAlignment past the size limit")
    probe = write_section(z, b".pvf", b"\x00", DATA_CHARACTERISTICS, False) if pads(pe) else None
    for slot in past_end_slots(pe, n, (EXPORT_ENTRY, IMPORT_ENTRY, RELOC_ENTRY)):
        if slot.entry == IMPORT_ENTRY:
            name, last = "imports", b"kernel32.dll"
            blob = import_blob(slot.rva, [(last, [b"GetProcAddress", b"LoadLibraryA"])], thunk)
            cut = len(blob) - len(last) // 2 - 1
        elif slot.entry == EXPORT_ENTRY:
            name, last = "exports", b"Zlast"
            blob = export_blob(slot.rva, b"module.dll", [b"Run", last], [], target)
            cut = len(blob) - len(last) // 2 - 1
        else:
            name = "relocs"
            blob = reloc_blob([(target, [(3, 4 * i) for i in range(8)]), (target + 0x1000, [(10, 8 * i) for i in range(9)])])
            cut = len(blob) - 7
        if slot.offset - n > MAX_FILL or len(blob) > slot.room:
            skipped.append(f"{name}: {'past the size limit' if len(blob) <= slot.room else 'no room'}")
            continue
        whole = append_fill(z, [(slot.offset, blob)], slot.offset + len(blob), b"\x00")
        at = slot.offset + cut
        out.append(Step("app", f"app_cut_{name}", whole[:at], rest=whole[at:]))
        # NOTE: the chunks cut the table itself; the zeros before it go with the first chunk.
        out.append(Step("app", f"app_whole_{name}", whole, whole=True, start=slot.offset))
        lead = -1 if probe is None else slot.offset - probe.layout["offset"]
        if slot.entry == RELOC_ENTRY or lead < 0:
            continue

        def build(l1: int, l2: int, rva: int = slot.rva, entry: int = slot.entry) -> tuple[bytes, bytes]:
            if entry == IMPORT_ENTRY:
                return import_blob(rva, [(b"kernel32.dll", [b"GetProcAddress", b"A" * l1, b"B" * l2])], thunk), b"kernel32.dll"
            return export_blob(rva, b"module.dll", [b"A" * l1, b"B" * l2, b"Zlast"], [], target), b"Zlast"

        cutting = cut_structure(build, lead, fa)
        if cutting is not None:
            full, k = cutting
            r = add_section(z, b".pvf", b"\x00" * lead + full[:k], DATA_CHARACTERISTICS, False)
            if r is not None:
                out.append(Step("sec", f"sec_cut_{name}", r[0], rest=full[k:]))

    past, op = missing_table_fills(z, pe, rng) if pads(pe) else [], "sec"
    if past and past[0][1] is None:
        # No room for a section header: grow the headers first.
        grown = grow_headers(z, bytes(int(fa)))
        parsed = parse_pe(grown) if grown is not None else None
        past, op = missing_table_fills(grown, parsed, rng) if grown is not None and parsed is not None else past, "hgr+sec"
    if past is None:
        skipped.append("past: no section reaches the table")
    for label, new in past or []:
        if new is None:
            skipped.append("past: no room for a section header")
        else:
            out.append(Step(op, f"{op}_past_{label}", new))

    missing = min(missing_data(pe, n), MAX_DATA)
    if missing > 1:
        for label, content in (("text", (TEXT * (missing // len(TEXT) + 1))[:missing]), ("random", random_bytes(missing, rng))):
            cut = int(rng.integers(1, missing))
            out.append(Step("app", f"app_cut_section_{label}", z + content[:cut], rest=content[cut:]))
            out.append(Step("app", f"app_whole_section_{label}", z + content, whole=True, start=n))
    r = add_section(z, b".pvd", random_bytes(4096, rng), DATA_CHARACTERISTICS, False) if pads(pe) else None
    if r is not None:
        out.append(Step("sec", "sec_data", r[0]))
    text = (TEXT * 3)[:200]
    out.append(Step("app", "app_text", z + text, rest=TEXT[200 % len(TEXT):]))
    return out, skipped


################################################################################
# One file
################################################################################

_STATE: dict[str, Any] = {}


def _init_worker(store: Path, directions: Path, image: bool = False, kinds: tuple[str, ...] = DEFAULT_KINDS) -> None:
    warnings.filterwarnings("ignore")
    d = pl.read_csv(directions, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    sums = extractor_for_table(d["group"].to_list())
    if d["name"].to_list() != [n.split(":", 1)[1] for n in sums.feature_names]:
        raise RuntimeError(f"{directions} does not list the extractor's features in order.")
    _STATE.update(
        store=FileStore(store), sums=sums, merged=fix_quirks(PEFeatureExtractor()),
        columns={op: [s or "" for s in d[f"op_{op}_pre"].to_list()] for op in LOOSE_OPS + CONTENT
                 if f"op_{op}_pre" in d.columns},
        full=[SIGNS[s] for s in d["M_full_pre"].to_list()], image=image, kinds=kinds,
        levels={m: [SIGNS[s] for s in d[f"{m}_pre"].to_list()] for m in {LEVELS[k] for k in kinds} | {"M_full"}},
    )
    if any(LEVELS[k] == "M_unused" for k in kinds) and not set(CONTENT) <= set(_STATE["columns"]):
        raise RuntimeError(f"{directions} lacks a column for one of {CONTENT}.")
    # The write of SizeOfImage alone is no operation of the table: the detector's constraints must allow it.
    _STATE["columns"]["img"] = _STATE["full"]


class _Recorder:
    """The rows of one file's sequences: every edited file compared with the original and with the file before it."""

    def __init__(self, name: str, group: str, z: bytes) -> None:
        self.base = {"name": name, "group": group}
        self.names: list[str] = _STATE["sums"].feature_names
        self.original = self.features(z)
        self.rows: list[dict[str, Any]] = []
        self._unions: dict[frozenset[str], list[str]] = {}

    @staticmethod
    def features(z: bytes) -> np.ndarray:
        return np.asarray(_STATE["sums"].feature_vector(z))

    def _union(self, ops: frozenset[str]) -> list[str]:
        if ops not in self._unions:
            columns = [_STATE["columns"][op] for op in sorted(ops)]
            self._unions[ops] = ["".join(s for s in "+-" if any(s in c for c in cell)) for cell in zip(*columns)]
        return self._unions[ops]

    def add(self, kind: str, first: str, depth: int, ops: frozenset[str], step: str, before: np.ndarray,
            new: bytes) -> np.ndarray:
        """Record one edited file; return its features."""
        x = self.features(new)
        net, last = observed_signs(self.original, x), observed_signs(before, x)

        def named(moves: dict[int, str], allowed: list[str]) -> list[str]:
            return [self.names[i] + s for i, s, _ in violations(moves, allowed)]

        self.rows.append({
            **self.base, "kind": kind, "first": first, "depth": depth, "ops": ",".join(sorted(ops)), "step": step,
            "length": len(new), "parses": parse_pe(new) is not None,
            "in_population": passes_precondition(_STATE["merged"], new, fill=True, image=_STATE["image"]), "moved": len(net),
            "net_union": named(net, self._union(ops)), "net_full": named(net, _STATE["full"]),
            "net_level": named(net, _STATE["levels"][LEVELS[kind]]), "step_full": named(last, _STATE["full"]),
        })
        return x


def _content(z: bytes, pe: pefile.PE, rng: np.random.Generator) -> list[tuple[str, str, bytes]]:
    """Every content overwrite and code edit that applies to `z`; a displacement is a sequence of three operations."""
    table = _STATE["merged"].item_table(z)
    every = unused_instances(z, pe, table, rng) + (code_instances(z, pe, table, rng) if pads(pe) else [])
    return [("cod+rel+sec" if op == "dsp" else op, label, new) for op, label, new, _, _ in every
            if new is not None and new != z]


def _catalogue(z: bytes, pe: pefile.PE, rng: np.random.Generator) -> list[tuple[str, str, bytes]]:
    """Every instance of the catalogue that applies to `z`, the section fills included."""
    table = _STATE["merged"].item_table(z)
    every = instances(z, pe, table, rng, padded=pads(pe)) + ent_instances(z, pe, rng)
    if pads(pe):
        every += fill_instances(z, pe)
    if _STATE["image"]:
        every += image_instances(z, pe)
    return [(op, label, new) for op, label, new, _, _ in every if new is not None and new != z]


def _draw(z: bytes, rest: bytes, rng: np.random.Generator, in_place: bool = False,
          only: Optional[tuple[str, ...]] = None) -> Optional[Step]:
    """
    A random step from `z`: an operation drawn uniformly among those that apply (and are in `only`), then one of its
    instances.
    """
    pe = parse_pe(z)
    if pe is None:
        return None
    steps = [Step(*s) for s in _catalogue(z, pe, rng)]
    if only is not None and set(CONTENT) <= set(only):
        steps += [Step(*s) for s in _content(z, pe, rng)]
    if in_place:
        steps = [s for s in steps if len(s.new) == len(z)]
    else:
        steps += fills(z, pe, rng)[0]
        if rest:
            steps.append(Step("app", "complete", z + rest))
    if only is not None:
        steps = [s for s in steps if s.ops <= set(only)]
    if not steps:
        return None
    ops = sorted({s.op for s in steps})
    op = ops[int(rng.integers(len(ops)))]
    steps = [s for s in steps if s.op == op]
    return steps[int(rng.integers(len(steps)))]


def _pairs(rec: _Recorder, first: Step, x: np.ndarray, rng: np.random.Generator) -> None:
    """`first`, then each operation of the catalogue, and the completions."""
    pe = parse_pe(first.new)
    if pe is None:
        return
    todo = _catalogue(first.new, pe, rng)
    if first.rest:
        todo.append(("app", "complete", first.new + first.rest))
        todo.append(("app", "complete_random", first.new + first.rest + random_bytes(4096, rng)))
    for op, label, new in todo:
        rec.add("pairs", first.label, 2, first.ops | {op}, f"{op}/{label}", x, new)


def _random(rec: _Recorder, first: Step, x: np.ndarray, rng: np.random.Generator, complete: bool,
            only: Optional[tuple[str, ...]] = None, kind: str = "random") -> None:
    """`first`, then random steps (of the operations in `only`); with `complete`, the second completes what it cut."""
    z, rest, ops = first.new, first.rest, first.ops
    for depth in range(2, RANDOM_STEPS + 2):
        step = Step("app", "complete", z + rest) if complete and rest and depth == 2 else _draw(z, rest, rng, only=only)
        if step is None or len(step.new) > MAX_FILE:
            return
        ops |= step.ops
        x = rec.add(kind, first.label, depth, ops, f"{step.op}/{step.label}", x, step.new)
        # An edit that keeps the length leaves the cut at the end of the file, so it can still be completed.
        rest = step.rest or (rest if len(step.new) == len(z) else b"")
        z = step.new


def _chunks(rec: _Recorder, z: bytes, whole: Step, rng: np.random.Generator) -> None:
    """The appended bytes of `whole` in pieces, a random in-place edit between two pieces."""
    n, end = max(whole.start, len(z)), len(whole.new)
    if end - n < CHUNKS:
        return
    cuts = sorted(int(c) for c in rng.choice(np.arange(n + 1, end), CHUNKS - 1, replace=False)) + [end]
    x, at, depth, ops = rec.original, len(z), 0, frozenset({"app"})
    for cut in cuts:
        z, at, depth = z + whole.new[at:cut], cut, depth + 1
        x = rec.add("chunks", whole.label, depth, ops, "app/chunk", x, z)
        step = _draw(z, b"", rng, in_place=True) if cut != end else None
        if step is not None:
            z, ops, depth = step.new, ops | step.ops, depth + 1
            x = rec.add("chunks", whole.label, depth, ops, f"{step.op}/{step.label}", x, z)


def _drops(z: bytes) -> bool:
    """Whether the parser still drops a table that points past the last section."""
    pe = parse_pe(z, fast=True)
    return pe is None or table_past_sections(pe)


def check_file(task: tuple[str, str, int]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """
    Every sequence from one file.

    Args:
        task: (name, group, seed).

    Returns:
        (the file's row, the rows of its edited files).
    """
    name, group, seed = task
    t0 = time.perf_counter()
    info: dict[str, Any] = {"name": name, "group": group, "first_steps": [], "supplied": [], "skipped": [], "error": None}
    rows: list[dict[str, Any]] = []
    try:
        z = _STATE["store"].get(name)
        pe = parse_pe(z)
        if pe is None or not passes_precondition(_STATE["merged"], z, fill=True, image=_STATE["image"]):
            raise RuntimeError("The file is not in the fill population.")
        key = [seed, int(name[:8], 16)]
        rec = _Recorder(name, group, z)
        rows = rec.rows
        steps, info["skipped"] = fills(z, pe, np.random.default_rng(key))
        info["first_steps"] = [s.label for s in steps]
        info["supplied"] = [s.label for s in steps if "_past_" in s.label and not _drops(s.new)]
        for k, first in enumerate(steps):
            rng = np.random.default_rng([*key, k])
            kinds = _STATE["kinds"]
            x = rec.add("first", first.label, 1, first.ops, f"{first.op}/{first.label}", rec.original, first.new)
            if group == "past" and not info["supplied"]:
                # No section makes this file's table appear: its sequences are those of any other file.
                continue
            if "pairs" in kinds:
                _pairs(rec, first, x, rng)
            for repeat in range(REPEATS):
                if "random" in kinds:
                    _random(rec, first, x, rng, complete=repeat == 0)
            if "additions" in kinds and first.ops <= set(ADDITIONS):
                _random(rec, first, x, rng, complete=False, only=ADDITIONS, kind="additions")
            if "chunks" in kinds and first.whole:
                _chunks(rec, z, first, rng)
            for repeat in range(REPEATS):
                if "shifts" in kinds:
                    _random(rec, first, x, rng, complete=repeat == 0, only=THREAT_MODELS["M_shift"], kind="shifts")
                if "content" in kinds:
                    _random(rec, first, x, rng, complete=repeat == 0, only=(*THREAT_MODELS["M_unused"], "img"),
                            kind="content")
            parsed = parse_pe(first.new) if "content_pairs" in kinds else None
            for op, label, new in _content(first.new, parsed, rng) if parsed is not None else []:
                rec.add("content_pairs", first.label, 2, first.ops | set(op.split("+")), f"{op}/{label}", x, new)
        if "content" in _STATE["kinds"]:
            _random(rec, Step("", "none", z), rec.original, np.random.default_rng([*key, len(steps)]), complete=False,
                    only=(*THREAT_MODELS["M_unused"], "img"), kind="content")
    except Exception:  # noqa: BLE001
        info["error"] = traceback.format_exc()[-1500:]
    info["states"], info["seconds"] = len(rows), time.perf_counter() - t0
    return info, rows


################################################################################
# The report
################################################################################

CHECKS = ("net_union", "net_full", "net_level", "step_full")


def summarize(files: pl.DataFrame, states: pl.DataFrame) -> dict[str, Any]:
    """The counts of report.json."""
    bad = [(pl.col(c).list.len() > 0).alias(c) for c in CHECKS]
    flags = states.select("name", "group", "kind", "first", "depth", "in_population", "parses", *bad)

    def count(d: pl.DataFrame) -> dict[str, Any]:
        out: dict[str, Any] = {"files": d["name"].n_unique(), "states": d.height,
                               "outside_population": int((~d["in_population"]).sum()),
                               "do_not_parse": int((~d["parses"]).sum())}
        for c in CHECKS:
            out[c] = {"states": int(d[c].sum()), "files": d.filter(pl.col(c))["name"].n_unique()}
        return out

    report: dict[str, Any] = {"files": files.height, "errors": int(files["error"].is_not_null().sum()),
                              "files_by_group": dict(files["group"].value_counts().rows()),
                              "skipped_fills": dict(Counter(s for x in files["skipped"] for s in x)),
                              "supplied": dict(Counter(s for x in files["supplied"] for s in x)),
                              "files_supplied": int((files["supplied"].list.len() > 0).sum()),
                              "first_steps": dict(Counter(s for x in files["first_steps"] for s in x).most_common()),
                              "total": count(flags)}
    for key in ("group", "kind", "first", "depth"):
        report[f"by_{key}"] = {str(v): count(flags.filter(pl.col(key) == v)) for v in flags[key].unique().sort()}
    for c in CHECKS:
        report[f"{c}_features"] = dict(Counter(f for x in states[c] for f in x).most_common(50))
    # The first two columns judge the kinds of the full threat model and of additions; `net_level` judges every kind.
    judged = flags.filter(pl.col("kind").is_in(["first", *DEFAULT_KINDS]))
    net = int(judged["net_union"].sum()) + int(judged["net_full"].sum()) + report["total"]["net_level"]["states"]
    report["control_found_violations"] = report["total"]["step_full"]["states"] > 0
    report["pass"] = net == 0 and report["errors"] == 0 and report["control_found_violations"]
    return report


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--files", type=Path, required=True, help="sample.py's files.parquet.")
    parser.add_argument("--store", type=Path, required=True, help="sample.py's files.sqlite.")
    parser.add_argument("--directions", type=Path, required=True, help="directions_sums.csv of the fill-exports table.")
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--num_files", type=int, default=0, help="Only the first N files of the list (0: all).")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--image", action="store_true",
                        help="Too large an image admitted; writing SizeOfImage (`img`) joins the operations.")
    parser.add_argument("--kinds", nargs="+", choices=[k for k in LEVELS if k != "first"], default=list(DEFAULT_KINDS),
                        help="The kinds of sequences to run (see above); content and content_pairs need a table with "
                             "the code edits' columns.")
    args = parser.parse_args()
    if args.num_files < 0:
        raise ValueError(f"num_files must not be negative, got {args.num_files}.")

    d = pl.read_parquet(args.files)
    if args.num_files:
        d = d.head(args.num_files)
    # The time goes with the size of the filled files: the largest first, so that none is left running alone at the end.
    d = d.sort(pl.col("length") + pl.col("missing").clip(0, MAX_FILL), descending=True)
    tasks = [(n, g, args.seed) for n, g in d.select("name", "group").iter_rows()]
    print(f"{len(tasks)} files, {args.workers} workers, directions {args.directions}", flush=True)
    files: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    with get_context("forkserver").Pool(args.workers, _init_worker, (args.store, args.directions, args.image, tuple(args.kinds))) as pool:
        for info, r in tqdm(pool.imap_unordered(check_file, tasks), total=len(tasks), mininterval=10, file=sys.stdout):
            files.append(info)
            rows += r
            found = [x for x in r if x["net_level"]]
            if found or info["error"]:
                print(f"{info['name']}: {len(found)} net violations; {info['error'] or found[0]}", flush=True)

    args.outdir.mkdir(parents=True, exist_ok=True)
    f = pl.DataFrame(files, infer_schema_length=None, schema_overrides={"error": pl.String})
    s = pl.DataFrame(rows, infer_schema_length=None).sort("name", maintain_order=True)
    f.sort("name").write_parquet(args.outdir / "files.parquet")
    s.write_parquet(args.outdir / "states.parquet")
    report = summarize(f, s)
    (args.outdir / "report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ("files", "errors", "skipped_fills", "by_group", "by_kind", "pass")}, indent=1))
    print("seconds per file:", f["seconds"].describe().rows())


if __name__ == "__main__":
    main()

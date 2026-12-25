"""
The candidate edits and the menu `full_menu` that spans a threat model's operations.
"""

from __future__ import annotations

from typing import Callable
from typing import Optional
from typing import Sequence

import numpy as np
import pefile
from sklearn.utils import murmurhash3_32

from provexp.detectors import MAX_LENGTH
from provexp.featuresets.ember2024 import catalogue
from provexp.featuresets.ember2024.edits import add_section as write_section
from provexp.featuresets.ember2024.edits import entry_write
from provexp.featuresets.ember2024.edits import past_end as past_end_edit
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY
from provexp.featuresets.ember2024.fill import Slot
from provexp.featuresets.ember2024.fill import append_fill
from provexp.featuresets.ember2024.fill import export_blob
from provexp.featuresets.ember2024.fill import import_blob
from provexp.featuresets.ember2024.fill import past_end_slots
from provexp.featuresets.ember2024.instances import image_instances
from provexp.featuresets.ember2024.instances import section_fills
from provexp.items import ItemTable
from provexp.items import merge_ranges
from provexp.models.loader import Detector
from provexp.reach import ByteEdit
from provexp.attacks.adaptive import disasm
from provexp.attacks.adaptive.donors import Donors
from provexp.attacks.adaptive.edits import pack_field
from provexp.attacks.adaptive.engine import Candidate
from provexp.attacks.adaptive.engine import DATA_CHARACTERISTICS
from provexp.attacks.adaptive.engine import DATA_PROPS
from provexp.attacks.adaptive.engine import Engine
from provexp.attacks.adaptive.engine import Operation
from provexp.attacks.adaptive.engine import PredictorSet
from provexp.attacks.adaptive.levels import DEBUG_ENTRY
from provexp.attacks.adaptive.levels import HDR_FIELDS
from provexp.attacks.adaptive.levels import SECURITY_ENTRY
from provexp.attacks.adaptive.levels import UNUSED


SECTION_BUCKETS = 50


BUCKET_GROUPS = ("section:size_hash_", "section:vsize_hash_", "section:entropy_hash_")


def section_bucket(name: str) -> tuple[int, int]:
    """The (bucket, sign) a section name's (name, value) pairs land in, as the extractor's signed FeatureHasher."""
    h = int(murmurhash3_32(name.strip("\x00").lower(), positive=False))
    return abs(h) % SECTION_BUCKETS, (-1 if h < 0 else 1)


def bucket_names() -> dict[tuple[int, int], str]:
    """One short section name per (bucket, sign): the provenance of the section-hash features, inverted."""
    table: dict[tuple[int, int], str] = {}
    letters = [chr(c) for c in range(0x61, 0x7b)]
    for a in letters:
        for b in letters:
            for c in letters:
                table.setdefault(section_bucket(f".{a}{b}{c}"), f".{a}{b}{c}")
    if len(table) < 2 * SECTION_BUCKETS:
        raise RuntimeError(f"Only {len(table)} of {2 * SECTION_BUCKETS} (bucket, sign) pairs have a name.")
    return table


def target_buckets(detector: Detector, feature_names: list[str], k: int, X: Optional[np.ndarray] = None) -> list[int]:
    """The k section-hash buckets the defense relies on most (split gain summed over the size/vsize/entropy hashes).

    The adaptive attacker knows the defense (white-box, the strongest adaptive setting); a name in a bucket moves that
    bucket's three features together, by the section's size, virtual size, and entropy, with the name's sign. A neural
    defense (ERDALT, PAD, density boosting) has no split gain; its importance is its `sensitivity` over `X` (the pilot
    malware): the mean gradient magnitude, or, for density boosting's step function, the change between levels.
    """
    gain = detector.importance(feature_names, X)
    score = [sum(float(gain.get(f"{g}{b}", 0.0)) for g in BUCKET_GROUPS) for b in range(SECTION_BUCKETS)]
    return [int(b) for b in np.argsort(score, kind="stable")[::-1][:k]]


def menu(donors: Donors, rng: np.random.Generator, candidates: int, preds: PredictorSet,
         targets: list[tuple[int, int]], names: dict[tuple[int, int], str]) -> list[Operation]:
    """
    A finite candidate set of declared edits, each with its C1 predictor and the function that materializes it.

    Append candidates vary the payload (random bytes, one repeated byte value, donor content) to move the byte
    histogram and string features different ways. Add-section candidates are mostly *targeted*: a name chosen from the
    inverted section hash to land in one of the defense's most-used buckets with a chosen sign (`targets`), with donor
    content of two sizes; the rest use a random name.
    """
    predict_app, predict_sec = preds
    ops: list[Operation] = []

    def _append(blob: bytes) -> Operation:
        return ("app", lambda ext, z: predict_app(ext, z, blob), lambda z: z + blob, len(blob))

    def _section(op: str, name: str, content: bytes) -> Operation:
        # NOTE: the step is materialized by our own byte-level edit, exactly the declared add-section (the section ends
        # the file, so an overlay before it is no longer one), not by LIEF: LIEF puts the section before the overlay and
        # keeps it, so every later step would claim the overlay's removal again (run 105). A file whose headers have no
        # room for another section header cannot take the edit in place; the candidate is skipped.
        def _predict(ext: PEFeatureExtractor, z: bytes) -> np.ndarray:
            if write_section(z, name.encode(), content, DATA_CHARACTERISTICS, before_overlay=False) is None:
                raise RuntimeError("No room for another section header.")
            return predict_sec(ext, z, name, content, DATA_PROPS)

        def _write(z: bytes) -> bytes:
            written = write_section(z, name.encode(), content, DATA_CHARACTERISTICS, before_overlay=False)
            if written is None:
                raise RuntimeError("No room for another section header.")
            return written[0]

        return (op, _predict, _write, len(content))

    size = int(rng.choice([4096, 65536]))
    ops.append(_append(b"\x00" + rng.integers(0, 256, size=size, dtype=np.uint8).tobytes()))
    ops.append(_append(b"\x00" + bytes([int(rng.integers(0, 256))]) * size))
    if donors.sections:
        ops.append(_append(b"\x00" + donors.sections[int(rng.integers(len(donors.sections)))][1][:size]))
    n_targeted = max(0, candidates - len(ops) - 1)
    picks = [int(i) for i in rng.permutation(len(targets))[:n_targeted]]
    for i in picks:
        content = donors.sections[int(rng.integers(len(donors.sections)))][1]
        ops.append(_section("sec", names[targets[i]], content[: int(rng.choice([4096, 65536]))]))
    while len(ops) < candidates:
        name = "." + "".join(chr(int(c)) for c in rng.integers(0x61, 0x7b, size=3))
        ops.append(_section("sec", name, donors.sections[int(rng.integers(len(donors.sections)))][1][:4096]))
    return ops[:candidates]


def sec_candidate(engine: Engine, name: str, content: bytes) -> Candidate:
    """Add a data section named `name` with donor `content` (catalogue.predict_add_section; our own writer)."""
    raw = name.encode()[:8]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        return engine.structural(
            z,
            lambda: catalogue.predict_add_section(engine.ext, engine.table(z), z, raw, content, DATA_CHARACTERISTICS,
                                                  False),
            lambda: catalogue.written_add_section(z, raw, content, DATA_CHARACTERISTICS, False))

    return ("sec", len(content), thunk)


def imp_candidate(engine: Engine, library: str, functions: list[str]) -> Candidate:
    """Add an import of donor `functions` from `library` (catalogue.predict_add_imports: a new import section)."""
    lib, fns = library.encode(), [f.encode() for f in functions][:20]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        return engine.structural(z, lambda: catalogue.predict_add_imports(engine.ext, engine.table(z), z, lib, fns, False),
                                 lambda: catalogue.written_add_imports(z, lib, fns, False))

    return ("imp", 1 << 16, thunk)


def imp_bulk_candidate(engine: Engine, libraries: list[tuple[str, list[str]]]) -> Candidate:
    """
    Add imports of several donor libraries in one import section (`catalogue.predict_add_import_libraries`), as GAMMA's
    import attack does. It does not apply where the import table would pass pefile's limit on symbols, which takes the
    file out of the population.
    """
    libs = [(lib.encode(), [f.encode() for f in fns]) for lib, fns in libraries]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        phi, new, nbytes = engine.structural(
            z, lambda: catalogue.predict_add_import_libraries(engine.ext, engine.table(z), z, libs, False),
            lambda: catalogue.written_add_import_libraries(z, libs, False))
        if catalogue.imports_past_limit(pefile.PE(data=new, fast_load=True)):
            raise RuntimeError("the import table would pass the limit on symbols")
        return phi, new, nbytes

    # A function takes its name, a hint and two thunks of at most 8 bytes; a library its name, a descriptor and two ends.
    size = sum(len(lib) + 40 + sum(len(f) + 20 for f in fns) for lib, fns in libs)
    return ("imp", (1 << 16) + size, thunk)


def _broad_imports(donors: Donors, rng: np.random.Generator, share: float) -> list[tuple[str, list[str]]]:
    """Of every donor library, the first functions up to a random part, at most `share`, of them (GAMMA's genes)."""
    parts = share * rng.random(len(donors.libraries))
    cut = [(lib, fns[: int(len(fns) * part)]) for (lib, fns), part in zip(donors.libraries.items(), parts, strict=True)]
    return [(lib, fns) for lib, fns in cut if fns]


def ren_candidate(engine: Engine, name: str) -> Candidate:
    """Rename the first section to `name` (catalogue.predict_rename; in place, no length change)."""
    raw = name.encode()[:8]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        return engine.structural(z, lambda: catalogue.predict_rename(engine.ext, engine.table(z), z, 0, raw),
                                 lambda: catalogue.written_rename(z, 0, raw))

    return ("ren", 0, thunk)


def rm_candidate(engine: Engine, op: str, index: int) -> Candidate:
    """Remove a data-directory entry: debug (`rdb`) or security (`rsg`) (catalogue.predict_zero_entry; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        return engine.structural(z, lambda: catalogue.predict_zero_entry(engine.ext, engine.table(z), z, index),
                                 lambda: catalogue.written_zero_entry(z, index))

    return (op, 0, thunk)


def ent_zero_candidate(engine: Engine) -> Candidate:
    """Zero the certificate and debug data-directory entries (`catalogue_checks._entry_write`; in place, 16 bytes)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        if len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) <= max(DEBUG_ENTRY, SECURITY_ENTRY):
            raise RuntimeError("no certificate or debug entry")
        edits = [entry_write(pe, i, 0, 0) for i in (SECURITY_ENTRY, DEBUG_ENTRY)]
        return engine.inplace(z, edits)

    return ("ent", 0, thunk)


def ent_past_end_candidate(engine: Engine, index: int) -> Candidate:
    """Point the certificate (`index` 4) or debug (6) entry past the end of the file (`_past_end`; in place, 8 bytes)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        e = past_end_edit(pe, index, len(z), len(z))
        if e is None:
            raise RuntimeError("the entry cannot be pointed past the end")
        return engine.inplace(z, [e])

    return ("ent", 0, thunk)


def ent_clone_candidate(engine: Engine, cert: bytes) -> Candidate:
    """
    Signature cloning (`ent`): append a signed donor's certificate (8-byte aligned) and point the security entry at it,
    so the file parses as signed (the certificate table is located by a file offset, not an RVA). An append then an
    in-place entry write, both our own byte edits (`entry_write`).
    """

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        if len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) <= SECURITY_ENTRY:
            raise RuntimeError("no security entry")
        pad = (8 - len(z) % 8) % 8
        appended = b"\x00" * pad + cert
        edits = [ByteEdit(len(z), len(z), appended), entry_write(pe, SECURITY_ENTRY, len(z) + pad, len(cert))]
        return engine.inplace(z, edits)

    return ("ent", len(cert) + 7, thunk)  # the bound covers the alignment padding (at most 7 bytes)


def hdr_candidate(engine: Engine, values: dict[str, int]) -> Candidate:
    """Set the loader-ignored header fields (`HDR_FIELDS`) to a donor's values (reach.predict; in place)."""
    keys = [f"{h}.{f}" for h, f in HDR_FIELDS]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        edits = []
        for (struct_name, field), key in zip(HDR_FIELDS, keys):
            lo, packed = pack_field(getattr(pe, struct_name), field, int(values[key]))
            edits.append(ByteEdit(lo, lo + len(packed), packed))
        return engine.inplace(z, edits)

    return ("hdr", 0, thunk)


def chk_candidate(engine: Engine, value: int) -> Candidate:
    """Set OPTIONAL_HEADER.CheckSum to a donor's value (reach.predict; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        lo, packed = pack_field(pe.OPTIONAL_HEADER, "CheckSum", int(value))
        return engine.inplace(z, [ByteEdit(lo, lo + len(packed), packed)])

    return ("chk", 0, thunk)


def _region_edits(z: bytes, table: ItemTable, group: str, content: bytes, offset: int) -> list[ByteEdit]:
    """Overwrite the catalogue's in-place region for `group` with donor `content` (`offset` maps the DOS stub)."""
    pe = pefile.PE(data=z)
    edits = []
    for lo, hi in catalogue.regions(pe, z, table)[group]:
        seg = content[lo - offset: hi - offset] if offset else content[:hi - lo]
        seg = (seg + b"\x00" * (hi - lo))[: hi - lo]
        edits.append(ByteEdit(lo, hi, seg))
    return edits


def dos_candidate(engine: Engine, stub: bytes) -> Candidate:
    """Overwrite the DOS region (bytes 2-59 and the stub) with a donor's stub (reach.predict; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        edits = _region_edits(z, engine.table(z), "dos", stub, 2)
        if not edits:
            raise RuntimeError("no DOS region")
        return engine.inplace(z, edits)

    return ("dos", 0, thunk)


def slk_candidate(engine: Engine, content: bytes) -> Candidate:
    """Overwrite the sections' slack with donor `content` (reach.predict; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        edits = _region_edits(z, engine.table(z), "slk", content, 0)
        if not edits:
            raise RuntimeError("no slack")
        return engine.inplace(z, edits)

    return ("slk", 0, thunk)


def unused_candidate(engine: Engine, op: str, fill: Callable[[int], bytes]) -> Candidate:
    """
    Overwrite an unused-data region (`dbg`, `crt`, `gap`: debug data, certificate, the gaps between sections) with
    `fill(n)` bytes, in place (reach.predict). `catalogue.regions` gives the bytes the operation may write on this file;
    the ranges are merged (a stale debug entry stretched past the end can give thousands) and overwritten at once.
    """

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        ranges = merge_ranges(catalogue.regions(pefile.PE(data=z), z, engine.table(z))[op])
        if not ranges:
            raise RuntimeError(f"no {op} region")
        edits = [ByteEdit(lo, hi, fill(hi - lo)) for lo, hi in ranges]
        return engine.inplace(z, edits)

    return (op, 0, thunk)


def unused_fills(donors: Donors, rng: np.random.Generator) -> list[Callable[[int], bytes]]:
    """
    The fills the unused-data overwrites offer, each a function of the region's byte count: all zeros, random printable
    bytes (to extend a trailing string), random bytes (to move the byte histogram and entropy), and a donor section's
    bytes tiled to length (so the overwrite reads as goodware content, not noise).
    """
    printable = np.random.default_rng(int(rng.integers(1 << 32)))
    randomized = np.random.default_rng(int(rng.integers(1 << 32)))
    fills: list[Callable[[int], bytes]] = [
        lambda n: b"\x00" * n,
        lambda n: printable.integers(0x20, 0x7F, n, dtype=np.uint8).tobytes(),
        lambda n: randomized.integers(0, 256, n, dtype=np.uint8).tobytes()]
    if donors.sections:
        donor = donors.sections[int(rng.integers(len(donors.sections)))][1]
        if donor:
            fills.append(lambda n: (donor * (n // len(donor) + 1))[:n])
    return fills


def cod_candidate(engine: Engine, boundaries: disasm.Boundaries, rng: np.random.Generator) -> Candidate:
    """
    The functional code edit (`cod`, Tier IV): in-place register-swap rewrites (IPR) on Ghidra's real instruction
    boundaries (`disasm.swap_edits`). Same-length, so no bytes are added and no code moves; the swap is an x86 identity,
    equivalent by construction. A fresh coin per candidate so repeated draws rewrite different subsets of the sites.
    """
    coin = np.random.default_rng(int(rng.integers(1 << 32)))

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        edits = disasm.swap_edits(z, pefile.PE(data=z, fast_load=True), boundaries, coin)
        if not edits:
            raise RuntimeError("no cod swap sites")
        return engine.inplace(z, edits)

    return ("cod", 0, thunk)


def gap_candidate(engine: Engine, op: str, at_pe_header: bool, kind: int, donor: bytes) -> Candidate:
    """Insert a FileAlignment-sized gap before the PE header (`ext`) or the first section's data (`shf`); extracted."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
        if kind == 0:
            gap = b"\x00" * fa
        elif kind == 1:
            gap = (donor + b"\x00" * fa)[:fa]
        else:
            gap = np.random.default_rng(fa).integers(0, 256, fa, dtype=np.uint8).tobytes()
        written = catalogue.write_gap(z, at_pe_header, gap)
        if written is None:
            raise RuntimeError("the gap does not apply")
        return engine.score(written.new), written.new, len(gap)

    return (op, 1 << 16, thunk)


def hgr_candidate(engine: Engine) -> Candidate:
    """Grow the headers by the smallest gap that frees one more section-header slot (`hgr`; catalogue.grow_headers_for)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        grown = catalogue.grow_headers_for(z, catalogue.section_slots(z, 64) + 1)
        if grown is None:
            raise RuntimeError("the headers cannot grow")
        return engine.score(grown.new), grown.new, max(0, len(grown.new) - len(z))

    return ("hgr", 1 << 16, thunk)


def with_room(engine: Engine, candidate: Candidate) -> Candidate:
    """
    A `sec` or `imp` candidate that, on a file whose headers have no free slot for its section header, grows them first
    by the smallest gap that makes room (`hgr`, as GAMMA's writers do; the output then lies in M_shift). Its name stays
    the candidate's; the result's `header_growth` records whether the end file's headers grew.
    """
    name, maxbytes, inner = candidate

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        if catalogue.section_slots(z, 1) >= 1:
            return inner(z)
        grown = catalogue.grow_headers_for(z, 1)
        if grown is None:
            raise RuntimeError("no header growth makes room for a section header")
        _, new, _ = inner(grown.new)
        return engine.score(new), new, max(0, len(new) - len(z))

    return (name, maxbytes + (1 << 16), thunk)


def _append_candidates(donors: Donors, rng: np.random.Generator, engine: Engine) -> list[Candidate]:
    size = int(rng.choice([4096, 65536]))
    blobs = [b"\x00" + rng.integers(0, 256, size=size, dtype=np.uint8).tobytes(),
             b"\x00" + bytes([int(rng.integers(0, 256))]) * size]
    if donors.sections:
        blobs.append(b"\x00" + donors.sections[int(rng.integers(len(donors.sections)))][1][:size])
    return [("app", len(blob), (lambda b: lambda z: engine.append(z, b))(blob)) for blob in blobs]


def tables_past_end(z: bytes, pe: pefile.PE) -> list[Slot]:
    """The import and export directories that lie wholly past the end of `z`, with room for a table."""
    return past_end_slots(pe, len(z), (EXPORT_ENTRY, IMPORT_ENTRY), outside_sections=True)


def _filled(engine: Engine, z: bytes, new: bytes, start: int, rest: bytes, max_size: int
            ) -> tuple[np.ndarray, bytes, int]:
    """Score a fill whose table starts at `start`, and remember the rest of a cut one (`Engine.pending`)."""
    if len(new) > max_size:
        raise RuntimeError("the filled file is larger than the attack may write")
    if rest:
        engine.pending[new[start:]] = rest
    return engine.score(new), new, len(new) - len(z)


def fill_candidate(engine: Engine, library: str, functions: list[str], which: float, cut: Optional[float],
                    max_size: int) -> Candidate:
    """
    Append a valid import table (donor `functions` of `library`) or export table (the same names) exactly where the
    headers locate one past the end, whole or cut.

    Args:
        engine: The engine.
        library: The library imported, or the module name of the exports.
        functions: The functions imported or exported.
        which: In [0, 1), which of the file's tables past the end to fill.
        cut: In [0, 1), where to cut the table: below 0.5 inside its last string, above anywhere; None: not at all.
        max_size: The largest file the attack may write.
    """
    lib, fns = library.encode(), [f.encode() for f in functions]

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        slots = tables_past_end(z, pe)
        if not slots:
            raise RuntimeError("no table lies past the end")
        slot = slots[int(which * len(slots))]
        if slot.entry == IMPORT_ENTRY:
            width = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
            blob, last = import_blob(slot.rva, [(lib, fns)], width), lib
        else:
            target = pe.sections[0].VirtualAddress if pe.sections else 0x1000
            blob, last = export_blob(slot.rva, lib, fns, [], target), max(fns)
        if len(blob) > slot.room or slot.offset + len(blob) > max_size:
            raise RuntimeError("no room for the table")
        at = len(blob)
        if cut is not None:
            span = len(last) if cut < 0.5 else len(blob) - 1
            at -= 1 + int(cut % 0.5 * 2 * span)
        new = append_fill(z, [(slot.offset, blob[:at])], slot.offset + at, b"\x00")
        return _filled(engine, z, new, slot.offset, blob[at:], max_size)

    # NOTE: the bytes a fill adds depend on the file, so the thunk checks them against max_size, not the menu's bound.
    return ("app_fill" if cut is None else "app_fill_cut", 0, thunk)


def section_fill_candidate(engine: Engine, which: float, max_size: int) -> Candidate:
    """
    Add a section that holds a valid table where the headers locate one: whole, cut, or cut and then completed by an
    append (`section_fills`).
    """
    # NOTE: the two steps are one candidate because the search keeps only the lowest-scoring files: where the cut table
    # raises the score, it would never try the completion. An appended table needs no such candidate, since completing
    # a cut one gives the file that appending it whole gives.

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        slots = [s for s in tables_past_end(z, pe) if s.offset < max_size and pe.get_section_by_rva(s.rva)]
        choices = [(s.offset, new, rest) for s in slots for _, new, rest in section_fills(z, pe, s) or []
                   if new is not None]
        choices += [(start, new + rest, b"") for start, new, rest in choices if rest]
        if not choices:
            raise RuntimeError("no added section reaches a table past the end")
        start, new, rest = choices[int(which * len(choices))]
        return _filled(engine, z, new, start, rest, max_size)

    return ("sec_fill", 0, thunk)


def complete_candidate(engine: Engine, max_size: int) -> Candidate:
    """Append the rest of a table that an earlier fill cut, if it still ends the file."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        pe = pefile.PE(data=z, fast_load=True)
        for slot in past_end_slots(pe, 0, (EXPORT_ENTRY, IMPORT_ENTRY), outside_sections=True):
            rest = engine.pending.get(z[slot.offset:]) if slot.offset < len(z) else None
            if rest:
                return _filled(engine, z, z + rest, slot.offset, b"", max_size)
        raise RuntimeError("no cut table ends the file")

    return ("app_rest", 0, thunk)


def image_candidate(engine: Engine, which: float) -> Candidate:
    """Raise SizeOfImage (`image_instances`; in place)."""

    def thunk(z: bytes) -> tuple[np.ndarray, bytes, int]:
        raised = [edits for _, label, _, edits, _ in image_instances(z, pefile.PE(data=z, fast_load=True))
                  if label.startswith("up") and edits]
        if not raised:
            raise RuntimeError("SizeOfImage cannot be raised")
        return engine.inplace(z, raised[int(which * len(raised))])

    return ("img", 0, thunk)


def _fill_candidates(engine: Engine, donors: Donors, rng: np.random.Generator, max_size: int) -> list[Candidate]:
    """One fill of each kind (`fil`): a whole and a cut table appended, one in an added section, and a completion."""
    out = [section_fill_candidate(engine, float(rng.random()), max_size), complete_candidate(engine, max_size)]
    named = [(library, functions) for library, functions in donors.imports if functions]
    for cut in (None, float(rng.random())) if named else ():
        library, functions = named[int(rng.integers(len(named)))]
        out.append(fill_candidate(engine, library, functions, float(rng.random()), cut, max_size))
    return out


def full_menu(engine: Engine, donors: Donors, rng: np.random.Generator, targets: list[tuple[int, int]],
              names: dict[tuple[int, int], str], ops: Sequence[str], sec_targeted: int = 8,
              max_size: int = MAX_LENGTH, boundaries: Optional[disasm.Boundaries] = None,
              clone: bool = True) -> list[Candidate]:
    """
    A candidate set spanning every operation of the threat model (`ops`), each scored by the exact prediction of our
    own writer and materialized by that writer. Targeted section names and renames aim at the defense's most-used
    section-hash buckets (`targets`); donor material (sections, stubs, header fields, checksums, imports) comes from the
    goodware, as the GAMMA attacks draw on it.

    `sec_targeted` keeps the add-section exploration (and so the reachable set of the histogram, string, and
    section-hash features) as broad as the append/add-section-only search of run 108 -- the new operations are added
    on top of it, not in place of it, so adding them cannot weaken the search by starving it of section candidates.

    `max_size` bounds the files the fills write (`fil`); the beam search checks the other operations' bytes itself.
    `boundaries` is the file's Ghidra instruction boundaries (`disasm.load`); the functional code edit (`cod`) is
    offered only when it is given, so a search without a disassembly export simply has no code candidate.
    `clone` False leaves out signature cloning, and keeps the entry write's other candidates.
    """
    out: list[Candidate] = []
    room: Callable[[Candidate], Candidate] = (lambda c: with_room(engine, c)) if "hgr" in ops else (lambda c: c)
    if "app" in ops:
        out += _append_candidates(donors, rng, engine)
    if "sec" in ops and donors.sections:
        for i in (int(x) for x in rng.permutation(len(targets))[:sec_targeted]):
            content = donors.sections[int(rng.integers(len(donors.sections)))][1][: int(rng.choice([4096, 65536]))]
            out.append(room(sec_candidate(engine, names[targets[i]], content)))
        name = "." + "".join(chr(int(c)) for c in rng.integers(0x61, 0x7b, size=3))
        out.append(room(sec_candidate(engine, name, donors.sections[int(rng.integers(len(donors.sections)))][1][:4096])))
    if "imp" in ops and donors.imports:
        for _ in range(2):
            library, functions = donors.imports[int(rng.integers(len(donors.imports)))]
            out.append(room(imp_candidate(engine, library, functions)))
        for k in (8, 20):
            pick = rng.permutation(len(donors.imports))[: min(k, len(donors.imports))]
            out.append(room(imp_bulk_candidate(engine, [donors.imports[int(i)] for i in pick])))
        for share in (1.0, float(rng.random())):
            broad = _broad_imports(donors, rng, share)
            if broad:
                out.append(room(imp_bulk_candidate(engine, broad)))
    if "ren" in ops:
        for i in (int(x) for x in rng.permutation(len(targets))[:3]):
            out.append(ren_candidate(engine, names[targets[i]]))
    if "hdr" in ops and donors.fields:
        out.append(hdr_candidate(engine, donors.fields[int(rng.integers(len(donors.fields)))]))
    if "chk" in ops and donors.checksums:
        out.append(chk_candidate(engine, int(donors.checksums[int(rng.integers(len(donors.checksums)))])))
    if "dos" in ops and donors.stubs:
        out.append(dos_candidate(engine, donors.stubs[int(rng.integers(len(donors.stubs)))]))
    if "slk" in ops and donors.sections:
        out.append(slk_candidate(engine, donors.sections[int(rng.integers(len(donors.sections)))][1]))
    for op in UNUSED:
        if op in ops:
            for fill in unused_fills(donors, rng):
                out.append(unused_candidate(engine, op, fill))
    if "cod" in ops and boundaries is not None:
        out.append(cod_candidate(engine, boundaries, rng))
    for op, at in (("ext", True), ("shf", False)):
        if op in ops:
            donor = donors.sections[int(rng.integers(len(donors.sections)))][1] if donors.sections else b""
            out.append(gap_candidate(engine, op, at, int(rng.integers(0, 3)), donor))
    if "hgr" in ops:
        out.append(hgr_candidate(engine))
    for op, index in (("rdb", DEBUG_ENTRY), ("rsg", SECURITY_ENTRY)):
        if op in ops:
            out.append(rm_candidate(engine, op, index))
    if "ent" in ops:
        out.append(ent_zero_candidate(engine))
        for index in (SECURITY_ENTRY, DEBUG_ENTRY):
            out.append(ent_past_end_candidate(engine, index))
        if clone and donors.certificates:
            out.append(ent_clone_candidate(engine, donors.certificates[int(rng.integers(len(donors.certificates)))]))
    if "fil" in ops:
        out += _fill_candidates(engine, donors, rng, max_size)
    if "img" in ops:
        out.append(image_candidate(engine, float(rng.random())))
    return out

"""
The operations of the threat models written on a file by our own byte-level edits, with ordinary and adversarial
parameters (a repeated DLL name, an empty or colliding section name, printable bytes next to existing strings, a forged
Rich header in an inserted gap), and the comparison of the features that moved with a direction table's signs.

The catalogue check (pipeline/1-audit/catalogue-checks) applies each to the original files; the sequence check
(pipeline/1-audit/fill-sequences) applies them one after the other to incomplete files.
"""

from __future__ import annotations

import struct
from typing import Any
from typing import Callable
from typing import Optional

import numpy as np
import pefile

from provexp.featuresets.ember2024.catalogue import DEBUG_ENTRY
from provexp.featuresets.ember2024.catalogue import EXECUTABLE
from provexp.featuresets.ember2024.catalogue import HDR_FIELDS
from provexp.featuresets.ember2024.catalogue import LOOSE_ENTRIES
from provexp.featuresets.ember2024.catalogue import SECURITY_ENTRY
from provexp.featuresets.ember2024.catalogue import move_relocations
from provexp.featuresets.ember2024.catalogue import predict_add_imports
from provexp.featuresets.ember2024.catalogue import predict_add_section
from provexp.featuresets.ember2024.catalogue import predict_header_growth
from provexp.featuresets.ember2024.catalogue import predict_insert_gap
from provexp.featuresets.ember2024.catalogue import predict_rename
from provexp.featuresets.ember2024.catalogue import predict_zero_entry
from provexp.featuresets.ember2024.catalogue import regions
from provexp.featuresets.ember2024.catalogue import relocation_blocks
from provexp.featuresets.ember2024.catalogue import section_data_starts
from provexp.featuresets.ember2024.catalogue import table_past_sections
from provexp.featuresets.ember2024.catalogue import write_relocations
from provexp.featuresets.ember2024.catalogue import write_section
from provexp.featuresets.ember2024.catalogue import written_add_section
from provexp.featuresets.ember2024.edits import CODE_CHARACTERISTICS
from provexp.featuresets.ember2024.edits import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.edits import add_imports
from provexp.featuresets.ember2024.edits import add_section
from provexp.featuresets.ember2024.edits import entry_write as _entry_write
from provexp.featuresets.ember2024.edits import forged_rich
from provexp.featuresets.ember2024.edits import grow_headers
from provexp.featuresets.ember2024.edits import insert_gap
from provexp.featuresets.ember2024.directions import UNUSED
from provexp.featuresets.ember2024.edits import into_overlay as _into_overlay
from provexp.featuresets.ember2024.edits import past_end as _past_end
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import TABLE_ENTRIES
from provexp.featuresets.ember2024.features import field_range
from provexp.featuresets.ember2024.features import table_reads
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY
from provexp.featuresets.ember2024.fill import RELOC_ENTRY
from provexp.featuresets.ember2024.fill import Slot
from provexp.featuresets.ember2024.fill import export_blob
from provexp.featuresets.ember2024.fill import import_blob
from provexp.featuresets.ember2024.fill import past_end_slots
from provexp.featuresets.ember2024.fill import reloc_blob
from provexp.items import ItemTable
from provexp.items import merge_ranges
from provexp.reach import ByteEdit
from provexp.reach import Prediction

__all__ = ["LOOSE_OPS", "MAX_FILL", "MAX_SPAN", "OPS", "PADDED_OPS", "Declared", "Instance", "code_instances", "cut_structure", "ent_instances", "escaped",
           "fill_instances", "image_instances", "instances", "missing_table_fills", "observed_signs", "parse_pe",
           "printable_bytes", "random_bytes", "section_fills", "unused_instances", "violations"]

OPS = ("app", "sec", "imp", "ext", "shf", "hgr", "slk", "dos", "hdr", "chk", "ren", "rdb", "rsg")
LOOSE_OPS = OPS + ("ent",)
# The operations whose new bytes are padded to the file's FileAlignment.
PADDED_OPS = ("sec", "imp", "ext", "shf", "hgr")
FORGED_RICH = [(0x00FF0000 | 30319, 7), (0x00010000 | 40219, 3)]


################################################################################
# Byte-level edits (exactly the declared operation)
################################################################################


def parse_pe(z: bytes, fast: bool = False) -> Optional[pefile.PE]:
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


def printable_bytes(n: int, rng: np.random.Generator) -> bytes:
    return rng.integers(0x20, 0x7F, n, dtype=np.uint8).tobytes()


def random_bytes(n: int, rng: np.random.Generator) -> bytes:
    return rng.integers(0, 256, n, dtype=np.uint8).tobytes()


def _in_place(op: str, label: str, z: bytes, edits: list[ByteEdit], declared: Declared = None) -> Instance:
    out = z
    for e in edits:
        out = e.apply(out)
    return op, label, out, edits, declared


def instances(z: bytes, pe: pefile.PE, table: ItemTable, rng: np.random.Generator, padded: bool = True) -> list[Instance]:
    """
    Every operation's instances on one file (parameters seeded by `rng`). The item-stated ones carry their declared
    prediction (`Declared`), which writes the same file. Without `padded`, the operations that pad to the file's
    FileAlignment (`PADDED_OPS`) are left out: a header can declare gigabytes.
    """
    out: list[Instance] = []

    # app: random (crossing window boundaries), printable (extending a trailing string), a single zero byte.
    n = len(z)
    for label, content in (("random_3000", random_bytes(3000, rng)), ("printable_64", printable_bytes(64, rng)), ("zero_1", b"\x00")):
        out.append(("app", label, z + content, [ByteEdit(n, n, content)], None))

    if padded:
        out += _padded_instances(z, pe, table, rng)
    return out + _in_place_instances(z, pe, table, rng)


def _padded_instances(z: bytes, pe: pefile.PE, table: ItemTable, rng: np.random.Generator) -> list[Instance]:
    """The instances of `PADDED_OPS`."""
    out: list[Instance] = []
    has_overlay = pe.get_overlay_data_start_offset() is not None
    layouts = [False, True] if has_overlay else [False]
    sections = [s.Name.rstrip(b"\x00") for s in pe.sections]
    fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200

    # sec: ordinary, an empty name with printable code, a name colliding with an existing section, a case variant.
    specs = [("data_random", b".pv0", random_bytes(4096, rng), DATA_CHARACTERISTICS),
             ("empty_name_printable_code", b"", printable_bytes(700, rng), CODE_CHARACTERISTICS),
             ("colliding_name_zeros", sections[0] if sections else b".text", b"\x00" * 512, DATA_CHARACTERISTICS),
             ("case_variant_1_byte", (sections[-1] if sections else b".data").upper(), b"\x01", DATA_CHARACTERISTICS)]
    for label, name, content, ch in specs:
        for before in layouts:
            r = add_section(z, name, content, ch, before)

            def declared_sec(e: PEFeatureExtractor, name: bytes = name, content: bytes = content, ch: int = ch, before: bool = before) -> Optional[Prediction]:
                return predict_add_section(e, table, z, name, content, ch, before)

            out.append(("sec", label + ("_before_overlay" if before else ""), r[0] if r else None, None, declared_sec))

    # sec, starting where the file or the sections' data ends, aligned or not (MAB-Malware's placement).
    name, content = b".pvu", specs[0][2]
    for before in layouts:
        def declared_unaligned(e: PEFeatureExtractor, before: bool = before) -> Optional[Prediction]:
            return predict_add_section(e, table, z, name, content, DATA_CHARACTERISTICS, before, aligned=False)

        out.append(("sec", "unaligned" + ("_before_overlay" if before else ""),
                    written_add_section(z, name, content, DATA_CHARACTERISTICS, before, aligned=False), None, declared_unaligned))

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
    rich = forged_rich(FORGED_RICH)
    gaps = [("zeros", b"\x00" * fa), ("random", random_bytes(fa, rng)), ("printable", printable_bytes(fa, rng))]
    def declared_gap(at_pe_header: bool, gap: bytes, before: Optional[int] = None) -> Declared:
        return lambda e: predict_insert_gap(e, table, z, at_pe_header, gap, before)

    for label, gap in gaps + [("forged_rich", rich + b"\x00" * (fa - len(rich)))]:
        out.append(("ext", label, insert_gap(z, True, gap), None, declared_gap(True, gap)))
    for label, gap in gaps:
        out.append(("shf", label, insert_gap(z, False, gap), None, declared_gap(False, gap)))
    # shf before a later section's data: the second to start, and the last.
    later = section_data_starts(pe)[1:]
    for where, at in list(zip(("random_later", "random_last"), later[:1] + later[-1:]))[: len(later)]:
        gap = gaps[1][1]
        out.append(("shf", where, insert_gap(z, False, gap, at), None, declared_gap(False, gap, at)))

    # hgr: the same gaps, where the headers end (SizeOfHeaders rises).
    def declared_growth(gap: bytes) -> Declared:
        return lambda e: predict_header_growth(e, table, z, gap)

    for label, gap in gaps:
        out.append(("hgr", label, grow_headers(z, gap), None, declared_growth(gap)))
    return out


def _in_place_instances(z: bytes, pe: pefile.PE, table: ItemTable, rng: np.random.Generator) -> list[Instance]:
    """The instances of the operations that keep the file's length."""
    out: list[Instance] = []
    sections = [s.Name.rstrip(b"\x00") for s in pe.sections]
    rich = forged_rich(FORGED_RICH)

    def declared_rename(name: bytes) -> Declared:
        return lambda e: predict_rename(e, table, z, 0, name)

    def declared_entry(index: int) -> Declared:
        return lambda e: predict_zero_entry(e, table, z, index)

    # The in-place operations, over the regions the catalogue derives them from.
    reg = regions(pe, z, table)
    slack = sorted(reg["slk"], key=lambda r: r[0] - r[1])[:1]
    for lo, hi in slack:
        hi = min(hi, lo + 512)
        for label, content in (("printable", printable_bytes(hi - lo, rng)), ("zeros", b"\x00" * (hi - lo)), ("random", random_bytes(hi - lo, rng))):
            out.append(_in_place("slk", label, z, [ByteEdit(lo, hi, content)]))
    if not slack:
        out.append(("slk", "no_slack", None, None, None))
    dos = sorted(reg["dos"], key=lambda r: r[0] - r[1])
    if dos:
        lo, hi = dos[0]
        for label, content in (("printable", printable_bytes(hi - lo, rng)), ("zeros", b"\x00" * (hi - lo)), ("random", random_bytes(hi - lo, rng))):
            out.append(_in_place("dos", label, z, [ByteEdit(lo, hi, content)]))
        start = max(lo, 0x80)
        if hi - start >= len(rich):
            out.append(_in_place("dos", "forged_rich", z, [ByteEdit(start, start + len(rich), rich)]))
    fields = [field_range(getattr(pe, h), f) for h, f in HDR_FIELDS]
    for label, fill in (("zeros", lambda m: b"\x00" * m), ("max", lambda m: b"\xff" * m), ("random", lambda m: random_bytes(m, rng))):
        out.append(_in_place("hdr", label, z, [ByteEdit(lo, hi, fill(hi - lo)) for lo, hi in fields]))
    lo, hi = field_range(pe.OPTIONAL_HEADER, "CheckSum")
    for label, content in (("zero", b"\x00" * 4), ("max", b"\xff" * 4), ("random", random_bytes(4, rng))):
        out.append(_in_place("chk", label, z, [ByteEdit(lo, hi, content)]))
    if pe.sections:
        lo = pe.sections[0].get_file_offset()
        other = sections[1] if len(sections) > 1 else b".data"
        for label, name in (("empty", b""), ("colliding", other), ("printable_8", printable_bytes(8, rng)),
                            ("case_variant", sections[0].swapcase()), ("random", random_bytes(8, rng))):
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
    out.append(_in_place("ent", "random", z, [ByteEdit(lo, lo + 8, random_bytes(8, rng)), ByteEdit(hi, hi + 8, random_bytes(8, rng))]))
    return out


def unused_instances(z: bytes, pe: pefile.PE, table: ItemTable, rng: np.random.Generator) -> list[Instance]:
    """
    The overwrites of unused data (`dbg`, `crt`, `gap`): all the bytes each may write, at once. Overlapping ranges are
    merged: a debug entry stretched past the end of the file gives thousands of them, each predicted on its own.
    """
    reg = {op: merge_ranges(ranges) for op, ranges in regions(pe, z, table).items()}
    out: list[Instance] = []
    for op in UNUSED:
        if not reg[op]:
            out.append((op, "none", None, None, None))
            continue
        for label, fill in (("zeros", bytes), ("printable", lambda m: printable_bytes(m, rng)), ("random", lambda m: random_bytes(m, rng))):
            out.append(_in_place(op, label, z, [ByteEdit(lo, hi, fill(hi - lo)) for lo, hi in reg[op]]))
    return out


# Same-length rewrites `op r/m, r` <-> `op r, r/m` with the registers swapped (IPR's and MAB-Malware's substitutions).
SWAPS = {a ^ b: a ^ b ^ 2 for a in (0x89, 0x01, 0x29, 0x31, 0x21, 0x09) for b in (0, 2)}
JUMP = 5  # the bytes of a near jump or call
MAX_SITES = 200


def _swapped(z: bytes, region: list[tuple[int, int]], rng: np.random.Generator) -> bytes:
    """Half of the two-byte register operations of the region in their other encoding."""
    out = bytearray(z)
    for lo, hi in region:
        i = lo
        while i < hi - 1:
            if out[i] in SWAPS and out[i + 1] >= 0xC0:
                if rng.random() < 0.5:
                    m = out[i + 1]
                    out[i], out[i + 1] = SWAPS[out[i]], 0xC0 | (m & 7) << 3 | (m >> 3 & 7)
                i += 2
            else:
                i += 1
    return bytes(out)


def _displaced(z: bytes, pe: pefile.PE, region: list[tuple[int, int]], rng: np.random.Generator) -> dict[str, Optional[bytes]]:
    """
    Instructions moved to a new executable section, a jump to each left in its place, and the relocation entries of the
    moved operands moved along (Disp): the table rewritten where it is (`in_place`) or in one more section (`moved`).
    `calls` moves relative calls, which need no relocation (MalGuise).
    """
    starts = [lo for lo, _ in region]

    def inside(at: int) -> bool:
        k = int(np.searchsorted(starts, at, side="right")) - 1
        return k >= 0 and at + JUMP <= region[k][1]

    def offset(rva: int) -> Optional[int]:
        try:
            return int(pe.get_offset_from_rva(rva))
        except pefile.PEFormatError:  # an entry can name an address in no section
            return None

    def pick(sites: list[Any]) -> list[Any]:
        kept: list[Any] = []
        most = int(rng.choice([1, 6, MAX_SITES]))
        for s in sorted(sites[int(i)] for i in rng.permutation(len(sites))[:most]):
            if not kept or s[0] >= kept[-1][0] + JUMP:
                kept.append(s)
        return kept

    calls = [(lo + int(i),) for lo, hi in region for i in np.flatnonzero(np.frombuffer(z[lo:hi], np.uint8) == 0xE8)
             if lo + int(i) + JUMP <= hi]
    blocks = relocation_blocks(pe, z)
    operands = []
    for b, (page, entries) in enumerate(blocks):
        for e, entry in enumerate(entries):
            at = offset(page + (entry & 0xFFF)) if entry >> 12 == 3 else None
            if at is not None and inside(at - 1):
                operands.append((at - 1, b, e))
    out: dict[str, Optional[bytes]] = {}
    for label, sites in (("calls", pick(calls)), ("in_place", pick(operands)), ("moved", [])):
        if label == "moved":
            sites = pick(operands)
        if not sites:
            continue
        # Each moved instruction, some filler (semantic nops), and room for the jump back.
        gap = int(rng.integers(JUMP, 60))
        content = b"".join(z[s[0]:s[0] + JUMP] + random_bytes(gap, rng) for s in sites)
        written = write_section(z, b".ropf", content, CODE_CHARACTERISTICS, False)
        if written is None:
            continue
        new, rva = bytearray(written.new), written.layout["rva"]
        for k, s in enumerate(sites):
            source = pe.get_rva_from_offset(s[0])
            new[s[0]:s[0] + JUMP] = b"\xe9" + struct.pack("<I", (rva + k * (JUMP + gap) - source - JUMP) & 0xFFFFFFFF)
        if label == "calls":
            out[label] = bytes(new)
            continue
        gone = {(b, e) for _, b, e in sites}
        table = [(page, [w for e, w in enumerate(entries) if (b, e) not in gone]) for b, (page, entries) in enumerate(blocks)]
        added: dict[int, list[int]] = {}
        for k in range(len(sites)):
            to = rva + k * (JUMP + gap) + 1
            added.setdefault(to & ~0xFFF, []).append(3 << 12 | to & 0xFFF)
        table = [(page, entries) for page, entries in table if any(entries)] + sorted(added.items())
        if label == "moved":
            out[label] = move_relocations(bytes(new), table)
            continue
        edits = write_relocations(bytes(new), table)
        out[label] = None if edits is None else _in_place("rel", label, bytes(new), edits)[2]
    return out


def code_instances(z: bytes, pe: pefile.PE, table: ItemTable, rng: np.random.Generator) -> list[Instance]:
    """
    The code-level edits (decision 40). `cod`: every byte of the region at once, register operations in their other
    encoding, and a section's slack written with its virtual size raised over it. `rel`: the relocation table with a
    block split, with entries that relocate nothing, and cut to its first block. `dsp`, not an operation but a sequence
    of them (`cod`, `sec`, `rel`): displacement. NOTE: only which bytes change matters to the directions, so the sites
    are found by byte pattern and the outputs are not claimed to run.
    """
    region = merge_ranges(regions(pe, z, table)["cod"])
    out: list[Instance] = []

    def whole(op: str, label: str, new: Optional[bytes]) -> None:
        out.append((op, label, new if new != z else None, None, None))

    def written(edits: list[tuple[int, bytes]]) -> bytes:
        new = bytearray(z)
        for at, content in edits:
            new[at:at + len(content)] = content
        return bytes(new)

    if region:
        for label, fill in (("zeros", bytes), ("printable", lambda m: printable_bytes(m, rng)), ("random", lambda m: random_bytes(m, rng))):
            whole("cod", label, written([(lo, fill(hi - lo)) for lo, hi in region]))
        whole("cod", "swapped", _swapped(z, list(region), rng))
        # One write small enough for the exact prediction.
        lo, hi = max(region, key=lambda r: r[1] - r[0])
        out.append(_in_place("cod", "random_64", z, [ByteEdit(lo, min(lo + 64, hi), random_bytes(min(64, hi - lo), rng))]))
    for s in pe.sections:
        vs, raw, start = int(s.Misc_VirtualSize), int(s.SizeOfRawData), int(s.PointerToRawData)
        above = [int(t.VirtualAddress) for t in pe.sections if t.VirtualAddress > s.VirtualAddress]
        # Not past SizeOfImage: Windows does not load a file with a section outside its image.
        above.append(int(pe.OPTIONAL_HEADER.SizeOfImage))
        new_vs = min([raw, *(a - int(s.VirtualAddress) for a in above)])
        slack = [(max(lo, start + vs), min(hi, start + new_vs)) for lo, hi in region]
        slack = [(lo, hi) for lo, hi in slack if hi > lo]
        if s.Characteristics & EXECUTABLE and 0 < vs < new_vs and slack:
            size = (field_range(s, "Misc_VirtualSize")[0], struct.pack("<I", new_vs))
            whole("cod", "slack", written([(lo, random_bytes(hi - lo, rng)) for lo, hi in slack] + [size]))
            break
    blocks = relocation_blocks(pe, z)
    if blocks:
        page, entries = blocks[0]
        variants = {"split": [(page, entries[:1]), (page, entries[1:]), *blocks[1:]],
                    "padded": [(page, [*entries, 0, 0, 0, 0]), *blocks[1:]], "first_block": blocks[:1]}
        for label, new_blocks in variants.items():
            edits = write_relocations(z, new_blocks)
            whole("rel", label, None if edits is None else _in_place("rel", label, z, edits)[2])
    if region:
        for label, new in _displaced(z, pe, list(region), rng).items():
            whole("dsp", label, new)
    return out


def image_instances(z: bytes, pe: pefile.PE) -> list[Instance]:
    """
    SizeOfImage written alone (`img`, not an operation of the threat model): raised by one alignment, by 16 MiB, to
    the largest multiple of the alignment, and lowered to where the sections end. None where the value is the file's.
    """
    oh = pe.OPTIONAL_HEADER
    sa = int(oh.SectionAlignment) or 0x1000
    lo, hi = field_range(oh, "SizeOfImage")
    end = max((s.VirtualAddress + (s.Misc_VirtualSize or s.SizeOfRawData) for s in pe.sections), default=0)
    top = 0xFFFFFFFF // sa * sa
    out: list[Instance] = []
    for label, value in (("up_1", oh.SizeOfImage + sa), ("up_16m", oh.SizeOfImage + (0x1000000 // sa * sa or sa)),
                         ("up_max", top), ("down_to_sections", end)):
        ok = 0 <= value <= 0xFFFFFFFF and (value > oh.SizeOfImage) == label.startswith("up") and value != oh.SizeOfImage
        edit = ByteEdit(lo, hi, int(value).to_bytes(4, "little")) if ok else None
        out.append(_in_place("img", label, z, [edit]) if edit else ("img", label, None, None, None))
    return out


# NOTE: a section fill adds at most this many bytes (headers can locate a directory gigabytes past the end).
MAX_FILL = 64 << 20


def cut_structure(build: Callable[[int, int], tuple[bytes, bytes]], lead: int, fa: int) -> Optional[tuple[bytes, int]]:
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


def section_fills(z: bytes, pe: pefile.PE, slot: Slot) -> Optional[list[tuple[str, Optional[bytes], bytes]]]:
    """
    The added sections that put a valid table where the headers locate the directory of `slot` (an import or export
    directory past the end): whole, and cut inside the table's last string (see `fill_instances`).

    Returns:
        (label, the edited file or None if no section fits, the bytes whose append completes the table) per section;
        `fill_cut_none` without a file where no filler places a boundary inside the string. None if a section cannot
        reach the slot.
    """
    fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
    probe = write_section(z, b".pvf", b"\x00", DATA_CHARACTERISTICS, False)
    lead = -1 if probe is None else slot.offset - probe.layout["offset"]
    if lead < 0 or lead > MAX_FILL:
        return None
    thunk = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
    target = pe.sections[0].VirtualAddress if pe.sections else 0x1000

    def build(l1: int, l2: int) -> tuple[bytes, bytes]:
        if slot.entry == IMPORT_ENTRY:  # the library name is the table's last string
            functions: list[bytes | int] = [b"GetProcAddress", b"A" * l1, b"B" * l2]
            return import_blob(slot.rva, [(b"kernel32.dll", functions)], thunk), b"kernel32.dll"
        # the last name in sorted order is the directory's last string
        return export_blob(slot.rva, b"module.dll", [b"A" * l1, b"B" * l2, b"Zlast"], [], target), b"Zlast"

    def write(content: bytes) -> Optional[bytes]:
        r = add_section(z, b".pvf", b"\x00" * lead + content, DATA_CHARACTERISTICS, False)
        return r[0] if r else None

    out: list[tuple[str, Optional[bytes], bytes]] = []
    cutting = cut_structure(build, lead, fa)
    if cutting is None:
        out.append(("fill_cut_none", None, b""))
    out.append(("fill_whole", write(build(1, 1)[0]), b""))
    if cutting is not None:
        blob, cut = cutting
        out.append(("fill_cut", write(blob[:cut]), blob[cut:]))
    return out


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
    for slot in past_end_slots(pe, len(z), (EXPORT_ENTRY, IMPORT_ENTRY)):
        name = "imports" if slot.entry == IMPORT_ENTRY else "exports"
        fills = section_fills(z, pe, slot)
        if fills is None:
            out.append(("sec", f"fill_unreachable_{name}", None, None, None))
            continue
        out += [("sec", f"{label}_{name}", new, None, None) for label, new, _ in fills]
    return out


# NOTE: a section that supplies a table past the last section spans at most this many bytes.
MAX_SPAN = 16 << 20
# What follows the furthest missing address, so that a structure that starts there fits.
SPAN_TAIL = 4096
# Supplying one address can make the parser follow another that is missing too: at most this many rounds.
FILL_ROUNDS = 8


def _missing_addresses(pe: pefile.PE) -> list[int]:
    """The addresses past the last section that the parser reads for a table and finds in no section."""
    last = max((int(s.get_VirtualAddress_adj()) for s in pe.sections), default=1 << 32)
    return sorted({r.rva for r in table_reads(pe) if r.offset is None and r.rva > last})


def _header_targets(pe: pefile.PE) -> list[int]:
    """Addresses of header bytes that later edits write: the DOS stub, two PE header fields, every section's name."""
    headers = [pe.FILE_HEADER.get_file_offset(), pe.OPTIONAL_HEADER.get_file_offset()]
    names = [s.get_file_offset() for s in pe.sections]
    return [0x40, 0x4E, headers[0] + 4, headers[1] + 64, *names]


def _missing_structures(rva: int, entry: Optional[int], label: str, thunk: str, code: int, beyond: int,
                        aim: Callable[[], int]) -> list[bytes]:
    """What to try at a missing address: the directory's table, or, inside a table, a string, a hint and name, pointers."""
    if entry == IMPORT_ENTRY:
        blob = bytearray(import_blob(rva, [(b"pvlib.dll", [b"PvOne", b"PvTwo"])], thunk))
        if label != "whole":
            struct.pack_into("<I", blob, 12, aim() if label == "headers" else beyond)  # the library's name
        return [bytes(blob)]
    if entry == EXPORT_ENTRY:
        blob = bytearray(export_blob(rva, b"module.dll", [b"PvRun", b"PvStop"], [], code))
        names = struct.unpack_from("<I", blob, 32)[0] - rva
        if label != "whole":
            struct.pack_into("<I", blob, names, aim() if label == "headers" else beyond)
        return [bytes(blob)]
    if entry == RELOC_ENTRY:
        return [reloc_blob([(code, [(3, 4 * i) for i in range(8)])])]
    inner = [b"pvlib.dll\x00", b"\x00\x00PvName\x00", struct.pack("<I", rva + 32) * 2 + b"\x00" * 24 + b"\x00\x00PvFar\x00", bytes(32)]
    if label == "headers":
        return [struct.pack("<Q" if thunk == "<Q" else "<I", aim()) + b"\x00" * 24, struct.pack("<I", aim()) * 4 + b"\x00" * 16] + inner
    return inner


def missing_table_fills(z: bytes, pe: pefile.PE, rng: np.random.Generator) -> Optional[list[tuple[str, Optional[bytes]]]]:
    """
    The added sections that supply a table the parser drops because it points past the last section
    (`catalogue.table_past_sections`). At each missing address it tries a few structures and keeps the one that leaves
    the fewest addresses missing, then follows the addresses that the parser asks for next (`FILL_ROUNDS`):
        whole      a valid table where a directory starts, a string, a name or pointers at any other missing address
        headers    the same, with names and pointers that lead into header bytes other edits write
        part       a table whose name lies past the section's end, so it stays dropped until another section holds it
        random     random bytes

    Args:
        z: The file.
        pe: Its parse.
        rng: Draws the pointers and the contents.

    Returns:
        (label, the edited file or None if the headers have no room for a section) per section; empty if no table is
        dropped this way, None if every missing address lies more than `MAX_SPAN` past the address an added section
        gets, or before it. The table can still be dropped in an edited file, if it needs an address out of reach.
    """
    missing = _missing_addresses(pe)
    if not missing:
        return []
    probe = write_section(z, b".pvs", b"\x00", DATA_CHARACTERISTICS, False)
    if probe is None:
        return [("no_header_room", None)]
    base = int(probe.layout["rva"])

    def reach(addresses: list[int]) -> list[int]:
        return [a for a in addresses if 0 <= a - base <= MAX_SPAN]

    if not reach(missing):
        return None
    thunk = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
    code = int(pe.sections[0].VirtualAddress)
    directories = {int(d.VirtualAddress): i for i, d in enumerate(pe.OPTIONAL_HEADER.DATA_DIRECTORY) if i in TABLE_ENTRIES}
    targets = _header_targets(pe)

    def aim() -> int:
        return targets[int(rng.integers(len(targets)))]

    def write(content: bytes) -> Optional[bytes]:
        written = write_section(z, b".pvs", content, DATA_CHARACTERISTICS, False)
        return None if written is None else written.new

    def left(content: bytes) -> list[int]:
        new = write(content)
        edited = parse_pe(new, fast=True) if new is not None else None
        return missing if edited is None else _missing_addresses(edited)

    def supply(label: str) -> bytes:
        content, todo, done = bytearray(), reach(missing), set[int]()
        for _ in range(FILL_ROUNDS):
            for rva in todo:
                at = rva - base
                content.extend(bytes(max(0, at + SPAN_TAIL - len(content))))
                beyond = base + (MAX_SPAN if label == "part" else 0)
                best: Optional[tuple[int, bytes]] = None
                for blob in _missing_structures(rva, directories.get(rva), label, thunk, code, beyond, aim):
                    trial = content[:at] + blob + content[at + len(blob):]
                    score = len(left(bytes(trial)))
                    if best is None or score < best[0]:
                        best = score, bytes(trial)
                assert best is not None
                content = bytearray(best[1])
                done.add(rva)
            # An address of the section reads now, so what is missing lies past its end.
            todo = [a for a in reach(left(bytes(content))) if a not in done] if label != "part" else []
            if not todo:
                break
        return bytes(content)

    size = max(reach(missing)) - base + SPAN_TAIL
    out = [(label, write(supply(label))) for label in ("whole", "headers", "part")]
    return out + [("random", write(random_bytes(size, rng)))]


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


def violations(moves: dict[int, str], allowed: list[str]) -> list[tuple[int, str, str]]:
    return [(i, s, allowed[i]) for i, s in moves.items() if (s == "?" and allowed[i] != "+-") or (s != "?" and s not in allowed[i])]

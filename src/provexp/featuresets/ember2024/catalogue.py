"""
The edit catalogue: the threat model's operations as item operations on EMBER's item table (docs/evidence/item-layer-design.md,
component 3; docs/evidence/direction-A-threat-model.md, Section 1).

Each operation maps the item table of a file z and a parameter value to the edited file (or its declared layout) and
the item delta, which the C1 engine (provexp.reach) turns into the new sums and features. Operations that write bytes
in place or append are stated as byte edits, and the engine derives their delta through the recognizers; structural
operations declare their delta. The catalogue is PE-specific and is the threat model, so it stays with the
experiment code; the model (provexp.items, provexp.reach) stays generic.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable
from collections.abc import Collection
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass
from dataclasses import replace
import struct
from typing import Optional

import pefile

from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import SectionInfo
from provexp.featuresets.ember2024.features import TableRead
from provexp.featuresets.ember2024.features import clipped
from provexp.featuresets.ember2024.features import entries_locating
from provexp.featuresets.ember2024.features import entropy_H
from provexp.featuresets.ember2024.features import field_range
from provexp.featuresets.ember2024.features import rva_ranges
from provexp.featuresets.ember2024.features import section_data_range
from provexp.featuresets.ember2024.features import section_locating
from provexp.featuresets.ember2024.features import section_table_end
from provexp.featuresets.ember2024.features import structure_range
from provexp.featuresets.ember2024.features import table_reads
from provexp.featuresets.ember2024.sums import SUMS_GROUPS
from provexp.items import Item
from provexp.items import ItemTable
from provexp.items import Range
from provexp.items import Term
from provexp.items import feature_hash
from provexp.reach import BOTH
from provexp.reach import UP
from provexp.reach import ByteEdit
from provexp.reach import Change
from provexp.reach import ChangeHow
from provexp.reach import Entry
from provexp.reach import KindProfile
from provexp.reach import Prediction
from provexp.reach import Signs
from provexp.reach import meets
from provexp.reach import moved
from provexp.reach import predict_declared
from provexp.reach import predict_structural
from provexp.reach import region_changes
from provexp.reach import splits

__all__ = [
    "add_section",
    "CONTENT_KINDS",
    "BODY_KINDS",
    "PAST_END_KINDS",
    "REGION_OPS",
    "LOOSE_ENTRIES",
    "LOOSE_PAST_END_KINDS",
    "FILL_PAST_END",
    "FILL_APPEAR",
    "FILL_GROW_FAMILIES",
    "SECTION_ENTROPY",
    "HEADER_OVERWRITES",
    "UNUSED_BODY_CHANGES",
    "debug_data",
    "regions",
    "file_region_changes",
    "declared_changes",
    "section_table_end",
    "section_data_starts",
    "gap_splits_data",
    "section_table_cut",
    "misaligned_data",
    "overlay_inside_run",
    "size_wraps",
    "relocations_stop_at_image",
    "kept_table_cut",
    "dynamic_relocations_open",
    "cut_section_overlaps",
    "imports_past_limit",
    "headers_reach",
    "table_in_headers",
    "table_before_data",
    "plain_layout",
    "precondition",
    "passes_precondition",
    "outside_fill",
    "Written",
    "new_section_slot",
    "write_section",
    "write_imports",
    "write_import_libraries",
    "write_gap",
    "write_header_growth",
    "section_slots",
    "grow_headers_for",
    "write_rename",
    "write_zero_entry",
    "predict_add_section",
    "predict_add_imports",
    "predict_add_import_libraries",
    "predict_insert_gap",
    "predict_header_growth",
    "predict_rename",
    "predict_zero_entry",
    "written_add_section",
    "written_add_imports",
    "written_add_import_libraries",
    "written_rename",
    "written_zero_entry",
]


################################################################################
# Helpers
################################################################################


def _group(extractor: PEFeatureExtractor, name: str) -> object:
    for fe in extractor.features:
        if fe.name == name:
            return fe
    raise KeyError(f"The extractor has no feature type {name!r}.")


def _tagged(items: Sequence[Item], group: str) -> list[Item]:
    for item in items:
        item.group = item.group or group
    return list(items)


################################################################################
# Declared structural operations
################################################################################


def add_section(extractor: PEFeatureExtractor, table: ItemTable, z: bytes, name: str, content: bytes, props: Sequence[str]) -> Prediction:
    """
    Add a section (`sec`): a new section item with the given name, raw content, and characteristics.

    The declared layout puts the content at the end of the file (as Table A0's predictor does, run 79), so the file's
    byte items, windows, and length grow as for an append, and the content's strings are its own (the tool pads around
    the section). The section item gets raw and virtual size len(content), the content's entropy, and the
    characteristics; the COFF NumberOfSections rises by one. The section's raw data then ends the file, so pefile's
    overlay rule finds no overlay: an old overlay's bytes stay in the file but no longer form the overlay (G7, finding
    4). What the declaration does not fix is the tool's layout: the section-table entry, alignment padding,
    SizeOfImage, and any directory it moves. Those are assumption A4 and show up as the residual against the tool's
    output.

    Args:
        extractor: The extractor whose item table `table` is.
        table: The item table of z.
        z: The file.
        name: The section name (at most 8 bytes).
        content: The section's raw content.
        props: Its characteristics, as pefile names without the IMAGE_SCN_ prefix (e.g., "MEM_READ").

    Returns:
        The prediction for the declared layout.
    """
    n = len(z)
    new = z + content
    append = ByteEdit(n, n, content)
    removed: list[Item] = []
    added: list[Item] = []

    # The content's bytes and windows, as appended.
    for group in ("general", "histogram", "byteentropy"):
        if any(fe.name == group for fe in extractor.features):
            r, a = _group(extractor, group).recognize(table.of_group(group), z, new, append)  # type: ignore[attr-defined]
            removed += r
            added += _tagged(a, group)

    # The content's own strings.
    strings = _group(extractor, "strings")
    added += _tagged(strings._string_items(new, n, n + len(content)), "strings")  # type: ignore[attr-defined]

    # The section, the file's length, and the section count.
    section: SectionInfo = _group(extractor, "section")  # type: ignore[assignment]
    file_items = [item for item in table.of_group("section") if item.kind == "file"]
    if file_items:
        s = {
            "name": name.strip("\x00").lower(),
            "size": len(content),
            "vsize": len(content),
            "entropy": entropy_H(content),
            "vsize_ratio": len(content) / max(len(content), 1),
            "props": list(props),
        }
        data: tuple[Range, ...] = ((n, n + len(content)),) if content else ()
        ranges: dict[str, tuple[Range, ...]] = {"table": (), "name": (), "size": (), "vsize": (), "props": (), "data": data}
        removed += file_items
        removed += [item for item in table.of_group("section") if item.kind == "overlay"]
        added += _tagged([section._file_item(len(new), file_items[0].locating), section.section_item(s, ranges, file_items[0].locating)], "section")
    for item in table.of_group("header"):
        if item.attrs.get("field") == "NumberOfSections":
            (term,) = item.terms
            removed.append(item)
            added += _tagged([replace(item, terms=(replace(term, value=term.value + 1),))], "header")

    return predict_declared(table, new, removed, added)


################################################################################
# C4: the operations as item changes over their domains
################################################################################


# NOTE: C4 (provexp.reach.directions) needs each operation as abstract item changes over its whole domain (any file,
# any parameter value), not one concrete edit. The in-place operations are derived from the bytes they write on each
# file (`regions`, through provexp.reach.region_changes, unioned over a corpus); the structural ones are declared here
# (`declared_changes`). The declared deltas are provisional until the catalogue's step 6 checks them against
# re-extraction (G7); they follow docs/evidence/direction-A-threat-model.md, Section 1, and name the anticipated
# disagreements of docs/evidence/item-layer-design.md where the hand rules disagree.

# The kinds recognized from content wherever it lies, and what an in-place write anywhere does to them: byte counts
# and windows get new values (the number of bytes stays), strings may appear, disappear, merge, or split.
CONTENT_KINDS: dict[str, ChangeHow] = {"bytes": "rewrite", "window": "rewrite", "string": "flag"}

# The same content restricted to the body regions (provexp.featuresets.ember2024.sums): the kinds of the re-encoded
# groups, located through the section table and the overlay rule. In-place writes reach them only through their
# members or locating ranges, like the parsed kinds.
BODY_KINDS = ("body_bytes", "body_window", "body_string")

# The (group, kind) pairs located through pointers that can lie past the end of the file (sections, directory
# addresses, the certificate table's offset, a header cut by the end): appending can complete them. Strict C4 flags
# them under append; the precondition row excludes the files where any locating range lies past the end.
PAST_END_KINDS = (
    ("section", "section"), ("section", "file"), ("section", "overlay"), ("section", "entry"),
    ("imports", "import"), ("imports", "library"), ("exports", "export"),
    ("datadirectories", "relocs"), ("datadirectories", "field"), ("header", "field"),
    ("authenticode", "certificate_table"),
    ("body_histogram", "body_bytes"), ("body_byteentropy", "body_window"), ("body_strings", "body_string"),
    ("section_split", "section"), ("exports_split", "export"),
)

# The loader-ignored header fields (`hdr`; pipeline/5-attacks/adaptive/adaptive.py, HDR_FIELDS).
HDR_FIELDS = (
    ("FILE_HEADER", "TimeDateStamp"), ("FILE_HEADER", "NumberOfSymbols"), ("FILE_HEADER", "PointerToSymbolTable"),
    ("OPTIONAL_HEADER", "MajorImageVersion"), ("OPTIONAL_HEADER", "MinorImageVersion"),
    ("OPTIONAL_HEADER", "MajorLinkerVersion"), ("OPTIONAL_HEADER", "MinorLinkerVersion"),
    ("OPTIONAL_HEADER", "MajorOperatingSystemVersion"), ("OPTIONAL_HEADER", "MinorOperatingSystemVersion"),
)
DEBUG_ENTRY, SECURITY_ENTRY, RELOC_ENTRY, LOAD_CONFIG_ENTRY = 6, 4, 5, 10
DOS_HEADER_SIZE = 64
DEBUG_ENTRY_SIZE = 28
SECTOR = 512  # pefile rounds PointerToRawData down to a multiple of it, whatever FileAlignment is
HEADROOM = 1 << 31  # the bytes all edits to a file may add in total, for `size_wraps`

# The operations derived from the bytes they write: (zero content, the change of kinds whose locating ranges they
# write, whether the write keeps every item's location, changes added whenever it writes a locating range).
REGION_OPS: dict[str, tuple[bool, dict[str, ChangeHow], bool, tuple[Change, ...]]] = {
    "slk": (False, {}, False, ()),
    "dos": (False, {}, False, ()),
    "hdr": (False, {}, False, ()),
    "chk": (False, {}, False, ()),
    # Renaming rewrites the name in the section table, which locates every section; the declared part: it changes
    # neither which sections exist nor where (pefile's plausibility checks do not read names).
    "ren": (False, {}, True, ()),
    # Removing debug removes one extent from pefile's overlay rule, so the overlay can only start earlier: it grows,
    # or one appears; the file's length stays. On a file where the debug directory is not the extent the overlay starts
    # after, nothing moves (`file_region_changes`). NOTE (R7): under LIEF's overlay rule, installed by `features` since
    # 2026-11-13, no directory decides the overlay's start, so nothing moves on any file; kept for pefile's own rule.
    "rdb": (True, {"overlay": "grow", "file": "rewrite"}, False, (Change("add", "overlay"),)),
    # Removing the signature removes the certificate table.
    "rsg": (True, {"certificate_table": "remove"}, False, ()),
    # The certificate and debug entries set to any value (R7): the loader maps neither directory's data, so it ignores
    # both entries. Everything located through them (the signature; under pefile's own rule, the overlay) is flagged.
    "ent": (False, {}, False, ()),
    # The data the program does not use, overwritten where the extractor counts it as body (decision 33): what the debug
    # entries locate, the certificate, and the runs between sections. Their changes to the body kinds are declared
    # (`UNUSED_BODY_CHANGES`).
    "dbg": (False, {}, False, ()),
    "crt": (False, {}, False, ()),
    "gap": (False, {}, False, ()),
    # Code rewritten in place, or displaced into its section's slack (decision 40); see `CODE_SECTION_CHANGES`.
    "cod": (False, {}, False, ()),
}
UNUSED_OPS = ("dbg", "crt", "gap")
# What they do to the body kinds, as `CONTENT_KINDS` says for the whole file's. NOTE: not derived from the bytes written,
# as the other in-place changes are: those name what the corpus's files hold there (a pattern no sampled debug record
# matches would stay rising-only), and never a string that disappears.
UNUSED_BODY_CHANGES = (Change("rewrite", "body_bytes"), Change("rewrite", "body_window"), Change("flag", "body_string"))

# The operations whose changes to the body kinds are declared.
BODY_WRITES = (*UNUSED_OPS, "cod")
# Code displaced into a section's slack raises the section's virtual size to cover it, at most to its raw size.
CODE_SECTION_CHANGES = (
    Change("modify", "section", group="section", families=frozenset({"section:vsize_hash"}),
           attrs=frozenset({"vsize", "vsize_ratio"})),
    Change("modify", "section", group="section_split", families=frozenset({"section_split:vsize"}),
           attrs=frozenset({"vsize"})),
)

# The data directories whose entries `ent` writes, and whose data the widened population lets lie past the end.
LOOSE_ENTRIES = (4, 6)  # SECURITY_ENTRY, DEBUG_ENTRY
# The kinds located through those entries that may then lie past the end (pefile's overlay rule ignores an extent past
# the end, so an operation that lengthens the file can bring one back into it and move the overlay's start). NOTE (R7):
# under LIEF's overlay rule (installed by `features` since 2026-11-13) only the certificate table is located through
# them; the overlay and file kinds are kept as a sound superset (more flags, never a wrong direction).
LOOSE_PAST_END_KINDS = (("authenticode", "certificate_table"), ("section", "overlay"), ("section", "file"))

# The fill model (the population hole, 2026-12-14): on an incomplete file, the bytes an operation that lengthens the
# file brings fill content that lies past the old end. Strict C4 flags every past-end kind (any item added or removed,
# with any content); here each kind changes only as filling can change it: a structure cut by the end grows, and a
# structure that lay wholly past the end appears. Kinds not listed (header and directory fields, a partial import or
# export) keep the file out of the fill population: filling can rewrite what the parser read from them (a name cut by
# the end). NOTE: the per-kind changes are checked by experiment (closure and soundness on incomplete files), not
# proven: decision 2.
FILL_PAST_END: dict[tuple[str, str], tuple[ChangeHow, ...]] = {
    ("section", "section"): ("grow",), ("section", "file"): ("grow",), ("section", "overlay"): ("add", "grow"),
    # A cut section holds its virtual size of addresses only, and a whole one its raw size too: it can then contain the
    # entry point.
    ("section", "entry"): ("modify",), ("section_split", "section"): ("grow",),
    ("body_histogram", "body_bytes"): ("add", "grow"), ("body_byteentropy", "body_window"): ("add", "grow"),
    ("body_strings", "body_string"): ("add", "grow"),
    ("datadirectories", "relocs"): ("add", "grow"),
}
# The families a grown past-end kind reads from its content, not its header: filling a section cut by the end changes
# its entropy either way (its sizes and characteristics are section-table fields). Found by the soundness check
# (2026-12-14): without them, grow leaves the entropy fixed.
FILL_GROW_FAMILIES: dict[tuple[str, str], frozenset[str]] = {
    ("section", "section"): frozenset({"section:entropy_hash"}),
    ("section_split", "section"): frozenset({"section_split:entropy"}),
}
# What a structural operation or a header overwrite can do to a section that stays where it is declared: its entropy
# moves, and nothing else.
# The parser reads a section from the multiple of 512 below its declared start, and those bytes can be the end of an
# inserted gap, a new section header, or a header field an insertion rewrites (decision 32, the second review).
SECTION_ENTROPY = tuple(Change("rewrite", kind, group=group, families=families, attrs=frozenset({"entropy"}))
                        for (group, kind), families in FILL_GROW_FAMILIES.items())
# The overwrites of header fields: a section can be read from a block that holds some of them (`file_region_changes`).
HEADER_OVERWRITES = ("hdr", "chk", "ren", "rdb", "rsg", "ent")
# The kinds a fill can only add: in the fill population every import and export the parser reads lies inside the file, so
# a fill brings new ones and leaves those as they are (`Change.keeps`), although the parser reads them in sequence.
# Checked on the 14,448 incomplete detected test malware (docs/evidence/closure-options/inside.py, 2026-12-16).
FILL_APPEAR = (("imports", "import"), ("imports", "library"), ("exports", "export"), ("exports_split", "export"))


# The kinds whose bytes the loader reads wherever they lie (import, export, and relocation data, the signature).
LOADED_KINDS = ("import", "library", "export", "relocs", "certificate_table")
# Those of them read through addresses in memory, which no operation updates if the bytes move (`table_in_headers`).
PARSED_TABLE_KINDS = ("import", "library", "export", "relocs")


def _mapped(section: pefile.SectionStructure) -> int:
    """The raw bytes of a section the loader maps: up to its virtual size, or all of them when that is zero."""
    vsize, raw = int(section.Misc_VirtualSize), int(section.SizeOfRawData)
    return min(vsize, raw) if vsize > 0 else raw


def debug_data(pe: pefile.PE, z: bytes) -> list[Range]:
    """
    The data every debug entry declares, of any type, clipped to the file: where its file offset says and where its
    address says. Published attacks follow the offset, which an insertion leaves stale; the address stays right. NOTE:
    read from the bytes, since pefile drops every entry when one crashes its parser (docs/upstream-issues.md, item 5).
    """
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    if len(directories) <= DEBUG_ENTRY or not directories[DEBUG_ENTRY].VirtualAddress:
        return []
    d = directories[DEBUG_ENTRY]
    out: list[Range] = []
    for lo, hi in clipped(len(z), rva_ranges(pe, d.VirtualAddress, d.Size)):
        for at in range(lo, hi - DEBUG_ENTRY_SIZE + 1, DEBUG_ENTRY_SIZE):
            size, rva, offset = struct.unpack_from("<III", z, at + 16)
            if offset:
                out.append((offset, offset + size))
            if rva:
                out += rva_ranges(pe, rva, size)
    return sorted(set(clipped(len(z), out)))


def regions(pe: pefile.PE, z: bytes, table: ItemTable) -> dict[str, tuple[Range, ...]]:
    """
    The bytes each in-place operation writes on the file (its domain on this file, with any content). NOTE: slack and
    the DOS region are restricted to bytes the loader ignores (domain knowledge inside the experiment, as for the
    loader-safe edit rules): both exclude the headers past the DOS header, other sections' mapped data, directory data,
    and the bytes of the `LOADED_KINDS` items (a section's raw data or the DOS stub can hold them), and the DOS region
    ends where the PE header starts (it can start inside the DOS header). Every region leaves out each byte the parser
    reads for the tables (`features.table_reads`), entries it skips and empty names included, which no item records.

    The unused data (`dbg`, `crt`, `gap`) leaves out the headers, the tables the parser reads, and the data of every
    directory but the certificate's. `crt` also leaves out the sections' data, slack included (a stale entry can point
    there; `slk` writes that slack once the entry is removed), and `dbg` and `gap` the certificate. `gap` leaves out the run that ends the file (the
    overlay, which a program can read) and what the loader maps for a section that starts unaligned. The debug data lies
    in mapped sections, so `dbg` cannot leave those out: an entry that points at code makes the code writable. So can
    other edits widen these regions (`ent` sets both entries; a section added at the end makes the overlay a gap). The
    directions and the population hold there too; that such an edit can break the program does not matter to them.

    The code (`cod`) is all the raw data of the executable sections, without the headers, the tables, the directories'
    data and the certificate. NOTE: which of those bytes are instructions is not decided, so no disassembler is needed;
    the region holds every byte a code transformation writes in place.
    """
    n = len(z)
    e_lfanew = int(pe.DOS_HEADER.e_lfanew)
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    read: list[Range] = [r for item in table.items if item.kind in LOADED_KINDS for r in item.members + item.locating]
    parsed = [(r.offset, r.offset + r.size) for r in table_reads(pe) if r.offset is not None and r.size]
    read += parsed
    holes = list(read)
    read.append((0, int(pe.OPTIONAL_HEADER.SizeOfHeaders)))
    # The loader maps a section from its offset rounded down to 512, which can lie in the slack of the one before.
    read += [(section_data_range(s)[0], s.PointerToRawData + _mapped(s)) for s in pe.sections if s.SizeOfRawData]
    read += [r for i, d in enumerate(directories) if i != SECURITY_ENTRY and d.VirtualAddress and d.Size for r in rva_ranges(pe, d.VirtualAddress, d.Size)]
    if len(directories) > SECURITY_ENTRY and directories[SECURITY_ENTRY].Size:
        d = directories[SECURITY_ENTRY]
        read.append((d.VirtualAddress, d.VirtualAddress + d.Size))
    tables = [r for item in table.items if item.kind in PARSED_TABLE_KINDS for r in item.members + item.locating]
    tables += [*parsed, (0, int(pe.OPTIONAL_HEADER.SizeOfHeaders))]
    tables += [r for i, d in enumerate(directories) if i != SECURITY_ENTRY and d.VirtualAddress and d.Size for r in rva_ranges(pe, d.VirtualAddress, d.Size)]
    mapped = [(section_data_range(s)[0], s.PointerToRawData + _mapped(s)) for s in pe.sections if s.SizeOfRawData]
    certificate: list[Range] = []
    if len(directories) > SECURITY_ENTRY and directories[SECURITY_ENTRY].VirtualAddress:
        d = directories[SECURITY_ENTRY]
        certificate = list(clipped(n, [(d.VirtualAddress, d.VirtualAddress + d.Size)]))
    claimed = [(int(s.PointerToRawData), int(s.PointerToRawData + s.SizeOfRawData)) for s in pe.sections if s.SizeOfRawData]
    gaps = [(lo, hi) for lo, hi in cut([(0, n)], claimed) if hi < n]
    code = clipped(n, [(section_data_range(s)[0], int(s.PointerToRawData + s.SizeOfRawData)) for s in pe.sections
                       if s.SizeOfRawData and s.Characteristics & EXECUTABLE])
    # Merged once: each `cut` below merges its holes again, and a file can have 10,000s of them.
    read, tables = merged(read), merged(tables)
    slack: list[Range] = []
    for s in pe.sections:
        lo = s.PointerToRawData + _mapped(s)
        hi = min(s.PointerToRawData + s.SizeOfRawData, n)
        if hi > lo:
            slack += cut([(lo, hi)], read)
    return {
        "slk": tuple(slack),
        "dos": tuple(cut(clipped(n, [(2, min(0x3C, e_lfanew)), (0x40, e_lfanew)]), holes)),
        "hdr": tuple(field_range(getattr(pe, h), f) for h, f in HDR_FIELDS),
        "chk": (field_range(pe.OPTIONAL_HEADER, "CheckSum"),),
        "ren": tuple(field_range(s, "Name") for s in pe.sections),
        "rdb": (structure_range(directories[DEBUG_ENTRY]),) if len(directories) > DEBUG_ENTRY else (),
        "rsg": (structure_range(directories[SECURITY_ENTRY]),) if len(directories) > SECURITY_ENTRY else (),
        "ent": tuple(structure_range(directories[i]) for i in LOOSE_ENTRIES if len(directories) > i),
        "dbg": tuple(cut(debug_data(pe, z), tables + certificate)),
        "crt": tuple(cut(certificate, tables + mapped + claimed)),
        "gap": tuple(cut(gaps, tables + mapped + certificate)),
        "cod": tuple(cut(code, tables + certificate)),
    }


def merged(ranges: Sequence[Range]) -> list[Range]:
    """The same elements as sorted ranges that neither overlap nor touch."""
    out: list[Range] = []
    for a, b in sorted(r for r in ranges if r[1] > r[0]):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def cut(ranges: Sequence[Range], holes: Sequence[Range]) -> list[Range]:
    """The ranges without the elements of the holes, each range's pieces in order (a file can have 10,000s of holes)."""
    holes = merged(holes)
    ends = [b for _, b in holes]
    out: list[Range] = []
    for lo, hi in ranges:
        for k in range(bisect_right(ends, lo), len(holes)):
            a, b = holes[k]
            if a >= hi:
                break
            if a > lo:
                out.append((lo, a))
            lo = b
        if hi > lo:
            out.append((lo, hi))
    return out


def overlay_start_without(pe: pefile.PE, entry: int) -> Optional[int]:
    """Where the overlay would start with one data directory entry zeroed (unchanged under LIEF's rule, R7)."""
    directory = pe.OPTIONAL_HEADER.DATA_DIRECTORY[entry]
    saved = directory.VirtualAddress, directory.Size
    directory.VirtualAddress, directory.Size = 0, 0
    try:
        start: Optional[int] = pe.get_overlay_data_start_offset()
    finally:
        directory.VirtualAddress, directory.Size = saved
    return start


def file_region_changes(pe: pefile.PE, z: bytes, table: ItemTable) -> dict[str, set[Change]]:
    """The changes each in-place operation makes on one file (union them over a corpus)."""
    out: dict[str, set[Change]] = {}
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    for op, region in regions(pe, z, table).items():
        zero, declared, keep, extra = REGION_OPS[op]
        if op == "rdb" and len(directories) > DEBUG_ENTRY:
            # Zeroing the debug entry is one edit with no parameter: whether it moves the overlay's start is decided on
            # the file. Where it does not, everything located through pefile's overlay rule keeps its place.
            keep = overlay_start_without(pe, DEBUG_ENTRY) == pe.get_overlay_data_start_offset()
        t = table if not keep else ItemTable(table.num_elements, table.families, [replace(item, locating=()) for item in table.items])
        out[op] = set(region_changes(t, region, CONTENT_KINDS, zero=zero, declared=declared))
        if any(meets(item.locating, r) for item in t.items for r in region):
            out[op].update(extra)
        if op == "cod" and region:
            out[op].update(c for c in CODE_SECTION_CHANGES if c.families and c.families <= set(table.families))
        if op in BODY_WRITES and region and any(f.startswith("body_") for f in table.families):
            out[op].update(UNUSED_BODY_CHANGES)
        if op in HEADER_OVERWRITES and region:
            # Declared on every file, not derived: few files have a section read from a block that holds these fields.
            out[op].update(c for c in SECTION_ENTROPY if c.families and c.families <= set(table.families))
    return out


def _fields(profiles: Mapping[tuple[str, str], KindProfile], group: str, names: Sequence[str], signs: Signs) -> tuple[tuple[Entry, Signs], ...]:
    """Signs for the entries the named fields of a group write."""
    p = profiles[(group, "field")]
    missing = [f for f in names if f not in p.fields]
    if missing:
        raise KeyError(f"No recorded {group} fields {missing}.")
    return tuple((e, signs) for f in names for e in sorted(p.fields[f]))


def declared_changes(profiles: Mapping[tuple[str, str], KindProfile], regex_monotone: Sequence[bool], strict: bool,
                     loose: bool = False, fill: bool = False, image: bool = False) -> dict[str, list[Change]]:
    """
    The declared operations (append, add a section, add imports, the three insertions) as item changes.

    Args:
        profiles: The kinds' vocabulary (to resolve field names to entries).
        regex_monotone: Per regex index, whether a string that matches it still does when extended
            (provexp.reach.extension_monotone).
        strict: Whether lengthening the file (appending, adding a section or imports, inserting a gap) may complete
            structures past its end (strict C4); without, the precondition row's files, where no locating range lies
            past the end.
        loose: The widened population (R7): the certificate and debug data may lie past the end.
        fill: The fill population (`precondition(..., fill=True)`): lengthening the file fills content past its old
            end, changing each kind as `FILL_PAST_END` and `FILL_APPEAR` say. Not with `strict`.
        image: The population without the clause on too large an image (`precondition(..., image=True)`): an added
            section recomputes SizeOfImage from the sections, which can then lower it.

    Returns:
        The changes per operation.
    """
    content = [Change("add", k) for k in CONTENT_KINDS]
    # The content an append, an added section, or a section shift brings is body (a new region, or the extension of
    # the unclaimed run it follows: the run that ends the file, or one before a section's data); a DOS
    # extension's gap is not (it lies below SizeOfHeaders). (Only for an extractor with the re-encoded groups.)
    groups = {g for g, _ in profiles}
    sums = bool(groups & set(SUMS_GROUPS))
    regex = tuple((("strings:regex", j), UP if mono else BOTH) for j, mono in enumerate(regex_monotone))
    body_regex = tuple((("body_strings:regex", j), s) for (_, j), s in regex)
    body = [Change("add", k) for k in BODY_KINDS] if sums else []
    # An unclaimed run extends at its end (its existing windows, full by construction, stay), and so does its
    # trailing string.
    body_grow = [Change("grow", "body_bytes"), Change("grow", "body_string", entries=body_regex)] if sums else []
    # Structural operations also write the header in place (a table entry, counts, pointers).
    in_place = [Change(how, k) for k, how in CONTENT_KINDS.items()]
    sizes_up = _fields(profiles, "header", ["NumberOfSections", "SizeOfCode", "SizeOfInitializedData", "SizeOfUninitializedData"], UP)
    sizes_up += _fields(profiles, "header", ["SizeOfImage"], BOTH if image else UP)
    # The certificate table's offset is a file offset: content inserted before it raises it.
    security_up = Change("modify", "field", group="datadirectories", families=frozenset(), entries=_fields(profiles, "datadirectories", ["IMAGE_DIRECTORY_ENTRY_SECURITY.VirtualAddress"], UP))
    # Every operation that lengthens the file can complete a structure located past its old end (strict only; G7).
    if strict and fill:
        raise ValueError("The fill model refines the precondition row's tables, not strict C4's.")
    kinds = PAST_END_KINDS if strict else LOOSE_PAST_END_KINDS if loose else ()
    past_end = [Change("flag", kind, group=group) for group, kind in kinds if group in groups]
    if fill:
        past_end += [Change(how, kind, group=group) for (group, kind), hows in FILL_PAST_END.items() if group in groups
                     for how in hows]
        past_end += [Change("grow", kind, group=group, families=families)
                     for (group, kind), families in FILL_GROW_FAMILIES.items() if group in groups]
        past_end += [Change("add", kind, group=group, keeps=True) for group, kind in FILL_APPEAR if group in groups]
    entropy = [c for c in SECTION_ENTROPY if c.group in groups]
    insertion = content + in_place + past_end + entropy + [
        # The gap's content joins the file; every window after it is re-tiled, and strings can merge across it.
        Change("flag", "window"),
        Change("grow", "file"),
        security_up,
    ]
    app = content + body + [
        # A file shorter than two windows is one window, which every append changes.
        Change("modify", "window"),
        # The trailing string, if the file ends in printable bytes, extends.
        Change("grow", "string", entries=regex),
        Change("grow", "file"),
        Change("grow", "overlay"),
        Change("add", "overlay"),
    ]
    app += body_grow + past_end
    sec = content + body + body_grow + in_place + past_end + entropy + [
        Change("add", "section"),
        Change("grow", "file"),
        # Placed before the overlay (as LIEF places it), the content moves the overlay and the certificate table in it.
        security_up,
        # Placed after it, the section claims the file's end: pefile's overlay rule finds no overlay (G7), and the old
        # overlay's bytes become a gap between sections (still body; padding up to FileAlignment extends it).
        Change("remove", "overlay"),
        Change("modify", "field", group="header", families=frozenset(), entries=sizes_up),
        # Anticipated disagreement: when no section contains the entry point, the first executable section is the
        # entry section, and an added one can become it.
        Change("modify", "entry"),
    ]
    if "datadirectories" in groups:
        # The parser drops the relocations if the first block's page or size exceeds SizeOfImage: a larger image can
        # make them appear, a smaller one disappear. The dynamic ones do not depend on it.
        sec.append(Change("modify", "relocs", group="datadirectories", families=frozenset(),
                          attrs=frozenset({"has_relocs"} if image else ()), rising=frozenset({"has_relocs"})))
    imp = sec + [
        Change("add", "import"),
        Change("add", "library"),
        # The import directory moves to the new section.
        Change("modify", "field", group="datadirectories", families=frozenset(), entries=_fields(
            profiles, "datadirectories", [f"IMAGE_DIRECTORY_ENTRY_{d}.{a}" for d in ("IMPORT", "IAT") for a in ("VirtualAddress", "Size")], BOTH)),
    ]
    ext = insertion + [
        Change("modify", "field", group="header", families=frozenset(), entries=_fields(profiles, "header", ["e_lfanew", "SizeOfHeaders"], UP)),
        # Anticipated disagreement: pefile searches for the Rich header up to the optional header, so the gap's
        # content can create, change, or end one.
        Change("flag", "rich_pair"),
    ]
    # Header growth: the gap joins the headers (below the raised SizeOfHeaders), so it is not body; the unclaimed run
    # before the first section's data, if any, moves intact.
    hgr = insertion + [
        Change("modify", "field", group="header", families=frozenset(), entries=_fields(profiles, "header", ["SizeOfHeaders"], UP)),
    ]
    # The relocation table rewritten, where it is or in an added section (`sec`): any valid table, and its entry.
    rel = in_place + entropy + (list(UNUSED_BODY_CHANGES) if sums else [])
    if "datadirectories" in groups:
        rel += [
            Change("flag", "relocs", group="datadirectories"),
            Change("modify", "field", group="datadirectories", families=frozenset(), entries=_fields(
                profiles, "datadirectories", [f"IMAGE_DIRECTORY_ENTRY_BASERELOC.{a}" for a in ("VirtualAddress", "Size")], BOTH)),
        ]
    return {"app": app, "sec": sec, "imp": imp, "ext": ext, "shf": insertion + body + body_grow, "hgr": hgr, "rel": rel}


def _align_up(x: int, a: int) -> int:
    return (x + a - 1) // a * a if a else x


def section_data_starts(pe: pefile.PE) -> list[int]:
    """The file offsets where sections' raw data starts, in order: where `shf` may insert its gap."""
    return sorted({int(s.PointerToRawData) for s in pe.sections if s.SizeOfRawData and s.PointerToRawData})


def gap_splits_data(pe: pefile.PE, at: int) -> bool:
    """
    True if a gap inserted at `at` would split the section table or the raw data another section declares, its slack
    included. `shf` leaves these positions out. In data the loader maps, the gap would change what the program loads. In
    slack it may not, but the bytes it pushes out of the section would join a run that no section claims.
    """
    if at < section_table_end(pe):
        return True
    return any(s.PointerToRawData < at < s.PointerToRawData + s.SizeOfRawData for s in pe.sections if s.SizeOfRawData)


def section_table_cut(pe: pefile.PE) -> bool:
    """
    True if pefile reads fewer sections than the header declares, or would after a rename: it stops at a header it
    finds malformed or all zero, so moving file offsets can bring the sections after it back, clearing the name of a
    header that holds nothing else ends the list there, and a section added at its end is never read.
    """
    if len(pe.sections) != pe.FILE_HEADER.NumberOfSections:
        return True
    return any(not any(s.__pack__()[8:]) for s in pe.sections)


def misaligned_data(pe: pefile.PE) -> bool:
    """
    True if FileAlignment, which the insertions follow, is no multiple of 512. The parser (as the loader) rounds a
    section's start down to one, so a gap of another size moves a section by another amount than the bytes read from it.
    A section that starts unaligned is no obstacle: MAB-Malware adds such sections (decision 32). Its body sums count
    from its declared start (`sums.body_layout`). The parser reads its entropy and its tables from the multiple of 512
    below: the entropy is declared to change (`SECTION_ENTROPY`), and a table entry read there excludes the file
    (`table_before_data`).
    """
    return bool((pe.OPTIONAL_HEADER.FileAlignment or SECTOR) % SECTOR)


def overlay_inside_run(pe: pefile.PE) -> bool:
    """
    True if `sec` and `imp` would not put their content, placed before the overlay, where the last run of bytes that
    no section claims begins (past the sections' data and the headers). The overlay starts at the furthest section's
    end, held data or not (LIEF's rule). A section without data can point into the run, which the content then
    splits; and if all the data ends inside the headers, the content pushes header bytes into the body and shifts the
    run's windows (seen on 2 certified files, only after an append had made the run long enough to hold windows).
    """
    if not pe.sections:
        return False
    end = max(s.PointerToRawData + s.SizeOfRawData for s in pe.sections)
    data = max((s.PointerToRawData + s.SizeOfRawData for s in pe.sections if s.SizeOfRawData), default=0)
    return bool(end != max(data, pe.OPTIONAL_HEADER.SizeOfHeaders))


def size_wraps(pe: pefile.PE) -> bool:
    """
    True if an edit that adds less than `HEADROOM` bytes could push a size or address it raises past the field's 32
    bits: the value would wrap around to a small one, and a feature declared to rise would fall. NOTE: the certificate
    table's offset is not checked, because `ent` sets it to any value and the tables let it move both ways.
    """
    oh = pe.OPTIONAL_HEADER
    values = [oh.SizeOfCode, oh.SizeOfInitializedData]
    values += [s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData) for s in pe.sections]
    values += [s.PointerToRawData + s.SizeOfRawData for s in pe.sections if s.SizeOfRawData]
    return any(v >= (1 << 32) - HEADROOM for v in values)


def headers_reach(pe: pefile.PE) -> int:
    """
    How far `ext` and `hgr` can grow the headers, over any number of edits: by multiples of FileAlignment, up to the
    first section's address (`write_gap`, `write_header_growth`). Neither edits a low-alignment image.
    """
    oh = pe.OPTIONAL_HEADER
    room = min((s.VirtualAddress for s in pe.sections), default=1 << 32) - oh.SizeOfHeaders
    if oh.SectionAlignment < PAGE or room <= 0:
        return int(oh.SizeOfHeaders)
    fa = oh.FileAlignment or 0x200
    return int(oh.SizeOfHeaders + room // fa * fa)


def table_before_data(pe: pefile.PE, reads: Optional[Collection[TableRead]] = None) -> bool:
    """
    True if the parser reads any part of a table (imports, exports, relocations, the load configuration) from the bytes
    before an unaligned section's declared start. The parser and the loader read such a section from the multiple of 512
    below its start, but an insertion right before the section, or a new section header, changes the bytes there: entries
    can disappear (the program then breaks too), and chosen bytes can write new ones.

    NOTE: decided by the address each entry is read at (`features.table_reads`), through the section that contains it,
    and not by the file offset. The bytes before a section added at the end of the file can hold the tables of the
    section before it, which are read through that one and stay as they are.

    Args:
        pe: The parsed file.
        reads: `table_reads(pe)`, if it is already known.
    """
    # Also a section without data: pefile reads the bytes below its pointer, which the insertions do not raise.
    if not any(s.PointerToRawData > s.get_PointerToRawData_adj() for s in pe.sections):
        return False
    through = ((r.rva, pe.get_section_by_rva(r.rva)) for r in (table_reads(pe) if reads is None else reads))
    return any(s is not None and bool(rva - s.get_VirtualAddress_adj() < s.PointerToRawData - s.get_PointerToRawData_adj())
               for rva, s in through)


def table_past_sections(pe: pefile.PE, reads: Optional[Collection[TableRead]] = None) -> bool:
    """
    True if the parser dropped a table over an address past the last section (`features.mapped_data`, rule 3). The file
    is then incomplete: an added section can supply what lies there, and the table appears, as one past the end of the
    file does with an append. Its pointers can lead into the headers, which later edits write, so a file with such a
    table is covered by comparing it with the final file and not one edit at a time (decision 34).

    Also if another data directory (not the certificate's, a file offset, nor the debug one) starts there: an added
    section can take its address and hold only the start of its data.

    Args:
        pe: The parsed file.
        reads: `table_reads(pe)`, if it is already known.
    """
    last = max((s.get_VirtualAddress_adj() for s in pe.sections), default=1 << 32)
    if any(d.Size and d.VirtualAddress >= last and pe.get_section_by_rva(d.VirtualAddress) is None
           for i, d in enumerate(pe.OPTIONAL_HEADER.DATA_DIRECTORY) if i not in LOOSE_ENTRIES):
        return True
    # At its address too: an empty last section maps nothing, and an added one gets the same address.
    return any(r.offset is None and r.rva >= last for r in (table_reads(pe) if reads is None else reads))


def least_image(pe: pefile.PE) -> int:
    """The smallest SizeOfImage the file has or an added section can give it: `write_section` recomputes a too large one."""
    oh = pe.OPTIONAL_HEADER
    end = max([oh.SizeOfHeaders] + [s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData) for s in pe.sections])
    return int(min(oh.SizeOfImage, _align_up(end, oh.SectionAlignment or PAGE)))


def relocations_stop_at_image(pe: pefile.PE) -> bool:
    """
    True if the parser stops in the relocation table at a block whose page address or size is larger than SizeOfImage,
    or would once an added section has lowered it (`least_image`). An added section can raise it again, and the parser then
    goes on: relocations can appear, or the table can turn out to point past the last section and be dropped. Such a file
    is incomplete, like one of `table_past_sections`.
    """
    directories, image = pe.OPTIONAL_HEADER.DATA_DIRECTORY, least_image(pe)
    if dynamic_relocations_open(pe):
        return True
    if len(directories) <= RELOC_ENTRY or not directories[RELOC_ENTRY].VirtualAddress or not directories[RELOC_ENTRY].Size:
        return False
    rva = int(directories[RELOC_ENTRY].VirtualAddress)
    end = rva + int(directories[RELOC_ENTRY].Size)
    while rva < end:
        try:
            header = pe.get_data(rva, 8)
        except pefile.PEFormatError:
            return False
        if len(header) < 8:
            return False
        page, size = struct.unpack("<II", header)
        if page > image or size > image:
            return True
        if not size:
            return False
        rva += size
    return False


def dynamic_relocations_open(pe: pefile.PE) -> bool:
    """
    True if an added section can change what the parser reads of the dynamic relocations: the load configuration names a
    section the file does not have, or the parser stops there at SizeOfImage too.
    """
    config = getattr(getattr(pe, "DIRECTORY_ENTRY_LOAD_CONFIG", None), "struct", None)
    if not getattr(config, "DynamicValueRelocTableOffset", 0):
        return False
    if getattr(config, "DynamicValueRelocTableSection", 0) > len(pe.sections):
        return True
    return _relocs_within(pe, least_image(pe))[1] != _relocs_within(pe, (1 << 32) - 1)[1]


def cut_section_overlaps(pe: pefile.PE) -> bool:
    """
    True if a section the end of the file cuts would, once filled, take addresses from a later one: pefile gives a cut
    section its virtual size only, and a whole one its raw size too. The loader rejects overlapping sections.
    """
    n = len(pe.__data__)
    for i, s in enumerate(pe.sections):
        if n - s.get_PointerToRawData_adj() >= s.SizeOfRawData or s.SizeOfRawData <= s.Misc_VirtualSize:
            continue
        start, following = s.get_VirtualAddress_adj(), s.next_section_virtual_address
        end = start + s.SizeOfRawData
        if following is not None and following > s.VirtualAddress:
            end = min(end, following)
        if any(t.get_VirtualAddress_adj() < end for t in pe.sections[i + 1:]):
            return True
    return False


def imports_past_limit(pe: pefile.PE) -> bool:
    """
    True if the import table reaches pefile's limit on symbols (8,192, those of skipped descriptors included). Adding
    imports copies only the descriptors the parser kept, so it can then read on.
    """
    reader = pefile.PE(data=pe.__data__, fast_load=True)
    reader.parse_data_directories(directories=[IMPORT_ENTRY])
    return bool(reader.__dict__["_PE__total_import_symbols"] > pefile.MAX_IMPORT_SYMBOLS)


def kept_table_cut(pe: pefile.PE) -> bool:
    """
    True if the parser keeps imports or exports from a table of which the end of the file cuts some read. An append
    supplies those bytes, and what they hold can cost the parser what it had read: a pointer to no section drops the
    table, a long list passes pefile's limit on imports, and an export listed by its ordinal gets its name. The items do
    not show it, since pefile makes none for the entry it could not read. (A table from which nothing was read has
    nothing to lose, and stays in the fill population.)
    """
    return any(r.short for entry, name in ((0, "DIRECTORY_ENTRY_EXPORT"), (1, "DIRECTORY_ENTRY_IMPORT"))
               if hasattr(pe, name) for r in table_reads(pe, (entry,)))


def table_in_headers(pe: pefile.PE, reads: Optional[Collection[TableRead]] = None) -> bool:
    """
    True if a table the parser reads (imports, exports, relocations, the load configuration) lies over header bytes that
    the operations rewrite or move: from the PE header to the end of the headers, where the fields, the directory entries
    and the section headers are, and the DOS header's pointer to it. Every byte the parser reads counts, also in a table
    it gives up on: an edit can make that one readable.

    Also true if the headers can grow over such a table: an address below the first section is read at that file offset,
    and only below the headers' end, which the insertions raise and move (`headers_reach`). 4 of the 168,984 complete
    files that a detector certified had one (on 3, the load configuration at 0x400, where the headers ended;
    2026-12-18).

    Args:
        pe: The parsed file.
        reads: `table_reads(pe)`, if it is already known.
    """
    start = int(pe.DOS_HEADER.e_lfanew)
    data = [s.PointerToRawData for s in pe.sections if s.SizeOfRawData and s.PointerToRawData]
    end = max(section_table_end(pe), min([pe.OPTIONAL_HEADER.SizeOfHeaders, *data]))
    written = ((start, end), field_range(pe.DOS_HEADER, "e_lfanew"))
    first = min((s.get_VirtualAddress_adj() for s in pe.sections), default=1 << 32)
    reach = min(first, headers_reach(pe))
    for r in table_reads(pe) if reads is None else reads:
        if r.rva < reach and r.rva + max(r.size, 1) > start:
            return True
        if r.offset is not None and r.size and any(r.offset < hi and r.offset + r.size > lo for lo, hi in written):
            return True
    return False


def plain_layout(pe: pefile.PE, image: bool = False) -> bool:
    """
    The layout clauses of the precondition (run 104, G7): the file's layout is one in which the operations move only what
    the catalogue declares (the hypothesis of the direction tables, checked on the file). That takes four things: the
    parser reads the sections the headers declare; the bytes an operation rewrites or moves hold nothing else that is
    read; the bytes it inserts land between two pieces that are read, not inside one; and the values it recomputes
    move as declared. Each clause excludes a layout where one of them fails:
        - every section's virtual range lies within SizeOfImage (the loader rejects the others; pefile's RVA mapping
          then shifts exports and relocations with the file layout);
        - SizeOfImage is at most what the sections need, aligned (adding a section and recomputing it, as tools do,
          would otherwise lower it);
        - the headers hold only the headers: the PE header starts past the DOS header, and no section's raw data starts
          before the PE header (writing or moving header fields would otherwise move DOS fields or that section);
        - the section table ends within SizeOfHeaders (otherwise the table runs into the body, which the sums
          re-encoding counts, and the insertions' pointer updates write body bytes: two files of the 2,000 in the
          catalogue check, with hundreds of sections; session 102);
        - every declared section is read (`section_table_cut`; 7 of the 174,510 certified files of the fill population,
          2026-12-16, all incomplete);
        - FileAlignment is a multiple of 512 (`misaligned_data`);
        - pefile's overlay starts where a section's raw data (or the optional header) ends, not at the end of a data
          directory's declared extent (a section inserted there would split an unclaimed body run). Under LIEF's
          overlay rule (installed by `features` since 2026-11-13, R7) this clause always holds.

        - content placed before the overlay lands where the last unclaimed run begins (`overlay_inside_run`);
        - some section holds data (otherwise nothing marks where the headers end and the body starts: the insertions
          leave the sections' offsets behind, and a section added before the overlay can land inside the headers);
        - no size or address an operation raises can pass 32 bits (`size_wraps`).
    Three more are in `precondition`, on what the parser reads (`features.table_reads`): no parsed table lies in the
    headers (`table_in_headers`) or before the declared start of the section it is read through (`table_before_data`), and the
    imports stay within pefile's limit on symbols (`imports_past_limit`).

    With `image`, SizeOfImage may be larger than the sections need (the second clause is dropped): raising it then
    keeps a file in the population, and the tables must let the feature move both ways (`declared_changes`). NOTE: not
    for a file without sections: its overlay follows pefile's own rule, which the debug entry moves
    (`features.overlay_data_start_offset`), so the population would not be closed.
    """
    oh = pe.OPTIONAL_HEADER
    sa = oh.SectionAlignment or 0x1000
    sections = list(pe.sections)
    if any(s.VirtualAddress + (s.Misc_VirtualSize or s.SizeOfRawData) > oh.SizeOfImage for s in sections):
        return False
    need = max([s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData) for s in sections] + [oh.SizeOfHeaders])
    if oh.SizeOfImage > _align_up(need, sa) and not (image and sections):
        return False
    e_lfanew = pe.DOS_HEADER.e_lfanew
    if e_lfanew < DOS_HEADER_SIZE or any(s.SizeOfRawData and section_data_range(s)[0] < e_lfanew for s in sections):
        return False
    if section_table_end(pe) > oh.SizeOfHeaders:
        return False
    if section_table_cut(pe) or misaligned_data(pe) or not any(s.SizeOfRawData for s in sections):
        return False
    if overlay_inside_run(pe) or size_wraps(pe):
        return False
    overlay = pe.get_overlay_data_start_offset()
    if overlay is not None:
        n = len(pe.__data__)
        ends = [s.PointerToRawData + s.SizeOfRawData for s in sections if s.PointerToRawData + s.SizeOfRawData <= n]
        if overlay > max(ends + [oh.get_file_offset() + pe.FILE_HEADER.SizeOfOptionalHeader]):
            return False
    return True


def precondition(pe: pefile.PE, table: ItemTable, loose: bool = False, fill: bool = False, image: bool = False) -> bool:
    """
    The precondition row's check, made at inference: nothing the parse is located through lies past the end of the
    file, so appending cannot complete any structure. No item has a locating range past the end, and no data directory
    (including one whose data pefile could not read, which has no items) or section extends past it. Nor does a table
    point past the last section, where an added section could complete it (`table_past_sections`). And the layout is plain
    (`plain_layout`).

    With `loose` (the widened population, R7), the certificate and debug entries are exempt: their data, and the
    signature located through the certificate entry, may lie past the end (`LOOSE_ENTRIES`).

    With `fill` (the fill population; implies `loose`), the file may be incomplete: only items of the kinds outside
    `FILL_PAST_END` (and the loose exemptions) may not be located past the end; data directories and sections may.

    With `image`, SizeOfImage may be larger than the sections need (`plain_layout`).
    """
    if not plain_layout(pe, image=image):
        return False
    reads = table_reads(pe)
    if table_in_headers(pe, reads) or table_before_data(pe, reads) or imports_past_limit(pe):
        return False
    if fill:
        if kept_table_cut(pe) or cut_section_overlaps(pe):
            return False
        allowed = set(FILL_PAST_END) | set(LOOSE_PAST_END_KINDS)
        return not any(hi > len(pe.__data__) for item in table.items if (item.group, item.kind) not in allowed
                       for _, hi in item.locating)
    if table_past_sections(pe, reads) or relocations_stop_at_image(pe):
        return False
    n = len(pe.__data__)
    exempt = {k for _, k in LOOSE_PAST_END_KINDS} if loose else set()
    if any(hi > n for item in table.items if item.kind not in exempt for _, hi in item.locating):
        return False
    for i, d in enumerate(pe.OPTIONAL_HEADER.DATA_DIRECTORY):
        if loose and i in LOOSE_ENTRIES:
            continue
        if d.VirtualAddress and d.Size:
            data = ((d.VirtualAddress, d.VirtualAddress + d.Size),) if i == SECURITY_ENTRY else rva_ranges(pe, d.VirtualAddress, d.Size)
            if any(hi > n for _, hi in data):
                return False
    return all(s.PointerToRawData + s.SizeOfRawData <= n for s in pe.sections)


def passes_precondition(extractor: PEFeatureExtractor, z: bytes, loose: bool = False, fill: bool = False,
                        image: bool = False) -> bool:
    """`precondition` from the bytes: False for a file that does not parse as a PE (it has no guarantee either)."""
    try:
        pe = pefile.PE(data=z)
    except (pefile.PEFormatError, AttributeError):
        return False
    return precondition(pe, extractor.item_table(z), loose=loose, fill=fill, image=image)


def outside_fill(table: ItemTable, n: int) -> list[str]:
    """
    The kinds of the items that keep a file of length `n` out of the fill population: those located past its end and
    outside `FILL_PAST_END` and the loose exemptions, as "group:kind" (empty for a file whose layout is plain and that
    `precondition(..., fill=True)` passes).
    """
    allowed = set(FILL_PAST_END) | set(LOOSE_PAST_END_KINDS)
    return sorted({f"{item.group}:{item.kind}" for item in table.items
                   if (item.group, item.kind) not in allowed and any(hi > n for _, hi in item.locating)})


################################################################################
# The item-stated operations, written and declared exactly (Table 5)
################################################################################

# NOTE: these are the operations of pipeline/1-audit/catalogue-checks/catalogue_checks.py (G7), written by our own byte-level edits, which do
# exactly the operation and nothing else (no relayout, unlike LIEF; assumption A4). Each `write_*` returns the byte
# edits that perform it, in order; each `predict_*` writes the operation and declares its item delta: the items it
# adds, removes, or modifies, and the items it keeps although it writes or moves the bytes that locate them (the
# pointers it adjusts). provexp.reach.predict_structural does the rest: the content kinds are re-recognized where the
# edits write, the items past an insertion move with their bytes, and an item the declaration does not cover flags the
# edit. Unlike `add_section` above (the end-of-file layout the toolkits' LIEF output is compared with), the declaration
# follows our own edit's layout, so its prediction is compared with re-extraction exactly. Items whose locating
# ranges reach past the end of the file are never declared kept: the operations' pointer updates do not cover data the
# parser had not found.

PAGE = 0x1000
SCN_CODE = 0x00000020
EXECUTABLE = SCN_CODE | 0x20000000  # contains code, or may be executed
DATA_CHARACTERISTICS = 0x00000040 | 0x40000000 | 0x80000000  # initialized data, read, write
IMPORT_ENTRY = 1


@dataclass
class Written:
    """
    An operation written by our own byte-level edit.

    Attributes:
        new: The edited file.
        edits: The byte edits that perform it, in order, each in the coordinates of the file the previous ones produced.
        layout: Where the operation put things (offsets, the new section's RVA, the shift of the bytes past an insertion).
    """

    new: bytes
    edits: list[ByteEdit]
    layout: dict[str, int]


def _align(x: int, a: int) -> int:
    """`x` rounded up to a multiple of `a` (unchanged when `a` is 0)."""
    return (x + a - 1) // a * a if a else x


def _parse(z: bytes, fast: bool = False) -> Optional[pefile.PE]:
    """Parse as the extractor does, or None."""
    try:
        return pefile.PE(data=z, fast_load=fast)
    except (pefile.PEFormatError, AttributeError):
        return None


def _field(offset: int, fmt: str, value: int) -> ByteEdit:
    """Write `value` (masked to the field's width) at `offset`."""
    width = struct.calcsize(fmt)
    return ByteEdit(offset, offset + width, struct.pack(fmt, value & ((1 << (8 * width)) - 1)))


def _apply(z: bytes, edits: Sequence[ByteEdit]) -> bytes:
    for e in edits:
        z = e.apply(z)
    return z


def new_section_slot(pe: pefile.PE, z: bytes) -> Optional[tuple[int, int]]:
    """Where a new section header goes (40 zero bytes after the table, within the headers) and the new section's RVA."""
    start = pe.DOS_HEADER.e_lfanew + 4 + 20 + pe.FILE_HEADER.SizeOfOptionalHeader
    slot = start + 40 * pe.FILE_HEADER.NumberOfSections
    first_data = min((s.PointerToRawData for s in pe.sections if s.SizeOfRawData and s.PointerToRawData), default=len(z))
    if slot + 40 > min(pe.OPTIONAL_HEADER.SizeOfHeaders, first_data, len(z)) or any(z[slot:slot + 40]):
        return None
    sa = pe.OPTIONAL_HEADER.SectionAlignment or 0x1000
    end = max((s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData) for s in pe.sections), default=0)
    return slot, _align(max(end, pe.OPTIONAL_HEADER.SizeOfHeaders), sa)


def write_section(z: bytes, name: bytes, content: bytes, characteristics: int, before_overlay: bool,
                  content_at_rva: Optional[Callable[[int], bytes]] = None, aligned: bool = True) -> Optional[Written]:
    """
    Add a section (`sec`): a header after the section table, the content padded to FileAlignment at the end of the file
    or (`before_overlay`) where pefile's overlay starts, moving the overlay and the certificate table's offset.

    Args:
        z: The file.
        name: The section name (at most 8 bytes; shorter names are NUL-padded).
        content: The section's content (ignored when `content_at_rva` is given).
        characteristics: The section's characteristics.
        before_overlay: Whether the content goes before the overlay (as LIEF puts it) instead of after it.
        content_at_rva: Builds the content from the section's RVA (for content that holds RVAs, as an import table).
        aligned: Whether the section starts at a multiple of FileAlignment. Without, it starts right where the file or
            the sections' data ends, as MAB-Malware places it; the loader maps it from that offset rounded down to 512,
            so its first mapped bytes are the ones before it.

    Returns:
        The written operation (layout: slot, rva, offset, at, raw, shift), or None if the headers have no room for
        another section header, or for an unaligned section in a low-alignment image, which is mapped flat.
    """
    if content_at_rva is not None and not aligned:
        raise ValueError("Content built for an RVA needs an aligned section: an unaligned one is mapped from earlier.")
    pe = _parse(z, fast=True)
    if pe is None:
        return None
    slot = new_section_slot(pe, z)
    if slot is None:
        return None
    table_slot, rva = slot
    fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
    sa = pe.OPTIONAL_HEADER.SectionAlignment or 0x1000
    overlay = pe.get_overlay_data_start_offset() if before_overlay else None
    # Past every section's raw data, also where pefile's overlay rule skips a section that runs past the end.
    ends = [min(s.PointerToRawData + s.SizeOfRawData, len(z)) for s in pe.sections if s.SizeOfRawData]
    at = len(z) if overlay is None else max([overlay] + ends)
    offset = _align(at, fa) if aligned else at
    if sa < PAGE:
        if not aligned:
            return None
        # NOTE: a low-alignment image is mapped flat, so a section's raw offset must equal its virtual address (run 104).
        offset = rva = max(offset, rva)
    if content_at_rva is not None:
        content = content_at_rva(rva)
    raw = content + b"\x00" * (_align(len(content), fa) - len(content))
    inserted = b"\x00" * (offset - at) + raw
    edits: list[ByteEdit] = [ByteEdit(at, at, inserted)] if inserted else []
    shift = len(inserted) if at < len(z) else 0
    security = pe.OPTIONAL_HEADER.DATA_DIRECTORY[SECURITY_ENTRY] if len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) > SECURITY_ENTRY else None
    if shift and security is not None and at <= security.VirtualAddress < (1 << 32) - shift:  # a larger one would wrap
        edits.append(_field(security.get_file_offset(), "<I", security.VirtualAddress + shift))
    header = name[:8].ljust(8, b"\x00") + struct.pack("<IIII", len(content), rva, len(raw), offset) + b"\x00" * 12
    edits.append(ByteEdit(table_slot, table_slot + 40, header + struct.pack("<I", characteristics)))
    edits.append(_field(pe.FILE_HEADER.get_file_offset() + 2, "<H", pe.FILE_HEADER.NumberOfSections + 1))
    oh = pe.OPTIONAL_HEADER
    edits.append(_field(field_range(oh, "SizeOfImage")[0], "<I", _align(rva + len(content), sa)))
    size_field = "SizeOfCode" if characteristics & SCN_CODE else "SizeOfInitializedData"
    edits.append(_field(field_range(oh, size_field)[0], "<I", getattr(oh, size_field) + len(raw)))
    layout = {"slot": table_slot, "rva": rva, "offset": offset, "at": at, "raw": len(raw), "shift": shift}
    return Written(_apply(z, edits), edits, layout)


def import_table(descriptors: Sequence[bytes], library: bytes, functions: Sequence[bytes], thunk: str, rva: int) -> bytes:
    """
    An import table at `rva`: the given descriptors, one for `library` with its own lookup table, address table, and
    hint/name entries, and the terminator.
    """
    return import_table_libraries(descriptors, [(library, functions)], thunk, rva)


def import_table_libraries(descriptors: Sequence[bytes], libraries: Sequence[tuple[bytes, Sequence[bytes]]], thunk: str,
                           rva: int) -> bytes:
    """
    An import table at `rva`: the given descriptors, one per library of `libraries` (in order), and the terminator; then
    each new library's lookup table and address table (in order); then each one's hint/name entries followed by its
    name. With one library this is `import_table`'s layout, byte for byte.
    """
    width = struct.calcsize(thunk)
    head = 20 * (len(descriptors) + len(libraries) + 1)
    names = head + sum(2 * width * (len(functions) + 1) for _, functions in libraries)
    blob = bytearray()
    tables = bytearray()
    new = bytearray()
    for library, functions in libraries:
        hint_names = []
        for f in functions:
            hint_names.append(names + len(blob))
            blob += b"\x00\x00" + f + b"\x00"
            if len(blob) % 2:
                blob += b"\x00"
        library_rva = rva + names + len(blob)
        blob += library + b"\x00"
        table = b"".join(struct.pack(thunk, rva + h) for h in hint_names) + b"\x00" * width
        lookup = head + len(tables)
        new += struct.pack("<IIIII", rva + lookup, 0, 0, library_rva, rva + lookup + len(table))
        tables += table + table
    return b"".join(descriptors) + bytes(new) + b"\x00" * 20 + bytes(tables) + bytes(blob)


def write_imports(z: bytes, library: bytes, functions: list[bytes], before_overlay: bool) -> Optional[Written]:
    """
    Add imports (`imp`): a new data section holding the existing import descriptors, one for `library` with its own
    lookup table, address table, and names, and the terminator; the IMPORT directory entry points to it.
    """
    return write_import_libraries(z, [(library, functions)], before_overlay)


def write_import_libraries(z: bytes, libraries: Sequence[tuple[bytes, Sequence[bytes]]],
                           before_overlay: bool) -> Optional[Written]:
    """
    Add imports from several libraries at once (`imp`, as `write_imports`): one new data section holding the existing
    import descriptors, one descriptor per library of `libraries` with its own lookup table, address table, and names,
    and the terminator; the IMPORT directory entry points to it. A library the file already imports gets a second
    descriptor (the extractor merges the two: `merge_import_descriptors`).

    Args:
        z: The file.
        libraries: (library name, function names) pairs, at least one.
        before_overlay: As `write_section`.

    Returns:
        The written operation (`write_section`'s layout), or None if the file does not parse, has no IMPORT entry, or
        its headers have no room for another section header.
    """
    if not libraries:
        raise ValueError("write_import_libraries needs at least one library.")
    pe = _parse(z)
    if pe is None or len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) <= IMPORT_ENTRY:
        return None
    old = [bytes(entry.struct.__pack__()) for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])]
    thunk = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
    written = write_section(z, b".pvimp", b"", DATA_CHARACTERISTICS, before_overlay,
                            content_at_rva=lambda rva: import_table_libraries(old, libraries, thunk, rva))
    if written is None:
        return None
    entry = pe.OPTIONAL_HEADER.DATA_DIRECTORY[IMPORT_ENTRY]
    edits = [_field(entry.get_file_offset(), "<I", written.layout["rva"]),
             _field(entry.get_file_offset() + 4, "<I", 20 * (len(old) + len(libraries) + 1))]
    return Written(_apply(written.new, edits), written.edits + edits, written.layout)


def write_gap(z: bytes, at_pe_header: bool, gap: bytes, before: Optional[int] = None) -> Optional[Written]:
    """
    Insert a gap (`ext` before the PE header, `shf` before a section's data) of a multiple of FileAlignment bytes,
    raising the pointers past it: e_lfanew and SizeOfHeaders (`ext`), PointerToRawData, and the certificate table's
    offset.

    Args:
        z: The file.
        at_pe_header: `ext` instead of `shf`.
        gap: The gap's content.
        before: `shf` only: which data to insert before, one of `section_data_starts`. The default is the smallest, where
            the published attacks insert (Demetrio et al.); Yuste et al. also insert before later sections.

    Returns:
        The written operation (layout: at, shift), or None if the gap is not a multiple of FileAlignment, the headers
        would outgrow the first section, no section has data, the gap would split the section table or another section's
        data (`gap_splits_data`), or the image is low-alignment (mapped flat: raw data cannot move off its virtual address).
    """
    if at_pe_header and before is not None:
        raise ValueError("A gap before the PE header takes no section position.")
    pe = _parse(z, fast=True)
    if pe is None:
        return None
    oh = pe.OPTIONAL_HEADER
    fa = oh.FileAlignment or 0x200
    if len(gap) % fa or oh.SectionAlignment < PAGE:
        # NOTE: a low-alignment image is mapped flat: moving raw data off its virtual address is not loader-safe.
        return None
    k = len(gap)
    if at_pe_header:
        at = pe.DOS_HEADER.e_lfanew
        first_rva = min((s.VirtualAddress for s in pe.sections), default=1 << 32)
        if oh.SizeOfHeaders + k > first_rva:
            return None
    else:
        starts = section_data_starts(pe)
        if before is not None and before not in starts:
            raise ValueError(f"No section's data starts at {before}; the starts are {starts}.")
        if not starts:
            return None
        at = starts[0] if before is None else before
        if gap_splits_data(pe, at):
            return None

    # NOTE: on a truncated file a section's data can start past the end; the gap then goes at the end (as the
    # original writer's slicing put it, runs 107 and 117), and the pointers past `at` are still raised.
    edits = [ByteEdit(min(at, len(z)), min(at, len(z)), gap)]
    if at_pe_header:
        edits.append(_field(0x3C, "<I", at + k))
        edits.append(_field(_moved_offset(field_range(oh, "SizeOfHeaders")[0], at, k), "<I", oh.SizeOfHeaders + k))
    edits += _raise_pointers(pe, at, k)
    return Written(_apply(z, edits), edits, {"at": at, "shift": k})


def write_header_growth(z: bytes, gap: bytes) -> Optional[Written]:
    """
    Grow the headers (`hgr`): insert a gap of a multiple of FileAlignment bytes where the headers end (at SizeOfHeaders)
    and raise SizeOfHeaders, PointerToRawData, and the certificate table's offset past it. The gap joins the headers,
    after the section table, so that new section headers fit (`new_section_slot`); everything past it, including any
    unclaimed run before the first section's data, moves intact.

    Returns:
        The written operation (layout: at, shift), or None if the gap is empty or not a multiple of FileAlignment, the
        image is low-alignment or has no sections, a section's raw data starts inside the headers, the section table
        runs past them, the grown headers would reach the first section's RVA (the loader maps the headers below it),
        or a data directory other than the certificate table lies between the headers' end and the first section's RVA
        (pefile reads it from the header region, whose bytes the gap would move).
    """
    pe = _parse(z, fast=True)
    if pe is None or not pe.sections:
        return None
    oh = pe.OPTIONAL_HEADER
    fa = oh.FileAlignment or 0x200
    if not gap or len(gap) % fa or oh.SectionAlignment < PAGE:
        # NOTE: a low-alignment image is mapped flat: moving raw data off its virtual address is not loader-safe.
        return None
    k, at = len(gap), int(oh.SizeOfHeaders)
    first_rva = min(s.VirtualAddress for s in pe.sections)
    if at + k > first_rva or any(s.SizeOfRawData and s.PointerToRawData < at for s in pe.sections):
        return None
    if section_table_end(pe) > at:
        # NOTE: a section table that runs past SizeOfHeaders (seen with hundreds of sections) would be split by the gap.
        return None
    if any(i != SECURITY_ENTRY and d.Size and d.VirtualAddress < first_rva and d.VirtualAddress + d.Size > at
           for i, d in enumerate(oh.DATA_DIRECTORY)):
        return None
    edits = [ByteEdit(min(at, len(z)), min(at, len(z)), gap)]
    edits.append(_field(_moved_offset(field_range(oh, "SizeOfHeaders")[0], at, k), "<I", at + k))
    edits += _raise_pointers(pe, at, k)
    return Written(_apply(z, edits), edits, {"at": at, "shift": k})


def section_slots(z: bytes, most: int) -> int:
    """
    How many new section headers fit after the section table (`new_section_slot`, applied in turn), counted up to
    `most`; 0 if the file does not parse.
    """
    if most < 0:
        raise ValueError(f"most must be >= 0, got {most}.")
    pe = _parse(z, fast=True)
    if pe is None:
        return 0
    start = pe.DOS_HEADER.e_lfanew + 4 + 20 + pe.FILE_HEADER.SizeOfOptionalHeader
    first_data = min((s.PointerToRawData for s in pe.sections if s.SizeOfRawData and s.PointerToRawData), default=len(z))
    end = min(pe.OPTIONAL_HEADER.SizeOfHeaders, first_data, len(z))
    n = 0
    slot = start + 40 * pe.FILE_HEADER.NumberOfSections
    while n < most and slot + 40 <= end and not any(z[slot:slot + 40]):
        n += 1
        slot += 40
    return n


def grow_headers_for(z: bytes, need: int) -> Optional[Written]:
    """
    The smallest header growth (`write_header_growth`, a gap of FileAlignment multiples) after which `need` new section
    headers fit (`section_slots`). None if the headers cannot grow (`write_header_growth` refuses) or no growth makes
    room: bytes after the section table block the slots, or the first section's RVA leaves too little space.

    Args:
        z: The file; call only when it lacks room (`section_slots(z, need) < need`).
        need: The section headers that must fit, at least 1.

    Returns:
        The written growth, or None.
    """
    if need < 1:
        raise ValueError(f"need must be >= 1, got {need}.")
    pe = _parse(z, fast=True)
    if pe is None or not pe.sections:
        return None
    fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
    # More than the headers themselves need cannot help: past it, the slots are blocked by bytes, not by the size.
    for k in range(fa, _align_up(40 * need, fa) + fa + 1, fa):
        grown = write_header_growth(z, b"\x00" * k)
        if grown is None:
            return None
        if section_slots(grown.new, need) >= need:
            return grown
    return None


def _moved_offset(offset: int, at: int, k: int) -> int:
    """Where a byte at `offset` lies after `k` bytes are inserted at `at`."""
    return offset + k if offset >= at else offset


def _raise_pointers(pe: pefile.PE, at: int, k: int) -> list[ByteEdit]:
    """
    Raise the file offsets past an insertion of `k` bytes at `at` (in the inserted file's coordinates): the sections'
    PointerToRawData and the certificate table's offset (not one that would pass 32 bits: it points at nothing, and would
    wrap around to a small one).

    NOTE: the debug entries' PointerToRawData (a file offset the loader never reads; pefile reads the CodeView payload
    through it, which no feature uses) is left stale, as the toolkits leave it: the entries lie in a section's data, so
    raising it would write inside a section body, which the insertions do not declare (user, session 102).
    """
    edits: list[ByteEdit] = []
    for s in pe.sections:
        if s.SizeOfRawData and s.PointerToRawData >= at:
            edits.append(_field(_moved_offset(s.get_file_offset() + 20, at, k), "<I", s.PointerToRawData + k))
    oh = pe.OPTIONAL_HEADER
    if len(oh.DATA_DIRECTORY) > SECURITY_ENTRY:
        security = oh.DATA_DIRECTORY[SECURITY_ENTRY]
        if security.Size and at <= security.VirtualAddress < (1 << 32) - k:
            edits.append(_field(_moved_offset(security.get_file_offset(), at, k), "<I", security.VirtualAddress + k))
    return edits


def write_rename(pe: pefile.PE, z: bytes, index: int, name: bytes) -> Written:
    """Rename a section (`ren`): its 8-byte name field, NUL-padded."""
    lo = pe.sections[index].get_file_offset()
    edits = [ByteEdit(lo, lo + 8, name[:8].ljust(8, b"\x00"))]
    return Written(_apply(z, edits), edits, {"index": index})


def relocation_blocks(pe: pefile.PE, z: bytes) -> list[tuple[int, list[int]]]:
    """The relocation table's blocks as (page, entries), read from the bytes; empty if the parser reads no table."""
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    if len(directories) <= RELOC_ENTRY or not pe.has_relocs():
        return []
    d = directories[RELOC_ENTRY]
    at = pe.get_offset_from_rva(d.VirtualAddress)
    end = min(at + d.Size, len(z))
    out: list[tuple[int, list[int]]] = []
    while at + 8 <= end:
        page, size = struct.unpack_from("<II", z, at)
        if size < 8 or at + size > end:
            break
        out.append((page, list(struct.unpack_from(f"<{(size - 8) // 2}H", z, at + 8))))
        at += size
    return out


def relocation_table(blocks: Sequence[tuple[int, Sequence[int]]]) -> bytes:
    """The bytes of a relocation table, each block padded to a multiple of four with an entry that relocates nothing."""
    out = b""
    for page, entries in blocks:
        padded = [*entries, 0] if len(entries) % 2 else list(entries)
        out += struct.pack(f"<II{len(padded)}H", page, 8 + 2 * len(padded), *padded)
    return out


def write_relocations(z: bytes, blocks: Sequence[tuple[int, Sequence[int]]]) -> Optional[list[ByteEdit]]:
    """
    Rewrite the relocation table where it is (`rel`): its bytes (zeros where the old one was longer) and its size.

    Returns:
        The edits, or None if there is no table, or the new one needs more than the old one's bytes and the zeros
        that follow them in the section's raw data and belong to no other table or directory (a packed file's import
        table can follow at once, and start with zeros).
    """
    pe = _parse(z)
    if pe is None or not relocation_blocks(pe, z):
        return None
    d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[RELOC_ENTRY]
    at = pe.get_offset_from_rva(d.VirtualAddress)
    section = pe.get_section_by_rva(d.VirtualAddress)
    new = relocation_table(blocks)
    end = min(int(section.PointerToRawData + section.SizeOfRawData), len(z)) if section is not None else 0
    if at + max(len(new), d.Size) > end or any(z[at + d.Size:at + len(new)]):
        return None
    if len(new) > d.Size:
        others = [(o.offset, o.offset + o.size) for o in table_reads(pe) if o.offset is not None and o.size]
        others += [rng for i, o in enumerate(pe.OPTIONAL_HEADER.DATA_DIRECTORY)
                   if i not in (RELOC_ENTRY, SECURITY_ENTRY) and o.VirtualAddress and o.Size
                   for rng in rva_ranges(pe, o.VirtualAddress, o.Size)]
        grown = [(at + d.Size, at + len(new))]
        if cut(grown, others) != grown:
            return None
    content = new.ljust(d.Size, b"\x00")
    return [ByteEdit(at, at + len(content), content), _field(field_range(d, "Size")[0], "<I", len(new))]


def move_relocations(z: bytes, blocks: Sequence[tuple[int, Sequence[int]]]) -> Optional[bytes]:
    """
    Put the relocation table in an added section (`sec`, then `rel`), where it can have any size; the old one stays as
    unused bytes. None if the headers have no room for a section, or the file has no relocation entry.
    """
    written = write_section(z, b".reloc2", relocation_table(blocks), DATA_CHARACTERISTICS, False)
    pe = _parse(z, fast=True)
    if written is None or pe is None or len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) <= RELOC_ENTRY:
        return None
    d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[RELOC_ENTRY]
    return _apply(written.new, [_field(field_range(d, "VirtualAddress")[0], "<I", written.layout["rva"]),
                                _field(field_range(d, "Size")[0], "<I", len(relocation_table(blocks)))])


def write_zero_entry(pe: pefile.PE, z: bytes, index: int) -> Optional[Written]:
    """Remove a data directory entry (`rdb`: debug, `rsg`: security) by zeroing it; None if the file has none."""
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    d = directories[index] if len(directories) > index else None
    if d is None or not (d.VirtualAddress or d.Size):
        return None
    lo = d.get_file_offset()
    edits = [ByteEdit(lo, lo + 8, b"\x00" * 8)]
    return Written(_apply(z, edits), edits, {"index": index})


# The attributes of the certificate table of a file without one (signify finds no signed data, and no error).
UNSIGNED = {"num_certs": 0, "self_signed": 0, "empty_program_name": 0, "no_countersigner": 0, "parse_error": 0,
            "chain_max_depth": 0, "latest_signing_time": 0, "signing_time_diff": 0}


def _kept(table: ItemTable, n: int, declared: Sequence[Item], excluded: Sequence[Item] = ()) -> list[Item]:
    """Every located item whose locating ranges lie within the file, except the declared and the excluded ones."""
    gone = {id(i) for i in declared} | {id(i) for i in excluded}
    return [i for i in table.items if i.locating and id(i) not in gone and all(b <= n for _, b in i.locating)]


def _move(extractor: PEFeatureExtractor, items: Sequence[Item], edit: Optional[ByteEdit], old: bytes) -> list[Item]:
    """The items moved by an insertion (copies when there is none), as their feature types move them."""
    if edit is None or edit.shift == 0 or edit.is_append(old):
        return [replace(i) for i in items]
    new = edit.apply(old)
    rec = extractor.recognizers
    return [rec[i.group].move(i, edit, old, new) if hasattr(rec[i.group], "move") else moved(i, edit, old) for i in items]  # type: ignore[attr-defined]


def _over_headers(pe: pefile.PE, items: Sequence[Item]) -> list[Item]:
    """The sections whose data covers part of the headers: rewriting a pointer there changes their entropy (not declared)."""
    end = section_table_end(pe)
    return [i for i in items if i.kind == "section" and any(lo < end and hi > lo for lo, hi in i.attrs["data"])]


def _section_name(raw: bytes) -> str:
    """A section's name as the extractor reads it."""
    return raw.strip(b"\x00").decode(errors="ignore").lower()


def _entry_choice(pe: pefile.PE, names: Sequence[str]) -> tuple[str, int, bool]:
    """
    The entry section the extractor selects, for the file's sections renamed to `names`: its name, its index (-1 if
    none), and whether it was selected as a fallback (the first executable section; see `SectionInfo.raw_features`).
    """
    aoep = pe.OPTIONAL_HEADER.AddressOfEntryPoint
    name, index, fallback = "", -1, False
    for i, section in enumerate(pe.sections):
        if section.contains_rva(aoep):
            name, index = names[i], i
    i = 0
    while name == "" and i < len(pe.sections):
        if pe.sections[i].Characteristics & 0x20000000 > 0:
            name, index, fallback = names[i], i, True
        i += 1
    return name, index, fallback


def _entry_item(pe: pefile.PE, n: int, old: Item, name: str, index: int, fallback: bool) -> Item:
    """The entry item for the selected section (the extractor's ranges: the entry point, the name, the fallback's flags)."""
    ranges = [field_range(pe.OPTIONAL_HEADER, "AddressOfEntryPoint")]
    if index >= 0:
        ranges.append(field_range(pe.sections[index], "Name"))
        if fallback:
            ranges.append(field_range(pe.sections[index], "Characteristics"))
    (b,), (sign,) = feature_hash(10, [name])
    term = Term("hashed", "section:entry_name_hash", index=int(b), sign=int(sign), key=name, ranges=clipped(n, ranges))
    return replace(old, terms=(term,), attrs={"name": name})


def _new_section(extractor: PEFeatureExtractor, pe: pefile.PE, new: bytes, written: Written, header: bytes) -> Item:
    """The item of the section `write_section` added, read from its declared header (as pefile reads a section)."""
    s = pefile.SectionStructure(getattr(pefile.PE, "__IMAGE_SECTION_HEADER_format__"), pe=pe)
    s.__unpack__(header)
    lo, hi = section_data_range(s)
    slot = written.layout["slot"]
    raw = {
        "name": _section_name(s.Name),
        "size": s.SizeOfRawData,
        "entropy": entropy_H(new[lo:hi]),
        "vsize": s.Misc_VirtualSize,
        "vsize_ratio": s.SizeOfRawData / max(s.Misc_VirtualSize, 1),
        "props": [sc[10:] for sc, _ in pefile.section_characteristics if s.__dict__.get(sc)],
    }
    ranges: dict[str, tuple[Range, ...]] = {
        "table": ((slot, slot + 40),), "name": ((slot, slot + 8),), "vsize": ((slot + 8, slot + 12),),
        "size": ((slot + 16, slot + 20),), "props": ((slot + 36, slot + 40),), "data": ((lo, hi),) if hi > lo else (),
    }
    section: SectionInfo = _group(extractor, "section")  # type: ignore[assignment]
    return _tagged([section.section_item(raw, ranges, section_locating(pe) + ((slot, slot + 40),))], "section")[0]


def _relocs_within(pe: pefile.PE, image: int) -> tuple[tuple[bool, bool], set[TableRead]]:
    """Whether the parser keeps the relocations and the dynamic ones if SizeOfImage is `image`, and what it then reads."""
    reader = pefile.PE(data=pe.__data__, fast_load=True)
    reader.OPTIONAL_HEADER.SizeOfImage = image
    reads = table_reads(reader, (RELOC_ENTRY, LOAD_CONFIG_ENTRY))
    reader.parse_data_directories(directories=[RELOC_ENTRY, LOAD_CONFIG_ENTRY])
    return (bool(reader.has_relocs()), bool(reader.has_dynamic_relocs())), reads


def _declare_section(extractor: PEFeatureExtractor, table: ItemTable, z: bytes, pe: pefile.PE, written: Written
                     ) -> tuple[list[Item], list[Item], list[Item]]:
    """
    The delta of `write_section` (and of the section `write_imports` adds): the new section; at the end of the file, the
    file's length and no overlay (the section's raw data now ends the file; an old overlay's bytes stay but are no
    longer past every extent); before the overlay, the overlay and the certificate table move with their bytes. The
    entry section is kept if an old section contains the entry point and has a name (the new one lies past every old one);
    otherwise the fallback may pick the new section, which the declaration does not state (flagged). The relocations can appear
    with the larger SizeOfImage, or disappear with a smaller one (`_relocs_within`).
    """
    new, n = written.new, len(z)
    insertion = written.edits[0] if written.edits and written.edits[0].lo == written.layout["at"] and written.layout["at"] < n else None
    slot = written.layout["slot"]
    header = next(e.content for e in written.edits if e.lo == slot and len(e.content) == 40)
    removed: list[Item] = []
    added: list[Item] = [_new_section(extractor, pe, new, written, header)]
    excluded: list[Item] = []
    if insertion is None:
        # The section's data ends the file: the file grows, and there is no overlay.
        section: SectionInfo = _group(extractor, "section")  # type: ignore[assignment]
        file_items = [i for i in table.of_group("section") if i.kind == "file"]
        removed += file_items + [i for i in table.of_group("section") if i.kind == "overlay"]
        added += _tagged([section._file_item(len(new), i.locating) for i in file_items], "section")
    certificates = [i for i in table.of_group("authenticode") if i.kind == "certificate_table"]
    if insertion is not None and written.layout["shift"]:
        # The certificate table moves with its bytes (its offset is rewritten; it is otherwise the same table). One the
        # insertion splits (its extent runs across the overlay's start, R7) is left to the engine, which declines.
        certificates = [i for i in certificates if not splits(i, insertion)]
        removed += certificates
        added += _move(extractor, certificates, insertion, z)
    aoep = pe.OPTIONAL_HEADER.AddressOfEntryPoint
    # Also if it has no name: the extractor then looks for the first executable section with one. The last one counts.
    if not ([""] + [_section_name(s.Name) for s in pe.sections if s.contains_rva(aoep)])[-1]:
        excluded += [i for i in table.of_group("section") if i.kind == "entry"]
    rva, reads = written.layout["rva"], table_reads(pe)
    if any(r.offset is None and rva <= r.rva < rva + max(written.layout["raw"], 1) for r in reads):
        # The parser tried an address that the new section makes readable: what it then reads is not declared.
        excluded += [i for i in table.items if i.kind in PARSED_TABLE_KINDS]
        return removed, added, excluded
    config = getattr(getattr(pe, "DIRECTORY_ENTRY_LOAD_CONFIG", None), "struct", None)
    if getattr(config, "DynamicValueRelocTableSection", 0) == len(pe.sections) + 1:
        # The load configuration names the new section as the one with the dynamic relocations: not declared.
        excluded += [i for i in table.of_group("datadirectories") if i.kind == "relocs"]
        return removed, added, excluded
    for item in table.of_group("datadirectories"):
        if item.kind == "relocs":
            image = int.from_bytes(new[slice(*field_range(pe.OPTIONAL_HEADER, "SizeOfImage"))], "little")
            before, _ = _relocs_within(pe, int(pe.OPTIONAL_HEADER.SizeOfImage))
            after, then = _relocs_within(pe, image)
            if before != (bool(item.attrs["has_relocs"]), bool(item.attrs["has_dynamic_relocs"])) or any(
                    r.offset is None and rva <= r.rva < rva + max(written.layout["raw"], 1) for r in then):
                excluded.append(item)
            elif before != after:
                removed.append(item)
                added.append(replace(item, attrs={**item.attrs, "has_relocs": int(after[0]),
                                                         "has_dynamic_relocs": int(after[1])}))
    return removed, added, excluded


def predict_add_section(extractor: PEFeatureExtractor, table: ItemTable, z: bytes, name: bytes, content: bytes,
                        characteristics: int, before_overlay: bool, aligned: bool = True) -> Optional[Prediction]:
    """
    `sec`, written by `write_section` and declared item by item (Table 5). None if it does not apply to the file.
    The prediction's `new` is the written file.
    """
    pe = _parse(z)
    written = write_section(z, name, content, characteristics, before_overlay, aligned=aligned)
    if pe is None or written is None:
        return None
    removed, added, excluded = _declare_section(extractor, table, z, pe, written)
    kept = _kept(table, len(z), removed, excluded)
    return predict_structural(table, z, written.edits, removed, added, kept, extractor.recognizers)


def predict_add_import_libraries(extractor: PEFeatureExtractor, table: ItemTable, z: bytes,
                                 libraries: Sequence[tuple[bytes, list[bytes]]], before_overlay: bool
                                 ) -> Optional[Prediction]:
    """
    `imp` from several libraries at once (`write_import_libraries`), declared as `predict_add_imports` declares one: the
    section that holds the new import table (as `predict_add_section`), and, per library with functions, one library
    item and one import item per function (pefile skips a descriptor without functions, so it adds nothing). A library
    the file already imports gets a second descriptor, and a function it already imports a second import item; the
    extractor emits a library item per descriptor and an import item per function and merges the descriptors
    (`merge_import_descriptors`), so the `libraries` readout (a distinct count of keys) and `num_imports` (a count of
    every function) both match re-extraction. The old imports are kept: the new table copies their descriptors.
    """
    pe = _parse(z)
    written = write_import_libraries(z, libraries, before_overlay)
    if pe is None or written is None:
        return None
    removed, added, excluded = _declare_section(extractor, table, z, pe, written)
    n = len(written.new)
    lo, hi = written.layout["offset"], written.layout["offset"] + written.layout["raw"]
    r = clipped(n, [(lo, hi)])
    # NOTE: the new items' ranges are the whole import section (their own names lie within it).
    old = table.of_group("imports")
    locating = old[0].locating if old else section_locating(pe)
    new_items: list[Item] = []
    for library, functions in libraries:
        if not functions:
            continue
        dll = library.decode().lower()
        (b,), _ = feature_hash(256, [dll])
        new_items.append(Item("library", terms=(Term("keyed", "imports:libraries", index=int(b), key=dll, ranges=r),), locating=locating))
        keys = [dll + ":" + f.decode()[:10000] for f in functions]
        buckets, _ = feature_hash(1024, keys)
        for key, fb in zip(keys, buckets.tolist(), strict=True):
            new_items.append(Item("import", terms=(
                Term("count", "imports:num_imports", ranges=r),
                Term("hashed", "imports:functions", index=fb, key=key, ranges=r),
            ), attrs={"dll": dll}, locating=locating))
    added += _tagged(new_items, "imports")
    kept = _kept(table, len(z), removed, excluded)
    return predict_structural(table, z, written.edits, removed, added, kept, extractor.recognizers)


def predict_add_imports(extractor: PEFeatureExtractor, table: ItemTable, z: bytes, library: bytes,
                        functions: list[bytes], before_overlay: bool) -> Optional[Prediction]:
    """`imp` from one library: `predict_add_import_libraries` with a single descriptor."""
    return predict_add_import_libraries(extractor, table, z, [(library, functions)], before_overlay)


def predict_insert_gap(extractor: PEFeatureExtractor, table: ItemTable, z: bytes, at_pe_header: bool, gap: bytes,
                       before: Optional[int] = None) -> Optional[Prediction]:
    """
    `ext` (`at_pe_header`) or `shf` (at `before`), written by `write_gap` and declared: every item past the gap moves with its bytes,
    and nothing else changes but the pointers the edit rewrites (e_lfanew and SizeOfHeaders, which are features, are
    re-read). The sections and the certificate table, whose pointers are rewritten, are declared moved. On a file without
    a Rich header, a gap that holds the "Rich" marker in the range pefile searches makes one, which the declaration does
    not state (flagged).
    """
    pe = _parse(z)
    written = write_gap(z, at_pe_header, gap, before)
    if pe is None or written is None:
        return None
    insertion = written.edits[0]
    moving = [i for i in table.of_group("section") if i.kind == "section"] + [i for i in table.of_group("authenticode") if i.kind == "certificate_table"]
    # NOTE: an item the gap splits is left to the engine, which declines (as in `_declare_section`).
    excluded = _over_headers(pe, moving)
    moving = [i for i in moving if not splits(i, insertion) and not any(i is j for j in excluded)]
    removed, added = moving, _move(extractor, moving, insertion, z)
    if pe.RICH_HEADER is None:
        k = written.layout["shift"]
        if b"Rich" in written.new[0x80:pe.OPTIONAL_HEADER.get_file_offset() + (k if at_pe_header else 0)]:
            excluded += table.of_group("richheader")
    kept = _kept(table, len(z), removed, excluded)
    return predict_structural(table, z, written.edits, removed, added, kept, extractor.recognizers)


def predict_header_growth(extractor: PEFeatureExtractor, table: ItemTable, z: bytes, gap: bytes) -> Optional[Prediction]:
    """
    `hgr`, written by `write_header_growth` and declared as `shf`'s insertion is: every item past the gap moves with its
    bytes, the sections and the certificate table (whose pointers are rewritten) are declared moved, and SizeOfHeaders, a
    feature, is re-read. The gap lies past the optional header, outside the range pefile searches for a Rich header.
    """
    pe = _parse(z)
    written = write_header_growth(z, gap)
    if pe is None or written is None:
        return None
    insertion = written.edits[0]
    moving = [i for i in table.of_group("section") if i.kind == "section"] + [i for i in table.of_group("authenticode") if i.kind == "certificate_table"]
    # NOTE: an item the gap splits is left to the engine, which declines (as in `_declare_section`).
    excluded = _over_headers(pe, moving)
    moving = [i for i in moving if not splits(i, insertion) and not any(i is j for j in excluded)]
    removed, added = moving, _move(extractor, moving, insertion, z)
    kept = _kept(table, len(z), removed, excluded)
    return predict_structural(table, z, written.edits, removed, added, kept, extractor.recognizers)


def predict_rename(extractor: PEFeatureExtractor, table: ItemTable, z: bytes, index: int, name: bytes) -> Optional[Prediction]:
    """
    `ren`, written by `write_rename` and declared: the section's item gets the new name (its hashed contributions move
    to the new name's buckets; an empty name counts), and the entry item follows if the extractor selects that section.
    """
    pe = _parse(z)
    if pe is None or not 0 <= index < len(pe.sections):
        return None
    written = write_rename(pe, z, index, name)
    section: SectionInfo = _group(extractor, "section")  # type: ignore[assignment]
    sections = [i for i in table.of_group("section") if i.kind == "section"]
    if len(sections) != len(pe.sections):
        return None
    old = sections[index]
    n = len(z)
    s = pe.sections[index]
    new_name = _section_name(written.edits[0].content)
    raw = {k: old.attrs[k] for k in ("size", "vsize", "entropy", "vsize_ratio", "props")} | {"name": new_name}
    ranges = {"table": clipped(n, [structure_range(s)]), "name": clipped(n, [field_range(s, "Name")]),
              "size": clipped(n, [field_range(s, "SizeOfRawData")]), "vsize": clipped(n, [field_range(s, "Misc_VirtualSize")]),
              "props": clipped(n, [field_range(s, "Characteristics")]), "data": old.attrs["data"]}
    removed, added = [old], _tagged([section.section_item(raw, ranges, old.locating)], "section")
    names = [_section_name(x.Name) for x in pe.sections]
    before = _entry_choice(pe, names)
    names[index] = new_name
    after = _entry_choice(pe, names)
    if before != after or after[1] == index:
        entries = [i for i in table.of_group("section") if i.kind == "entry"]
        removed += entries
        added += [_entry_item(pe, n, e, *after) for e in entries]
    excluded = _over_headers(pe, [old])
    if excluded:
        removed, added = removed[1:], added[1:]
    kept = _kept(table, n, removed, excluded)
    return predict_structural(table, z, written.edits, removed, added, kept, extractor.recognizers)


def predict_zero_entry(extractor: PEFeatureExtractor, table: ItemTable, z: bytes, index: int) -> Optional[Prediction]:
    """
    `rdb` (the debug entry) or `rsg` (the security entry), written by `write_zero_entry` and declared. Removing the debug
    entry removes one extent from pefile's overlay rule, so the overlay may start earlier (or appear); removing the
    security entry removes the certificate table (its bytes stay, as overlay bytes, which they already were: pefile's
    overlay rule skips the security entry). The entry's two fields are re-read.
    """
    pe = _parse(z)
    if pe is None:
        return None
    written = write_zero_entry(pe, z, index)
    if written is None:
        return None
    n = len(z)
    removed: list[Item] = []
    added: list[Item] = []
    if index == SECURITY_ENTRY:
        certificates = [i for i in table.of_group("authenticode") if i.kind == "certificate_table"]
        removed += certificates
        added += [replace(i, attrs=dict(UNSIGNED)) for i in certificates]
    elif index == DEBUG_ENTRY:
        start, after = pe.get_overlay_data_start_offset(), overlay_start_without(pe, DEBUG_ENTRY)
        if start != after:
            section: SectionInfo = _group(extractor, "section")  # type: ignore[assignment]
            overlays = [i for i in table.of_group("section") if i.kind == "overlay"]
            file_items = [i for i in table.of_group("section") if i.kind == "file"]
            locating = (overlays or file_items)[0].locating
            removed += overlays
            if after is not None:
                added += _tagged([section._overlay_item(written.new, after, locating)], "section")
    kept = _kept(table, n, removed)
    return predict_structural(table, z, written.edits, removed, added, kept, extractor.recognizers)


################################################################################
# The same operations, written only (no declaration)
################################################################################

# NOTE: the extraction-scored adaptive search (`RealEngine`) needs only the file each `predict_*` writes, not its
# prediction, which cost more than extracting the file (session 69's profile). Each `written_*` returns the
# `Prediction.new` of its `predict_*` under the same conditions for applying, without the declaration. One condition
# is left out: `predict_rename` also abstains when the item table holds a different number of sections than pefile
# parses, which needs the table; on 357 renames of 48 evaluation and pilot files it never did, nor did any
# `predict_*` raise where its writer applied (session 69).
def written_add_section(z: bytes, name: bytes, content: bytes, characteristics: int,
                        before_overlay: bool, aligned: bool = True) -> Optional[bytes]:
    """The file `predict_add_section` writes, or None where it does not apply."""
    written = write_section(z, name, content, characteristics, before_overlay, aligned=aligned)
    return None if _parse(z) is None or written is None else written.new


def written_add_import_libraries(z: bytes, libraries: Sequence[tuple[bytes, list[bytes]]], before_overlay: bool
                                 ) -> Optional[bytes]:
    """The file `predict_add_import_libraries` writes, or None where it does not apply."""
    written = write_import_libraries(z, libraries, before_overlay)
    return None if _parse(z) is None or written is None else written.new


def written_add_imports(z: bytes, library: bytes, functions: list[bytes], before_overlay: bool) -> Optional[bytes]:
    """The file `predict_add_imports` writes, or None where it does not apply."""
    written = write_imports(z, library, functions, before_overlay)
    return None if _parse(z) is None or written is None else written.new


def written_rename(z: bytes, index: int, name: bytes) -> Optional[bytes]:
    """The file `predict_rename` writes, or None where it does not apply (see the NOTE above)."""
    pe = _parse(z)
    if pe is None or not 0 <= index < len(pe.sections):
        return None
    return write_rename(pe, z, index, name).new


def written_zero_entry(z: bytes, index: int) -> Optional[bytes]:
    """The file `predict_zero_entry` writes, or None where it does not apply."""
    pe = _parse(z)
    written = None if pe is None else write_zero_entry(pe, z, index)
    return None if written is None else written.new

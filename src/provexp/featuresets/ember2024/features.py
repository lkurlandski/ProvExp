"""
Extracts some basic features from PE files. Many of the features
implemented have been used in previously published works. For more information,
check out the following resources:
* Schultz, et al., 2001: http://128.59.14.66/sites/default/files/binaryeval-ieeesp01.pdf
* Kolter and Maloof, 2006: http://www.jmlr.org/papers/volume7/kolter06a/kolter06a.pdf
* Shafiq et al., 2009: https://www.researchgate.net/profile/Fauzan_Mirza/publication/242084613_A_Framework_for_Efficient_Mining_of_Structural_Information_to_Detect_Zero-Day_Malicious_Portable_Executables/links/0c96052e191668c3d5000000.pdf
* Raman, 2012: http://2012.infosecsouthwest.com/files/speaker_materials/ISSW2012_Selecting_Features_to_Classify_Malware.pdf
* Saxe and Berlin, 2015: https://arxiv.org/pdf/1508.03096.pdf

It may be useful to do feature selection to reduce this set of features to a meaningful set
for your modeling problem.
"""

import os
import hashlib
import json
import re
import io
import math
from pathlib import Path
from collections import Counter, OrderedDict

import numpy as np
import pefile
from sklearn.feature_extraction import FeatureHasher
import signify
from signify.authenticode import SignedPEFile
from datetime import datetime

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace as _replace
from typing import Any
from typing import Callable
from typing import NamedTuple
from typing import Optional

from provexp.boxmatrix import BoxMatrix
from provexp.provenance import EmptyPolicy
from provexp.items import BitTest
from provexp.items import DistinctCount
from provexp.items import Entropy
from provexp.items import Identity
from provexp.items import Item
from provexp.items import ItemTable
from provexp.items import Lookup
from provexp.items import Max
from provexp.items import Min
from provexp.items import Normalized
from provexp.items import Opaque
from provexp.items import Outside
from provexp.items import Positive
from provexp.items import Ratio
from provexp.items import Readout
from provexp.items import Selection
from provexp.items import Term
from provexp.items import feature_hash
from provexp.reach import ByteEdit
from provexp.reach import NotLocal
from provexp.reach import meets
from provexp.reach import moved
from provexp.reach import shift_ranges
from provexp.provenance import Provenance


################################################################################
# Explanation Provenance
################################################################################

# NOTE: everything in this section, the `feature_names` properties, and the `provenance` methods were added on top of
# thrember to track the explanation provenance of every feature, i.e., the raw contribution of each byte to each
# feature. The original feature extraction code is unchanged. See provexp.provenance for how raw contributions are
# normalized into a provenance matrix. The conventions are:
#   - A byte contributes to a feature if the feature's value is computed from it, i.e., the byte is counted, read, or
#     hashed. Bytes that only influence a feature indirectly, e.g., through a normalizing denominator or through a
#     pointer that determines where a structure is read from, do not contribute.
#   - A feature that counts items (strings, sections, imports, etc.) receives one unit of contribution per item,
#     spread uniformly over the item's bytes. A feature computed from the content of a region (sizes, entropies,
#     histograms, etc.) receives one unit of contribution per byte.
#   - A hashed feature receives contributions from every item that hashes into its bucket, regardless of the sign the
#     hasher assigns to the item, so items whose values cancel each other out still contribute.
#   - Byte ranges are clipped to the file, which matters for truncated files.
#   - NOTE (Axiom 3): features that are not computed from any particular bytes, e.g., whether the file parsed as a PE,
#     and features that are constant, e.g., the minimum of a list that always contains a zero, receive no
#     contributions. See provexp.provenance.EmptyPolicy.


Range = tuple[int, int]


class Contributions:
    """
    Accumulates raw contributions and builds them into a BoxMatrix in one shot.
    """

    def __init__(self, num_bytes: int, num_features: int) -> None:
        self.shape = (num_bytes, num_features)
        self.matrix = BoxMatrix(self.shape)
        self._lo: list[int] = []
        self._hi: list[int] = []
        self._col: list[int] = []
        self._w: list[float] = []

    def _clip(self, r: Range) -> Range:
        return max(0, min(r[0], self.shape[0])), max(0, min(r[1], self.shape[0]))

    def add_item(self, col: int, ranges: Sequence[Optional[Range]], weight: float = 1.0) -> None:
        """
        Add one item to a feature, spreading `weight` uniformly over the bytes in `ranges` (None ranges are skipped).
        """
        ranges = [self._clip(r) for r in ranges if r is not None]
        ranges = [r for r in ranges if r[1] > r[0]]
        total = sum(hi - lo for lo, hi in ranges)
        if total == 0:
            return
        for lo, hi in ranges:
            self._lo.append(lo)
            self._hi.append(hi)
            self._col.append(col)
            self._w.append(weight / total)

    def add_bytes(self, col: int, r: Optional[Range], weight: float = 1.0) -> None:
        """
        Add `weight` to a feature for every byte in `r`.
        """
        if r is None:
            return
        lo, hi = self._clip(r)
        if hi > lo:
            self._lo.append(lo)
            self._hi.append(hi)
            self._col.append(col)
            self._w.append(weight)

    def add_keyed(self, lo: Sequence[int], hi: Sequence[int], col: Sequence[int], key: np.ndarray) -> None:
        """
        Add one unit to feature `col + key[i]` for every byte i in each range `[lo, hi)`.
        """
        k = self.matrix.add_key(key)
        self.matrix.add_keyed_boxes(np.asarray(lo, dtype=np.int64), np.asarray(hi, dtype=np.int64), np.asarray(col, dtype=np.int64), k)

    def build(self) -> BoxMatrix:
        col = np.array(self._col, dtype=np.int64)
        self.matrix.add_boxes(np.array(self._lo, dtype=np.int64), np.array(self._hi, dtype=np.int64), col, col + 1, np.array(self._w, dtype=np.float64))
        self._lo, self._hi, self._col, self._w = [], [], [], []
        return self.matrix


def field_range(structure: pefile.Structure, field: str) -> Range:
    """
    Return the byte range of a field of a pefile Structure within the file.
    """
    offsets = structure.__field_offsets__
    lo = offsets[field]
    following = [o for o in offsets.values() if o > lo]
    hi = min(following) if following else structure.sizeof()
    base = structure.get_file_offset()
    return base + lo, base + hi


def structure_range(structure: pefile.Structure) -> Range:
    """
    Return the byte range of a pefile Structure within the file.
    """
    return structure.get_file_offset(), structure.get_file_offset() + structure.sizeof()


def section_data_range(section: pefile.SectionStructure) -> Range:
    """
    Return the byte range of the data `pefile.SectionStructure.get_data` returns, i.e., the data `get_entropy` uses.
    """
    lo = section.get_PointerToRawData_adj()
    hi = lo + section.SizeOfRawData
    hi = min(hi, section.PointerToRawData + section.SizeOfRawData)
    return lo, max(lo, hi)


def rva_string_range(pe: pefile.PE, rva: int, length: int) -> Optional[Range]:
    """
    Return the byte range of a string at a relative virtual address, or None if it is not within the file.
    """
    try:
        lo = pe.get_offset_from_rva(rva)
    except pefile.PEFormatError:
        return None
    if lo is None:
        return None
    return lo, lo + length


def hash_indices(n_features: int, items: Sequence[str]) -> np.ndarray:
    """
    Return the bucket each item hashes into under sklearn's FeatureHasher, regardless of its sign or value.
    """
    if len(items) == 0:
        return np.zeros(0, dtype=np.int64)
    X = FeatureHasher(n_features, input_type="string", alternate_sign=False).transform([[s] for s in items]).tocsr()
    if not np.all(np.diff(X.indptr) == 1):
        raise RuntimeError("Expected each item to hash into exactly one bucket.")
    return X.indices.astype(np.int64)


# NOTE: the `items` methods and `readouts` properties were added on top of thrember as well. They record the item layer
# of feature provenance (docs/evidence/item-layer-design.md; provexp.items): each feature type's items (sections, strings,
# windows, fields, ...), what each contributes to which sums (layer 2), and each feature's formula over the sums, as
# data (layer 3). `provexp.items.evaluate(items, readouts)` must reproduce `feature_vector` exactly (check G1) and
# `provexp.items.project(items, readouts)` must reproduce `provenance` (check G2). Like `provenance`, the emitters
# mirror the selection logic of `raw_features` and reuse its per-item attributes (e.g., pefile's section entropy).
# Families of sums are named "<feature type>:<family>".


def zstring_end(bytez: bytes, lo: int, limit: int) -> int:
    """The end of a zero-terminated string at `lo` read up to `limit` bytes: past its terminator, or at the limit."""
    end = bytez.find(b"\0", lo, lo + limit)
    return end + 1 if end >= 0 else lo + limit


def zstring_range(pe: pefile.PE, rva: int, limit: int) -> Optional[Range]:
    """The bytes of a zero-terminated string at a relative virtual address, through its terminator (unclipped)."""
    r = rva_string_range(pe, rva, 0)
    return (r[0], zstring_end(pe.__data__, r[0], limit)) if r is not None else None


def thunk_array_range(pe: pefile.PE, rva: int, thunk_size: int) -> Optional[Range]:
    """The bytes of an import thunk array at a relative virtual address, through its terminating zero entry (unclipped)."""
    r = rva_string_range(pe, rva, 0)
    if r is None:
        return None
    data = pe.__data__
    end = r[0]
    for _ in range(pefile.MAX_IMPORT_SYMBOLS + 1):
        end += thunk_size
        if end > len(data) or not any(data[end - thunk_size:end]):
            break
    return r[0], end


def clipped(num_bytes: int, ranges: Sequence[Optional[Range]]) -> tuple[Range, ...]:
    """The ranges clipped to the file, without None and empty ranges (the clipping of `Contributions`)."""
    out = []
    for r in ranges:
        if r is None:
            continue
        lo, hi = max(0, min(r[0], num_bytes)), max(0, min(r[1], num_bytes))
        if hi > lo:
            out.append((lo, hi))
    return tuple(out)


# NOTE: locating ranges (assumption A1) are the bytes that decide whether an item exists and where its members are,
# as opposed to the bytes its value is read from. They are recorded per structure, in three nested levels:
# - `header_locating`: whether pefile's parse succeeds and where the headers' fields lie (every parsed item);
# - `section_locating`: the section table, and the mapping of relative virtual addresses through it (pefile stops at
#   the first header that is all zeros or has too many implausible fields, so a section's existence depends on the
#   headers before it);
# - `directory_locating`: a data directory's entry and data (the items read from that directory).
# Per-structure ranges are sound because a directory's parse cannot end another's: pefile catches PEFormatError per
# directory, and the guard at the end of this module does the same for any other exception (before it, a crash in
# one directory made the extractor treat the file as not a PE; docs/upstream-issues.md, item 5). Kinds add their own
# (an import's descriptor and thunks, the overlay's extents). Locating ranges are not clipped to the file: an extent
# past the end of the file is locating, since appending can bring it inside (docs/evidence/item-layer-design.md, the overlay
# case and "structures past the end of the file"). Check G5 (`pipeline/1-audit/item-checks/item_checks.py locating`) flips header and
# directory bytes and fails on any change of an item not recorded in its ranges.
_HEADER_LOCATING_FIELDS = [
    ("DOS_HEADER", "e_magic"),
    ("DOS_HEADER", "e_lfanew"),
    ("NT_HEADERS", "Signature"),
    ("OPTIONAL_HEADER", "Magic"),
]
_SECTION_LOCATING_FIELDS = [
    ("FILE_HEADER", "NumberOfSections"),
    ("FILE_HEADER", "SizeOfOptionalHeader"),
    ("OPTIONAL_HEADER", "SectionAlignment"),
    ("OPTIONAL_HEADER", "FileAlignment"),
]

# The end of a range that reaches every byte past the end of the file.
_PAST_EOF = 2 ** 62


def header_locating(pe: pefile.PE) -> tuple[Range, ...]:
    """The bytes every item of a parsed PE file is located through: whether the parse succeeds, and the header layout."""
    return tuple(field_range(getattr(pe, header), name) for header, name in _HEADER_LOCATING_FIELDS)


def section_locating(pe: pefile.PE) -> tuple[Range, ...]:
    """The bytes the sections, and every address mapped through them, are located through."""
    fields = tuple(field_range(getattr(pe, header), name) for header, name in _SECTION_LOCATING_FIELDS)
    return header_locating(pe) + fields + section_table_ranges(pe)


def entries_locating(pe: pefile.PE, *indices: int) -> tuple[Range, ...]:
    """The bytes the given data directory entries are located through (and the entries themselves)."""
    return header_locating(pe) + (field_range(pe.OPTIONAL_HEADER, "NumberOfRvaAndSizes"),) + directory_ranges(pe, *indices)


def directory_locating(pe: pefile.PE, *indices: int) -> tuple[Range, ...]:
    """The bytes the items parsed from the given data directories are located through: their entries and data."""
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    # pefile parses a directory only if its address is nonzero (`parse_data_directories`).
    data = tuple(r for i in indices if i < len(directories) and directories[i].VirtualAddress for r in rva_ranges(pe, directories[i].VirtualAddress, directories[i].Size))
    return section_locating(pe) + entries_locating(pe, *indices) + data


def overlay_extents_locating(pe: pefile.PE) -> tuple[Range, ...]:
    """
    The bytes where the overlay starts is located through, besides `section_locating`. pefile starts it after the
    furthest extent of the optional header, the sections, and the data directories (but security) that lies within
    the file, so all of them locate it (the directories through their entries, not their data), and so do the bytes
    past the end of the file that an extent reaches (appending can bring the extent inside; a directory address pefile
    cannot map lies past the end).

    NOTE: written for pefile's own rule. Under the rule installed at the end of this module (LIEF's: the sections only),
    the directory entries and extents recorded here no longer locate the overlay; the record is kept as a superset,
    which is sound (an edit that writes them is declined or flagged, never mispredicted), until the extractor's
    redesign tightens it (R7, docs/evidence/r7-overlay-rule.md).
    """
    n = len(pe.__data__)
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    extents = [(s.PointerToRawData, s.PointerToRawData + s.SizeOfRawData) for s in pe.sections]
    for i, d in enumerate(directories):
        if i != 4:
            try:
                extents.append((pe.get_offset_from_rva(d.VirtualAddress), pe.get_offset_from_rva(d.VirtualAddress) + d.Size))
            except pefile.PEFormatError:
                extents.append((d.VirtualAddress, d.VirtualAddress + d.Size))
    entries = entries_locating(pe, *(i for i in range(len(directories)) if i != 4))
    return entries + tuple((n, hi) for _, hi in extents if hi > n)


def section_table_end(pe: pefile.PE) -> int:
    """The file offset where the section table ends (after NumberOfSections headers of 40 bytes)."""
    return int(pe.DOS_HEADER.e_lfanew + 4 + 20 + pe.FILE_HEADER.SizeOfOptionalHeader + 40 * pe.FILE_HEADER.NumberOfSections)


def section_table_ranges(pe: pefile.PE) -> tuple[Range, ...]:
    """
    The declared section table, including headers pefile dropped; if it dropped any, also every byte past the end of
    the file (pefile's plausibility checks compare the headers with the file size, so appending can restore them).
    """
    declared = min(pe.FILE_HEADER.NumberOfSections, pefile.MAX_SECTIONS)
    lo = pe.OPTIONAL_HEADER.get_file_offset() + pe.FILE_HEADER.SizeOfOptionalHeader
    out: tuple[Range, ...] = ((lo, lo + 40 * declared),) if declared > 0 else ()
    if len(pe.sections) < declared:
        out += ((len(pe.__data__), _PAST_EOF),)
    return out


def directory_ranges(pe: pefile.PE, *indices: int) -> tuple[Range, ...]:
    """The entries of the given data directories (those the file has)."""
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    return tuple(structure_range(directories[i]) for i in indices if i < len(directories))


def rva_ranges(pe: pefile.PE, rva: int, size: int) -> tuple[Range, ...]:
    """
    The bytes at a relative virtual address (unclipped). An address in no section and past the headers has none (see
    `mapped_data`). It is returned as a file offset all the same, as pefile itself would read it: a superset, which keeps
    a file with a directory past every section and past its end out of the complete files.
    """
    if size <= 0:
        return ()
    r = rva_string_range(pe, rva, size)
    return (r if r is not None else (rva, rva + size),)


def dynamic_relocation_ranges(pe: pefile.PE) -> tuple[Range, ...]:
    """The dynamic relocation table the load configuration points to (its header and its declared size), if any."""
    lc = getattr(getattr(pe, "DIRECTORY_ENTRY_LOAD_CONFIG", None), "struct", None)
    offset = getattr(lc, "DynamicValueRelocTableOffset", 0)
    index = getattr(lc, "DynamicValueRelocTableSection", 0)
    if not offset or not index or index > len(pe.sections):
        return ()
    # pefile indexes its sections sorted by virtual address, as `pe.sections` is.
    rva = pe.sections[index - 1].VirtualAddress + offset
    header = rva_ranges(pe, rva, 8)
    if not header:
        return ()
    size = int.from_bytes(pe.__data__[header[0][0] + 4:header[0][0] + 8], "little")
    return ((header[0][0], header[0][0] + 8 + size),)


# NOTE: the `recognize` methods translate an in-place write or an append into item operations for the C1 engine
# (provexp.reach.predict; assumption A3): each feature type re-recognizes its items around the written bytes, with
# its margins (strings: out to the nearest non-printable byte; windows: every window that overlaps; fields: re-read),
# and raises NotLocal for what it cannot re-recognize locally. Writes to locating ranges never reach them (the engine
# flags those first). They reuse the emitters' helpers, so a re-recognized item is the item the emitter would record.
# They also take the insertions of declared structural edits (provexp.reach.predict_structural): an item the
# insertion splits is re-recognized, position-defined items past it (windows) are re-recognized, and the engine moves
# every other item past it.


def entropy_H(data: bytes) -> float:
    """The entropy pefile computes for a section's data and thrember for the overlay (the same formula and order)."""
    return float(pefile.SectionStructure.entropy_H(None, data))


def cut(ranges: Sequence[Range], lo: int, hi: int) -> tuple[Range, ...]:
    """The ranges without the elements in [lo, hi)."""
    out: list[Range] = []
    for a, b in ranges:
        out += [r for r in ((a, min(b, lo)), (max(a, hi), b)) if r[1] > r[0]]
    return tuple(out)


def recognize_runs(items: Sequence[Item], kind: str, make: Callable[[bytes, tuple[Range, ...]], Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
    """
    Runs of per-byte items (each byte an item, stored as runs): an in-place write replaces the written bytes' items;
    an append adds the new bytes' items. `make(bytez, ranges)` builds the run of `bytez` over `ranges`.
    """
    if edit.is_append(old):
        return [], [make(new, ((len(old), len(new)),))]
    if edit.hi == edit.lo and not edit.content:
        return [], []
    removed = [item for item in items if item.kind == kind and edit.hits(item.members, old)]
    if edit.shift == 0:
        added = [make(old, rest) for item in removed if (rest := cut(item.members, edit.lo, edit.hi))]
    else:
        # An insertion or a deletion: the rest of a split run follows its bytes.
        added = [make(new, shift_ranges(rest, edit)) for item in removed if (rest := cut(item.members, edit.lo, edit.hi))]
    return removed, added + ([make(new, ((edit.lo, edit.lo + len(edit.content)),))] if edit.content else [])


def recognize_fields(items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
    """Field items (one slot each, read as a little-endian unsigned integer from its bytes) meeting the write."""
    if edit.shift != 0 and not edit.is_append(old):
        split = [item for item in items if item.kind == "field" and edit.hits(item.members, old)]
        if split:
            raise NotLocal(split, "an insertion or deletion inside a field")
        return [], []
    span = edit.touched(old)
    removed = [item for item in items if item.kind == "field" and meets(item.members, span)]
    added = []
    for item in removed:
        (term,) = item.terms
        if len(term.ranges) != 1 or item.open_end:
            raise NotLocal([item], "a field cut by the end of the file")
        lo, hi = term.ranges[0]
        added.append(_replace(item, terms=(_replace(term, value=int.from_bytes(new[lo:hi], "little")),)))
    return removed, added


def recognize_nothing(items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
    """For feature types without local recognizers: no item may meet the write or grow with an append."""
    blocked = [item for item in items if edit.hits(item.members, old) or (edit.is_append(old) and item.open_end)]
    if blocked:
        raise NotLocal(blocked, f"no local recognizer for {sorted({item.kind for item in blocked})}")
    return [], []


class FeatureType(object):
    """
    Base class from which each feature type may inherit
    """

    name: str = ""
    dim: int = 0

    def __repr__(self):
        return "{}({})".format(self.name, self.dim)

    def raw_features(self, bytez: bytes, pe: pefile.PE | None = None):
        """Generate a JSON-able representation of the file"""
        raise (NotImplementedError)

    def process_raw_features(self, raw_obj):
        """Generate a feature vector from the raw features"""
        raise (NotImplementedError)

    def feature_vector(self, bytez: bytes, pe: pefile.PE | None = None):
        """Directly calculate the feature vector from the sample itself. This should only be implemented differently
        if there are significant speedups to be gained from combining the two functions."""
        return self.process_raw_features(self.raw_features(bytez, pe))

    @property
    def feature_names(self) -> list[str]:
        """The name of each feature, in the order of the feature vector."""
        raise (NotImplementedError)

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        """The raw contribution of each byte to each feature, as a (len(bytez), dim) BoxMatrix."""
        raise (NotImplementedError)

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        """The items of the file this feature type reads, with their contributions to its sums."""
        raise (NotImplementedError)

    @property
    def readouts(self) -> list[Readout]:
        """The formula of each feature over the sums and items, in the order of the feature vector."""
        raise (NotImplementedError)

    def recognize(self, items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
        """The items that leave and join after an in-place write or an append (see `provexp.reach.Recognizer`)."""
        return recognize_nothing(items, old, new, edit)


class GeneralFileInfo(FeatureType):
    """
    General information about the file
    """

    name = "general"
    dim = 3 + 4

    def __init__(self):
        super(FeatureType, self).__init__()

    def raw_features(self, bytez, pe=None):
        # From pefile entropy_H()
        size = len(bytez)
        bytez_arr = bytearray(bytez)
        occurences = Counter(bytez_arr)
        entropy = 0
        for x in occurences.values():
            p_x = float(x) / size
            entropy -= p_x * math.log(p_x, 2)

        raw_obj = {
            "size": size,
            "entropy": entropy,
            "is_pe": 0 if pe is None else 1,
            "start_bytes": [
                int(bytez_arr[0]),
                int(bytez_arr[1]) if size >= 2 else 0,
                int(bytez_arr[2]) if size >= 3 else 0,
                int(bytez_arr[3]) if size >= 4 else 0,
            ],
        }
        return raw_obj

    def process_raw_features(self, raw_obj):
        return np.hstack(
            [
                raw_obj["size"],
                raw_obj["entropy"],
                raw_obj["is_pe"], # categorical
                raw_obj["start_bytes"], # categorical
            ],
            dtype=np.float32,
        )

    @property
    def feature_names(self) -> list[str]:
        return ["size", "entropy", "is_pe"] + [f"start_byte_{i}" for i in range(4)]

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        # The size and entropy are computed from every byte.
        C.add_bytes(0, (0, len(bytez)))
        C.add_bytes(1, (0, len(bytez)))
        # NOTE (Axiom 3): whether the file parsed as a PE is not computed from any particular bytes.
        # Each of the first four bytes (if present).
        for i in range(min(4, len(bytez))):
            C.add_bytes(3 + i, (i, i + 1))
        return C.build()

    def _run(self, bytez: bytes, ranges: tuple[Range, ...]) -> Item:
        """The bytes in `ranges` (each an item, stored as one run): their number and their counts."""
        return Item("bytes", terms=(
            Term("add", "general:size", value=sum(hi - lo for lo, hi in ranges), ranges=ranges, per_byte=True),
            Term("bins", "general:bytes", ranges=ranges, bin_key=np.frombuffer(bytez, dtype=np.uint8)),
        ))

    def _start_byte(self, bytez: bytes, i: int) -> Item:
        return Item("field", terms=(Term("slot", "general:start", index=i, value=bytez[i], ranges=((i, i + 1),)),))

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        n = len(bytez)
        # The file's bytes: its size and the byte counts its entropy is computed from.
        items = [self._run(bytez, clipped(n, [(0, n)]))]
        # The first four bytes, each a field.
        for i in range(min(4, n)):
            items.append(self._start_byte(bytez, i))
        # Whether the file parsed as a PE (NOTE (Axiom 3): from no particular bytes).
        if pe is not None:
            items.append(Item("pe", attrs={"is_pe": 1}, locating=header_locating(pe)))
        return ItemTable(n, {"general:size": 1, "general:bytes": 256, "general:start": 4}, items)

    def recognize(self, items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
        if edit.shift != 0 and not edit.is_append(old) and edit.lo < 4:
            raise NotLocal([item for item in items if item.kind == "field"], "an insertion or deletion among the first four bytes")
        removed, added = recognize_runs(items, "bytes", self._run, old, new, edit)
        r, a = recognize_fields(items, old, new, edit)
        # Appending to a file of fewer than four bytes adds start bytes.
        a += [self._start_byte(new, i) for i in range(len(old), min(4, len(new)))]
        return removed + r, added + a

    @property
    def readouts(self) -> list[Readout]:
        return [
            Identity("general:size"),
            Entropy("general:bytes", precision="python"),
            Opaque("pe", ("is_pe",), (0.0,), ranges=((0.0, 1.0),)),
            Identity("general:start", 0, 4),
        ]


class ByteHistogram(FeatureType):
    """
    Byte histogram (count + non-normalized) over the entire binary file
    """

    name = "histogram"
    dim = 256

    def __init__(self):
        super(FeatureType, self).__init__()

    def raw_features(self, bytez, pe):
        counts = np.bincount(np.frombuffer(bytez, dtype=np.uint8), minlength=256)
        return counts.tolist()
    
    def process_raw_features(self, raw_obj):
        counts = np.array(raw_obj, dtype=np.float32)
        sum = counts.sum()
        normalized = counts / sum
        return normalized

    @property
    def feature_names(self) -> list[str]:
        return [f"byte_{b:02x}" for b in range(256)]

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        # Each byte is counted in the bin of its value.
        C.add_keyed([0], [len(bytez)], [0], np.frombuffer(bytez, dtype=np.uint8))
        return C.build()

    def _run(self, bytez: bytes, ranges: tuple[Range, ...]) -> Item:
        """The bytes in `ranges` (each an item, stored as one run), each counted in the bin of its value."""
        return Item("bytes", terms=(Term("bins", "histogram:counts", ranges=ranges, bin_key=np.frombuffer(bytez, dtype=np.uint8)),))

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        n = len(bytez)
        return ItemTable(n, {"histogram:counts": 256}, [self._run(bytez, clipped(n, [(0, n)]))])

    def recognize(self, items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
        return recognize_runs(items, "bytes", self._run, old, new, edit)

    @property
    def readouts(self) -> list[Readout]:
        return [Normalized("histogram:counts", 256, precision="float32")]


class ByteEntropyHistogram(FeatureType):
    """
    2d byte/entropy histogram based loosely on (Saxe and Berlin, 2015).
    This roughly approximates the joint probability of byte value and local entropy.
    See Section 2.1.1 in https://arxiv.org/pdf/1508.03096.pdf for more info.
    """

    name = "byteentropy"
    dim = 256

    def __init__(self, step=1024, window=2048):
        super(FeatureType, self).__init__()
        self.window = window
        self.step = step

    def _entropy_bin_counts(self, block):
        # coarse histogram, 16 bytes per bin
        c = np.bincount(block >> 4, minlength=16)  # 16-bin histogram
        p = c.astype(np.float32) / self.window
        wh = np.where(c)[0]
        # * x2 b.c. we reduced information by half: 256 bins (8 bits) to 16 bins (4 bits)
        H = np.sum(-p[wh] * np.log2(p[wh])) * 2

        Hbin = int(H * 2)  # up to 16 bins (max entropy is 8 bits)
        if Hbin == 16:  # handle entropy = 8.0 bits
            Hbin = 15

        return Hbin, c

    def raw_features(self, bytez, pe):
        output = np.zeros((16, 16), dtype=np.int32)
        a = np.frombuffer(bytez, dtype=np.uint8)
        if a.shape[0] < self.window:
            Hbin, c = self._entropy_bin_counts(a)
            output[Hbin, :] += c
        else:
            # strided trick from here: http://www.rigtorp.se/2011/01/01/rolling-statistics-numpy.html
            shape = a.shape[:-1] + (a.shape[-1] - self.window + 1, self.window)
            strides = a.strides + (a.strides[-1],)
            blocks = np.lib.stride_tricks.as_strided(a, shape=shape, strides=strides)[:: self.step, :]

            # from the blocks, compute histogram
            for block in blocks:
                Hbin, c = self._entropy_bin_counts(block)
                output[Hbin, :] += c

        return output.flatten().tolist()

    def process_raw_features(self, raw_obj):
        counts = np.array(raw_obj, dtype=np.float32)
        sum = counts.sum()
        normalized = counts / sum
        return normalized

    @property
    def feature_names(self) -> list[str]:
        return [f"entropy_{h:x}_nibble_{b:x}" for h in range(16) for b in range(16)]

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        a = np.frombuffer(bytez, dtype=np.uint8)
        # Mirror the windowing in `raw_features`: each byte of each window is counted in the bin of its high nibble,
        # within the row of the window's entropy.
        if a.shape[0] < self.window:
            starts = np.array([0])
            stops = np.array([a.shape[0]])
            Hbins = np.array([self._entropy_bin_counts(a)[0]])
        else:
            starts = np.arange(0, a.shape[0] - self.window + 1, self.step)
            stops = starts + self.window
            Hbins = np.array([self._entropy_bin_counts(a[s:s + self.window])[0] for s in starts])
        C.add_keyed(starts, stops, 16 * Hbins, a >> 4)
        return C.build()

    def _spans(self, n: int) -> list[Range]:
        """Mirror the windowing in `raw_features`: windows at multiples of the step; a short file is one window."""
        if n < self.window:
            return [(0, n)]
        return [(s, s + self.window) for s in range(0, n - self.window + 1, self.step)]

    def _windows(self, bytez: bytes, spans: Sequence[Range]) -> list[Item]:
        """Each window counts the high nibbles of its bytes in the row of its entropy bin."""
        n = len(bytez)
        a = np.frombuffer(bytez, dtype=np.uint8)
        nibbles = a >> 4
        items = []
        for s, e in spans:
            h = self._entropy_bin_counts(a[s:e])[0]
            items.append(Item("window", attrs={"Hbin": h, "span": (s, e)}, terms=(Term("bins", "byteentropy:counts", index=16 * h, ranges=clipped(n, [(s, e)]), bin_key=nibbles),)))
        return items

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        return ItemTable(len(bytez), {"byteentropy:counts": 256}, self._windows(bytez, self._spans(len(bytez))))

    def recognize(self, items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
        # Windows are located by position: the windows that overlap the write, and those the new length adds or
        # drops (the short-file window, the new windows over appended bytes), are re-recognized.
        spans = set(self._spans(len(new)))
        span = edit.touched(old)
        # An insertion or a deletion re-tiles every window past its start.
        shifts = edit.shift != 0 and not edit.is_append(old)
        removed = [w for w in items if w.kind == "window" and (w.attrs["span"] not in spans or meets([w.attrs["span"]], span) or (shifts and w.attrs["span"][1] > edit.lo))]
        kept = {w.attrs["span"] for w in items if w.kind == "window"} - {w.attrs["span"] for w in removed}
        return removed, self._windows(new, sorted(spans - kept))

    @property
    def readouts(self) -> list[Readout]:
        return [Normalized("byteentropy:counts", 256, precision="float32")]


class StringExtractor(FeatureType):
    """
    Extracts strings from raw byte stream
    """

    name = "strings"
    dim = 5 + 96 + 76

    def __init__(self):
        super(FeatureType, self).__init__()
        # all consecutive runs of 0x20 - 0x7f that are 5+ characters
        self._allstrings = re.compile(b"[\x20-\x7f]{5,}")

        # Scan _allstrings with these regexes
        self._regexes = {
            # IOC strings, from:
            # https://www.stackzero.net/python-string-analysis/
            # https://engineering.avast.io/yara-in-search-of-regular-expressions/
            "url": re.compile("\\b(?:http|https|ftp):\\/\\/[a-zA-Z0-9-._~:?#[\\]@!$&'()*+,;=]+"),
            "ipv4_addr": re.compile("\\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\b"),
            "ipv6_addr": re.compile("\\b(?:[A-Fa-f0-9]{1,4}:){7}[A-Fa-f0-9]{1,4}\\b|\\b(?:[A-Fa-f0-9]{1,4}:){1,7}:\\b|\\b:[A-Fa-f0-9]{1,4}(?::[A-Fa-f0-9]{1,4}){1,6}\\b"),
            "mac_addr": re.compile("\\b(?:[0-9A-Fa-f]{2}[:-]){5}(?:[0-9A-Fa-f]{2})\\b"),
            "email_addr": re.compile("\\b(?:[0-9A-Fa-f]{2}[:-]){5}(?:[0-9A-Fa-f]{2})\\b"),
            "btc_wallet": re.compile("[13][a-km-zA-HJ-NP-Z1-9]{25,34}"),

            # Windows strings
            "file_path": re.compile("\\bC:/"),
            "dos_msg": re.compile("!This program "),
            "registry_key": re.compile("\\b(?:KHEY_|KHLM|HKCU)"),

            # Linux strings
            "/dev/": re.compile("/dev/"),
            "/proc/": re.compile("/proc/"),
            "/bin/": re.compile("/bin/"),
            "/usr/": re.compile("/usr/"),
            "/tmp/": re.compile("/tmp/"),

            # PDF strings
            "/URI": re.compile("/URI"),
            "/FlateDecode": re.compile("/FlateDecode"),
            "/EmbeddedFile": re.compile("/EmbeddedFile"),

            # HTML and JS strings
            "html": re.compile("html", re.IGNORECASE),
            "javascript": re.compile("javascript", re.IGNORECASE),
            "<script": re.compile("<script", re.IGNORECASE),
            ".click(": re.compile(".click", re.IGNORECASE),
            "onlick": re.compile("onclick", re.IGNORECASE),

            # Powershell strings
            "powershell": re.compile("powershell", re.IGNORECASE),
            "Invoke-Expression": re.compile("Invoke-Expression"),
            "Invoke-Command": re.compile("Invoke-Command"),
            "Start-process": re.compile("Start-process"),

            # Network strings
            "get": re.compile("GET /", re.IGNORECASE),
            "post": re.compile("POST /", re.IGNORECASE),
            "http": re.compile("HTTP/", re.IGNORECASE),
            "http://": re.compile("http://", re.IGNORECASE),
            "https://": re.compile("https://", re.IGNORECASE),
            "ftp": re.compile("ftp:", re.IGNORECASE),
            "useragent": re.compile("User-Agent", re.IGNORECASE),
            "cookie": re.compile("cookie", re.IGNORECASE),
            "internet": re.compile("internet", re.IGNORECASE),
            "download": re.compile("download", re.IGNORECASE),
            "connect": re.compile("connect", re.IGNORECASE),

            # Cryptography and encoding strings
            "base64": re.compile("base64", re.IGNORECASE),
            "base64string": re.compile("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"),
            "crypt": re.compile("crypt"),
            "encode": re.compile("encode", re.IGNORECASE),
            "decode": re.compile("decode", re.IGNORECASE),

            # Miscellaneous strings
            "cache": re.compile("cache", re.IGNORECASE),
            "certificate": re.compile("certificate", re.IGNORECASE),
            "clipboard": re.compile("clipboard", re.IGNORECASE),
            "command": re.compile("command", re.IGNORECASE),
            "create": re.compile("create", re.IGNORECASE),
            "debug": re.compile("debug", re.IGNORECASE),
            "delete": re.compile("delete", re.IGNORECASE),
            "desktop": re.compile("desktop", re.IGNORECASE),
            "directory": re.compile("directory", re.IGNORECASE),
            "disk": re.compile("disk", re.IGNORECASE),
            "environment": re.compile("environment", re.IGNORECASE),
            "enum": re.compile("enum", re.IGNORECASE),
            "exit": re.compile("exit", re.IGNORECASE),
            "file": re.compile("file", re.IGNORECASE),
            "hostname": re.compile("hostname", re.IGNORECASE),
            "install": re.compile("install", re.IGNORECASE),
            "hidden": re.compile("hidden", re.IGNORECASE),
            "keyboard": re.compile("keyboard", re.IGNORECASE),
            "memory": re.compile("memory", re.IGNORECASE),
            "module": re.compile("module", re.IGNORECASE),
            "mutex": re.compile("mutex", re.IGNORECASE),
            "password": re.compile("password", re.IGNORECASE),
            "privilege": re.compile("privilege", re.IGNORECASE),
            "process": re.compile("process", re.IGNORECASE),
            "remote": re.compile("remote", re.IGNORECASE),
            "resource": re.compile("resource", re.IGNORECASE),
            "security": re.compile("security", re.IGNORECASE),
            "service": re.compile("service", re.IGNORECASE),
            "shell": re.compile("shell", re.IGNORECASE),
            "snapshot": re.compile("snapshot", re.IGNORECASE),
            "system": re.compile("system", re.IGNORECASE),
            "thread": re.compile("thread", re.IGNORECASE),
            "token": re.compile("token", re.IGNORECASE),
            "wallet": re.compile("wallet", re.IGNORECASE),
            "window": re.compile("window", re.IGNORECASE),
        }
        self.regex_idxs = {k: v for v, k in enumerate(sorted(self._regexes))}

    def raw_features(self, bytez, pe):
        allstrings = self._allstrings.findall(bytez)
        allstrings_ascii = [s.decode() for s in allstrings]
        if allstrings:
            # statistics about strings:
            string_lengths = [len(s) for s in allstrings]
            avlength = sum(string_lengths) / len(string_lengths)
            # map printable characters 0x20 - 0x7f to an int array consisting of 0-95, inclusive
            as_shifted_string = [b - ord(b"\x20") for b in b"".join(allstrings)]
            c = np.bincount(as_shifted_string, minlength=96)  # histogram count
            # distribution of characters in printable strings
            csum = c.sum()
            p = c.astype(np.float32) / csum
            wh = np.where(c)[0]
            H = np.sum(-p[wh] * np.log2(p[wh]))  # entropy

        else:
            avlength = 0
            c = np.zeros((96,), dtype=np.float32)
            H = 0
            csum = 0

        # Search strings with all regexes
        string_counts = {}
        for s in allstrings_ascii:
            for k, r in self._regexes.items():
                if re.search(r, s):
                    if string_counts.get(k) is None:
                        string_counts[k] = 0
                    string_counts[k] += 1
        string_counts = OrderedDict(sorted(string_counts.items()))

        return {
            "numstrings": len(allstrings),
            "avlength": avlength,
            "printabledist": c.tolist(),  # store non-normalized histogram
            "printables": int(csum),
            "entropy": float(H),
            "string_counts": string_counts,
        }

    def process_raw_features(self, raw_obj):
        hist_divisor = float(raw_obj["printables"]) if raw_obj["printables"] > 0 else 1.0
        string_counts = np.zeros(len(self.regex_idxs), dtype=np.float32)
        for regex, count in raw_obj["string_counts"].items():
            idx = self.regex_idxs[regex]
            string_counts[idx] = count

        return np.hstack(
            [
                raw_obj["numstrings"],
                raw_obj["avlength"],
                raw_obj["printables"],
                np.asarray(raw_obj["printabledist"]) / hist_divisor,
                raw_obj["entropy"],
                string_counts,
            ]
        ).astype(np.float32)

    @property
    def feature_names(self) -> list[str]:
        regexes = sorted(self.regex_idxs, key=lambda k: self.regex_idxs[k])
        return (
            ["numstrings", "avlength", "printables"]
            + [f"printable_{c:02x}" for c in range(0x20, 0x20 + 96)]
            + ["entropy"]
            + [f"regex_{k}" for k in regexes]
        )

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        spans = [(mt.start(), mt.end()) for mt in self._allstrings.finditer(bytez)]
        if not spans:
            return C.build()

        for span in spans:
            C.add_item(0, [span])   # numstrings: each string counts once.
            C.add_bytes(1, span)    # avlength: every character of every string.
            C.add_bytes(2, span)    # printables: every character of every string.
            C.add_bytes(99, span)   # entropy: every character of every string.

        # printabledist: each character is counted in the bin of its value. The key wraps around for the bytes
        # outside of the strings, but those are never addressed.
        key = np.frombuffer(bytez, dtype=np.uint8) - np.uint8(0x20)
        C.add_keyed([lo for lo, _ in spans], [hi for _, hi in spans], [3] * len(spans), key)

        # string_counts: each string counts once toward each regex it matches. Mirrors `raw_features`.
        for span in spans:
            s = bytez[span[0]:span[1]].decode()
            for k, r in self._regexes.items():
                if re.search(r, s):
                    C.add_item(100 + self.regex_idxs[k], [span])

        return C.build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        families = {"strings:numstrings": 1, "strings:printables": 1, "strings:printabledist": 96, "strings:regex": len(self._regexes)}
        return ItemTable(len(bytez), families, self._string_items(bytez, 0, len(bytez)))

    def recognize(self, items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
        # A string is a maximal printable run: the written bytes are widened to the nearest non-printable byte (or
        # the end of the file) on each side, in the new file; outside the write the old file has the same bytes.
        lo, hi = edit.lo, edit.lo + len(edit.content)
        while lo > 0 and 0x20 <= new[lo - 1] <= 0x7f:
            lo -= 1
        while hi < len(new) and 0x20 <= new[hi] <= 0x7f:
            hi += 1
        # The old strings there: the same span in the old file's coordinates (past an insertion or deletion, its end
        # moves back by the shift).
        removed = [item for item in items if item.kind == "string" and meets(item.members, (lo, hi - edit.shift))]
        return removed, self._string_items(new, lo, hi)

    def _string_items(self, bytez: bytes, lo: int, hi: int) -> list[Item]:
        """The strings of the file within [lo, hi) (whose ends are non-printable or the file's ends)."""
        spans = [(mt.start(), mt.end()) for mt in self._allstrings.finditer(bytez, lo, hi)]
        # The regexes each string matches, in one pass per regex over the strings joined by newlines (see the NOTE on
        # `_strings_raw_features`: exact).
        matched: list[list[int]] = [[] for _ in spans]
        if spans:
            text = "\n".join(bytez[lo:hi].decode() for lo, hi in spans)
            starts = np.cumsum([0] + [hi - lo + 1 for lo, hi in spans[:-1]])
            for k, r in self._regexes.items():
                positions = [m.start() for m in r.finditer(text)]
                for i in np.unique(np.searchsorted(starts, positions, side="right") - 1).tolist():
                    matched[i].append(self.regex_idxs[k])
        # The bin of each printable character; bytes outside the strings are never read.
        key = np.frombuffer(bytez, dtype=np.uint8).astype(np.int16) - 0x20
        items = []
        for (lo, hi), regexes in zip(spans, matched, strict=True):
            r = ((lo, hi),)
            terms = [
                Term("count", "strings:numstrings", ranges=r),
                Term("add", "strings:printables", value=hi - lo, ranges=r, per_byte=True),
                Term("bins", "strings:printabledist", ranges=r, bin_key=key),
            ]
            terms += [Term("count", "strings:regex", index=j, ranges=r) for j in sorted(regexes)]
            items.append(Item("string", terms=tuple(terms)))
        return items

    @property
    def readouts(self) -> list[Readout]:
        return [
            Identity("strings:numstrings"),
            Ratio(("strings:printables", 0), ("strings:numstrings", 0)),  # avlength
            Identity("strings:printables"),
            Normalized("strings:printabledist", 96, precision="float64"),
            Entropy("strings:printabledist", precision="numpy"),
            Identity("strings:regex", 0, len(self._regexes)),
        ]


class SectionInfo(FeatureType):
    """
    Information about section names, sizes and entropy.  Uses hashing trick
    to summarize all this section info into a feature vector.
    """

    name = "section"
    dim = 11 + 50 + 50 + 50 + 50 + 10 + 3

    def __init__(self):
        super(FeatureType, self).__init__()

    def raw_features(self, bytez, pe):
        if pe is None:
            return {}

        # Properties of entry point. Or if invalid, the first executable section.
        entry_section = ""
        aoep = pe.OPTIONAL_HEADER.AddressOfEntryPoint
        for section in pe.sections:
            if section.contains_rva(aoep):
                entry_section = section.Name.strip(b"\x00").decode(errors="ignore").lower()

        isection = 0
        while entry_section == "" and isection < len(pe.sections):
            if pe.sections[isection].Characteristics & 0x20000000 > 0:
                entry_section = pe.sections[isection].Name.strip(b"\x00").decode(errors="ignore").lower()
            isection += 1

        raw_obj = {"entry": entry_section}
        raw_obj["sections"] = [
            {
                "name": section.Name.strip(b"\x00").decode(errors="ignore").lower(),
                "size": section.SizeOfRawData,
                "entropy": section.get_entropy(),
                "vsize": section.Misc_VirtualSize,
                "size_ratio": section.SizeOfRawData / len(bytez),
                "vsize_ratio": section.SizeOfRawData / max(section.Misc_VirtualSize, 1),
                "props": [sc[10:] for sc, _ in pefile.section_characteristics if section.__dict__[sc]],
            }
            for section in pe.sections
        ]
        raw_obj["overlay"] = {
            "size": 0,
            "size_ratio": 0,
            "entropy": 0,
        }

        overlay = pe.get_overlay()
        if overlay is not None:

            # From pefile entropy_H()
            overlay_size = len(overlay)
            occurences = Counter(bytearray(overlay))
            entropy = 0
            for x in occurences.values():
                p_x = float(x) / len(overlay)
                entropy -= p_x * math.log(p_x, 2)

            raw_obj["overlay"] = {
                "size": overlay_size,
                "size_ratio": overlay_size / len(bytez),
                "entropy": entropy
            }

        return raw_obj

    def process_raw_features(self, raw_obj):
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        sections = raw_obj["sections"]

        # General properties of sections
        n_sections = len(sections)
        n_zero_size = sum(1 for s in sections if s["size"] == 0)
        n_emtpy_name = sum(1 for s in sections if s["name"] == "")
        n_rx = sum(1 for s in sections if "MEM_READ" in s["props"] and "MEM_EXECUTE" in s["props"])
        n_w = sum(1 for s in sections if "MEM_WRITE" in s["props"])
        entropies = [s["entropy"] for s in sections] + [raw_obj["overlay"]["entropy"]] + [0]
        size_ratios = [s["size_ratio"] for s in sections] + [raw_obj["overlay"]["size_ratio"]] + [0]
        vsize_ratios = [s["vsize_ratio"] for s in sections] + [0]

        general = [
            n_sections,
            n_zero_size,
            n_emtpy_name,
            n_rx,
            n_w,
            max(entropies),
            min(entropies),
            max(size_ratios),
            min(size_ratios),
            max(vsize_ratios),
            min(vsize_ratios)
        ]

        # Properties of all the individual sections
        section_sizes = [(s["name"], s["size"]) for s in sections]
        section_sizes_hashed = FeatureHasher(50, input_type="pair").transform([section_sizes]).toarray()[0]
        section_vsize = [(s["name"], s["vsize"]) for s in sections]
        section_vsize_hashed = FeatureHasher(50, input_type="pair").transform([section_vsize]).toarray()[0]
        section_entropy = [(s["name"], s["entropy"]) for s in sections]
        section_entropy_hashed = FeatureHasher(50, input_type="pair").transform([section_entropy]).toarray()[0]
        characteristics = [f"{s['name']}:{p}" for s in sections for p in s["props"]]
        characteristics_hashed = FeatureHasher(50, input_type="string").transform([characteristics]).toarray()[0]
        entry_name_hashed = FeatureHasher(10, input_type="string").transform([[raw_obj["entry"]]]).toarray()[0]

        return np.hstack(
            [
                general,
                section_sizes_hashed,
                section_vsize_hashed,
                section_entropy_hashed,
                characteristics_hashed,
                entry_name_hashed,
                raw_obj["overlay"]["size"],
                raw_obj["overlay"]["size_ratio"],
                raw_obj["overlay"]["entropy"]
            ]
        ).astype(np.float32)

    @property
    def feature_names(self) -> list[str]:
        return (
            [
                "num_sections",
                "num_zero_size",
                "num_empty_name",
                "num_rx",
                "num_w",
                "max_entropy",
                "min_entropy",
                "max_size_ratio",
                "min_size_ratio",
                "max_vsize_ratio",
                "min_vsize_ratio",
            ]
            + [f"size_hash_{i}" for i in range(50)]
            + [f"vsize_hash_{i}" for i in range(50)]
            + [f"entropy_hash_{i}" for i in range(50)]
            + [f"characteristics_hash_{i}" for i in range(50)]
            + [f"entry_name_hash_{i}" for i in range(10)]
            + ["overlay_size", "overlay_size_ratio", "overlay_entropy"]
        )

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        if pe is None:
            return C.build()

        # The raw features of each section, in the same order as `pe.sections`.
        raw_obj = self.raw_features(bytez, pe)
        sections = raw_obj["sections"]
        table = [structure_range(s) for s in pe.sections]
        names = [field_range(s, "Name") for s in pe.sections]
        sizes = [field_range(s, "SizeOfRawData") for s in pe.sections]
        vsizes = [field_range(s, "Misc_VirtualSize") for s in pe.sections]
        props = [field_range(s, "Characteristics") for s in pe.sections]
        datas = [section_data_range(s) for s in pe.sections]

        overlay_offset = pe.get_overlay_data_start_offset()
        overlay = (overlay_offset, len(bytez)) if overlay_offset is not None else None

        # General properties of sections.
        for i, s in enumerate(sections):
            C.add_item(0, [table[i]])
            if s["size"] == 0:
                C.add_item(1, [sizes[i]])
            if s["name"] == "":
                C.add_item(2, [names[i]])
            if "MEM_READ" in s["props"] and "MEM_EXECUTE" in s["props"]:
                C.add_item(3, [props[i]])
            if "MEM_WRITE" in s["props"]:
                C.add_item(4, [props[i]])

        # The maxima are attributed to the sections (and overlay) that attain them. The entropy of a section is
        # computed from its data, unless it has none, in which case its entropy is determined by its size.
        # NOTE (Axiom 3): the minima are always zero because `process_raw_features` appends a zero to each list of
        # nonnegative values, so they receive no contributions.
        entropy_candidates = [(s["entropy"], datas[i] if datas[i][1] > datas[i][0] else sizes[i]) for i, s in enumerate(sections)]
        size_ratio_candidates = [(s["size_ratio"], sizes[i]) for i, s in enumerate(sections)]
        if overlay is not None:
            entropy_candidates.append((raw_obj["overlay"]["entropy"], overlay))
            size_ratio_candidates.append((raw_obj["overlay"]["size_ratio"], overlay))
        for col, candidates in [(5, entropy_candidates), (7, size_ratio_candidates)]:
            if candidates:
                best = max(v for v, _ in candidates)
                for v, r in candidates:
                    if v == best:
                        C.add_item(col, [r])
        vsize_ratios = [s["vsize_ratio"] for s in sections]
        if vsize_ratios:
            best = max(vsize_ratios)
            for i, v in enumerate(vsize_ratios):
                if v == best:
                    C.add_item(9, [sizes[i], vsizes[i]])

        # Hashed properties of the individual sections.
        buckets = hash_indices(50, [s["name"] for s in sections])
        for i, b in enumerate(buckets):
            C.add_item(11 + b, [names[i], sizes[i]])
            C.add_item(61 + b, [names[i], vsizes[i]])
            C.add_item(111 + b, [names[i], datas[i]])
        characteristics = [(i, f"{s['name']}:{p}") for i, s in enumerate(sections) for p in s["props"]]
        buckets = hash_indices(50, [c for _, c in characteristics])
        for (i, _), b in zip(characteristics, buckets, strict=True):
            C.add_item(161 + b, [names[i], props[i]])

        # The entry section, mirroring the selection logic in `raw_features`. The entry point always contributes,
        # as do the name of the selected section and, if it was selected as a fallback, its characteristics.
        entry_ranges = [field_range(pe.OPTIONAL_HEADER, "AddressOfEntryPoint")]
        entry_section = ""
        aoep = pe.OPTIONAL_HEADER.AddressOfEntryPoint
        for i, section in enumerate(pe.sections):
            if section.contains_rva(aoep):
                entry_section = sections[i]["name"]
                entry_ranges = [field_range(pe.OPTIONAL_HEADER, "AddressOfEntryPoint"), names[i]]
        isection = 0
        while entry_section == "" and isection < len(pe.sections):
            if pe.sections[isection].Characteristics & 0x20000000 > 0:
                entry_section = sections[isection]["name"]
                entry_ranges = [field_range(pe.OPTIONAL_HEADER, "AddressOfEntryPoint"), names[isection], props[isection]]
            isection += 1
        if entry_section != raw_obj["entry"]:
            raise RuntimeError(f"Failed to mirror the entry section selection: {entry_section!r} != {raw_obj['entry']!r}")
        C.add_item(211 + hash_indices(10, [entry_section])[0], entry_ranges)

        # The overlay.
        for col in (221, 222, 223):
            C.add_bytes(col, overlay)

        return C.build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        n = len(bytez)
        families = {
            "section:file_size": 1,
            "section:counts": 5,
            "section:size_hash": 50,
            "section:vsize_hash": 50,
            "section:entropy_hash": 50,
            "section:characteristics_hash": 50,
            "section:entry_name_hash": 10,
            "section:overlay": 2,
        }
        if pe is None:
            return ItemTable(n, families, [])

        raw_obj = self.raw_features(bytez, pe)
        sections = raw_obj["sections"]
        located = section_locating(pe)
        items: list[Item] = []

        # The sections, in the order of `pe.sections`. Each one's header and its data's pointer and size are in the
        # section table, which is locating; so is any part of its declared data past the end of the file, which
        # appending fills.
        for section, s in zip(pe.sections, sections, strict=True):
            end = section.PointerToRawData + section.SizeOfRawData
            ranges = {
                "table": clipped(n, [structure_range(section)]),
                "name": clipped(n, [field_range(section, "Name")]),
                "size": clipped(n, [field_range(section, "SizeOfRawData")]),
                "vsize": clipped(n, [field_range(section, "Misc_VirtualSize")]),
                "props": clipped(n, [field_range(section, "Characteristics")]),
                "data": clipped(n, [section_data_range(section)]),
            }
            items.append(self.section_item(s, ranges, located + (((n, end),) if end > n else ())))

        # The overlay.
        overlay_offset = pe.get_overlay_data_start_offset()
        overlay_locating = located + overlay_extents_locating(pe)
        # The file's length, which the size ratios divide by; it also carries the overlay's locating ranges when
        # there is no overlay (appending creates one).
        items.insert(0, self._file_item(n, overlay_locating))
        if overlay_offset is not None:
            items.append(self._overlay_item(bytez, overlay_offset, overlay_locating))

        # The entry section, mirroring the selection logic in `raw_features` (and `provenance`). The entry point
        # always contributes, as do the name of the selected section and, if it was selected as a fallback, its
        # characteristics.
        entry_ranges = [field_range(pe.OPTIONAL_HEADER, "AddressOfEntryPoint")]
        entry_section = ""
        aoep = pe.OPTIONAL_HEADER.AddressOfEntryPoint
        for i, section in enumerate(pe.sections):
            if section.contains_rva(aoep):
                entry_section = sections[i]["name"]
                entry_ranges = [field_range(pe.OPTIONAL_HEADER, "AddressOfEntryPoint"), field_range(section, "Name")]
        isection = 0
        while entry_section == "" and isection < len(pe.sections):
            if pe.sections[isection].Characteristics & 0x20000000 > 0:
                entry_section = sections[isection]["name"]
                entry_ranges = [
                    field_range(pe.OPTIONAL_HEADER, "AddressOfEntryPoint"),
                    field_range(pe.sections[isection], "Name"),
                    field_range(pe.sections[isection], "Characteristics"),
                ]
            isection += 1
        if entry_section != raw_obj["entry"]:
            raise RuntimeError(f"Failed to mirror the entry section selection: {entry_section!r} != {raw_obj['entry']!r}")
        buckets, signs = feature_hash(10, [entry_section])
        items.append(Item(
            "entry",
            terms=(Term("hashed", "section:entry_name_hash", index=int(buckets[0]), sign=int(signs[0]), key=entry_section, ranges=clipped(n, entry_ranges)),),
            attrs={"name": entry_section},
            # Selected by the entry point among every section's range and characteristics.
            locating=located + (field_range(pe.OPTIONAL_HEADER, "AddressOfEntryPoint"),),
        ))
        return ItemTable(n, families, items)

    def section_item(self, s: dict, ranges: dict[str, tuple[Range, ...]], locating: tuple[Range, ...]) -> Item:  # type: ignore[type-arg]
        """
        A section item from its raw features `s` (as in `raw_features`: name, size, vsize, entropy, vsize_ratio,
        props) and the ranges of its header fields and data ("table", "name", "size", "vsize", "props", "data").
        """
        (b,), (sign,) = feature_hash(50, [s["name"]])
        characteristics = [f"{s['name']}:{p}" for p in s["props"]]
        char_buckets, char_signs = feature_hash(50, characteristics)
        name, size, vsize, props, data = (ranges[k] for k in ("name", "size", "vsize", "props", "data"))
        terms = [Term("count", "section:counts", index=0, ranges=ranges["table"])]
        if s["size"] == 0:
            terms.append(Term("count", "section:counts", index=1, ranges=size))
        if s["name"] == "":
            terms.append(Term("count", "section:counts", index=2, ranges=name))
        if "MEM_READ" in s["props"] and "MEM_EXECUTE" in s["props"]:
            terms.append(Term("count", "section:counts", index=3, ranges=props))
        if "MEM_WRITE" in s["props"]:
            terms.append(Term("count", "section:counts", index=4, ranges=props))
        terms += [
            Term("hashed", "section:size_hash", index=int(b), value=s["size"], sign=int(sign), key=s["name"], attr="size", ranges=name + size),
            Term("hashed", "section:vsize_hash", index=int(b), value=s["vsize"], sign=int(sign), key=s["name"], attr="vsize", ranges=name + vsize),
            Term("hashed", "section:entropy_hash", index=int(b), value=s["entropy"], sign=int(sign), key=s["name"], attr="entropy", ranges=name + data),
        ]
        for key, cb, cs in zip(characteristics, char_buckets.tolist(), char_signs.tolist(), strict=True):
            terms.append(Term("hashed", "section:characteristics_hash", index=cb, sign=cs, key=key, ranges=name + props))
        return Item(
            "section",
            terms=tuple(terms),
            attrs={"name": s["name"], "size": s["size"], "vsize": s["vsize"], "entropy": s["entropy"], "vsize_ratio": s["vsize_ratio"], "props": list(s["props"]), "data": data},
            # The entropy of a section without data is determined by its size.
            attr_ranges={"entropy": (data if data else size,), "size": (size,), "vsize_ratio": (size + vsize,)},
            locating=locating,
        )

    def _file_item(self, n: int, locating: tuple[Range, ...]) -> Item:
        return Item("file", terms=(Term("add", "section:file_size", value=n, ranges=clipped(n, [(0, n)]), per_byte=True),), locating=locating, open_end=True)

    def _overlay_item(self, bytez: bytes, start: int, locating: tuple[Range, ...]) -> Item:
        """The overlay from `start` to the end of the file: its size and entropy (thrember's formula)."""
        n = len(bytez)
        r = clipped(n, [(start, n)])
        size, entropy = n - start, entropy_H(bytez[start:])
        return Item(
            "overlay",
            terms=(
                # Its size is a count of bytes (an add, as the file's), its entropy a value of the whole (a slot).
                Term("add", "section:overlay", index=0, value=size, attr="size", ranges=r, per_byte=True),
                Term("slot", "section:overlay", index=1, value=entropy, attr="entropy", ranges=r, per_byte=True),
            ),
            attrs={"size": size, "entropy": entropy, "start": start},
            attr_ranges={"size": (r,), "entropy": (r,)},
            locating=locating,
            open_end=True,
        )

    def recognize(self, items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
        n, m = len(old), len(new)
        span = edit.touched(old)
        removed: list[Item] = []
        added: list[Item] = []
        for item in items:
            if item.kind == "file":
                if m != n:
                    removed.append(item)
                    added.append(self._file_item(m, item.locating))
            elif item.kind == "overlay":
                if edit.is_append(old) or edit.hits(item.members, old):
                    removed.append(item)
                    added.append(self._overlay_item(new, item.attrs["start"], item.locating))
            elif item.kind == "section" and edit.shift == 0 and meets(item.attrs["data"], span) and not meets(cut(item.members, *item.attrs["data"][0]), span):
                # A write into a section's data changes its entropy (its header is in the section table, which is
                # locating, so the engine flags writes to it).
                (lo, hi), = item.attrs["data"]
                entropy = entropy_H(new[lo:hi])
                terms = tuple(_replace(t, value=entropy) if t.family == "section:entropy_hash" else t for t in item.terms)
                removed.append(item)
                added.append(_replace(item, terms=terms, attrs={**item.attrs, "entropy": entropy}))
            elif edit.hits(item.members, old) or (edit.is_append(old) and item.open_end):
                raise NotLocal([item], f"no local recognizer for a write to a {item.kind} item")
        if edit.is_append(old) and not any(item.kind == "overlay" for item in items) and any(item.kind == "file" for item in items):
            # pefile places the overlay after the furthest extent within the file; the file had none, so the furthest
            # extent ends at the old end of the file (the extents past it are locating, so the engine flagged them).
            file_item = next(item for item in items if item.kind == "file")
            added.append(self._overlay_item(new, n, file_item.locating))
        return removed, added

    def move(self, item: Item, edit: ByteEdit, old: bytes, new: bytes) -> Item:
        """An item moved by an insertion or deletion before it: a section's data and the overlay's start are positions."""
        out = moved(item, edit, old)
        if item.kind == "section":
            out.attrs = {**out.attrs, "data": shift_ranges(item.attrs["data"], edit)}
        elif item.kind == "overlay":
            out.attrs = {**out.attrs, "start": shift_ranges(((item.attrs["start"], item.attrs["start"]),), edit)[0][0]}
        return out

    @property
    def readouts(self) -> list[Readout]:
        return [
            Identity("section:counts", 0, 5),
            Max(("section", "overlay"), "entropy", group=self.name),
            Min(("section", "overlay"), "entropy", group=self.name),
            Max(("section", "overlay"), "size", divide_by=("section:file_size", 0), group=self.name),
            Min(("section", "overlay"), "size", divide_by=("section:file_size", 0), group=self.name),
            Max(("section",), "vsize_ratio", group=self.name),
            Min(("section",), "vsize_ratio", group=self.name),
            Identity("section:size_hash", 0, 50),
            Identity("section:vsize_hash", 0, 50),
            Identity("section:entropy_hash", 0, 50),
            Identity("section:characteristics_hash", 0, 50),
            Selection("section:entry_name_hash", 0, 10),
            Identity("section:overlay", 0, 1),
            Ratio(("section:overlay", 0), ("section:file_size", 0)),
            Identity("section:overlay", 1, 1),
        ]


class ImportsInfo(FeatureType):
    """
    Information about imported libraries and functions from the
    import address table.  Note that the total number of imported
    functions is contained in GeneralFileInfo.
    """

    name = "imports"
    dim = 2 + 256 + 1024

    def __init__(self):
        super(FeatureType, self).__init__()

    def raw_features(self, bytez, pe):
        imports = {}
        if pe is None or "DIRECTORY_ENTRY_IMPORT" not in pe.__dict__.keys():
            return imports

        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            dll_name = entry.dll.decode()
            imports[dll_name] = []

            # Clipping assumes there are diminishing returns on the discriminatory power of imported functions
            # beyond the first 10000 characters, and this will help limit the dataset size
            for lib in entry.imports:
                if lib.name is not None and len(lib.name):
                    imports[dll_name].append(lib.name.decode()[:10000])
                elif lib.ordinal is not None:
                    imports[dll_name].append(f"{dll_name}:ordinal{lib.ordinal}")

        return imports

    def process_raw_features(self, raw_obj):
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        # Unique libraries
        libraries = list(set([l.lower() for l in raw_obj.keys()]))
        libraries_hashed = FeatureHasher(256, input_type="string", alternate_sign=False).transform([libraries]).toarray()[0]

        # A string like "kernel32.dll:CreateFileMappingA" for each imported function
        imports = [lib.lower() + ":" + e for lib, elist in raw_obj.items() for e in elist]
        imports_hashed = FeatureHasher(1024, input_type="string", alternate_sign=False).transform([imports]).toarray()[0]

        # Number of libraries/imports
        lengths = [len(imports), len(libraries)]

        # Two separate elements: libraries (alone) and fully-qualified names of imported functions
        return np.hstack([lengths, libraries_hashed, imports_hashed]).astype(np.float32)

    @property
    def feature_names(self) -> list[str]:
        return ["num_imports", "num_libraries"] + [f"library_hash_{i}" for i in range(256)] + [f"import_hash_{i}" for i in range(1024)]

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        if pe is None or "DIRECTORY_ENTRY_IMPORT" not in pe.__dict__.keys():
            return C.build()

        # Mirror `raw_features`. A later import descriptor for the same DLL replaces the functions of an earlier
        # one, but the names of all of the descriptors for a DLL contribute to the DLL's features.
        thunk_size = 8 if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else 4
        dll_ranges: dict[str, list[Optional[Range]]] = defaultdict(list)
        imports: dict[str, list[tuple[str, Optional[Range]]]] = {}
        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            dll_name = entry.dll.decode()
            dll_ranges[dll_name].append(rva_string_range(pe, entry.struct.Name, len(entry.dll)))
            imports[dll_name] = []
            for lib in entry.imports:
                if lib.name is not None and len(lib.name):
                    r = (lib.name_offset, lib.name_offset + min(len(lib.name), 10000)) if lib.name_offset is not None else None
                    imports[dll_name].append((lib.name.decode()[:10000], r))
                elif lib.ordinal is not None:
                    r = (lib.ordinal_offset, lib.ordinal_offset + thunk_size) if lib.ordinal_offset is not None else None
                    imports[dll_name].append((f"{dll_name}:ordinal{lib.ordinal}", r))

        # Unique libraries.
        libraries: dict[str, list[Optional[Range]]] = defaultdict(list)
        for dll_name in imports:
            libraries[dll_name.lower()].extend(dll_ranges[dll_name])
        for b, ranges in zip(hash_indices(256, list(libraries)), libraries.values(), strict=True):
            C.add_item(1, ranges)
            C.add_item(2 + b, ranges)

        # Fully-qualified names of imported functions.
        items = [(dll_name.lower() + ":" + e, [r] + dll_ranges[dll_name]) for dll_name, elist in imports.items() for e, r in elist]
        for b, (_, ranges) in zip(hash_indices(1024, [s for s, _ in items]), items, strict=True):
            C.add_item(0, ranges)
            C.add_item(258 + b, ranges)

        return C.build()

    def _import_items(self, bytez: bytes, pe: pefile.PE | None, merged: bool) -> ItemTable:
        """The items of `raw_features` (`merged=False`) or of `ImportsInfoMerged.raw_features` (`merged=True`)."""
        n = len(bytez)
        families = {"imports:num_imports": 1, "imports:libraries": 256, "imports:functions": 1024}
        if pe is None or "DIRECTORY_ENTRY_IMPORT" not in pe.__dict__.keys():
            return ItemTable(n, families, [])

        # Mirrors `provenance`: the names of all of the descriptors for a DLL contribute to the DLL's features.
        thunk_size = 8 if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else 4
        dll_ranges: dict[str, list[Optional[Range]]] = defaultdict(list)
        imports: dict[str, list[tuple[str, Optional[Range]]]] = {}
        # Located through the import directory, the section table, the descriptors, the thunks, and each name's
        # terminating zero byte. pefile stops reading descriptors at the first one it cannot read (or past its symbol
        # limit), so every import and library is located through all of them (`imports_located` below).
        located = directory_locating(pe, 1)
        descriptor_locating: dict[str, list[Range]] = defaultdict(list)
        function_locating: dict[str, list[tuple[Range, ...]]] = {}
        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            dll_name = entry.dll.decode()
            dll_ranges[dll_name].append(rva_string_range(pe, entry.struct.Name, len(entry.dll)))
            descriptor_locating[dll_name].append(structure_range(entry.struct))
            descriptor_locating[dll_name].extend(rva_ranges(pe, entry.struct.Name + len(entry.dll), 1))
            thunks = [
                tuple(structure_range(t) for t in (lib.struct_table, lib.struct_iat) if t is not None)
                + (((lib.name_offset + len(lib.name), lib.name_offset + len(lib.name) + 1),) if lib.name and lib.name_offset is not None else ())
                for lib in entry.imports
                if (lib.name is not None and len(lib.name)) or lib.ordinal is not None
            ]
            if merged:
                function_locating.setdefault(dll_name, []).extend(thunks)
            else:
                function_locating[dll_name] = thunks
            if merged:
                functions = imports.setdefault(dll_name, [])
            else:
                # A later descriptor for the same DLL replaces the functions of an earlier one.
                functions = imports[dll_name] = []
            for lib in entry.imports:
                if lib.name is not None and len(lib.name):
                    r = (lib.name_offset, lib.name_offset + min(len(lib.name), 10000)) if lib.name_offset is not None else None
                    functions.append((lib.name.decode()[:10000], r))
                elif lib.ordinal is not None:
                    r = (lib.ordinal_offset, lib.ordinal_offset + thunk_size) if lib.ordinal_offset is not None else None
                    functions.append((f"{dll_name}:ordinal{lib.ordinal}", r))

        # The names count too: pefile replaces an unreadable name with "*invalid*" and aborts the directory after too
        # many of them.
        # Each name is read through its terminating zero (up to pefile's limit), whatever pefile records for it, and
        # both thunk arrays of every descriptor through their terminating entry (pefile falls back to the import address
        # table when the lookup table looks damaged).
        arrays = tuple(
            r for entry in pe.DIRECTORY_ENTRY_IMPORT for rva in (entry.struct.OriginalFirstThunk, entry.struct.FirstThunk)
            if rva and (r := thunk_array_range(pe, rva, thunk_size)) is not None
        )
        names = tuple(r for entry in pe.DIRECTORY_ENTRY_IMPORT if (r := zstring_range(pe, entry.struct.Name, pefile.MAX_DLL_LENGTH)) is not None) + tuple(
            (lib.name_offset, zstring_end(bytez, lib.name_offset, pefile.MAX_IMPORT_NAME_LENGTH))
            for entry in pe.DIRECTORY_ENTRY_IMPORT for lib in entry.imports if lib.name and lib.name_offset is not None
        )
        imports_located = located + tuple(r for rs in descriptor_locating.values() for r in rs) + tuple(r for ts in function_locating.values() for t in ts for r in t) + arrays + names

        # One library item per descriptor, keyed by the lowercased name (the readout counts distinct keys).
        items = []
        libraries = [dll_name.lower() for dll_name in imports for _ in dll_ranges[dll_name]]
        ranges = [r for dll_name in imports for r in dll_ranges[dll_name]]
        buckets, _ = feature_hash(256, libraries)
        for key, r, b in zip(libraries, ranges, buckets.tolist(), strict=True):
            items.append(Item("library", terms=(Term("keyed", "imports:libraries", index=b, key=key, ranges=clipped(n, [r])),), locating=imports_located))

        # One import item per function. NOTE: without merging, a function's contribution depends on the later
        # descriptors for its DLL (assumption A2), so these items are not local.
        functions = [(dll_name.lower() + ":" + e, clipped(n, [r] + dll_ranges[dll_name])) for dll_name, elist in imports.items() for e, r in elist]
        buckets, _ = feature_hash(1024, [k for k, _ in functions])
        for (key, r), b in zip(functions, buckets.tolist(), strict=True):
            items.append(Item("import", terms=(
                Term("count", "imports:num_imports", ranges=r),
                Term("hashed", "imports:functions", index=b, key=key, ranges=r),
            ), attrs={"dll": key.split(":", 1)[0]}, locating=imports_located, local=merged))
        return ItemTable(n, families, items)

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        return self._import_items(bytez, pe, merged=False)

    @property
    def readouts(self) -> list[Readout]:
        return [
            Identity("imports:num_imports"),
            DistinctCount("imports:libraries"),
            DistinctCount("imports:libraries", 256, per_bucket=True),
            Identity("imports:functions", 0, 1024),
        ]


class ImportsInfoMerged(ImportsInfo):
    """
    `ImportsInfo` with the import descriptors of the same DLL merged instead of overwritten.

    NOTE: an addition on top of thrember, not part of it. thrember's `ImportsInfo.raw_features` starts a DLL's function
    list over (`imports[dll_name] = []`) at every descriptor for it, so a second descriptor for an already imported
    DLL (same spelling) erases the first one's functions from the features. That is an implementation quirk, not a
    design choice of the feature set; direction A's experiments use this class (via `merge_import_descriptors`) so
    that no result depends on it (docs/evidence/direction-A-threat-model.md). On files with one descriptor per DLL, which is
    almost every file, the features and provenance equal `ImportsInfo`'s.
    """

    def raw_features(self, bytez, pe):
        imports: dict[str, list[str]] = {}
        if pe is None or "DIRECTORY_ENTRY_IMPORT" not in pe.__dict__.keys():
            return imports

        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            dll_name = entry.dll.decode()
            functions = imports.setdefault(dll_name, [])
            for lib in entry.imports:
                if lib.name is not None and len(lib.name):
                    functions.append(lib.name.decode()[:10000])
                elif lib.ordinal is not None:
                    functions.append(f"{dll_name}:ordinal{lib.ordinal}")
        return imports

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        if pe is None or "DIRECTORY_ENTRY_IMPORT" not in pe.__dict__.keys():
            return C.build()

        # Mirrors `ImportsInfo.provenance`, with the descriptors of a DLL merged as in `raw_features`.
        thunk_size = 8 if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else 4
        dll_ranges: dict[str, list[Optional[Range]]] = defaultdict(list)
        imports: dict[str, list[tuple[str, Optional[Range]]]] = {}
        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            dll_name = entry.dll.decode()
            dll_ranges[dll_name].append(rva_string_range(pe, entry.struct.Name, len(entry.dll)))
            functions = imports.setdefault(dll_name, [])
            for lib in entry.imports:
                if lib.name is not None and len(lib.name):
                    r = (lib.name_offset, lib.name_offset + min(len(lib.name), 10000)) if lib.name_offset is not None else None
                    functions.append((lib.name.decode()[:10000], r))
                elif lib.ordinal is not None:
                    r = (lib.ordinal_offset, lib.ordinal_offset + thunk_size) if lib.ordinal_offset is not None else None
                    functions.append((f"{dll_name}:ordinal{lib.ordinal}", r))

        libraries: dict[str, list[Optional[Range]]] = defaultdict(list)
        for dll_name in imports:
            libraries[dll_name.lower()].extend(dll_ranges[dll_name])
        for b, ranges in zip(hash_indices(256, list(libraries)), libraries.values(), strict=True):
            C.add_item(1, ranges)
            C.add_item(2 + b, ranges)

        items = [(dll_name.lower() + ":" + e, [r] + dll_ranges[dll_name]) for dll_name, elist in imports.items() for e, r in elist]
        for b, (_, ranges) in zip(hash_indices(1024, [s for s, _ in items]), items, strict=True):
            C.add_item(0, ranges)
            C.add_item(258 + b, ranges)

        return C.build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        return self._import_items(bytez, pe, merged=True)


def merge_import_descriptors(extractor: "PEFeatureExtractor") -> "PEFeatureExtractor":
    """Replace the extractor's `ImportsInfo` with `ImportsInfoMerged` (in place) and return the extractor."""
    replaced = [ImportsInfoMerged() if type(fe) is ImportsInfo else fe for fe in extractor.features]
    if replaced == extractor.features:
        raise ValueError("The extractor has no ImportsInfo feature type to replace.")
    extractor.features = replaced
    return extractor


def _export_address_offset(pe: pefile.PE, exp: pefile.ExportData) -> Optional[int]:
    """
    The file offset of an export's entry in the export address table.

    pefile omits `address_offset` for exports that it finds only by ordinal (in its second pass over the address
    table), so it is recomputed from the ordinal for them, at the same location pefile read the address from.
    """
    offset: Optional[int] = getattr(exp, "address_offset", None)
    if offset is not None:
        return offset
    try:
        directory = pe.DIRECTORY_ENTRY_EXPORT.struct
        offset = pe.get_offset_from_rva(directory.AddressOfFunctions + 4 * (exp.ordinal - directory.Base))
    except Exception:
        return None
    return int(offset) if offset is not None else None


class ExportsInfo(FeatureType):
    """
    Information about exported functions. Note that the total number of exported
    functions is contained in GeneralFileInfo.
    """

    name = "exports"
    dim = 1 + 128

    def __init__(self):
        super(FeatureType, self).__init__()

    def raw_features(self, bytez, pe):
        if pe is None:
            return []

        clipped_exports = []
        if "DIRECTORY_ENTRY_EXPORT" in pe.__dict__.keys():
            for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
                if exp.name is not None and len(exp.name):
                    clipped_exports.append(exp.name.decode()[:10000])
                elif exp.ordinal is not None:
                    clipped_exports.append(f"ordinal{exp.ordinal}")

        return clipped_exports

    def process_raw_features(self, raw_obj):
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        exports_hashed = FeatureHasher(128, input_type="string").transform([raw_obj]).toarray()[0]
        return np.hstack([np.array([len(exports_hashed)]), exports_hashed.astype(np.float32)])

    @property
    def feature_names(self) -> list[str]:
        return ["num_exports"] + [f"export_hash_{i}" for i in range(128)]

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        if pe is None or "DIRECTORY_ENTRY_EXPORT" not in pe.__dict__.keys():
            return C.build()

        # NOTE (Axiom 3): the first feature is meant to be the number of exports, but it is the length of the hashed
        # vector, i.e., always 128 (or 0 if there are no exports), so it receives no contributions.
        items: list[tuple[str, Optional[Range]]] = []
        for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if exp.name is not None and len(exp.name):
                r = (exp.name_offset, exp.name_offset + min(len(exp.name), 10000)) if exp.name_offset is not None else None
                items.append((exp.name.decode()[:10000], r))
            elif exp.ordinal is not None:
                offset = _export_address_offset(pe, exp)
                r = (offset, offset + 4) if offset is not None else None
                items.append((f"ordinal{exp.ordinal}", r))
        for b, (_, r) in zip(hash_indices(128, [s for s, _ in items]), items, strict=True):
            C.add_item(1 + b, [r])

        return C.build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        n = len(bytez)
        families = {"exports:count": 1, "exports:hash": 128}
        if pe is None or "DIRECTORY_ENTRY_EXPORT" not in pe.__dict__.keys():
            return ItemTable(n, families, [])

        # Located through the export directory, the section table, and the entries of the name, ordinal, and
        # address tables. NOTE: pefile stops at the first invalid name, so an export's existence also depends on the
        # names before it (not local, assumption A2; the C1 engine re-parses the export directory on any write to it).
        directory = pe.DIRECTORY_ENTRY_EXPORT.struct
        located = directory_locating(pe, 0) + (structure_range(directory),)
        exports: list[tuple[str, Optional[Range], tuple[Range, ...]]] = []
        i = 0
        for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            tables = rva_ranges(pe, directory.AddressOfFunctions + 4 * (exp.ordinal - directory.Base), 4) if exp.ordinal is not None else ()
            if exp.name is not None and len(exp.name):
                r = (exp.name_offset, exp.name_offset + min(len(exp.name), 10000)) if exp.name_offset is not None else None
                tables += rva_ranges(pe, directory.AddressOfNames + 4 * i, 4) + rva_ranges(pe, directory.AddressOfNameOrdinals + 2 * i, 2)
                if exp.name_offset is not None:
                    tables += ((exp.name_offset + len(exp.name), exp.name_offset + len(exp.name) + 1),)
                exports.append((exp.name.decode()[:10000], r, tables))
                i += 1
            elif exp.ordinal is not None:
                offset = _export_address_offset(pe, exp)
                r = (offset, offset + 4) if offset is not None else None
                exports.append((f"ordinal{exp.ordinal}", r, tables))
        buckets, signs = feature_hash(128, [k for k, _, _ in exports])
        items = [
            Item("export", terms=(
                Term("count", "exports:count", ranges=clipped(n, [r])),
                Term("hashed", "exports:hash", index=b, sign=sign, key=key, ranges=clipped(n, [r])),
            ), locating=located + tables, local=False)
            for (key, r, tables), b, sign in zip(exports, buckets.tolist(), signs.tolist(), strict=True)
        ]
        return ItemTable(n, families, items)

    @property
    def readouts(self) -> list[Readout]:
        # NOTE: the first feature is meant to be the number of exports, but it is the length of the hashed vector:
        # 128 if there is any export, else 0.
        return [Positive(("exports:count", 0), scale=128.0), Identity("exports:hash", 0, 128)]


class HeaderFileInfo(FeatureType):
    """
    Features from the COFF, OPTIONAL, and DOS headers.
    """

    name = "header"
    dim = 74

    def __init__(self):
        super(FeatureType, self).__init__()
        # We save our own lists so that our one hot encodings and categorical features are more robust to future
        # changes in the list of possibilities from Microsoft or pefile
        self._machine_types = [
            "IMAGE_FILE_MACHINE_UNKNOWN",
            "IMAGE_FILE_MACHINE_I386",
            "IMAGE_FILE_MACHINE_R3000",
            "IMAGE_FILE_MACHINE_R4000",
            "IMAGE_FILE_MACHINE_R10000",
            "IMAGE_FILE_MACHINE_WCEMIPSV2",
            "IMAGE_FILE_MACHINE_ALPHA",
            "IMAGE_FILE_MACHINE_SH3",
            "IMAGE_FILE_MACHINE_SH3DSP",
            "IMAGE_FILE_MACHINE_SH3E",
            "IMAGE_FILE_MACHINE_SH4",
            "IMAGE_FILE_MACHINE_SH5",
            "IMAGE_FILE_MACHINE_ARM",
            "IMAGE_FILE_MACHINE_THUMB",
            "IMAGE_FILE_MACHINE_ARMNT",
            "IMAGE_FILE_MACHINE_AM33",
            "IMAGE_FILE_MACHINE_POWERPC",
            "IMAGE_FILE_MACHINE_POWERPCFP",
            "IMAGE_FILE_MACHINE_IA64",
            "IMAGE_FILE_MACHINE_MIPS16",
            "IMAGE_FILE_MACHINE_ALPHA64",
            "IMAGE_FILE_MACHINE_AXP64",
            "IMAGE_FILE_MACHINE_MIPSFPU",
            "IMAGE_FILE_MACHINE_MIPSFPU16",
            "IMAGE_FILE_MACHINE_TRICORE",
            "IMAGE_FILE_MACHINE_CEF",
            "IMAGE_FILE_MACHINE_EBC",
            "IMAGE_FILE_MACHINE_RISCV32",
            "IMAGE_FILE_MACHINE_RISCV64",
            "IMAGE_FILE_MACHINE_RISCV128",
            "IMAGE_FILE_MACHINE_LOONGARCH32",
            "IMAGE_FILE_MACHINE_LOONGARCH64",
            "IMAGE_FILE_MACHINE_AMD64",
            "IMAGE_FILE_MACHINE_M32R",
            "IMAGE_FILE_MACHINE_ARM64",
            "IMAGE_FILE_MACHINE_CEE",
        ]
        self._machine_types_dict = dict([(mt, i) for i, mt in enumerate(self._machine_types)])
        self._subsystem_types = [
            "IMAGE_SUBSYSTEM_UNKNOWN",
            "IMAGE_SUBSYSTEM_NATIVE",
            "IMAGE_SUBSYSTEM_WINDOWS_GUI",
            "IMAGE_SUBSYSTEM_WINDOWS_CUI",
            "IMAGE_SUBSYSTEM_OS2_CUI",
            "IMAGE_SUBSYSTEM_POSIX_CUI",
            "IMAGE_SUBSYSTEM_NATIVE_WINDOWS",
            "IMAGE_SUBSYSTEM_WINDOWS_CE_GUI",
            "IMAGE_SUBSYSTEM_EFI_APPLICATION",
            "IMAGE_SUBSYSTEM_EFI_BOOT_SERVICE_DRIVER",
            "IMAGE_SUBSYSTEM_EFI_RUNTIME_DRIVER",
            "IMAGE_SUBSYSTEM_EFI_ROM",
            "IMAGE_SUBSYSTEM_XBOX",
            "IMAGE_SUBSYSTEM_WINDOWS_BOOT_APPLICATION",
        ]
        self._subsystem_types_dict = dict([(st, i) for i, st in enumerate(self._subsystem_types)])
        self._image_characteristics = [
            "RELOCS_STRIPPED",
            "EXECUTABLE_IMAGE",
            "LINE_NUMS_STRIPPED",
            "LOCAL_SYMS_STRIPPED",
            "AGGRESIVE_WS_TRIM",
            "LARGE_ADDRESS_AWARE",
            "16BIT_MACHINE",
            "BYTES_REVERSED_LO",
            "32BIT_MACHINE",
            "DEBUG_STRIPPED",
            "REMOVABLE_RUN_FROM_SWAP",
            "NET_RUN_FROM_SWAP",
            "SYSTEM",
            "DLL",
            "UP_SYSTEM_ONLY",
            "BYTES_REVERSED_HI",
        ]
        self._dll_characteristics = [
            "HIGH_ENTROPY_VA",
            "DYNAMIC_BASE",
            "FORCE_INTEGRITY",
            "NX_COMPAT",
            "NO_ISOLATION",
            "NO_SEH",
            "NO_BIND",
            "APPCONTAINER",
            "WDM_DRIVER",
            "GUARD_CF",
            "TERMINAL_SERVER_AWARE",
        ]
        self._dos_members = [
            "e_magic",
            "e_cblp",
            "e_cp",
            "e_crlc",
            "e_cparhdr",
            "e_minalloc",
            "e_maxalloc",
            "e_ss",
            "e_sp",
            "e_csum",
            "e_ip",
            "e_cs",
            "e_lfarlc",
            "e_ovno",
            "e_oemid",
            "e_oeminfo",
            "e_lfanew",
        ]

    def raw_features(self, bytez, pe):
        if pe is None:
            return {}

        raw_obj = {}
        raw_obj["coff"] = {
            "timestamp": 0,
            "machine": "",
            "number_of_sections": 0,
            "number_of_symbols": 0,
            "sizeof_optional_header": 0,
            "pointer_to_symbol_table": 0,
            "characteristics": [],
        }
        raw_obj["optional"] = {
            "magic": 0,
            "subsystem": "",
            "major_image_version": 0,
            "minor_image_version": 0,
            "major_linker_version": 0,
            "minor_linker_version": 0,
            "major_operating_system_version": 0,
            "minor_operating_system_version": 0,
            "major_subsystem_version": 0,
            "minor_subsystem_version": 0,
            "sizeof_code": 0,
            "sizeof_headers": 0,
            "sizeof_image": 0,
            "sizeof_initialized_data": 0,
            "sizeof_uninitialized_data": 0,
            "sizeof_stack_reserve": 0,
            "sizeof_stack_commit": 0,
            "sizeof_heap_reserve": 0,
            "sizeof_heap_commit": 0,
            "address_of_entrypoint": 0,
            "base_of_code": 0,
            "base_of_data": 0,
            "image_base": 0,
            "section_alignment": 0,
            "checksum": 0,
            "number_of_rvas_and_sizes": 0,
            "dll_characteristics": [],
        }
        raw_obj["dos"] = {member: 0 for member in self._dos_members}
        if pe is None:
            return raw_obj

        raw_obj["coff"]["timestamp"] = pe.FILE_HEADER.TimeDateStamp
        raw_obj["coff"]["machine"] = pefile.MACHINE_TYPE.get(pe.FILE_HEADER.Machine, "IMAGE_FILE_MACHINE_UNKNOWN")
        raw_obj["coff"]["number_of_sections"] = pe.FILE_HEADER.NumberOfSections
        raw_obj["coff"]["number_of_symbols"] = pe.FILE_HEADER.NumberOfSymbols
        raw_obj["coff"]["sizeof_optional_header"] = pe.FILE_HEADER.SizeOfOptionalHeader
        raw_obj["coff"]["pointer_to_symbol_table"] = pe.FILE_HEADER.PointerToSymbolTable
        raw_obj["coff"]["characteristics"] = [
            k[11:] for k, v in pe.FILE_HEADER.__dict__.items() if k.startswith("IMAGE_FILE_") and v
        ]
        raw_obj["optional"]["magic"] = pe.OPTIONAL_HEADER.Magic
        raw_obj["optional"]["subsystem"] = pefile.SUBSYSTEM_TYPE.get(
            pe.OPTIONAL_HEADER.Subsystem, "IMAGE_SUBSYSTEM_UNKNOWN"
        )
        raw_obj["optional"]["major_image_version"] = pe.OPTIONAL_HEADER.MajorImageVersion
        raw_obj["optional"]["minor_image_version"] = pe.OPTIONAL_HEADER.MinorImageVersion
        raw_obj["optional"]["major_linker_version"] = pe.OPTIONAL_HEADER.MajorLinkerVersion
        raw_obj["optional"]["minor_linker_version"] = pe.OPTIONAL_HEADER.MinorLinkerVersion
        raw_obj["optional"]["major_operating_system_version"] = pe.OPTIONAL_HEADER.MajorOperatingSystemVersion
        raw_obj["optional"]["minor_operating_system_version"] = pe.OPTIONAL_HEADER.MinorOperatingSystemVersion
        raw_obj["optional"]["major_subsystem_version"] = pe.OPTIONAL_HEADER.MajorSubsystemVersion
        raw_obj["optional"]["minor_subsystem_version"] = pe.OPTIONAL_HEADER.MinorSubsystemVersion
        raw_obj["optional"]["sizeof_code"] = pe.OPTIONAL_HEADER.SizeOfCode
        raw_obj["optional"]["sizeof_headers"] = pe.OPTIONAL_HEADER.SizeOfHeaders
        raw_obj["optional"]["sizeof_image"] = pe.OPTIONAL_HEADER.SizeOfImage
        raw_obj["optional"]["sizeof_initialized_data"] = pe.OPTIONAL_HEADER.SizeOfInitializedData
        raw_obj["optional"]["sizeof_uninitialized_data"] = pe.OPTIONAL_HEADER.SizeOfUninitializedData
        raw_obj["optional"]["sizeof_stack_reserve"] = pe.OPTIONAL_HEADER.SizeOfStackReserve
        raw_obj["optional"]["sizeof_stack_commit"] = pe.OPTIONAL_HEADER.SizeOfStackCommit
        raw_obj["optional"]["sizeof_heap_reserve"] = pe.OPTIONAL_HEADER.SizeOfHeapReserve
        raw_obj["optional"]["sizeof_heap_commit"] = pe.OPTIONAL_HEADER.SizeOfHeapCommit
        raw_obj["optional"]["address_of_entrypoint"] = pe.OPTIONAL_HEADER.AddressOfEntryPoint
        raw_obj["optional"]["base_of_code"] = pe.OPTIONAL_HEADER.BaseOfCode
        raw_obj["optional"]["image_base"] = pe.OPTIONAL_HEADER.ImageBase
        raw_obj["optional"]["section_alignment"] =  pe.OPTIONAL_HEADER.SectionAlignment
        raw_obj["optional"]["checksum"] =  pe.OPTIONAL_HEADER.CheckSum
        raw_obj["optional"]["number_of_rvas_and_sizes"] = pe.OPTIONAL_HEADER.NumberOfRvaAndSizes
        raw_obj["optional"]["dll_characteristics"] = [
            k[25:] for k, v in pe.OPTIONAL_HEADER.__dict__.items() if k.startswith("IMAGE_DLLCHARACTERISTICS_") and v
        ]
        dos_dict = pe.DOS_HEADER.dump_dict()
        for member in self._dos_members:
            if dos_dict[member].get("Value") is not None:
                raw_obj["dos"][member] = dos_dict[member]["Value"]
        return raw_obj

    def process_raw_features(self, raw_obj):
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        return np.hstack(
            [
                raw_obj["coff"]["timestamp"],
                raw_obj["coff"]["number_of_sections"],
                raw_obj["coff"]["number_of_symbols"],
                raw_obj["coff"]["sizeof_optional_header"],
                raw_obj["coff"]["pointer_to_symbol_table"],
                self._machine_types_dict.get(raw_obj["coff"]["machine"], 0),  # Categorical
                self._subsystem_types_dict.get(raw_obj["optional"]["subsystem"], 0),  # Categorical
                raw_obj["optional"]["major_image_version"],
                raw_obj["optional"]["minor_image_version"],
                raw_obj["optional"]["major_linker_version"],
                raw_obj["optional"]["minor_linker_version"],
                raw_obj["optional"]["major_operating_system_version"],
                raw_obj["optional"]["minor_operating_system_version"],
                raw_obj["optional"]["major_subsystem_version"],
                raw_obj["optional"]["minor_subsystem_version"],
                raw_obj["optional"]["sizeof_code"],
                raw_obj["optional"]["sizeof_headers"],
                raw_obj["optional"]["sizeof_image"],
                raw_obj["optional"]["sizeof_initialized_data"],
                raw_obj["optional"]["sizeof_uninitialized_data"],
                raw_obj["optional"]["sizeof_stack_reserve"],
                raw_obj["optional"]["sizeof_stack_commit"],
                raw_obj["optional"]["sizeof_heap_reserve"],
                raw_obj["optional"]["sizeof_heap_commit"],
                raw_obj["optional"]["address_of_entrypoint"],
                raw_obj["optional"]["base_of_code"],
                raw_obj["optional"]["image_base"],
                raw_obj["optional"]["section_alignment"],
                raw_obj["optional"]["checksum"],
                raw_obj["optional"]["number_of_rvas_and_sizes"],
                [ch in raw_obj["coff"]["characteristics"] for ch in self._image_characteristics],
                [ch in raw_obj["optional"]["dll_characteristics"] for ch in self._dll_characteristics],
                [raw_obj["dos"][member] for member in self._dos_members],
            ]
        ).astype(np.float32)

    # The header field each of the first 30 features is read from, in the order of `process_raw_features`.
    _fields = [
        ("FILE_HEADER", "TimeDateStamp"),
        ("FILE_HEADER", "NumberOfSections"),
        ("FILE_HEADER", "NumberOfSymbols"),
        ("FILE_HEADER", "SizeOfOptionalHeader"),
        ("FILE_HEADER", "PointerToSymbolTable"),
        ("FILE_HEADER", "Machine"),
        ("OPTIONAL_HEADER", "Subsystem"),
        ("OPTIONAL_HEADER", "MajorImageVersion"),
        ("OPTIONAL_HEADER", "MinorImageVersion"),
        ("OPTIONAL_HEADER", "MajorLinkerVersion"),
        ("OPTIONAL_HEADER", "MinorLinkerVersion"),
        ("OPTIONAL_HEADER", "MajorOperatingSystemVersion"),
        ("OPTIONAL_HEADER", "MinorOperatingSystemVersion"),
        ("OPTIONAL_HEADER", "MajorSubsystemVersion"),
        ("OPTIONAL_HEADER", "MinorSubsystemVersion"),
        ("OPTIONAL_HEADER", "SizeOfCode"),
        ("OPTIONAL_HEADER", "SizeOfHeaders"),
        ("OPTIONAL_HEADER", "SizeOfImage"),
        ("OPTIONAL_HEADER", "SizeOfInitializedData"),
        ("OPTIONAL_HEADER", "SizeOfUninitializedData"),
        ("OPTIONAL_HEADER", "SizeOfStackReserve"),
        ("OPTIONAL_HEADER", "SizeOfStackCommit"),
        ("OPTIONAL_HEADER", "SizeOfHeapReserve"),
        ("OPTIONAL_HEADER", "SizeOfHeapCommit"),
        ("OPTIONAL_HEADER", "AddressOfEntryPoint"),
        ("OPTIONAL_HEADER", "BaseOfCode"),
        ("OPTIONAL_HEADER", "ImageBase"),
        ("OPTIONAL_HEADER", "SectionAlignment"),
        ("OPTIONAL_HEADER", "CheckSum"),
        ("OPTIONAL_HEADER", "NumberOfRvaAndSizes"),
    ]

    @property
    def feature_names(self) -> list[str]:
        return (
            [f"{header.lower()}_{field}" for header, field in self._fields]
            + [f"characteristics_{c}" for c in self._image_characteristics]
            + [f"dll_characteristics_{c}" for c in self._dll_characteristics]
            + [f"dos_{m}" for m in self._dos_members]
        )

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        if pe is None:
            return C.build()

        for i, (header, field) in enumerate(self._fields):
            C.add_item(i, [field_range(getattr(pe, header), field)])
        offset = len(self._fields)
        for i in range(len(self._image_characteristics)):
            C.add_item(offset + i, [field_range(pe.FILE_HEADER, "Characteristics")])
        offset += len(self._image_characteristics)
        for i in range(len(self._dll_characteristics)):
            C.add_item(offset + i, [field_range(pe.OPTIONAL_HEADER, "DllCharacteristics")])
        offset += len(self._dll_characteristics)
        for i, member in enumerate(self._dos_members):
            C.add_item(offset + i, [field_range(pe.DOS_HEADER, member)])

        return C.build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        n = len(bytez)
        families = {"header:fields": len(self._fields), "header:characteristics": 2, "header:dos": len(self._dos_members)}
        if pe is None:
            return ItemTable(n, families, [])

        located = header_locating(pe)

        def field(family: str, index: int, structure: pefile.Structure, name: str, value: int) -> Item:
            r = field_range(structure, name)
            # A field cut by the end of the file is padded by pefile, and grows with an append; its bytes past the end
            # are locating (appending writes them).
            past_end = ((n, r[1]),) if r[1] > n else ()
            return Item("field", terms=(Term("slot", family, index=index, value=value, ranges=clipped(n, [r])),), attrs={"field": name}, locating=located + past_end, open_end=r[1] > n)

        items = [field("header:fields", i, getattr(pe, header), name, getattr(getattr(pe, header), name)) for i, (header, name) in enumerate(self._fields)]
        items.append(field("header:characteristics", 0, pe.FILE_HEADER, "Characteristics", pe.FILE_HEADER.Characteristics))
        items.append(field("header:characteristics", 1, pe.OPTIONAL_HEADER, "DllCharacteristics", pe.OPTIONAL_HEADER.DllCharacteristics))
        dos_dict = pe.DOS_HEADER.dump_dict()
        for i, member in enumerate(self._dos_members):
            value = dos_dict[member].get("Value")
            items.append(field("header:dos", i, pe.DOS_HEADER, member, value if value is not None else 0))
        return ItemTable(n, families, items)

    def recognize(self, items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
        if edit.is_append(old) and any(item.open_end for item in items):
            raise NotLocal([item for item in items if item.open_end], "a header field cut by the end of the file")
        return recognize_fields(items, old, new, edit)

    @property
    def readouts(self) -> list[Readout]:
        # The category codes of `process_raw_features`, as lookups of the raw field value.
        machine = {v: float(self._machine_types_dict.get(k, 0)) for k, v in pefile.MACHINE_TYPE.items() if isinstance(k, str)}
        subsystem = {v: float(self._subsystem_types_dict.get(k, 0)) for k, v in pefile.SUBSYSTEM_TYPE.items() if isinstance(k, str)}
        # The flags pefile sets from the bit fields (`set_flags`); a flag pefile does not know is never set.
        image = tuple(pefile.IMAGE_CHARACTERISTICS.get(f"IMAGE_FILE_{c}", 0) for c in self._image_characteristics)
        dll = tuple(pefile.DLL_CHARACTERISTICS.get(f"IMAGE_DLLCHARACTERISTICS_{c}", 0) for c in self._dll_characteristics)
        return [
            Identity("header:fields", 0, 5),
            Lookup(("header:fields", 5), machine, default=float(self._machine_types_dict.get("IMAGE_FILE_MACHINE_UNKNOWN", 0))),
            Lookup(("header:fields", 6), subsystem, default=float(self._subsystem_types_dict.get("IMAGE_SUBSYSTEM_UNKNOWN", 0))),
            Identity("header:fields", 7, len(self._fields) - 7),
            BitTest(("header:characteristics", 0), image),
            BitTest(("header:characteristics", 1), dll),
            Identity("header:dos", 0, len(self._dos_members)),
        ]


class DataDirectories(FeatureType):
    """
    Extracts size and virtual address of the first 15 data directories
    """

    name = "datadirectories"
    dim = 16*2 + 2

    def __init__(self):
        super(FeatureType, self).__init__()
        self._name_order = [
            "EXPORT",
            "IMPORT",
            "RESOURCE",
            "EXCEPTION",
            "SECURITY",
            "BASERELOC",
            "DEBUG",
            "COPYRIGHT",
            "GLOBALPTR",
            "TLS",
            "LOAD_CONFIG",
            "BOUND_IMPORT",
            "IAT",
            "DELAY_IMPORT",
            "COM_DESCRIPTOR",
            "RESERVED",
        ]

    def raw_features(self, bytez, pe):
        output = []
        if pe is None:
            return output

        output.append(
            {
                "has_relocs": int(pe.has_relocs()),
                "has_dynamic_relocs": int(pe.has_dynamic_relocs()),
            }
        )

        for data_directory in pe.OPTIONAL_HEADER.DATA_DIRECTORY:
            output.append(
                {
                    "name": str(data_directory.name).replace("IMAGE_DIRECTORY_ENTRY_", ""),
                    "size": data_directory.Size,
                    "virtual_address": data_directory.VirtualAddress,
                }
            )

        return output

    def process_raw_features(self, raw_obj):
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        features = np.zeros(2 * len(self._name_order) + 2, dtype=np.float32)
        for i in range(1, len(raw_obj)-1):
            idx = self._name_order.index(raw_obj[i]["name"])
            features[2 * idx] = raw_obj[i]["size"]
            features[2 * idx + 1] = raw_obj[i]["virtual_address"]
        features[-2] = raw_obj[0]["has_relocs"]
        features[-1] = raw_obj[0]["has_dynamic_relocs"]
        return features

    @property
    def feature_names(self) -> list[str]:
        return [f"{n.lower()}_{f}" for n in self._name_order for f in ("size", "virtual_address")] + ["has_relocs", "has_dynamic_relocs"]

    def _read_entries(self, directories: list[pefile.Structure]) -> list[pefile.Structure]:
        """The directory entries `process_raw_features` reads: every one but the last (usually RESERVED)."""
        return list(directories[:-1])

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        if pe is None:
            return C.build()

        directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
        for d in self._read_entries(directories):
            idx = self._name_order.index(str(d.name).replace("IMAGE_DIRECTORY_ENTRY_", ""))
            C.add_item(2 * idx, [field_range(d, "Size")])
            C.add_item(2 * idx + 1, [field_range(d, "VirtualAddress")])

        # Whether the relocations were parsed is determined by the directory that points to them.
        for col, which in [(32, "BASERELOC"), (33, "LOAD_CONFIG")]:
            idx = self._name_order.index(which)
            if idx < len(directories):
                C.add_item(col, [structure_range(directories[idx])])

        return C.build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        n = len(bytez)
        families = {"datadirectories:fields": 2 * len(self._name_order)}
        if pe is None:
            return ItemTable(n, families, [])

        items = []
        located = entries_locating(pe)
        directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
        for d in self._read_entries(directories):
            idx = self._name_order.index(str(d.name).replace("IMAGE_DIRECTORY_ENTRY_", ""))
            for k, name in enumerate(("Size", "VirtualAddress")):
                r = field_range(d, name)
                term = Term("slot", "datadirectories:fields", index=2 * idx + k, value=getattr(d, name), ranges=clipped(n, [r]))
                # An entry cut by the end of the file is padded by pefile (as header fields are).
                past_end = ((n, r[1]),) if r[1] > n else ()
                items.append(Item("field", terms=(term,), attrs={"field": f"{d.name}.{name}"}, locating=located + past_end, open_end=r[1] > n))

        # Whether the relocations were parsed: an outcome of pefile's parser, determined by the directories that
        # point to them.
        attr_ranges = {}
        for attr, which in [("has_relocs", "BASERELOC"), ("has_dynamic_relocs", "LOAD_CONFIG")]:
            idx = self._name_order.index(which)
            attr_ranges[attr] = (clipped(n, [structure_range(directories[idx])]),) if idx < len(directories) else ()
        # Parsed from the relocation and load configuration directories; pefile stops at a block past SizeOfImage, and
        # reads the dynamic relocations from the table the load configuration points to (`parse_dynamic_relocations`).
        relocs_locating = directory_locating(pe, 5, 10) + (field_range(pe.OPTIONAL_HEADER, "SizeOfImage"),) + dynamic_relocation_ranges(pe)
        items.append(Item("relocs", attrs={"has_relocs": int(pe.has_relocs()), "has_dynamic_relocs": int(pe.has_dynamic_relocs())}, attr_ranges=attr_ranges, locating=relocs_locating))
        return ItemTable(n, families, items)

    def recognize(self, items: Sequence[Item], old: bytes, new: bytes, edit: ByteEdit) -> tuple[list[Item], list[Item]]:
        # The entries are fields, re-read when written (a declared edit writes them; the engine flags other writes,
        # which meet the relocations' locating ranges).
        if edit.is_append(old) and any(item.open_end for item in items):
            raise NotLocal([item for item in items if item.open_end], "a directory entry cut by the end of the file")
        blocked = [item for item in items if item.kind != "field" and edit.hits(item.members, old)]
        if blocked:
            raise NotLocal(blocked, "no local recognizer for the relocations")
        return recognize_fields(items, old, new, edit)

    @property
    def readouts(self) -> list[Readout]:
        return [
            Identity("datadirectories:fields", 0, 2 * len(self._name_order)),
            Opaque("relocs", ("has_relocs", "has_dynamic_relocs"), (0.0, 0.0), ranges=((0.0, 1.0), (0.0, 1.0))),
        ]


class RichHeader(FeatureType):
    """
    Extracts features based on the file's rich header information
    """

    name = "richheader"
    dim = 1 + 32

    def __init__(self):
        super(FeatureType, self).__init__()

    def raw_features(self, bytez, pe):
        if pe is not None and pe.RICH_HEADER is not None:
            return pe.RICH_HEADER.values
        return []

    def process_raw_features(self, raw_obj):
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        number_of_pairs = int(len(raw_obj) / 2)
        paired_values = [(str(raw_obj[i]), raw_obj[i + 1]) for i in range(0, len(raw_obj) - 1, 2)]
        paired_values_hashed = FeatureHasher(32, input_type="pair").transform([paired_values]).toarray()[0]
        return np.hstack([number_of_pairs, paired_values_hashed]).astype(np.float32)

    @property
    def feature_names(self) -> list[str]:
        return ["num_pairs"] + [f"pair_hash_{i}" for i in range(32)]

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        if pe is None or pe.RICH_HEADER is None:
            return C.build()

        # pefile reads the Rich header as dwords starting at 0x80: the DanS signature and three padding dwords,
        # followed by the (compid, count) pairs, eight bytes each.
        values = pe.RICH_HEADER.values
        pairs = [(0x80 + 16 + 8 * i, 0x80 + 16 + 8 * i + 8) for i in range(len(values) // 2)]
        for b, r in zip(hash_indices(32, [str(values[2 * i]) for i in range(len(pairs))]), pairs, strict=True):
            C.add_item(0, [r])
            C.add_item(1 + b, [r])

        return C.build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        n = len(bytez)
        families = {"richheader:num_pairs": 1, "richheader:pairs": 32}
        if pe is None:
            return ItemTable(n, families, [])
        if pe.RICH_HEADER is None:
            # NOTE: a structure found by searching a range is located by that range also when the search finds nothing:
            # a write there can create one (G7: a forged Rich block in the DOS stub). One pair with no contribution
            # records it, so the engine flags such a write instead of predicting no change.
            search = header_locating(pe) + ((0x80, pe.OPTIONAL_HEADER.get_file_offset()),)
            return ItemTable(n, families, [Item("rich_pair", locating=search)])

        # The (compid, count) pairs, eight bytes each after the DanS signature and padding (see `provenance`).
        values = pe.RICH_HEADER.values
        num_pairs = len(values) // 2
        # pefile searches for the "Rich" marker in [0x80, optional header), so the whole range locates every pair.
        located = header_locating(pe) + ((0x80, pe.OPTIONAL_HEADER.get_file_offset()),)
        # The marker may end where the optional header starts; pefile then reads the 4-byte key past it (the decoding
        # key of every pair), so those bytes locate the pairs too.
        key_at = pe.OPTIONAL_HEADER.get_file_offset()
        located = located + clipped(n, [(key_at, key_at + 4)])
        buckets, signs = feature_hash(32, [str(values[2 * i]) for i in range(num_pairs)])
        items = []
        for i in range(num_pairs):
            r = clipped(n, [(0x80 + 16 + 8 * i, 0x80 + 16 + 8 * i + 8)])
            items.append(Item("rich_pair", terms=(
                Term("count", "richheader:num_pairs", ranges=r),
                Term("hashed", "richheader:pairs", index=int(buckets[i]), value=values[2 * i + 1], sign=int(signs[i]), key=str(values[2 * i]), attr="count", ranges=r),
            ), attrs={"compid": values[2 * i], "count": values[2 * i + 1]}, locating=located))
        return ItemTable(n, families, items)

    @property
    def readouts(self) -> list[Readout]:
        return [Identity("richheader:num_pairs"), Identity("richheader:pairs", 0, 32)]


class AuthenticodeSignature(FeatureType):
    """
    Extracts Authenticode Digital Signature features
    """

    name = "authenticode"
    dim = 8

    def __init__(self):
        super(FeatureType, self).__init__()

    def raw_features(self, bytez, pe):
        if pe is None:
            return {}

        raw_obj = {
            "num_certs": 0,
            "self_signed": 0,
            "empty_program_name": 0,
            "no_countersigner": 0,
            "parse_error": 0,
            "chain_max_depth": 0,
            "latest_signing_time": 0,
            "signing_time_diff": 0,
        }
        try:
            signed_pe = SignedPEFile(io.BytesIO(bytez))
            for signed_data in signed_pe.iter_signed_datas():
                raw_obj["num_certs"] += 1
                if signed_data.signer_info.program_name is None:
                    raw_obj["empty_program_name"] = 1

                # Parse countersigner
                signer_info = signed_data.signer_info
                countersigner = signer_info.countersigner

                # Parse signing time
                if countersigner is not None:
                    signing_time = countersigner.signing_time.timestamp()
                    if signing_time >= raw_obj["latest_signing_time"]:
                        raw_obj["latest_signing_time"] = signing_time
                    pe_timestamp = pe.FILE_HEADER.TimeDateStamp
                    raw_obj["signing_time_diff"] = signing_time - pe_timestamp
                else:
                    raw_obj["no_countersigner"] = 1

                # Check if cert is self-signed
                certs = signed_data.certificates
                if len(certs) > raw_obj["chain_max_depth"]:
                    raw_obj["chain_max_depth"] = len(certs)
                for cert in certs[:-1]:
                    if cert.issuer == cert.subject:
                        raw_obj["self_signed"] = 1

        except signify.exceptions.SignerInfoParseError:
            raw_obj["parse_error"] = 1
        except signify.exceptions.ParseError:
            raw_obj["parse_error"] = 1
        except ValueError:
            raw_obj["parse_error"] = 1
        except KeyError:
            raw_obj["parse_error"] = 1
        return raw_obj

    def process_raw_features(self, raw_obj):
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        return np.hstack([
            raw_obj["num_certs"],
            raw_obj["self_signed"],
            raw_obj["empty_program_name"],
            raw_obj["no_countersigner"],
            raw_obj["parse_error"],
            raw_obj["chain_max_depth"],
            raw_obj["latest_signing_time"],
            raw_obj["signing_time_diff"],
        ]).astype(np.float32)

    @property
    def feature_names(self) -> list[str]:
        return [
            "num_certs",
            "self_signed",
            "empty_program_name",
            "no_countersigner",
            "parse_error",
            "chain_max_depth",
            "latest_signing_time",
            "signing_time_diff",
        ]

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        C = Contributions(len(bytez), self.dim)
        if pe is None:
            return C.build()

        # Every feature is computed by parsing the certificate table, which the security directory points to. Note
        # that the security directory's address is a file offset, not an RVA.
        directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
        ranges: list[Optional[Range]] = []
        if len(directories) > 4:
            security = directories[4]
            ranges.append(structure_range(security))
            if security.Size > 0:
                ranges.append((security.VirtualAddress, security.VirtualAddress + security.Size))
        for col in range(self.dim):
            C.add_item(col, ranges)
        # The signing time difference also depends upon the timestamp in the COFF header.
        C.add_item(7, [field_range(pe.FILE_HEADER, "TimeDateStamp")])

        return C.build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        n = len(bytez)
        if pe is None:
            return ItemTable(n, {}, [])

        # The certificate table, parsed by signify (opaque to the model), located by the security directory (whose
        # address is a file offset, not an RVA) and SizeOfOptionalHeader, which signify reads to find it. The signing time difference also reads the COFF timestamp.
        directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
        ranges: list[Optional[Range]] = []
        # Any part of the table past the end of the file is locating: appending completes it.
        past_end: tuple[Range, ...] = ()
        if len(directories) > 4:
            security = directories[4]
            ranges.append(structure_range(security))
            if security.Size > 0:
                ranges.append((security.VirtualAddress, security.VirtualAddress + security.Size))
                if security.VirtualAddress + security.Size > n:
                    past_end = ((max(n, security.VirtualAddress), security.VirtualAddress + security.Size),)
        unit = clipped(n, ranges)
        attrs = self.raw_features(bytez, pe)
        attr_ranges = {a: (unit,) for a in self.feature_names}
        attr_ranges["signing_time_diff"] = (unit, clipped(n, [field_range(pe.FILE_HEADER, "TimeDateStamp")]))
        return ItemTable(n, {}, [Item("certificate_table", attrs=attrs, attr_ranges=attr_ranges, locating=entries_locating(pe, 4) + (field_range(pe.FILE_HEADER, "SizeOfOptionalHeader"),) + past_end)])

    @property
    def readouts(self) -> list[Readout]:
        # The declared ranges: counts and flags are nonnegative, the latest signing time starts at zero and only rises
        # (`raw_features`), the difference from the COFF timestamp has either sign.
        inf = float("inf")
        ranges = {"self_signed": (0.0, 1.0), "empty_program_name": (0.0, 1.0), "no_countersigner": (0.0, 1.0), "parse_error": (0.0, 1.0), "signing_time_diff": (-inf, inf)}
        return [Opaque("certificate_table", tuple(self.feature_names), (0.0,) * self.dim, ranges=tuple(ranges.get(a, (0.0, inf)) for a in self.feature_names))]


class PEFormatWarnings(FeatureType):
    """
    Features based on warnings thrown by PEFile parsing
    """

    name = "pefilewarnings"
    dim = 87 + 1

    def __init__(self, warnings_file: Path):
        self.warning_prefixes = set()
        self.warning_suffixes = set()
        self.warning_ids = {}
        
        if isinstance(warnings_file, Path) and warnings_file.exists():
            with open(warnings_file, "r") as f:
                i = 0
                for line in f:
                    line = line.strip()
                    if line.startswith("..."):
                        self.warning_suffixes.add(line[3:])
                        self.warning_ids[line] = i
                    else:
                        self.warning_prefixes.add(line[:-3])
                        self.warning_ids[line] = i
                    i += 1

    def raw_features(self, bytez, pe):
        if pe is None:
            return []

        warnings = set(pe.get_warnings())
        warnings_norm = set()
        for warning in warnings:
            found_warning = False
            for suf in self.warning_suffixes:
                if warning.endswith(suf):
                    warnings_norm.add("..." + suf)
                    found_warning = True
                    break
            if found_warning:
                continue
            for pre in self.warning_prefixes:
                if warning.startswith(pre):
                    warnings_norm.add(pre + "...")
                    found_warning = True
                    break
            if not found_warning:
                print("WARN: Unknown pefile warning:", warning)

        return sorted(warnings_norm)


    def process_raw_features(self, raw_obj):
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        ids = [0 for _ in range(self.dim)]
        for warning_norm in raw_obj:
            ids[self.warning_ids[warning_norm]] = 1.0
        ids[self.dim-1] = len(raw_obj)
        return np.array(ids, dtype=np.float32)

    @property
    def feature_names(self) -> list[str]:
        warnings = sorted(self.warning_ids, key=lambda w: self.warning_ids[w])
        return [f"warning_{w}" for w in warnings] + ["num_warnings"]

    def provenance(self, bytez: bytes, pe: pefile.PE | None = None) -> BoxMatrix:
        # NOTE (Axiom 3): pefile emits warnings from all over its parser and does not record which bytes caused them,
        # so these features receive no contributions.
        return Contributions(len(bytez), self.dim).build()

    def items(self, bytez: bytes, pe: pefile.PE | None = None) -> ItemTable:
        # NOTE (Axiom 3): pefile does not record which bytes caused a warning; these features are outside the model.
        return ItemTable(len(bytez), {}, [])

    @property
    def readouts(self) -> list[Readout]:
        return [Outside(self.dim)]


class PEFeatureExtractor(object):
    """
    Extract useful features from a PE file, and return as a vector of fixed size.
    """

    def __init__(self, features_file: Path | None = None):

        cwd = os.path.dirname(os.path.abspath(__file__))
        warnings_file = Path(os.path.join(cwd, "pefile_warnings.txt"))

        self.features = []
        features = OrderedDict([
            ("GeneralFileInfo", GeneralFileInfo()),
            ("ByteHistogram", ByteHistogram()),
            ("ByteEntropyHistogram", ByteEntropyHistogram()),
            ("StringExtractor", StringExtractor()),
            ("HeaderFileInfo", HeaderFileInfo()),
            ("SectionInfo", SectionInfo()),
            ("ImportsInfo", ImportsInfo()),
            ("ExportsInfo", ExportsInfo()),
            ("DataDirectories", DataDirectories()),
            ("RichHeader", RichHeader()),
            ("AuthenticodeSignature", AuthenticodeSignature()),
            ("PEFormatWarnings", PEFormatWarnings(warnings_file)),
        ])
        feature_names = features.keys()

        if isinstance(features_file, Path) and features_file.exists():
            with features_file.open(encoding="utf8") as f:
                x = json.load(f)
                self.features = [features[feature] for feature in feature_names if x["features"].get(feature) is not None]
        else:
            self.features = [features[feature] for feature in feature_names]

        self.dim = sum([fe.dim for fe in self.features])

    def raw_features(self, bytez: bytes):
        pe = None
        try:
            pe = pefile.PE(data=bytez)
        except pefile.PEFormatError:
            pass
        except AttributeError:
            pass
        features = {"sha256": hashlib.sha256(bytez).hexdigest()}
        features.update({fe.name: fe.raw_features(bytez, pe) for fe in self.features})
        return features

    def process_raw_features(self, raw_obj):
        feature_vectors = [fe.process_raw_features(raw_obj[fe.name]) for fe in self.features]
        return np.hstack(feature_vectors).astype(np.float32)

    def feature_vector(self, bytez):
        return self.process_raw_features(self.raw_features(bytez))

    @property
    def feature_names(self) -> list[str]:
        """The name of each feature, prefixed by the name of its feature type, in the order of the feature vector."""
        return [f"{fe.name}:{n}" for fe in self.features for n in fe.feature_names]

    def feature_vector_with_provenance(self, bytez: bytes, empty: EmptyPolicy = "null") -> tuple[np.ndarray, Provenance]:
        """
        Compute the feature vector and its explanation provenance, parsing the file only once.

        Args:
            bytez: The raw bytes of the file.
            empty: How to treat features that receive no contributions (see provexp.provenance.EmptyPolicy).

        Returns:
            The feature vector, identical to `feature_vector(bytez)`, and its provenance.
        """
        # Mirrors `raw_features`.
        pe = None
        try:
            pe = pefile.PE(data=bytez)
        except pefile.PEFormatError:
            pass
        except AttributeError:
            pass
        raw_obj = {fe.name: fe.raw_features(bytez, pe) for fe in self.features}
        x = self.process_raw_features(raw_obj)
        C = BoxMatrix.hstack([fe.provenance(bytez, pe) for fe in self.features])
        return x, Provenance(C, self.feature_names, empty)

    def provenance(self, bytez: bytes, empty: EmptyPolicy = "null") -> Provenance:
        """
        Compute the explanation provenance of the feature vector of a file.
        """
        return self.feature_vector_with_provenance(bytez, empty)[1]

    def item_table(self, bytez: bytes) -> ItemTable:
        """
        The items of every feature type, parsing the file only once (docs/evidence/item-layer-design.md, Section 1).
        """
        # Mirrors `raw_features`.
        pe = None
        try:
            pe = pefile.PE(data=bytez)
        except pefile.PEFormatError:
            pass
        except AttributeError:
            pass
        tables = [fe.items(bytez, pe) for fe in self.features]
        for fe, table in zip(self.features, tables, strict=True):
            for item in table.items:
                item.group = fe.name
        return ItemTable.concatenate(tables)

    @property
    def readouts(self) -> list[Readout]:
        """The formula of every feature, in the order of the feature vector (`provexp.items.evaluate`)."""
        return [r for fe in self.features for r in fe.readouts]

    @property
    def recognizers(self) -> dict[str, FeatureType]:
        """The recognizer of each feature type, for the C1 engine (`provexp.reach.predict`)."""
        return {fe.name: fe for fe in self.features}


################################################################################
# Speed: the string regexes in one pass over all strings (added on top of thrember)
################################################################################


# NOTE: StringExtractor.raw_features searches every string with every regex through `re.search(pattern, string)`, about
# 76 calls per string (590,000 for a 2 MB file), most of whose time is the `re` module's cache lookup; it was about 60%
# of an extraction. `_strings_raw_features` computes the same dictionary with one `finditer` per regex over the strings
# joined by newlines, then counts the distinct strings that contain a match. This is exact, not approximate: strings
# are runs of 0x20-0x7f, so they contain no newline; no regex can match a newline (no `\s`, `.`, or negated class can
# reach across, and `.` excludes it); and `\b` sees the newline as a non-word character, exactly like the string's end.
# The original method is kept unchanged above (this file only adds to thrember) and replaced here; tests compare the
# two on real files.
# NOTE (session 69): two more exact shortcuts, after the regexes still made up most of an extraction.
#   - The strings, the maximal runs of 0x20-0x7f of at least 5 bytes (thrember's `[\x20-\x7f]{5,}`, which is greedy
#     and so finds exactly those runs), are found with numpy (`_printable_runs`) when the extractor uses that pattern.
#   - A pattern that is a plain word (no regex metacharacter, at most the IGNORECASE flag; 67 of the 77) is found with
#     `str.find`, advancing past each match, which gives finditer's positions: a literal's leftmost non-overlapping
#     matches. Under IGNORECASE the search runs on the lowercased text: the text is ASCII (the strings' bytes are
#     0x20-0x7f), and in ASCII a case-insensitive match of an ASCII word is exactly a match of the lowercased word in
#     the lowercased text, at the same positions (lowercasing ASCII keeps every length).
_PRINTABLE_RUNS = b"[\x20-\x7f]{5,}"
_REGEX_META = frozenset(".^$*+?{}[]\\|()")


def _printable_runs(bytez: bytes) -> list[bytes]:
    """The maximal runs of bytes 0x20-0x7f of length 5 or more, in order (thrember's `_allstrings.findall(bytez)`)."""
    a = np.frombuffer(bytez, dtype=np.uint8)
    edges = np.diff(((a >= 0x20) & (a <= 0x7F)).view(np.int8), prepend=np.int8(0), append=np.int8(0))
    starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
    keep = ends - starts >= 5
    return [bytez[lo:hi] for lo, hi in zip(starts[keep].tolist(), ends[keep].tolist())]


def _literal(r: re.Pattern[str]) -> Optional[tuple[str, bool]]:
    """(the word, case-insensitive) if `r` matches a plain word, else None."""
    if not isinstance(r.pattern, str) or not r.pattern or _REGEX_META & set(r.pattern):
        return None
    if r.flags & ~(re.IGNORECASE | re.UNICODE):
        return None
    return (r.pattern.lower(), True) if r.flags & re.IGNORECASE else (r.pattern, False)


def _find_all(text: str, word: str) -> list[int]:
    """The starts of the leftmost non-overlapping occurrences of `word` in `text` (finditer's, for a literal)."""
    out, i = [], text.find(word)
    while i >= 0:
        out.append(i)
        i = text.find(word, i + len(word))
    return out


def _strings_raw_features(self: StringExtractor, bytez: bytes, pe: Optional[pefile.PE]) -> dict:  # type: ignore[type-arg]
    """StringExtractor.raw_features, with the regex counts computed in one pass per regex (see the NOTE above)."""
    if self._allstrings.pattern == _PRINTABLE_RUNS:
        allstrings = _printable_runs(bytez)
    else:
        allstrings = self._allstrings.findall(bytez)
    allstrings_ascii = [s.decode() for s in allstrings]
    if allstrings:
        string_lengths = [len(s) for s in allstrings]
        avlength = sum(string_lengths) / len(string_lengths)
        # The same counts as the original's per-character list, without the Python loop.
        as_shifted_string = np.frombuffer(b"".join(allstrings), dtype=np.uint8) - np.uint8(0x20)
        c = np.bincount(as_shifted_string, minlength=96)
        csum = c.sum()
        p = c.astype(np.float32) / csum
        wh = np.where(c)[0]
        H = np.sum(-p[wh] * np.log2(p[wh]))
    else:
        avlength = 0
        c = np.zeros((96,), dtype=np.float32)
        H = 0
        csum = 0

    string_counts = {}
    if allstrings_ascii:
        text = "\n".join(allstrings_ascii)
        lower: Optional[str] = None
        # Where each string starts in `text`; a match belongs to the last string starting at or before it.
        starts = np.cumsum([0] + [len(s) + 1 for s in allstrings_ascii[:-1]])
        for k, r in self._regexes.items():
            word = _literal(r)
            if word is None:
                positions = [m.start() for m in r.finditer(text)]
            elif word[1]:
                lower = text.lower() if lower is None else lower
                positions = _find_all(lower, word[0])
            else:
                positions = _find_all(text, word[0])
            if positions:
                string_counts[k] = int(np.unique(np.searchsorted(starts, positions, side="right") - 1).size)
    string_counts = OrderedDict(sorted(string_counts.items()))

    return {
        "numstrings": len(allstrings),
        "avlength": avlength,
        "printabledist": c.tolist(),
        "printables": int(csum),
        "entropy": float(H),
        "string_counts": string_counts,
    }


_strings_raw_features_original = StringExtractor.raw_features
StringExtractor.raw_features = _strings_raw_features  # type: ignore[method-assign]



################################################################################
# Speed: byte counts with numpy, for thrember's and pefile's entropies (added on top of thrember)
################################################################################


# NOTE: thrember (the file entropy in GeneralFileInfo, the overlay entropy in SectionInfo) and pefile (a check for a
# dominant byte value on every parse, and section entropies) count bytes with `collections.Counter`, a Python-level
# loop over every byte: about 60 ms for a 4 MB file, four times per ablated file in the faithfulness experiments (two
# counts in thrember; one parse in the extractor and one in ablation.verify), about half the cost of a query.
# `byte_counter` computes the same Counter, the same counts in the same (first-occurrence) order, with numpy, so every
# float sum over it, and every warning pefile appends while iterating over it, is unchanged. It replaces the name
# `Counter` in this module (whose only uses are those two counts) and in pefile, at import; the original lines of both
# stay unchanged. Tests compare it with collections.Counter and the patched extraction with thrember's on real files.
_COUNTER = Counter
_BYTE_COUNTER_CHUNK = 1 << 16


def byte_counter(data: object) -> Counter[int]:
    """collections.Counter(data), computed with numpy when `data` is bytes or a bytearray (see the NOTE above)."""
    if not isinstance(data, (bytes, bytearray)):
        return _COUNTER(data)  # type: ignore[call-overload,no-any-return]
    a = np.frombuffer(data, dtype=np.uint8)
    counts = np.bincount(a, minlength=256)
    present = int(np.count_nonzero(counts))
    # The first position of each byte value, chunk by chunk; usually every value has appeared within the first chunk.
    first: dict[int, int] = {}
    for lo in range(0, a.size, _BYTE_COUNTER_CHUNK):
        if len(first) == present:
            break
        values, index = np.unique(a[lo:lo + _BYTE_COUNTER_CHUNK], return_index=True)
        for v, i in zip(values.tolist(), index.tolist()):
            first.setdefault(v, lo + i)
    return _COUNTER({v: int(counts[v]) for v in sorted(first, key=first.__getitem__)})


Counter = byte_counter  # type: ignore[misc,assignment]
pefile.Counter = byte_counter  # type: ignore[attr-defined]


################################################################################
# Correctness: a crash in one directory's parser loses only that directory (added on top of thrember and pefile)
################################################################################


# NOTE: pefile catches its own PEFormatError inside the directory parsers, but any other exception escapes the whole
# parse, and the extractor (which catches AttributeError around `pefile.PE`) then treats the file as not a PE: every
# header, section, import, export, directory, Rich, and signature feature becomes zero. pefile 2024.8.26 has at least
# two such bugs, both a structure that could not be read (None) used without a check: a type-20 debug entry whose
# payload lies outside the file, and a dynamic relocation table header outside the file (`parse_debug_directory`,
# `parse_dynamic_relocations`; docs/upstream-issues.md, item 5). Appending bytes to a file whose directory data lies
# past its end can trigger them. Rather than patch each bug, each directory parser is guarded: an exception other
# than PEFormatError loses that directory only (pefile warns and the parser returns None, as for a PEFormatError).
# Installed in pefile at import, like `byte_counter`, so every parse in the process is guarded; the original lines of
# both stay unchanged. In the corpus, it makes 394 of the 2,879,653 stored files parse (2026-10-27).
_DIRECTORY_PARSERS = (
    "parse_import_directory",
    "parse_export_directory",
    "parse_resources_directory",
    "parse_debug_directory",
    "parse_relocations_directory",
    "parse_directory_tls",
    "parse_directory_load_config",
    "parse_delay_import_directory",
    "parse_directory_bound_imports",
    "parse_exceptions_directory",
)
UNGUARDED_PARSERS: dict[str, Callable[..., object]] = {name: getattr(pefile.PE, name) for name in _DIRECTORY_PARSERS}


def _guard(name: str, parse: Callable[..., object]) -> Callable[..., object]:
    """A directory parser that warns and returns None on any exception other than PEFormatError."""
    def guarded(self: pefile.PE, *args: object, **kwargs: object) -> object:
        try:
            return parse(self, *args, **kwargs)
        except pefile.PEFormatError:
            raise
        except Exception as e:
            self.get_warnings().append(f"{name} failed ({type(e).__name__}: {e}); the directory is skipped")
            return None
    guarded.__name__ = guarded.__qualname__ = name
    guarded.__wrapped__ = parse  # type: ignore[attr-defined]
    return guarded


for _name, _parse in UNGUARDED_PARSERS.items():
    setattr(pefile.PE, _name, _guard(_name, _parse))


################################################################################
# Correctness: an address is read where the loader maps it, or not at all (added on top of pefile)
################################################################################


# NOTE: pefile reads an address that no section contains from the file at that offset, wherever it lies, and a read that
# starts in a section goes on into raw data past the next section's address, which the loader maps from the next section.
# Both reads return bytes the program never sees there, and an insertion moves other bytes to them: the parsed imports,
# exports or relocations then change although the program does not (docs/upstream-issues.md, item 17). Three rules, on
# the three functions through which the directory parsers map addresses (the original lines stay unchanged):
#   1. An address in no section and past the headers reads nothing, as pefile already treats one past the end of the
#      file. The headers end at SizeOfHeaders, or at the first section's address if that is lower. A file without
#      sections keeps pefile's reads.
#   2. A read through a section stops at the next section's address, or, through the last, where its own pages end.
#   3. A table (`TABLE_PARSERS`) of which any read lands at an address of rule 1 is dropped whole, as damaged. An added
#      section can cover that address, and pefile would go on with bytes the attacker chose, which can take away imports
#      it had read. Under this rule the edit can only make a table appear.
# Two more keep a table's parse from depending on where other things lie: an import list has no limit on its length
# (`imports_without_limit`), and of two sections that share an address, the first is read (`first_section_by_rva`).
# Installed in pefile at import, like the guard above. The version is pinned, since the rules replace these functions'
# own mapping.
PEFILE_VERSION = "2024.8.26"
if pefile.__version__ != PEFILE_VERSION:
    raise RuntimeError(f"The parser fix was written for pefile {PEFILE_VERSION}, not {pefile.__version__}.")
PEFILE_READS: dict[str, Callable[..., Any]] = {
    name: getattr(pefile.PE, name) for name in ("get_data", "get_string_at_rva", "get_offset_from_rva")}
TABLE_ENTRIES = (0, 1, 5, 10)  # the parsed tables' directory entries: exports, imports, relocations, load configuration


TABLE_PARSERS = ("parse_export_directory", "parse_import_directory", "parse_relocations_directory",
                 "parse_directory_load_config")


class _Unmapped(BaseException):
    """A table's read at an address the loader maps nothing to. Not an Exception, so that pefile's handlers let it by."""


class TableRead(NamedTuple):
    """
    One read the parser attempts: its address, where that lies in the file (None: nowhere), the bytes it returns, and
    whether it reaches the end of the file inside a section's declared data (an append then can supply more: pefile
    itself asks for no more of an export array than the file holds, so the read need not be shorter than asked).
    """

    rva: int
    offset: Optional[int]
    size: int
    short: bool = False


def headers_end(pe: pefile.PE) -> int:
    """The address where the headers end: SizeOfHeaders, or the first section's address if that is lower."""
    end = int(pe.OPTIONAL_HEADER.SizeOfHeaders)
    return min([end] + [int(s.get_VirtualAddress_adj()) for s in pe.sections[:1]])  # sorted by address


def _nowhere(pe: pefile.PE, rva: int, section: Optional[pefile.SectionStructure]) -> bool:
    """Whether an address is in no section and past the headers (rule 1); inside a table, that ends its parse (rule 3)."""
    nowhere = section is None and bool(pe.sections) and rva >= headers_end(pe)
    if nowhere and pe.__dict__.get("_in_table"):
        _record(pe, rva, None, 0, True)
        raise _Unmapped(f"0x{rva:x}")
    return nowhere


def _until_next(section: Optional[pefile.SectionStructure], rva: int, length: Optional[int]) -> Optional[int]:
    """
    The length of a read, cut at the next section's address (rule 2). Through the last section, it is cut where that
    one's own pages end: an added section starts there or later, so adding one changes no read. (Only an unaligned
    section holds bytes past that point.)
    """
    if section is None:
        return length
    following = section.next_section_virtual_address
    if following is None:
        alignment = int(section.pe.OPTIONAL_HEADER.SectionAlignment) or 0x1000
        end = int(section.VirtualAddress) + max(int(section.Misc_VirtualSize), int(section.SizeOfRawData))
        following = (end + alignment - 1) // alignment * alignment
    if following <= section.VirtualAddress:
        return length
    room = int(following) - rva
    return room if length is None else min(length, room)


def _record(pe: pefile.PE, rva: int, section: Optional[pefile.SectionStructure], size: int, nowhere: bool,
            wanted: Optional[int] = None) -> None:
    """Note a read, if `table_reads` asked for it. `wanted`: the bytes it asked for, if it can be cut short."""
    reads = pe.__dict__.get("_table_reads")
    if reads is not None:
        offset = None if nowhere else rva if section is None else int(section.get_offset_from_rva(rva))
        n = len(pe.__data__)
        short = (wanted is not None and section is not None and offset is not None
                 and offset + size >= n and int(section.PointerToRawData) + int(section.SizeOfRawData) > n)
        reads.add(TableRead(int(rva), offset, size, short))


def mapped_data(self: pefile.PE, rva: int = 0, length: Optional[int] = None) -> bytes:
    """`pefile.PE.get_data` under the two rules above."""
    section = self.get_section_by_rva(rva)
    if _nowhere(self, rva, section):
        _record(self, rva, section, 0, True)
        raise pefile.PEFormatError("data at RVA can't be fetched: it lies in no section and past the headers")
    wanted = _until_next(section, rva, length)
    try:
        data: bytes = PEFILE_READS["get_data"](self, rva, wanted)
    except pefile.PEFormatError:
        _record(self, rva, section, 0, True)
        raise
    _record(self, rva, section, len(data), False, wanted)
    return data


def mapped_string(self: pefile.PE, rva: Optional[int], max_length: int = pefile.MAX_STRING_LENGTH) -> Optional[bytes]:
    """`pefile.PE.get_string_at_rva` under the two rules above."""
    if rva is None:
        return None
    section = self.get_section_by_rva(rva)
    if _nowhere(self, rva, section):
        _record(self, rva, section, 0, True)
        return b""
    limit = _until_next(section, rva, max_length)
    text: bytes = PEFILE_READS["get_string_at_rva"](self, rva, limit)
    # The terminator is read too, unless the file, the section's data or the limit ends the read before one.
    end = len(self.__data__)
    if section is not None:
        end = min(end, int(section.PointerToRawData) + int(section.SizeOfRawData))
    offset = int(rva) if section is None else int(section.get_offset_from_rva(rva))
    terminated = offset + len(text) < end and (limit is None or len(text) < limit)
    _record(self, rva, section, len(text) + int(terminated), False, limit)
    return text


def mapped_offset(self: pefile.PE, rva: int) -> int:
    """`pefile.PE.get_offset_from_rva` under the first rule above."""
    if _nowhere(self, rva, self.get_section_by_rva(rva)):
        # The parser asks where an export array lies before it reads it, and gives the table up if nowhere.
        _record(self, rva, None, 0, True)
        raise pefile.PEFormatError(f"data at RVA 0x{rva:x} can't be fetched: it lies in no section and past the headers")
    offset: int = PEFILE_READS["get_offset_from_rva"](self, rva)
    return offset


MAPPED_READS: dict[str, Callable[..., Any]] = {
    "get_data": mapped_data, "get_string_at_rva": mapped_string, "get_offset_from_rva": mapped_offset}
for _name, _read in MAPPED_READS.items():
    setattr(pefile.PE, _name, _read)


PEFILE_PARSE_IMPORTS: Callable[..., Any] = pefile.PE.parse_imports


def imports_without_limit(self: pefile.PE, original_first_thunk: int, first_thunk: int, forwarder_chain: int,
                          max_length: Optional[int] = None, contains_addresses: bool = False) -> Any:
    """
    `pefile.PE.parse_imports` without a limit on the arrays' length. pefile takes one from the bytes the file holds past
    the descriptor, or from the distance between the descriptor and its arrays. Appended bytes raise the first, and
    added imports, which move the descriptors, the second. The parser then goes on into entries it had not read, one of
    which can cost it the whole array. Without a limit, an array ends at a zero entry or where its section does.
    """
    return PEFILE_PARSE_IMPORTS(self, original_first_thunk, first_thunk, forwarder_chain, None, contains_addresses)


setattr(pefile.PE, "parse_imports", imports_without_limit)


def first_section_by_rva(self: pefile.PE, rva: int) -> Optional[pefile.SectionStructure]:
    """
    `pefile.PE.get_section_by_rva` without its memory of the last section used. Where two sections share an address, that
    memory decides which one is read, so what one table reads depends on where the table before it lies.
    """
    return next((s for s in self.sections if s.contains_rva(rva)), None)


setattr(pefile.PE, "get_section_by_rva", first_section_by_rva)


def _drop_unmapped(name: str, parse: Callable[..., object]) -> Callable[..., object]:
    """A table's parser that returns None if any of its reads lands at an unmapped address (rule 3)."""
    def dropping(self: pefile.PE, *args: object, **kwargs: object) -> object:
        self.__dict__["_in_table"] = True
        try:
            return parse(self, *args, **kwargs)
        except _Unmapped:
            return None
        finally:
            self.__dict__["_in_table"] = False
    dropping.__name__ = dropping.__qualname__ = name
    dropping.__wrapped__ = parse  # type: ignore[attr-defined]
    return dropping


for _name in TABLE_PARSERS:
    setattr(pefile.PE, _name, _drop_unmapped(_name, getattr(pefile.PE, _name)))


def table_reads(pe: pefile.PE, entries: tuple[int, ...] = TABLE_ENTRIES) -> set[TableRead]:
    """
    Every read the parser attempts for the imports, the exports, the relocations and the load configuration (or the
    `entries` given), those that return nothing included. An edit that changes no byte listed here, and makes no listed
    address readable that was not, leaves the parse as it was, with two exceptions: a larger SizeOfImage lets it go on
    in the relocations (`catalogue.relocations_stop_at_image`), and a new section can be the one the load configuration
    names by its number. It reads SizeOfImage from `pe`. NOTE: recorded from a parse of these four directories, not derived
    from their declared sizes or from what pefile kept: it drops the tables it finds damaged.
    """
    reader = pefile.PE(data=pe.__data__, fast_load=True)
    reader.OPTIONAL_HEADER.SizeOfImage = pe.OPTIONAL_HEADER.SizeOfImage
    reads: set[TableRead] = set()
    reader.__dict__["_table_reads"] = reads
    reader.parse_data_directories(directories=list(entries))
    return reads


################################################################################
# Definition: the overlay starts after the last section, as LIEF defines it (added on top of pefile)
################################################################################


# NOTE: pefile starts the overlay after the furthest extent, within the file, of the optional header, the sections, and
# every data directory but the certificate's (`get_overlay_data_start_offset`, unchanged since at least 2017). The
# loader maps only the sections and ignores some of those entries (debug, architecture), so one write to such an entry,
# which the program never notices, can relabel bytes as overlay or not (R7; docs/evidence/r7-overlay-rule.md). LIEF,
# the parser of EMBER v1 and v2 and of the attack toolkits, starts the overlay where the furthest section's raw data
# ends and finds none when that lies at or past the end of the file; we use its rule. On the files of the population
# the two rules agree; they differ on about 4% of the test files below 4 MB and of the training files, mostly
# incomplete ones (a section past the end). A file without sections keeps pefile's start (after the optional header).
# Installed in pefile at import, like the guard above, so every overlay in the process (thrember's features, the item
# layer, the catalogue, the edits) follows it; pefile's lines stay unchanged.
PEFILE_OVERLAY_START: Callable[[pefile.PE], Optional[int]] = pefile.PE.get_overlay_data_start_offset


def overlay_data_start_offset(pe: pefile.PE) -> Optional[int]:
    """Where the overlay starts (LIEF's rule): after the furthest section's raw data; None if that is not in the file."""
    n = len(pe.__data__)
    ends = [int(s.PointerToRawData) + int(s.SizeOfRawData) for s in pe.sections]
    if not ends:
        start: Optional[int] = PEFILE_OVERLAY_START(pe)
        return start
    end = max(ends)
    return end if end < n else None


setattr(pefile.PE, "get_overlay_data_start_offset", overlay_data_start_offset)


################################################################################
# Correctness: thrember's data-directory and string-pattern quirks fixed (added on top of thrember)
################################################################################


# NOTE: two more quirks of thrember's, fixed as `ImportsInfoMerged` fixes the import overwrite: subclasses that change
# only what is wrong, installed into an extractor by `fix_quirks` together with `merge_import_descriptors`
# (docs/evidence/extractor-audit.md, 2.1 and 2.5; docs/upstream-issues.md). thrember's classes stay unchanged, so
# `PEFeatureExtractor()` alone still computes EMBER v3's vectors.
#   - `DataDirectories.process_raw_features` reads every entry but the last, meant to skip the 16th, RESERVED one. A
#     file that declares fewer than 16 directories (`NumberOfRvaAndSizes`) loses a real one: most often a .NET
#     program's COM descriptor (15 declared). pefile names the entries by position and stops at 16, so skipping the
#     entry named RESERVED reads exactly the first min(n, 15).
#   - Three of `StringExtractor`'s patterns are typos: `registry_key` searches for `KHEY_|KHLM` (for `HKEY_|HKLM`),
#     `email_addr` repeats `mac_addr`'s pattern, and `.click(` is the pattern `.click` (any character, then `click`).
#     The fixed patterns keep v3's feature names, the misspelt key `onlick` included (its pattern is right), so the
#     regex columns keep their order. Every repeat in the e-mail pattern is bounded, so a search stays linear in a
#     string's length; none of the three can match a newline, as `_strings_raw_features` requires.
_RESERVED_DIRECTORY = "IMAGE_DIRECTORY_ENTRY_RESERVED"
FIXED_STRING_PATTERNS: dict[str, re.Pattern[str]] = {
    "registry_key": re.compile("\\b(?:HKEY_|HKLM|HKCU)"),
    "email_addr": re.compile("\\b[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,255}\\.[A-Za-z]{2,24}\\b"),
    ".click(": re.compile("\\.click\\(", re.IGNORECASE),
}


class DataDirectoriesReserved(DataDirectories):
    """`DataDirectories` that skips the entry named RESERVED instead of the last entry read (see the NOTE above)."""

    def process_raw_features(self, raw_obj):  # type: ignore[no-untyped-def]
        if not raw_obj:
            return np.zeros(self.dim, dtype=np.float32)

        features = np.zeros(2 * len(self._name_order) + 2, dtype=np.float32)
        for entry in raw_obj[1:]:
            if entry["name"] == "RESERVED":
                continue
            idx = self._name_order.index(entry["name"])
            features[2 * idx] = entry["size"]
            features[2 * idx + 1] = entry["virtual_address"]
        features[-2] = raw_obj[0]["has_relocs"]
        features[-1] = raw_obj[0]["has_dynamic_relocs"]
        return features

    def _read_entries(self, directories: list[pefile.Structure]) -> list[pefile.Structure]:
        """Every entry but the one named RESERVED."""
        return [d for d in directories if d.name != _RESERVED_DIRECTORY]


class StringExtractorFixed(StringExtractor):
    """`StringExtractor` with the typos in three of its patterns fixed (see the NOTE above)."""

    def __init__(self) -> None:
        super().__init__()  # type: ignore[no-untyped-call]
        missing = set(FIXED_STRING_PATTERNS) - set(self._regexes)
        if missing:
            raise RuntimeError(f"thrember's string patterns no longer include {sorted(missing)}.")
        self._regexes = {k: FIXED_STRING_PATTERNS.get(k, r) for k, r in self._regexes.items()}
        self.regex_idxs = {k: v for v, k in enumerate(sorted(self._regexes))}


_FIXED_TYPES: dict[type[FeatureType], Callable[[], FeatureType]] = {
    DataDirectories: DataDirectoriesReserved,
    StringExtractor: StringExtractorFixed,
}


def fix_quirks(extractor: PEFeatureExtractor) -> PEFeatureExtractor:
    """
    Fix every thrember quirk we know of in an extractor (in place): merged import descriptors, the RESERVED directory,
    and the string patterns.

    Args:
        extractor: An extractor with thrember's `ImportsInfo`, `DataDirectories`, and `StringExtractor`.

    Returns:
        The extractor.
    """
    merge_import_descriptors(extractor)
    found = {type(fe) for fe in extractor.features} & set(_FIXED_TYPES)
    if found != set(_FIXED_TYPES):
        raise ValueError(f"The extractor has no {sorted(t.__name__ for t in set(_FIXED_TYPES) - found)} to replace.")
    extractor.features = [_FIXED_TYPES[type(fe)]() if type(fe) in _FIXED_TYPES else fe for fe in extractor.features]
    return extractor

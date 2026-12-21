"""
Fills with valid structures: on an incomplete file (its headers locate data past the end), an append
that writes a valid import table, export table, or relocation blocks exactly where the headers say
they lie. The soundness check of the fill model (`catalogue.FILL_PAST_END`, `FILL_APPEAR`) applies
these to real files and compares the features that move with the fill tables.

Every fill is an append: the original bytes stay, and the structures are written only past the old
end. A structure whose directory starts inside the file is never written (that would be an in-place
edit, not an append).
"""

from __future__ import annotations

from dataclasses import dataclass
import struct
import sys
from typing import Optional
from typing import Sequence
from typing import Union

import pefile

__all__ = ["EXPORT_ENTRY", "IMPORT_ENTRY", "RELOC_ENTRY", "Slot", "append_fill", "export_blob",
           "import_blob", "past_end_slots", "reloc_blob"]


EXPORT_ENTRY, IMPORT_ENTRY, RELOC_ENTRY = 0, 1, 5
EXPORT_DIRECTORY_SIZE = 40
IMPORT_DESCRIPTOR_SIZE = 20


################################################################################
# Where the headers locate a structure past the end
################################################################################


@dataclass(frozen=True)
class Slot:
    """
    A data directory that lies wholly past the end of the file.

    Attributes:
        entry: The directory's index (`EXPORT_ENTRY`, `IMPORT_ENTRY`, `RELOC_ENTRY`).
        rva: The directory's RVA.
        size: The directory's size, from its entry.
        offset: The file offset the RVA maps to (at or past the end of the file).
        room: The bytes of the containing section's raw data from `offset` on (what a structure
            written there can use).
    """

    entry: int
    rva: int
    size: int
    offset: int
    room: int


def past_end_slots(pe: pefile.PE, n: int, entries: Sequence[int] = (EXPORT_ENTRY, IMPORT_ENTRY,
                                                                      RELOC_ENTRY),
                   outside_sections: bool = False) -> list[Slot]:
    """
    The directories of `entries` whose data starts at or past the end of the file and lies in a
    section's raw data.

    Args:
        pe: The parsed file.
        n: The file's length.
        entries: The directory indices to look at.
        outside_sections: Also return the directories that lie in no section. NOTE: pefile alone
            reads such an RVA as a file offset, which an append reaches. Under the parser fix
            (`features.mapped_data`) only an added section that covers the address does, so the
            attacks that append there gain nothing by it.

    Returns:
        One slot per such directory, in the order of `entries`.
    """
    directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    slots: list[Slot] = []
    for i in entries:
        if len(directories) <= i:
            continue
        d = directories[i]
        if not d.VirtualAddress or not d.Size:
            continue
        section = pe.get_section_by_rva(d.VirtualAddress)
        if section is None:
            if outside_sections and d.VirtualAddress >= n:
                slots.append(Slot(i, d.VirtualAddress, d.Size, d.VirtualAddress, sys.maxsize))
            continue
        delta = d.VirtualAddress - section.VirtualAddress
        if delta >= section.SizeOfRawData:
            continue
        offset = section.PointerToRawData + delta
        if offset < n:
            continue
        slots.append(Slot(i, d.VirtualAddress, d.Size, offset, section.SizeOfRawData - delta))
    return slots


################################################################################
# The structures
################################################################################


def import_blob(rva: int, libraries: Sequence[tuple[bytes, Sequence[Union[bytes, int]]]],
                thunk: str) -> bytes:
    """
    A complete import table at `rva`: one descriptor per library and the terminator, then each
    library's lookup and address tables, then the hint/name entries and the library names. A
    function given as an int is imported by that ordinal.

    Args:
        rva: Where the table starts.
        libraries: (library name, functions) pairs.
        thunk: "<I" (PE32) or "<Q" (PE32+).

    Returns:
        The table's bytes.
    """
    width = struct.calcsize(thunk)
    flag = 1 << (8 * width - 1)
    head = IMPORT_DESCRIPTOR_SIZE * (len(libraries) + 1)
    names = head + sum(2 * width * (len(functions) + 1) for _, functions in libraries)
    descriptors = bytearray()
    tables = bytearray()
    blob = bytearray()
    for library, functions in libraries:
        thunks = []
        for f in functions:
            if isinstance(f, int):
                thunks.append(flag | f)
                continue
            thunks.append(rva + names + len(blob))
            blob += b"\x00\x00" + f + b"\x00"
            if len(blob) % 2:
                blob += b"\x00"
        library_rva = rva + names + len(blob)
        blob += library + b"\x00"
        table = b"".join(struct.pack(thunk, t) for t in thunks) + b"\x00" * width
        lookup = head + len(tables)
        descriptors += struct.pack("<IIIII", rva + lookup, 0, 0, library_rva,
                                   rva + lookup + len(table))
        tables += table + table
    return bytes(descriptors) + b"\x00" * IMPORT_DESCRIPTOR_SIZE + bytes(tables) + bytes(blob)


def export_blob(rva: int, library: bytes, functions: Sequence[Optional[bytes]],
                forwarders: Sequence[tuple[bytes, bytes]], target: int, base: int = 1) -> bytes:
    """
    A complete export directory at `rva`: the directory, the address, name-pointer and ordinal
    tables, then the strings. Functions point to `target`; a forwarder's address points to its
    "LIBRARY.Function" string (a forwarder only while that string lies inside the directory's
    extent, which the caller arranges by the entry's size).

    Args:
        rva: Where the directory starts.
        library: The module name.
        functions: Exported functions, each named or (None) exported by ordinal only.
        forwarders: (name, "LIBRARY.Function") pairs, exported by name.
        target: The RVA every non-forwarded function points to.
        base: The ordinal base.

    Returns:
        The directory's bytes.
    """
    count = len(functions) + len(forwarders)
    named = [(i, f) for i, f in enumerate(functions) if f is not None]
    named += [(len(functions) + j, name) for j, (name, _) in enumerate(forwarders)]
    named.sort(key=lambda pair: pair[1])
    eat = EXPORT_DIRECTORY_SIZE
    enpt = eat + 4 * count
    eot = enpt + 4 * len(named)
    strings = bytearray()
    start = eot + 2 * len(named)

    def string(s: bytes) -> int:
        at = rva + start + len(strings)
        strings.extend(s + b"\x00")
        return at

    library_rva = string(library)
    addresses = [target] * len(functions) + [string(f) for _, f in forwarders]
    name_rvas = [string(name) for _, name in named]
    header = struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, library_rva, base, count, len(named),
                         rva + eat, rva + enpt, rva + eot)
    return (header + b"".join(struct.pack("<I", a) for a in addresses)
            + b"".join(struct.pack("<I", r) for r in name_rvas)
            + b"".join(struct.pack("<H", i) for i, _ in named) + bytes(strings))


def reloc_blob(blocks: Sequence[tuple[int, Sequence[tuple[int, int]]]]) -> bytes:
    """
    Base relocation blocks: per block, its page RVA and size, then the (type, offset) entries,
    padded to four bytes with an absolute (type 0) entry.

    Args:
        blocks: (page RVA, [(type, offset within the page)]) pairs.

    Returns:
        The blocks' bytes.
    """
    out = bytearray()
    for page, entries in blocks:
        words = [(t << 12) | (o & 0xFFF) for t, o in entries]
        if len(words) % 2:
            words.append(0)
        out += struct.pack("<II", page, 8 + 2 * len(words))
        out += b"".join(struct.pack("<H", w) for w in words)
    return bytes(out)


################################################################################
# The append
################################################################################


def append_fill(z: bytes, placements: Sequence[tuple[int, bytes]], length: int,
                pad: bytes) -> bytes:
    """
    Append to `z` up to `length` bytes in all: `pad` (repeated or cut to fit) everywhere, with each
    placement's bytes written at its offset.

    Args:
        z: The file.
        placements: (offset, bytes) pairs, each at or past the end of `z`; a placement is cut at
            `length`.
        length: The filled file's length (at least the file's).
        pad: The filler for the bytes no placement covers (non-empty).

    Returns:
        The filled file.
    """
    n = len(z)
    if length < n:
        raise ValueError(f"A fill cannot shorten the file ({length} < {n}).")
    if not pad:
        raise ValueError("The pad must not be empty.")
    tail = bytearray((pad * ((length - n) // len(pad) + 1))[: length - n])
    for offset, data in placements:
        if offset < n:
            raise ValueError(f"A placement at {offset} lies inside the file (length {n}).")
        lo = offset - n
        hi = min(lo + len(data), length - n)
        if hi > lo:
            tail[lo:hi] = data[: hi - lo]
    return z + bytes(tail)

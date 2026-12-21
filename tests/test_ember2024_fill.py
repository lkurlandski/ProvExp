"""
Tests for provexp.featuresets.ember2024.fill: the append itself, and each structure written past the
end of a truncated test file, parsed back by pefile exactly as written.

The structure tests need executables in tests/data/ (see pipeline/setup/make_fixtures.py) and are
skipped without them.
"""

from pathlib import Path
import struct
import warnings

import pefile
import pytest

from provexp.featuresets.ember2024.catalogue import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.catalogue import plain_layout
from provexp.featuresets.ember2024.catalogue import write_section
from provexp.featuresets.ember2024.fill import EXPORT_ENTRY
from provexp.featuresets.ember2024.fill import IMPORT_ENTRY
from provexp.featuresets.ember2024.fill import RELOC_ENTRY
from provexp.featuresets.ember2024.fill import append_fill
from provexp.featuresets.ember2024.fill import export_blob
from provexp.featuresets.ember2024.fill import import_blob
from provexp.featuresets.ember2024.fill import past_end_slots
from provexp.featuresets.ember2024.fill import reloc_blob

warnings.filterwarnings("ignore", category=SyntaxWarning)

ROOT = Path(__file__).parent.parent
DATA = ROOT / "tests" / "data"
FILES = sorted(f for f in DATA.glob("*/*") if f.is_file())[:6]


@pytest.fixture(scope="module", params=FILES, ids=[f.name[:12] for f in FILES])
def sample(request: pytest.FixtureRequest) -> bytes:
    data: bytes = request.param.read_bytes()
    try:
        pe = pefile.PE(data=data, fast_load=True)
    except pefile.PEFormatError:
        pytest.skip("pefile cannot parse this file.")
    if not pe.sections or not plain_layout(pe) or pe.sections[-1].SizeOfRawData < 0x400:
        pytest.skip("The file is not plain, or its last section is too small.")
    return data


def _cut(sample: bytes, entry: int) -> tuple[bytes, int, int]:
    """
    The sample cut at its last section's raw data, with directory `entry` pointing to that
    section's start (size 0x400). Returns the cut file, the directory's RVA and file offset.
    """
    pe = pefile.PE(data=sample, fast_load=True)
    last = pe.sections[-1]
    d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[entry]
    at = d.get_file_offset()
    z = bytearray(sample)
    z[at: at + 8] = struct.pack("<II", last.VirtualAddress, 0x400)
    return bytes(z[: last.PointerToRawData]), last.VirtualAddress, last.PointerToRawData


################################################################################
# The append
################################################################################


class TestAppendFill:

    def test_keeps_the_file_and_writes_placements(self) -> None:
        out = append_fill(b"abc", [(5, b"XY")], 9, b"-")
        assert out == b"abc--XY--"

    def test_cuts_a_placement_at_the_length(self) -> None:
        assert append_fill(b"abc", [(4, b"XYZ")], 6, b"\x00") == b"abc\x00XY"

    def test_refuses_a_placement_inside_the_file(self) -> None:
        with pytest.raises(ValueError):
            append_fill(b"abc", [(2, b"X")], 6, b"\x00")

    def test_refuses_to_shorten(self) -> None:
        with pytest.raises(ValueError):
            append_fill(b"abc", [], 2, b"\x00")


################################################################################
# The structures, parsed back
################################################################################


class TestStructures:

    def test_slot_found(self, sample: bytes) -> None:
        z, rva, offset = _cut(sample, IMPORT_ENTRY)
        slots = past_end_slots(pefile.PE(data=z, fast_load=True), len(z))
        assert [(s.entry, s.rva, s.offset) for s in slots if s.entry == IMPORT_ENTRY] == [
            (IMPORT_ENTRY, rva, offset)]

    def test_slot_outside_sections(self, sample: bytes) -> None:
        pe = pefile.PE(data=sample, fast_load=True)
        rva = max(s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData) for s in pe.sections)
        rva = max(rva, len(sample)) + 0x100000
        entry = pe.OPTIONAL_HEADER.DATA_DIRECTORY[EXPORT_ENTRY]
        entry.VirtualAddress, entry.Size = rva, 40
        z = bytes(pe.write())
        pe = pefile.PE(data=z, fast_load=True)
        assert past_end_slots(pe, len(z), (EXPORT_ENTRY,)) == []
        (slot,) = past_end_slots(pe, len(z), (EXPORT_ENTRY,), outside_sections=True)
        assert slot.offset == rva
        blob = export_blob(rva, b"x.dll", [b"Run"], [], target=0x1000)
        # Nothing is mapped at such an address, so bytes appended at that file offset are not read as the table
        # (`features.mapped_data`); an added section that covers the address supplies it.
        filled = pefile.PE(data=append_fill(z, [(rva, blob)], rva + len(blob) + 0x200, b"\x00"))
        assert not hasattr(filled, "DIRECTORY_ENTRY_EXPORT")
        w = write_section(z, b".pvt", b"", DATA_CHARACTERISTICS, False,
                          content_at_rva=lambda start: b"\x00" * (rva - start) + blob)
        if w is not None:
            assert [e.name for e in pefile.PE(data=w.new).DIRECTORY_ENTRY_EXPORT.symbols] == [b"Run"]

    def test_imports(self, sample: bytes) -> None:
        z, rva, offset = _cut(sample, IMPORT_ENTRY)
        pe = pefile.PE(data=z, fast_load=True)
        thunk = "<Q" if pe.PE_TYPE == pefile.OPTIONAL_HEADER_MAGIC_PE_PLUS else "<I"
        libraries: list[tuple[bytes, list[bytes | int]]] = [
            (b"kernel32.dll", [b"GetProcAddress", 7]), (b"user32.dll", [b"MessageBoxA"])]
        blob = import_blob(rva, libraries, thunk)
        filled = pefile.PE(data=append_fill(z, [(offset, blob)], offset + 0x400, b"\x00"))
        got = [(e.dll, [i.name if i.name else i.ordinal for i in e.imports])
               for e in filled.DIRECTORY_ENTRY_IMPORT]
        assert got == [(b"kernel32.dll", [b"GetProcAddress", 7]), (b"user32.dll", [b"MessageBoxA"])]

    def test_exports(self, sample: bytes) -> None:
        z, rva, offset = _cut(sample, EXPORT_ENTRY)
        blob = export_blob(rva, b"x.dll", [b"Run", None, b"Alpha"], [(b"Fwd", b"k.Sleep")],
                           target=rva)
        filled = pefile.PE(data=append_fill(z, [(offset, blob)], offset + 0x400, b"\x00"))
        symbols = {s.name: s for s in filled.DIRECTORY_ENTRY_EXPORT.symbols}
        assert set(symbols) == {b"Run", b"Alpha", b"Fwd", None}
        assert symbols[b"Fwd"].forwarder == b"k.Sleep"
        assert not symbols[b"Run"].forwarder

    def test_relocations(self, sample: bytes) -> None:
        z, rva, offset = _cut(sample, RELOC_ENTRY)
        pe = pefile.PE(data=z, fast_load=True)
        page = pe.sections[0].VirtualAddress
        blob = reloc_blob([(page, [(3, 0x10), (3, 0x20), (10, 0x30)])])
        e = pe.OPTIONAL_HEADER.DATA_DIRECTORY[RELOC_ENTRY].get_file_offset()
        z = z[: e + 4] + struct.pack("<I", len(blob)) + z[e + 8:]
        filled = pefile.PE(data=append_fill(z, [(offset, blob)], offset + 0x400, b"\x00"))
        (block,) = filled.DIRECTORY_ENTRY_BASERELOC
        assert [(r.type, r.rva) for r in block.entries if r.type] == [
            (3, page + 0x10), (3, page + 0x20), (10, page + 0x30)]

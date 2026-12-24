"""
Tests for provexp.featuresets.ember2024.catalogue: the layout clauses of the precondition (`plain_layout`), each on a
test file edited into the layout it excludes; and the item-stated operations' declarations, each against re-extraction
of the file our own edit writes.

The tests need executables in tests/data/ (see pipeline/setup/make_fixtures.py) and are skipped without them.
"""

from pathlib import Path
import struct
from typing import Optional
import warnings

import numpy as np
import pefile
import pytest

from provexp.featuresets.ember2024 import features
from provexp.featuresets.ember2024.catalogue import CODE_SECTION_CHANGES
from provexp.featuresets.ember2024.catalogue import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.catalogue import DEBUG_ENTRY
from provexp.featuresets.ember2024.catalogue import EXECUTABLE
from provexp.featuresets.ember2024.catalogue import RELOC_ENTRY
from provexp.featuresets.ember2024.catalogue import SECURITY_ENTRY
from provexp.featuresets.ember2024.catalogue import HEADER_OVERWRITES
from provexp.featuresets.ember2024.catalogue import SECTION_ENTROPY
from provexp.featuresets.ember2024.catalogue import UNUSED_BODY_CHANGES
from provexp.featuresets.ember2024.catalogue import UNUSED_OPS
from provexp.featuresets.ember2024.catalogue import cut
from provexp.featuresets.ember2024.catalogue import debug_data
from provexp.featuresets.ember2024.catalogue import declared_changes
from provexp.featuresets.ember2024.catalogue import file_region_changes
from provexp.featuresets.ember2024.catalogue import plain_layout
from provexp.featuresets.ember2024.catalogue import predict_add_imports
from provexp.featuresets.ember2024.catalogue import predict_add_import_libraries
from provexp.featuresets.ember2024.catalogue import predict_add_section
from provexp.featuresets.ember2024.catalogue import gap_splits_data
from provexp.featuresets.ember2024.catalogue import headers_reach
from provexp.featuresets.ember2024.catalogue import misaligned_data
from provexp.featuresets.ember2024.catalogue import overlay_inside_run
from provexp.featuresets.ember2024.catalogue import precondition
from provexp.featuresets.ember2024.catalogue import section_table_cut
from provexp.featuresets.ember2024.catalogue import size_wraps
from provexp.featuresets.ember2024.catalogue import table_before_data
from provexp.featuresets.ember2024.catalogue import table_in_headers
from provexp.featuresets.ember2024.catalogue import new_section_slot
from provexp.featuresets.ember2024.catalogue import predict_header_growth
from provexp.featuresets.ember2024.catalogue import predict_insert_gap
from provexp.featuresets.ember2024.catalogue import predict_rename
from provexp.featuresets.ember2024.catalogue import predict_zero_entry
from provexp.featuresets.ember2024.catalogue import grow_headers_for
from provexp.featuresets.ember2024.catalogue import import_table
from provexp.featuresets.ember2024.catalogue import import_table_libraries
from provexp.featuresets.ember2024.catalogue import section_slots
from provexp.featuresets.ember2024.catalogue import section_data_starts
from provexp.featuresets.ember2024.catalogue import section_table_end
from provexp.featuresets.ember2024.catalogue import move_relocations
from provexp.featuresets.ember2024.catalogue import regions
from provexp.featuresets.ember2024.catalogue import relocation_blocks
from provexp.featuresets.ember2024.catalogue import relocation_table
from provexp.featuresets.ember2024.catalogue import write_gap
from provexp.featuresets.ember2024.catalogue import write_header_growth
from provexp.featuresets.ember2024.catalogue import write_import_libraries
from provexp.featuresets.ember2024.catalogue import write_relocations
from provexp.featuresets.ember2024.catalogue import write_section
from provexp.featuresets.ember2024.catalogue import written_add_imports
from provexp.featuresets.ember2024.catalogue import written_add_import_libraries
from provexp.featuresets.ember2024.catalogue import written_add_section
from provexp.featuresets.ember2024.catalogue import written_rename
from provexp.featuresets.ember2024.catalogue import written_zero_entry
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import field_range
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.features import table_reads
from provexp.featuresets.ember2024.instances import code_instances
from provexp.featuresets.ember2024.sums import SumsFeatureExtractor
from provexp.reach import Prediction
from provexp.reach import Vocabulary
from provexp.reach import directions

warnings.filterwarnings("ignore", category=SyntaxWarning)

ROOT = Path(__file__).parent.parent
DATA = ROOT / "tests" / "data"
FILES = sorted(f for f in DATA.glob("*/*") if f.is_file())[:12]


def needs_files() -> None:
    if not FILES:
        pytest.skip(f"No test files found in {DATA.as_posix()} (see pipeline/setup/make_fixtures.py).")


def _pe(data: bytes) -> pefile.PE:
    return pefile.PE(data=data, fast_load=True)


@pytest.fixture(scope="module", params=FILES, ids=[f.name[:12] for f in FILES])
def sample(request: pytest.FixtureRequest) -> bytes:
    data: bytes = request.param.read_bytes()
    try:
        pe = _pe(data)
    except pefile.PEFormatError:
        pytest.skip("pefile cannot parse this file.")
    if not pe.sections or not plain_layout(pe):
        pytest.skip("The file is not plain to begin with.")
    return data


def _put(data: bytes, offset: int, value: int) -> bytes:
    return data[:offset] + struct.pack("<I", value) + data[offset + 4:]


def _declared_later(data: bytes, index: int, by: int) -> bytes:
    """The file with a section declared to start `by` bytes later: read from the same block, so parsed the same."""
    s = _pe(data).sections[index]
    data = _put(data, s.get_file_offset() + 20, s.PointerToRawData + by)
    return _put(data, s.get_file_offset() + 16, s.SizeOfRawData - by)


def _crossing(case: str) -> bytes:
    """
    Two sections, one page each and adjacent in memory; the second is declared 0x1C0 bytes past the block it is read
    from. A table of the first, by `case`, is read on in that block.
    """
    e, start, declared = 0x80, 0x400, 0x15C0
    z = bytearray(0x2400)
    z[:2] = b"MZ"
    struct.pack_into("<I", z, 0x3C, e)
    z[e:e + 24] = b"PE\0\0" + struct.pack("<HHIIIHH", 0x14C, 2, 1, 0, 0, 0xE0, 0x102)
    struct.pack_into("<HBBIIIIII", z, e + 24, 0x10B, 14, 0, 512, 512, 0, 0x1000, 0x1000, 0x1000)
    struct.pack_into("<IIIHHHHHHIIIIHHIIIIII", z, e + 52, 0x400000, 0x1000, 0x200, 6, 0, 0, 0, 6, 0, 0, 0x3000, start, 0, 3,
                     0, 0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    for i, (raw, size, rva) in enumerate([(start, 0x1000, 0x1000), (declared, 0x2400 - declared, 0x2000)]):
        z[e + 0xF8 + 40 * i:e + 0x120 + 40 * i] = (
            b".s%d" % i).ljust(8, b"\0") + struct.pack("<IIII", 0x1000, rva, size, raw) + bytes(12) + struct.pack("<I", 0x60000020)

    def put(rva: int, data: bytes) -> None:
        z[rva - 0x1000 + start:rva - 0x1000 + start + len(data)] = data

    hint, table, first, second = 0x1140, 0x1100, 0x1160, 0x1180
    put(hint, b"\0\0Beep\0")
    put(table, struct.pack("<II", hint, 0))
    put(first, b"KERNEL32.dll\0")
    put(second, b"USER32.dll\0")
    one, two = (struct.pack("<IIIII", table, 0, 0, name, table) for name in (first, second))
    entry, at, size = 1, 0x1FEC, 20
    if case == "descriptor":  # the second library's descriptor
        put(at, one + two)
    elif case == "terminator":  # only the zero entry that ends the array
        put(at, one)
    elif case == "ends before":
        at, size = 0x1FD8, 4000
        put(at, one)
    elif case == "lookup":  # the second and third function
        at = 0x1200
        put(at, struct.pack("<IIIII", 0x1FFC, 0, 0, first, 0x1FFC))
        put(0x1FFC, struct.pack("<IIII", hint, hint, hint, 0))
    elif case == "hint":  # the string after a function's two-byte hint
        at = 0x1200
        put(at, struct.pack("<IIIII", 0x1220, 0, 0, first, 0x1220))
        put(0x1220, struct.pack("<II", 0x1FFE, 0))
        put(0x1FFE, b"\0\0Beep\0")
    elif case == "relocs":  # the second block
        entry, at, size = 5, 0x1FF4, 24
        put(at, struct.pack("<IIHH", 0x1000, 12, 0x3004, 0) * 2)
    elif case == "exports":  # a table the parser gives up on (an ordinal past the functions), its names in the block
        entry, at, size = 0, 0x1200, 40
        put(at, struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, first, 1, 1, 1, 0x1240, 0x2010, 0x1250))
        put(0x1240, struct.pack("<I", 0x1000))
        put(0x1250, struct.pack("<H", 9))
    elif case == "dynamic":  # the first entry of the dynamic relocation table, whose header ends the first section
        entry, at, size = 10, 0x1200, 0xA4
        layout = pefile.Structure(getattr(pefile.PE, "__IMAGE_LOAD_CONFIG_DIRECTORY_format__"))
        put(at, struct.pack("<I", layout.sizeof()))
        put(at + layout.get_field_relative_offset("DynamicValueRelocTableOffset"), struct.pack("<I", 0xFF8))
        put(at + layout.get_field_relative_offset("DynamicValueRelocTableSection"), struct.pack("<H", 1))
        put(0x1FF8, struct.pack("<IIII", 1, 8, 6, 0))
    else:
        raise ValueError(f"Unknown case {case!r}.")
    struct.pack_into("<II", z, e + 24 + 96 + 8 * entry, at, size)
    return bytes(z)


def _imports(data: bytes) -> list[tuple[bytes, int]]:
    return [(e.dll, len(e.imports)) for e in getattr(pefile.PE(data=data), "DIRECTORY_ENTRY_IMPORT", [])]


################################################################################
# plain_layout
################################################################################


class TestPlainLayout:

    def test_section_past_image(self, sample: bytes) -> None:
        pe = _pe(sample)
        s = pe.sections[0]
        assert not plain_layout(_pe(_put(sample, s.get_file_offset() + 8, pe.OPTIONAL_HEADER.SizeOfImage + 0x10000)))

    def test_image_larger_than_needed(self, sample: bytes) -> None:
        pe = _pe(sample)
        lo, _ = field_range(pe.OPTIONAL_HEADER, "SizeOfImage")
        assert not plain_layout(_pe(_put(sample, lo, pe.OPTIONAL_HEADER.SizeOfImage + 0x100000)))

    def test_section_raw_data_before_pe_header(self, sample: bytes) -> None:
        pe = _pe(sample)
        s = next((s for s in pe.sections if s.SizeOfRawData), None)
        if s is None:
            pytest.skip("No section with raw data.")
        assert not plain_layout(_pe(_put(sample, s.get_file_offset() + 20, 0)))

    def test_section_table_past_headers(self, sample: bytes) -> None:
        pe = _pe(sample)
        lo, _ = field_range(pe.OPTIONAL_HEADER, "SizeOfHeaders")
        end = pe.DOS_HEADER.e_lfanew + 24 + pe.FILE_HEADER.SizeOfOptionalHeader + 40 * pe.FILE_HEADER.NumberOfSections
        assert not plain_layout(_pe(_put(sample, lo, end - 8)))

    def test_gap_splits_data(self, sample: bytes) -> None:
        pe = _pe(sample)
        starts = section_data_starts(pe)
        first = next((s for s in pe.sections if s.SizeOfRawData and s.PointerToRawData == starts[0]), None) if starts else None
        if first is None or len(starts) < 2 or gap_splits_data(pe, starts[0]):
            pytest.skip("Needs two sections with data, past the section table.")
        # The first section's raw data now runs into the second's, mapped there or as slack: no gap goes between.
        inside = _put(sample, first.get_file_offset() + 16, starts[1] + 0x200 - starts[0])
        gap = b"\x00" * (pe.OPTIONAL_HEADER.FileAlignment or 0x200)
        for vsize in (starts[1] + 0x200 - starts[0], starts[1] - starts[0]):
            z = _put(inside, first.get_file_offset() + 8, vsize)
            assert gap_splits_data(_pe(z), starts[1])
            assert write_gap(z, False, gap, starts[1]) is None

    def test_added_section_in_cut_slack(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # A file cut inside the slack its last section declares: an added section lands in that slack, and stays in.
        pe = _pe(sample)
        last = max(pe.sections, key=lambda s: s.PointerToRawData + s.SizeOfRawData)
        if last.SizeOfRawData < 512 or last.PointerToRawData + last.SizeOfRawData > len(sample):
            pytest.skip("Needs a last section with data.")
        z = _put(sample, last.get_file_offset() + 16, len(sample) + 0x100000 - last.PointerToRawData)
        z = _put(z, last.get_file_offset() + 8, 16)
        if not plain_layout(_pe(z), image=True):
            pytest.skip("Outside the population.")
        for aligned in (True, False):
            new = written_add_section(z, b".pvu", b"\x02" * 700, DATA_CHARACTERISTICS, False, aligned=aligned)
            assert new is None or plain_layout(_pe(new), image=True)

    def test_gap_positions(self, sample: bytes) -> None:
        pe = _pe(sample)
        oh = pe.OPTIONAL_HEADER
        starts = section_data_starts(pe)
        fa = oh.FileAlignment or 0x200
        if not starts or oh.SectionAlignment < 0x1000:
            pytest.skip("Needs section data that can move.")
        for before in [None, *starts]:
            at = starts[0] if before is None else before
            written = write_gap(sample, False, b"\xcc" * fa, before)
            if gap_splits_data(pe, at):
                assert written is None
                continue
            assert written is not None and written.layout == {"at": at, "shift": fa}
            assert written.new[:at][section_table_end(pe):] == sample[:at][section_table_end(pe):]
            for old, new in zip(pe.sections, _pe(written.new).sections, strict=True):
                moved = fa if old.SizeOfRawData and old.PointerToRawData >= at else 0
                assert new.PointerToRawData == old.PointerToRawData + moved
        with pytest.raises(ValueError, match="No section's data"):
            write_gap(sample, False, b"\x00" * fa, starts[0] + 1)
        with pytest.raises(ValueError, match="no section position"):
            write_gap(sample, True, b"\x00" * fa, starts[0])

    def test_section_table_cut(self, sample: bytes) -> None:
        pe = _pe(sample)
        last = pe.sections[-1].get_file_offset()
        # The last header all zero: pefile stops before it. With only its name left, a rename would do the same.
        for header in (b"\x00" * 40, b".name".ljust(40, b"\x00")):
            z = sample[:last] + header + sample[last + 40:]
            assert section_table_cut(_pe(z))
            assert not plain_layout(_pe(z), image=True)
        assert not section_table_cut(pe)

    def test_misaligned_data(self, sample: bytes) -> None:
        pe = _pe(sample)
        s = next((s for s in pe.sections if s.SizeOfRawData), None)
        if s is None:
            pytest.skip("No section with raw data.")
        lo, _ = field_range(pe.OPTIONAL_HEADER, "FileAlignment")
        assert not misaligned_data(pe)
        edited = _put(sample, lo, 720)
        assert misaligned_data(_pe(edited))
        assert not plain_layout(_pe(edited), image=True)
        # A section that starts unaligned stays.
        z = _put(sample, s.get_file_offset() + 20, s.PointerToRawData + 10)
        assert not misaligned_data(_pe(z))

    def test_unaligned_section(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        pe = _pe(sample)
        content = bytes(range(256)) * 9
        z = sample + b"\x01" * (10 - len(sample) % 512 + 512)  # the file ends 10 bytes past a multiple of 512
        new = written_add_section(z, b".pvu", content, DATA_CHARACTERISTICS, False, aligned=False)
        if pe.OPTIONAL_HEADER.SectionAlignment < 0x1000 or new_section_slot(pe, z) is None:
            assert new is None
            return
        assert new is not None and new[len(z):].startswith(content)
        edited = pefile.PE(data=new)
        assert edited.sections[-1].PointerToRawData == len(z)
        assert plain_layout(edited, image=True)
        # A gap right before it: the program does not use the added section, so the edit works.
        gap = write_gap(new, False, b"\x00" * (pe.OPTIONAL_HEADER.FileAlignment or 0x200), len(z))
        assert (gap is None) == gap_splits_data(edited, len(z))
        with pytest.raises(ValueError, match="aligned section"):
            write_section(z, b".pvu", b"", 0, False, content_at_rva=lambda rva: content, aligned=False)

    def test_slack_before_unaligned_section(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # The last data cut to end 10 bytes past a multiple of 512, all but its first byte slack: the loader maps the
        # last 10 bytes of that slack for an unaligned section added there.
        pe = _pe(sample)
        last = max(pe.sections, key=lambda s: s.PointerToRawData + s.SizeOfRawData)
        end = last.PointerToRawData + last.SizeOfRawData - 502
        if last.SizeOfRawData < 1024 or end % 512 != 10 or end > len(sample):
            pytest.skip("Needs aligned data of 1,024 bytes at the end.")
        # Zeros in the slack: nothing the parser reads is left there to cut it.
        z = sample[:last.PointerToRawData + 1] + b"\x00" * (end - last.PointerToRawData - 1)
        z = _put(_put(z, last.get_file_offset() + 8, 1), last.get_file_offset() + 16, last.SizeOfRawData - 502)
        new = written_add_section(z, b".pvu", b"\x02" * 700, DATA_CHARACTERISTICS, False, aligned=False)
        if new is None:
            pytest.skip("No room for a section.")
        slack = [hi for _, hi in regions(pefile.PE(data=z), z, extractor.item_table(z))["slk"]]
        if not slack or max(slack) != end:
            pytest.skip("The slack does not reach the end of the data.")
        slack = [hi for lo, hi in regions(pefile.PE(data=new), new, extractor.item_table(new))["slk"] if lo < end]
        assert max(slack) == end - 10

    def test_overlay_inside_run(self, sample: bytes) -> None:
        pe = _pe(sample)
        ends = [s.PointerToRawData + s.SizeOfRawData for s in pe.sections if s.SizeOfRawData]
        slot = new_section_slot(pe, sample)
        if not ends or slot is None:
            pytest.skip("Needs a section with data, and room for a section header.")
        lo, _ = field_range(pe.FILE_HEADER, "NumberOfSections")
        n = pe.FILE_HEADER.NumberOfSections

        def with_empty_section(pointer: int) -> pefile.PE:
            header = b".empty\x00\x00" + struct.pack("<IIII", 1, slot[1], 0, pointer) + b"\x00" * 16
            z = sample[:slot[0]] + header + sample[slot[0] + 40:]
            return _pe(z[:lo] + struct.pack("<H", n + 1) + z[lo + 2:])

        # At the end of the data the overlay starts where the unclaimed run does; past it, inside the run.
        assert not overlay_inside_run(pe)
        assert not overlay_inside_run(with_empty_section(max(ends)))
        if max(ends) + 0x200 <= len(sample):
            assert overlay_inside_run(with_empty_section(max(ends) + 0x200))
            assert not plain_layout(with_empty_section(max(ends) + 0x200), image=True)
        # All the data inside the headers: the content would push header bytes into the body.
        lo_h, _ = field_range(pe.OPTIONAL_HEADER, "SizeOfHeaders")
        assert overlay_inside_run(_pe(_put(sample, lo_h, max(ends) + 0x200)))
        # pefile can drop a section that points past the file's end (`section_table_cut`): out either way.
        assert not plain_layout(with_empty_section(len(sample) + 0x10000), image=True)

    def test_size_wraps(self, sample: bytes) -> None:
        pe = _pe(sample)
        assert not size_wraps(pe)
        for name in ("SizeOfCode", "SizeOfInitializedData"):
            lo, _ = field_range(pe.OPTIONAL_HEADER, name)
            assert size_wraps(_pe(_put(sample, lo, 0xFFFFFE00)))
            assert not plain_layout(_pe(_put(sample, lo, 0xFFFFFE00)), image=True)

    def test_table_in_headers(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        pe = pefile.PE(data=sample)
        directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
        if len(directories) < 2 or pe.OPTIONAL_HEADER.SizeOfHeaders > pe.sections[0].VirtualAddress:
            pytest.skip("Needs an import entry, and headers mapped at their own offsets.")
        assert not table_in_headers(pe)
        # An export table that names one function by ordinal, over the directory entries (as in three certified files).
        at = directories[1].get_file_offset()
        z = _put(_put(sample, directories[0].get_file_offset(), at), directories[0].get_file_offset() + 4, 40)
        z = z[:at] + struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, at, 1, 1, 0, at + 20, 0, 0) + z[at + 40:]
        # Declared, but with nothing to read yet: out as well.
        empty = z[:at] + b"\x00" * 40 + z[at + 40:]
        assert table_in_headers(pefile.PE(data=empty))
        edited = pefile.PE(data=z)
        table = extractor.item_table(z)
        if not any(item.kind == "export" for item in table.items):
            pytest.skip("pefile reads no export from the edited table.")
        assert table_in_headers(edited)
        assert not precondition(edited, table, fill=True, image=True)

    def test_table_the_headers_can_reach(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # The load configuration at the headers' end, below the first section: one gap puts headers there.
        pe = pefile.PE(data=sample)
        oh = pe.OPTIONAL_HEADER
        directories, end = oh.DATA_DIRECTORY, oh.SizeOfHeaders
        if len(directories) < 11 or headers_reach(pe) <= end or end + 0x100 > len(sample):
            pytest.skip("Needs a load configuration entry, and room for the headers to grow.")
        assert not table_in_headers(pe)
        at = directories[10].get_file_offset()
        z = _put(_put(sample, at, end), at + 4, 0x100)
        edited = pefile.PE(data=z)
        assert any(r.rva == end for r in table_reads(edited))
        assert table_in_headers(edited)
        # At the first section's address it is read through the section, which the headers never reach.
        inside = _put(z, at, min(s.VirtualAddress for s in pe.sections))
        assert not table_in_headers(pefile.PE(data=inside))

    def test_table_before_data(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # An import table at the start of a section that is then declared to start 496 bytes later.
        w = write_import_libraries(sample, [(b"pvext.dll", [b"PvOne"])], False)
        if w is None or not precondition(pefile.PE(data=w.new), extractor.item_table(w.new), fill=True, image=True):
            pytest.skip("Needs room for a section, in the population.")
        z = _declared_later(w.new, -1, 496)
        assert _imports(z) == _imports(w.new)
        assert not table_before_data(pefile.PE(data=w.new))
        assert table_before_data(pefile.PE(data=z))
        assert not precondition(pefile.PE(data=z), extractor.item_table(z), fill=True, image=True)
        # Why: a gap right before the section takes the table away.
        gap = write_gap(z, False, b"\xa5" * (_pe(z).OPTIONAL_HEADER.FileAlignment or 512), _pe(z).sections[-1].PointerToRawData)
        assert gap is None or _imports(gap.new) != _imports(z)

    @pytest.mark.parametrize("entry", [0, 1, 5, 10])
    def test_table_before_data_by_address(self, sample: bytes, entry: int) -> None:
        content = b"\x00" * 1024
        w = write_section(sample, b".pvt", content, DATA_CHARACTERISTICS, False)
        if w is None or table_before_data(pefile.PE(data=sample)):
            pytest.skip("No room for a section.")
        z = _declared_later(w.new, -1, 400)
        # The directory's first byte decides: the last one before the declared start, and the first one after it.
        assert table_before_data(pefile.PE(data=_entry(z, entry, w.layout["rva"] + 399, 8)))
        assert not table_before_data(pefile.PE(data=_entry(z, entry, w.layout["rva"] + 400, 8)))
        assert not table_before_data(pefile.PE(data=_entry(w.new, entry, w.layout["rva"] + 399, 8)))

    def test_added_section_after_a_table_stays(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # The file ends unaligned, right after its import table: the block an unaligned section added there is read from
        # holds that table, which is still read through its own section.
        w = write_import_libraries(sample, [(b"pvext.dll", [b"PvOne"])], False)
        if w is None or w.new[w.layout["offset"]:] == b"":
            pytest.skip("No room for a section.")
        end = len(w.new.rstrip(b"\x00")) + 1
        s = _pe(w.new).sections[-1]
        z = _put(w.new[:end], s.get_file_offset() + 16, end - s.PointerToRawData)
        new = written_add_section(z, b".pvu", b"\x02" * 700, DATA_CHARACTERISTICS, False, aligned=False)
        if new is None or end % 512 == 0 or end // 512 * 512 > s.PointerToRawData + 512 * 8:
            pytest.skip("No room for a second section, or an aligned end.")
        assert _imports(new) == _imports(z)
        before, after = pefile.PE(data=z), pefile.PE(data=new)
        assert not table_before_data(after)
        for loose, fill in ((True, False), (True, True)):
            assert precondition(after, extractor.item_table(new), loose=loose, fill=fill, image=True) or not precondition(
                before, extractor.item_table(z), loose=loose, fill=fill, image=True)
        # Nor does the gap before the added section move that table.
        gap = write_gap(new, False, b"\xa5" * (_pe(new).OPTIONAL_HEADER.FileAlignment or 512), end)
        assert gap is None or _imports(gap.new) == _imports(z)

    @pytest.mark.parametrize("case", ["descriptor", "terminator", "lookup", "hint", "relocs", "exports", "dynamic"])
    def test_table_that_runs_into_the_block(self, extractor: PEFeatureExtractor, case: str) -> None:
        """
        A table that starts in one section and is read on in the bytes before the next section's declared start, or one
        the parser gave up on. The directory declares one entry only: what is read decides, not the declared size.
        """
        z = _crossing(case)
        assert table_before_data(pefile.PE(data=z))
        for loose, fill in ((True, False), (True, True)):
            assert not precondition(pefile.PE(data=z), extractor.item_table(z), loose=loose, fill=fill, image=True)
        # Read the same, with the next section declared where its block starts: nothing lies before it.
        s = _pe(z).sections[1]
        aligned = _put(z, s.get_file_offset() + 20, s.PointerToRawData // 512 * 512)
        assert not table_before_data(pefile.PE(data=aligned))
        assert precondition(pefile.PE(data=aligned), extractor.item_table(aligned), loose=True)

    def test_declared_size_alone_does_not_exclude(self) -> None:
        # A terminated table whose directory declares far more bytes than are read: an unaligned section added after it
        # must not take the file out of the population.
        z = _crossing("ends before")
        assert _imports(z) and not table_before_data(pefile.PE(data=z))

    def test_headers_reach_is_kept(self, sample: bytes) -> None:
        # The largest gap that `ext` accepts takes the headers exactly to their reach, and then none fits.
        pe = _pe(sample)
        fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
        room = headers_reach(pe) - pe.OPTIONAL_HEADER.SizeOfHeaders
        if room > 0:
            written = write_gap(sample, True, b"\x00" * room)
            assert written is not None
            assert _pe(written.new).OPTIONAL_HEADER.SizeOfHeaders == headers_reach(pe)
            assert headers_reach(_pe(written.new)) == headers_reach(pe)
        assert write_gap(sample, True, b"\x00" * (room + fa)) is None

    def test_image_admitted(self, sample: bytes) -> None:
        pe = _pe(sample)
        lo, _ = field_range(pe.OPTIONAL_HEADER, "SizeOfImage")
        z = _put(sample, lo, pe.OPTIONAL_HEADER.SizeOfImage + 0x100000)
        assert plain_layout(_pe(z), image=True)
        assert not plain_layout(_pe(z))
        # Below where the sections end, the file stays out: that write is still an escape.
        assert not plain_layout(_pe(_put(sample, lo, 0x1000)), image=True)

    def test_overlay_past_last_raw_data(self, sample: bytes) -> None:
        pe = _pe(sample)
        n = len(sample)
        ends = [s.PointerToRawData + s.SizeOfRawData for s in pe.sections if s.PointerToRawData + s.SizeOfRawData <= n]
        last = max(pe.sections, key=lambda s: s.PointerToRawData + s.SizeOfRawData)
        if last.PointerToRawData + last.SizeOfRawData != max(ends) or len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) < 3:
            pytest.skip("The furthest raw data is not a section's within the file.")
        # Point the (unused) third directory entry's extent past the last raw data, inside the file: pefile's own
        # overlay rule then starts the overlay there, which the layout clause excludes, monkeypatched back below. Under
        # the rule installed by `features` (LIEF's, R7), the overlay still starts after the last section, and the
        # file stays plain.
        z = sample + b"\x00" * 0x400
        entry = pe.OPTIONAL_HEADER.DATA_DIRECTORY[2]
        rva = last.VirtualAddress + max(last.SizeOfRawData - 0x10, 0)
        z = _put(_put(z, entry.get_file_offset(), rva), entry.get_file_offset() + 4, 0x200)
        assert _pe(z).get_overlay_data_start_offset() == max(ends)
        assert plain_layout(_pe(z)) == plain_layout(_pe(sample + b"\x00" * 0x400))
        with pytest.MonkeyPatch.context() as m:
            m.setattr(pefile.PE, "get_overlay_data_start_offset", features.PEFILE_OVERLAY_START)
            assert _pe(z).get_overlay_data_start_offset() > max(ends)
            assert not plain_layout(_pe(z))


################################################################################
# The item-stated operations, declared exactly
################################################################################


@pytest.fixture(scope="module")
def extractor() -> PEFeatureExtractor:
    return fix_quirks(PEFeatureExtractor())


def _check_exact(extractor: PEFeatureExtractor, p: Optional[Prediction]) -> None:
    """The declared prediction equals re-extraction of the written file on every modeled feature, or it is flagged."""
    if p is None or p.table is None:
        return
    modeled = ~np.array([n.startswith("pefilewarnings:") for n in extractor.feature_names])
    x = np.asarray(extractor.feature_vector(p.new))  # type: ignore[no-untyped-call]
    y = np.asarray(p.features(extractor.readouts))
    same = (x == y) | (np.isnan(x) & np.isnan(y))
    names = np.array(extractor.feature_names)
    assert same[modeled].all(), names[modeled & ~same][:10].tolist()


class TestDeclaredOperations:

    def test_section_entropy_is_declared(self, sample: bytes) -> None:
        """
        A gap before an unaligned section, and a new header in the block the first section is read from, move a section's
        entropy: the tables for complete files alone must say so, and nothing else about the sections may widen.
        """
        sums = SumsFeatureExtractor()
        added = written_add_section(sample + b"\x01" * 77, b".pvu", bytes(range(256)) * 4, DATA_CHARACTERISTICS, False,
                                    aligned=False)
        if added is None:
            pytest.skip("No room for a section.")
        vocabulary = Vocabulary()
        for data in (added, added + b"\x01" * 100):  # with an overlay, so that every kind the changes name is recorded
            vocabulary.add(sums.item_table(data))
        profiles, sizes = vocabulary.finish()
        declared = declared_changes(profiles, [False] * sizes["body_strings:regex"], strict=False, loose=True)
        ops = {op: declared[op] for op in ("sec", "ext", "shf", "hgr")}
        signs = directions(sums.readouts, ops, profiles, sizes)
        names = sums.feature_names
        free = ("section:entropy_hash", "section_split:entropy", "section:max_entropy")
        still = ("section:size_hash", "section_split:size", "section_split:vsize", "section_split:characteristics", "section:num_")
        entropy, fixed = ([i for i, n in enumerate(names) if n.startswith(p)] for p in (free, still))
        for op in ops:
            assert all(signs[op][i] == frozenset("+-") for i in entropy)
        for op in ("ext", "shf", "hgr"):
            assert not any(signs[op][i] for i in fixed)
        pe = _pe(added)
        gap = bytes(range(256)) * ((pe.OPTIONAL_HEADER.FileAlignment or 512) // 256)
        w = write_gap(added, False, gap, pe.sections[-1].PointerToRawData)
        if w is None or pe.sections[-1].PointerToRawData % 512 == 0:
            pytest.skip("The gap does not apply.")
        a, b = (np.asarray(sums.feature_vector(f)) for f in (added, w.new))  # type: ignore[no-untyped-call]
        moved = {i for i in np.flatnonzero(a != b).tolist() if names[i].startswith(free + still)}
        assert moved and moved <= set(entropy)

    def test_header_overwrites_declare_section_entropy(self, sample: bytes) -> None:
        """
        A section can be read from a block that holds header fields, so overwriting them can move its entropy. Every
        file's changes say so, whether or not its own headers lie in such a block.
        """
        sums = SumsFeatureExtractor()
        table = sums.item_table(sample)
        changes = file_region_changes(pefile.PE(data=sample), sample, table)
        written = [op for op in HEADER_OVERWRITES if regions(pefile.PE(data=sample), sample, table)[op]]
        assert {"hdr", "chk", "ren"} <= set(written)
        for op in written:
            assert set(SECTION_ENTROPY) <= changes[op]
        vocabulary = Vocabulary()
        vocabulary.add(table)
        profiles, sizes = vocabulary.finish()
        signs = directions(sums.readouts, {op: sorted(changes[op], key=repr) for op in written}, profiles, sizes)
        names = sums.feature_names
        for op in written:
            for i, n in enumerate(names):
                if n.startswith(("section:entropy_hash", "section_split:entropy", "section:max_entropy")):
                    assert signs[op][i] == frozenset("+-"), (op, n)
                if op != "ren" and n.startswith(("section:size_hash", "section_split:size", "section:num_")):
                    assert not signs[op][i], (op, n)

    @pytest.mark.parametrize("aligned", [True, False])
    @pytest.mark.parametrize("before_overlay", [False, True])
    @pytest.mark.parametrize("name,content,characteristics", [
        (b".pv0", bytes(range(256)) * 16, DATA_CHARACTERISTICS),
        (b"", b"printable text " * 40, 0x60000020),
    ])
    def test_add_section(self, extractor: PEFeatureExtractor, sample: bytes, name: bytes, content: bytes,
                         characteristics: int, before_overlay: bool, aligned: bool) -> None:
        # Not a multiple of 512, so that an unaligned section is one.
        sample += b"\x01" * 77
        table = extractor.item_table(sample)
        p = predict_add_section(extractor, table, sample, name, content, characteristics, before_overlay, aligned)
        written = write_section(sample, name, content, characteristics, before_overlay, aligned=aligned)
        if p is not None:
            assert written is not None and p.new == written.new
        _check_exact(extractor, p)

    @pytest.mark.parametrize("library,functions", [(b"pvext.dll", [b"PvOne", b"PvTwo"]), (b"pvempty.dll", [])])
    def test_add_imports(self, extractor: PEFeatureExtractor, sample: bytes, library: bytes, functions: list[bytes]) -> None:
        _check_exact(extractor, predict_add_imports(extractor, extractor.item_table(sample), sample, library, functions, False))

    @pytest.mark.parametrize("libraries", [
        [(b"pvext.dll", [b"PvOne"]), (b"pvtwo.dll", [b"PvA", b"PvB"])],
        # A library the file very likely already imports (merge), a descriptor with no functions (skipped), and a novel.
        [(b"KERNEL32.dll", [b"Sleep", b"GetTickCount"]), (b"pvempty.dll", []), (b"pvnovel.dll", [b"Only"])],
    ])
    def test_add_import_libraries(self, extractor: PEFeatureExtractor, sample: bytes,
                                  libraries: list[tuple[bytes, list[bytes]]]) -> None:
        _check_exact(extractor, predict_add_import_libraries(extractor, extractor.item_table(sample), sample, libraries, False))

    @pytest.mark.parametrize("at_pe_header", [True, False])
    @pytest.mark.parametrize("fill", [b"\x00", b"A"])
    def test_insert_gap(self, extractor: PEFeatureExtractor, sample: bytes, at_pe_header: bool, fill: bytes) -> None:
        fa = _pe(sample).OPTIONAL_HEADER.FileAlignment or 0x200
        _check_exact(extractor, predict_insert_gap(extractor, extractor.item_table(sample), sample, at_pe_header, fill * fa))

    @pytest.mark.parametrize("fill", [b"\x00", b"A"])
    def test_header_growth(self, extractor: PEFeatureExtractor, sample: bytes, fill: bytes) -> None:
        fa = _pe(sample).OPTIONAL_HEADER.FileAlignment or 0x200
        _check_exact(extractor, predict_header_growth(extractor, extractor.item_table(sample), sample, fill * fa))

    @pytest.mark.parametrize("name", [b"", b".data", b"\xff\xfe.x"])
    def test_rename(self, extractor: PEFeatureExtractor, sample: bytes, name: bytes) -> None:
        _check_exact(extractor, predict_rename(extractor, extractor.item_table(sample), sample, 0, name))

    @pytest.mark.parametrize("index", [DEBUG_ENTRY, SECURITY_ENTRY])
    def test_zero_entry(self, extractor: PEFeatureExtractor, sample: bytes, index: int) -> None:
        _check_exact(extractor, predict_zero_entry(extractor, extractor.item_table(sample), sample, index))


################################################################################
# The same operations, written only
################################################################################


def _new(p: Optional[Prediction]) -> Optional[bytes]:
    return None if p is None else p.new


class TestWrittenOnly:
    """Each `written_*` returns the file its `predict_*` writes, and None exactly where the prediction is None."""

    @pytest.mark.parametrize("before_overlay", [False, True])
    def test_add_section(self, extractor: PEFeatureExtractor, sample: bytes, before_overlay: bool) -> None:
        name, content = b".pv0", bytes(range(256)) * 16
        p = predict_add_section(extractor, extractor.item_table(sample), sample, name, content, DATA_CHARACTERISTICS,
                                before_overlay)
        assert written_add_section(sample, name, content, DATA_CHARACTERISTICS, before_overlay) == _new(p)

    @pytest.mark.parametrize("library,functions", [(b"pvext.dll", [b"PvOne", b"PvTwo"]), (b"pvempty.dll", [])])
    def test_add_imports(self, extractor: PEFeatureExtractor, sample: bytes, library: bytes, functions: list[bytes]) -> None:
        p = predict_add_imports(extractor, extractor.item_table(sample), sample, library, functions, False)
        assert written_add_imports(sample, library, functions, False) == _new(p)

    def test_add_import_libraries(self, extractor: PEFeatureExtractor, sample: bytes) -> None:
        libs = [(b"pvext.dll", [b"PvOne"]), (b"pvtwo.dll", [b"PvA", b"PvB"])]
        p = predict_add_import_libraries(extractor, extractor.item_table(sample), sample, libs, False)
        assert written_add_import_libraries(sample, libs, False) == _new(p)

    @pytest.mark.parametrize("index,name", [(0, b".data"), (0, b""), (99, b".x")])
    def test_rename(self, extractor: PEFeatureExtractor, sample: bytes, index: int, name: bytes) -> None:
        p = predict_rename(extractor, extractor.item_table(sample), sample, index, name)
        assert written_rename(sample, index, name) == _new(p)

    @pytest.mark.parametrize("index", [DEBUG_ENTRY, SECURITY_ENTRY])
    def test_zero_entry(self, extractor: PEFeatureExtractor, sample: bytes, index: int) -> None:
        p = predict_zero_entry(extractor, extractor.item_table(sample), sample, index)
        assert written_zero_entry(sample, index) == _new(p)


################################################################################
# Header growth
################################################################################


class TestHeaderGrowth:

    @staticmethod
    def _grown(sample: bytes, slots: int) -> tuple[pefile.PE, bytes, int]:
        """The file with the headers grown by enough FileAlignment units for `slots` section headers (skip if not)."""
        pe = _pe(sample)
        fa = pe.OPTIONAL_HEADER.FileAlignment or 0x200
        k = -(-40 * slots // fa) * fa
        written = write_header_growth(sample, b"\x00" * k)
        if written is None:
            pytest.skip("The headers cannot grow on this file.")
        return pe, written.new, k

    def test_layout(self, sample: bytes) -> None:
        pe, z, k = self._grown(sample, 1)
        new = _pe(z)
        at = pe.OPTIONAL_HEADER.SizeOfHeaders
        assert new.OPTIONAL_HEADER.SizeOfHeaders == at + k
        assert new.OPTIONAL_HEADER.SizeOfHeaders <= min(s.VirtualAddress for s in new.sections)
        for s, t in zip(pe.sections, new.sections, strict=True):
            assert t.PointerToRawData == s.PointerToRawData + (k if s.SizeOfRawData else 0)
            assert t.get_data() == s.get_data()
        assert z[at + k:] == sample[at:]
        assert z[at:at + k] == b"\x00" * k

    def test_makes_room(self, sample: bytes) -> None:
        """Thirty section headers fit after the growth, one after another, when the headers past the table are free."""
        pe, z, _ = self._grown(sample, 30)
        end = pe.DOS_HEADER.e_lfanew + 24 + pe.FILE_HEADER.SizeOfOptionalHeader + 40 * pe.FILE_HEADER.NumberOfSections
        if any(sample[end:pe.OPTIONAL_HEADER.SizeOfHeaders]):
            pytest.skip("The headers past the section table hold data.")
        for _ in range(30):
            new = _pe(z)
            slot = new_section_slot(new, z)
            assert slot is not None
            n = new.FILE_HEADER.NumberOfSections + 1
            header = b".pv\x00\x00\x00\x00\x00" + b"\x00" * 32
            z = z[:slot[0]] + header + z[slot[0] + 40:]
            offset = new.FILE_HEADER.get_file_offset() + 2
            z = z[:offset] + struct.pack("<H", n) + z[offset + 2:]

    @pytest.mark.parametrize("fill", [b"\x00", b"A"])
    def test_sums_exact(self, sample: bytes, fill: bytes) -> None:
        extractor = SumsFeatureExtractor()
        fa = _pe(sample).OPTIONAL_HEADER.FileAlignment or 0x200
        _check_exact(extractor, predict_header_growth(extractor, extractor.item_table(sample), sample, fill * fa))


################################################################################
# Imports from several libraries, header room (GAMMA through our writers)
################################################################################


class TestImportLibraries:

    def test_one_library_is_import_table(self) -> None:
        for thunk in ("<I", "<Q"):
            old = [b"\x01" * 20, b"\x02" * 20]
            fs = [b"MessageBoxA", b"GetDC", b"X"]
            assert import_table_libraries(old, [(b"user32.dll", fs)], thunk, 0x5000) == \
                import_table(old, b"user32.dll", fs, thunk, 0x5000)

    def test_parses(self, sample: bytes) -> None:
        """pefile reads every existing descriptor and both new ones, with their functions."""
        before = pefile.PE(data=sample)
        libs = [(b"kernel32.dll", [b"GetTickCount", b"Sleep"]), (b"pvtest.dll", [b"F"])]
        written = write_import_libraries(sample, libs, before_overlay=False)
        if written is None:
            pytest.skip("No room for a section header.")
        after = pefile.PE(data=written.new)
        old = [(e.dll, [f.name for f in e.imports]) for e in getattr(before, "DIRECTORY_ENTRY_IMPORT", [])]
        new = [(e.dll, [f.name for f in e.imports]) for e in after.DIRECTORY_ENTRY_IMPORT]
        assert new == old + [(name, fs) for name, fs in libs]

    def test_needs_a_library(self, sample: bytes) -> None:
        with pytest.raises(ValueError):
            write_import_libraries(sample, [], before_overlay=False)


class TestRoom:

    def test_slots_match_new_section_slot(self, sample: bytes) -> None:
        """section_slots counts the headers write_section can add, one after another."""
        n = section_slots(sample, 8)
        z = sample
        for _ in range(n):
            written = write_section(z, b".pv", b"", 0, before_overlay=False)
            assert written is not None
            z = written.new
        assert (write_section(z, b".pv", b"", 0, before_overlay=False) is None) == (n < 8)

    def test_growth_is_smallest(self, sample: bytes) -> None:
        need = section_slots(sample, 80) + 1
        grown = grow_headers_for(sample, need)
        if grown is None:
            pytest.skip("The headers cannot grow enough on this file.")
        assert section_slots(grown.new, need) >= need
        fa = _pe(sample).OPTIONAL_HEADER.FileAlignment or 0x200
        k = grown.layout["shift"]
        if k > fa:
            smaller = write_header_growth(sample, b"\x00" * (k - fa))
            assert smaller is None or section_slots(smaller.new, need) < need

    def test_need_positive(self, sample: bytes) -> None:
        with pytest.raises(ValueError):
            grow_headers_for(sample, 0)


################################################################################
# The overwrites of unused data
################################################################################


def _entry(z: bytes, index: int, address: int, size: int) -> bytes:
    lo = _pe(z).OPTIONAL_HEADER.DATA_DIRECTORY[index].get_file_offset()
    return z[:lo] + struct.pack("<II", address, size) + z[lo + 8:]


def _overwrite(z: bytes, ranges: tuple[tuple[int, int], ...], seed: int = 0) -> bytes:
    rng = np.random.default_rng(seed)
    b = bytearray(z)
    for lo, hi in ranges:
        b[lo:hi] = rng.integers(0, 256, hi - lo, dtype=np.uint8).tobytes()
    return bytes(b)


def _with_debug_record(sample: bytes, offset: int, rva: int, size: int) -> Optional[bytes]:
    """The sample with an added section that holds one debug entry (of an unknown type), located by the debug entry."""
    entry = b"\x00" * 12 + struct.pack("<IIII", 99, size, rva, offset)
    w = write_section(sample, b".dbg", entry, DATA_CHARACTERISTICS, False)
    return None if w is None else _entry(w.new, DEBUG_ENTRY, w.layout["rva"], len(entry))


class TestUnusedData:
    def test_cut(self) -> None:
        rng = np.random.default_rng(0)
        for _ in range(500):
            ranges, holes = ([(int(a), int(a + n)) for a, n in zip(rng.integers(0, 40, k), rng.integers(1, 12, k), strict=True)]
                             for k in (3, int(rng.integers(0, 7))))
            hole = {i for a, b in holes for i in range(a, b)}
            pieces = cut(ranges, holes)
            assert sorted(i for a, b in pieces for i in range(a, b)) == sorted(i for a, b in ranges for i in range(a, b) if i not in hole)
            assert all(b > a for a, b in pieces)

    def test_debug_data_by_offset_and_address(self, sample: bytes) -> None:
        n = len(sample)
        first = next((s for s in _pe(sample).sections if min(s.SizeOfRawData, s.Misc_VirtualSize) >= 64), None)
        if first is None:
            pytest.skip("Needs a section with data.")
        z = _with_debug_record(sample, n - 16, first.VirtualAddress + 8, 16)
        if z is None:
            pytest.skip("No room for a section.")
        at = first.PointerToRawData + 8
        assert debug_data(_pe(z), z) == sorted({(at, at + 16), (n - 16, n)})
        # Clipped to the file, and nothing without an entry.
        cut_ = _with_debug_record(sample, 0x7FFFFFF0, 0, 0x1000)
        assert cut_ is not None and debug_data(_pe(cut_), cut_) == []
        gone = _entry(z, DEBUG_ENTRY, 0, 0)
        assert debug_data(_pe(gone), gone) == []

    def test_forged_record_over_the_file(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # A forged record that covers the whole file makes the code writable, but never the headers or a parsed table:
        # the population and the region stay as they are, and nothing but content changes.
        z = _with_debug_record(sample, 1, 0, len(sample))
        if z is None:
            pytest.skip("No room for a section.")
        pe, table = pefile.PE(data=z), extractor.item_table(z)
        region = regions(pe, z, table)["dbg"]
        assert region and min(lo for lo, _ in region) >= pe.OPTIONAL_HEADER.SizeOfHeaders
        new = _overwrite(z, region)
        edited, after = pefile.PE(data=new), extractor.item_table(new)
        assert regions(edited, new, after)["dbg"] == region
        assert precondition(edited, after, fill=True, image=True) == precondition(pe, table, fill=True, image=True)
        parsed = [i for i, name in enumerate(extractor.feature_names)
                  if name.startswith(("header:", "imports:", "exports:", "datadirectories:", "richheader:"))]
        a, b = (np.asarray(extractor.feature_vector(f)) for f in (z, new))  # type: ignore[no-untyped-call]
        assert np.array_equal(a[parsed], b[parsed])

    def test_certificate(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # At the end of the file: written as far as it lies in the file. Over section data: nothing.
        n = len(sample)
        z = _entry(sample + b"\x01" * 64, SECURITY_ENTRY, n, 1000)
        assert regions(pefile.PE(data=z), z, extractor.item_table(z))["crt"] == ((n, n + 64),)
        z = _entry(sample, SECURITY_ENTRY, n + 8, 64)
        assert regions(pefile.PE(data=z), z, extractor.item_table(z))["crt"] == ()
        data = [s for s in _pe(sample).sections if min(s.SizeOfRawData, s.Misc_VirtualSize) >= 64 and s.PointerToRawData]
        z = _entry(sample, SECURITY_ENTRY, data[0].PointerToRawData, data[0].SizeOfRawData)  # its slack included
        assert regions(pefile.PE(data=z), z, extractor.item_table(z))["crt"] == ()

    def test_gap(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # Bytes inserted before a later section are a gap; the overlay is none until a section follows it.
        overlay = _entry(sample, SECURITY_ENTRY, 0, 0) + b"\x05" * 700
        before = regions(pefile.PE(data=overlay), overlay, extractor.item_table(overlay))["gap"]
        assert all(hi < len(overlay) for _, hi in before)
        w = write_section(overlay, b".pvu", b"\x02" * 512, DATA_CHARACTERISTICS, False)
        if w is None:
            pytest.skip("No room for a section.")
        after = regions(pefile.PE(data=w.new), w.new, extractor.item_table(w.new))["gap"]
        assert any(lo <= len(overlay) - 700 and hi >= len(overlay) for lo, hi in after)

    def test_body_changes_are_declared(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # Whatever the file holds there, for an extractor with the body sums; the other one has no such kinds.
        z = _entry(sample + b"\x01" * 64, SECURITY_ENTRY, len(sample), 64)
        pe, sums = pefile.PE(data=z), SumsFeatureExtractor()
        table, plain = sums.item_table(z), extractor.item_table(z)
        changes, without = file_region_changes(pe, z, table), file_region_changes(pe, z, plain)
        region = regions(pe, z, table)
        for op in UNUSED_OPS:
            assert (set(UNUSED_BODY_CHANGES) <= changes[op]) == bool(region[op])
            assert not any(c.kind.startswith("body_") for c in without[op])
        assert set(UNUSED_BODY_CHANGES) <= changes["crt"]


################################################################################
# Code-level edits (`cod`, `rel`)
################################################################################


class TestCode:

    def test_region(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # Only executable sections' data, and none of the bytes the parser reads for a table.
        pe = pefile.PE(data=sample)
        region = regions(pe, sample, extractor.item_table(sample))["cod"]
        code = [(s.PointerToRawData // 512 * 512, s.PointerToRawData + s.SizeOfRawData) for s in pe.sections
                if s.Characteristics & EXECUTABLE]
        read = [(r.offset, r.offset + r.size) for r in table_reads(pe) if r.offset is not None and r.size]
        for lo, hi in region:
            assert any(a <= lo and hi <= b for a, b in code)
            assert not any(a < hi and lo < b for a, b in read)

    def test_overwrite_moves_only_content(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        pe, table = pefile.PE(data=sample), extractor.item_table(sample)
        new = _overwrite(sample, regions(pe, sample, table)["cod"])
        a, b = (np.asarray(extractor.feature_vector(f)) for f in (sample, new))  # type: ignore[no-untyped-call]
        moved = {extractor.feature_names[i].split(":")[0] for i in np.where((a != b) & ~(np.isnan(a) & np.isnan(b)))[0]}
        assert moved <= {"general", "histogram", "byteentropy", "strings", "section", "pefilewarnings"}
        after = extractor.item_table(new)
        assert precondition(pefile.PE(data=new), after, fill=True, image=True) == precondition(pe, table, fill=True, image=True)

    def test_changes_are_declared(self, sample: bytes) -> None:
        pe, table = pefile.PE(data=sample), SumsFeatureExtractor().item_table(sample)
        changes = file_region_changes(pe, sample, table)["cod"]
        declared = {*UNUSED_BODY_CHANGES, *(c for c in CODE_SECTION_CHANGES if c.families and c.families <= set(table.families))}
        assert (declared <= changes) == bool(regions(pe, sample, table)["cod"])


class TestRelocations:

    @staticmethod
    def _read(z: bytes) -> list[int]:
        """The addresses the parser relocates."""
        return sorted(e.rva for b in getattr(pefile.PE(data=z), "DIRECTORY_ENTRY_BASERELOC", []) for e in b.entries if e.type)

    @staticmethod
    def _blocks(sample: bytes) -> list[tuple[int, list[int]]]:
        blocks = relocation_blocks(pefile.PE(data=sample), sample)
        if not blocks:
            pytest.skip("No relocations.")
        return blocks

    def test_round_trip(self, sample: bytes) -> None:
        # Written back as it is, the table relocates the same addresses.
        edits = write_relocations(sample, self._blocks(sample))
        assert edits is not None
        z = sample
        for e in edits:
            z = e.apply(z)
        assert self._read(z) == self._read(sample)

    def test_shorter_table(self, sample: bytes) -> None:
        # The size falls to the new table's, and the parser reads the new table alone.
        blocks = self._blocks(sample)[:1]
        edits = write_relocations(sample, blocks)
        assert edits is not None
        z = sample
        for e in edits:
            z = e.apply(z)
        assert len(z) == len(sample)
        assert pefile.PE(data=z).OPTIONAL_HEADER.DATA_DIRECTORY[RELOC_ENTRY].Size == len(relocation_table(blocks))
        assert self._read(z) == sorted(p + (w & 0xFFF) for p, ws in blocks for w in ws if w >> 12)

    def test_no_room(self, sample: bytes) -> None:
        blocks = self._blocks(sample)
        assert write_relocations(sample, blocks * (len(sample) // len(relocation_table(blocks)) + 1)) is None

    def test_zeros_of_another_directory(self, sample: bytes) -> None:
        # The zeros after the table are free only while no other directory holds them (a packed file's import table
        # starts there, with zeros).
        blocks = self._blocks(sample)
        page, entries = blocks[0]
        longer = [(page, [*entries, 0, 0, 0, 0]), *blocks[1:]]
        pe = pefile.PE(data=sample)
        directories = pe.OPTIONAL_HEADER.DATA_DIRECTORY
        reloc = directories[RELOC_ENTRY]
        if len(relocation_table(longer)) <= reloc.Size or write_relocations(sample, longer) is None:
            pytest.skip("The longer table does not grow into free zeros.")
        lo = directories[DEBUG_ENTRY].get_file_offset()
        taken = sample[:lo] + struct.pack("<II", reloc.VirtualAddress + reloc.Size, 4) + sample[lo + 8:]
        assert write_relocations(taken, longer) is None
        assert write_relocations(taken, blocks) is not None

    def test_moved_table(self, sample: bytes) -> None:
        # In a section of its own the table may grow; entries that relocate nothing change its size alone.
        blocks = self._blocks(sample)
        page, entries = blocks[0]
        z = move_relocations(sample, [(page, [*entries, 0, 0, 0, 0]), *blocks[1:]])
        if z is None:
            pytest.skip("No room for a section.")
        old, new = (pefile.PE(data=f).OPTIONAL_HEADER.DATA_DIRECTORY[RELOC_ENTRY] for f in (sample, z))
        assert new.VirtualAddress > old.VirtualAddress
        assert self._read(z) == self._read(sample)

    def test_entry_in_no_section(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # A block may name a page between or past the sections: the edits are still built, and all parse.
        blocks = self._blocks(sample)
        pe = pefile.PE(data=sample)
        beyond = (max(s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData) for s in pe.sections) + 0xFFF) & ~0xFFF
        size = pe.OPTIONAL_HEADER.SizeOfImage
        z = _put(sample, field_range(pe.OPTIONAL_HEADER, "SizeOfImage")[0], size + 0x10000)
        d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[RELOC_ENTRY]
        z = _put(z, pe.get_offset_from_rva(d.VirtualAddress), beyond + 0x1000)
        assert relocation_blocks(pefile.PE(data=z), z)[0] == (beyond + 0x1000, blocks[0][1])
        made = code_instances(z, pefile.PE(data=z), extractor.item_table(z), np.random.default_rng(0))
        assert all(pefile.PE(data=new) for _, _, new, _, _ in made if new is not None)

    def test_slack_stays_in_the_image(self, sample: bytes, extractor: PEFeatureExtractor) -> None:
        # Slack in the last section, and an image that ends where the sections do: no virtual size passes its end.
        pe = pefile.PE(data=sample)
        s = max(pe.sections, key=lambda t: t.VirtualAddress)
        z = _put(sample, field_range(s, "Characteristics")[0], s.Characteristics | 0x20000020)
        z = _put(z, field_range(s, "Misc_VirtualSize")[0], max(s.SizeOfRawData - 64, 1))
        for t in pe.sections:
            if t.VirtualAddress != s.VirtualAddress:
                z = _put(z, field_range(t, "Characteristics")[0], t.Characteristics & ~0x20000020)
        end = s.VirtualAddress + max(s.SizeOfRawData - 64, 1)
        made = []
        for size in (end, end + 64, end + 0x10000):
            y = _put(z, field_range(pe.OPTIONAL_HEADER, "SizeOfImage")[0], size)
            edits = code_instances(y, pefile.PE(data=y), extractor.item_table(y), np.random.default_rng(0))
            made.append(any(label == "slack" for _, label, _, _, _ in edits))
        # The slack may hold something parsed, which the edit leaves alone: then no image has it.
        assert not made[0] and made[1] == made[2]

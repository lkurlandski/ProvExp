"""
Tests for the parser fix of provexp.featuresets.ember2024.features (`mapped_data`, `mapped_string`, `mapped_offset`) and
the record of the parser's reads (`table_reads`): the three rules, and the clauses and overwrites that rest on the record.
Small generated files; the two real files that broke the direction table are read from tests/data/parser (real malware,
never committed), and those tests are skipped without them.
"""

import struct
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pefile
import pytest

from provexp.featuresets.ember2024 import features
from provexp.featuresets.ember2024.catalogue import (
    DATA_CHARACTERISTICS,
    declared_changes,
    kept_table_cut,
    precondition,
    predict_add_section,
    regions,
    relocations_stop_at_image,
    table_before_data,
    table_in_headers,
    table_past_sections,
    write_gap,
    write_section,
)
from provexp.featuresets.ember2024.features import PEFeatureExtractor, fix_quirks, table_reads
from provexp.featuresets.ember2024.population import clauses
from provexp.featuresets.ember2024.sums import SumsExportsFeatureExtractor
from provexp.reach import ByteEdit, Prediction, Vocabulary, directions, predict

PARSER_FILES = Path(__file__).parent / "data" / "parser"

EXPORTS, IMPORTS, RELOCS, LOAD_CONFIG = 0, 1, 5, 10
STUB, HEADERS = 0x100, 0x400  # where the generated files' PE header starts, and SizeOfHeaders
OPTIONAL = STUB + 24


################################################################################
# Generated files
################################################################################


def _file(sections: list[tuple[int, int, int]], tables: dict[int, tuple[int, int]], data: dict[int, bytes]) -> bytes:
    """
    A 32-bit file.

    Args:
        sections: (raw offset, raw size, address) of each; the virtual size is the raw size, at most a page.
        tables: Data directory entries: index to (address, size).
        data: Bytes by file offset.
    """
    z = bytearray(max(offset + size for offset, size, _ in sections))
    z[:2] = b"MZ"
    struct.pack_into("<I", z, 0x3C, STUB)
    z[STUB:OPTIONAL] = b"PE\0\0" + struct.pack("<HHIIIHH", 0x14C, len(sections), 1, 0, 0, 0xE0, 0x102)
    image = max(address for _, _, address in sections) + 0x1000
    struct.pack_into("<HBBIIIIII", z, OPTIONAL, 0x10B, 14, 0, 512, 512, 0, sections[0][2], 0x1000, 0x1000)
    struct.pack_into("<IIIHHHHHHIIIIHHIIIIII", z, OPTIONAL + 28, 0x400000, 0x1000, 0x200, 6, 0, 0, 0, 6, 0, 0, image,
                     HEADERS, 0, 3, 0, 0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    for index, entry in tables.items():
        struct.pack_into("<II", z, OPTIONAL + 96 + 8 * index, *entry)
    for i, (offset, size, address) in enumerate(sections):
        header = (b".s%d" % i).ljust(8, b"\0") + struct.pack("<IIII", min(size, 0x1000), address, size, offset)
        z[OPTIONAL + 0xE0 + 40 * i:OPTIONAL + 0x108 + 40 * i] = header + bytes(12) + struct.pack("<I", 0x60000020)
    for offset, content in data.items():
        z[offset:offset + len(content)] = content
    return bytes(z)


def _imports(z: bytes) -> list[tuple[bytes, int]]:
    return [(e.dll, len(e.imports)) for e in getattr(pefile.PE(data=z), "DIRECTORY_ENTRY_IMPORT", [])]


def _exports(z: bytes) -> list[tuple[Optional[bytes], int]]:
    symbols = getattr(getattr(pefile.PE(data=z), "DIRECTORY_ENTRY_EXPORT", None), "symbols", [])
    return [(s.name, s.ordinal) for s in symbols]


def _gap(z: bytes, size: int = 0x200, byte: bytes = b"\xa5") -> bytes:
    written = write_gap(z, False, (byte * size)[:size])
    assert written is not None
    return written.new


def _with_pefile(monkeypatch: pytest.MonkeyPatch) -> None:
    """pefile's own reads, to check that a test's file shows the fault without the fix."""
    for name, read in features.PEFILE_READS.items():
        monkeypatch.setattr(pefile.PE, name, read)


def _far_name() -> bytes:
    """One imported function, its library's name at an address between two sections, where the file holds a name."""
    descriptor = struct.pack("<IIIII", 0x1100, 0, 0, 0x2010, 0x1100)
    return _file([(0x400, 0x1000, 0x1000), (0x1400, 0x1000, 0x4000)], {IMPORTS: (0x1000, 40)},
                 {0x400: descriptor, 0x500: struct.pack("<II", 0x1200, 0), 0x600: b"\0\0Beep\0", 0x2010: b"USER32.dll\0"})


def _long_section() -> bytes:
    """An export table whose array of functions starts in the first section and ends past the second one's address."""
    directory = struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, 0x1200, 1, 8, 0, 0x1FF0, 0x1200, 0x1200)
    return _file([(0x400, 0x2000, 0x1000), (0x2400, 0x1000, 0x2000)], {EXPORTS: (0x1000, 40)},
                 {0x400: directory, 0x600: b"lib.dll\0", 0x13F0: struct.pack("<8I", *range(0x1300, 0x1308))})


def _stub_name(name: bytes, second: int = 1) -> bytes:
    """
    Two named exports; the first name lies in the DOS stub, and the second has the ordinal `second` (of three). A junk
    name ends pefile's loop over the names, which goes on to the functions. With a valid one it reads the second, and if
    that one's ordinal is damaged, it drops the directory.
    """
    directory = struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, 0x1200, 1, 3, 2, 0x1100, 0x1140, 0x1180)
    return _file([(0x400, 0x1000, 0x1000)], {EXPORTS: (0x1000, 40)},
                 {0x400: directory, 0x600: b"lib.dll\0", 0x500: struct.pack("<3I", 0x1300, 0x1310, 0x1320),
                  0x540: struct.pack("<II", 0x80, 0x1210), 0x580: struct.pack("<HH", 0, second), 0x610: b"Second\0",
                  0x80: name + b"\0"})


################################################################################
# The three rules
################################################################################


class TestMappedReads:

    def test_installed(self) -> None:
        assert pefile.__version__ == features.PEFILE_VERSION
        assert set(features.MAPPED_READS) == set(features.PEFILE_READS)
        for name, read in features.MAPPED_READS.items():
            assert getattr(pefile.PE, name) is read
            assert features.PEFILE_READS[name] is not read

    def test_address_in_no_section(self, monkeypatch: pytest.MonkeyPatch) -> None:
        z = _far_name()
        pe = pefile.PE(data=z)
        for read in (pe.get_data, pe.get_offset_from_rva):
            with pytest.raises(pefile.PEFormatError):
                read(0x2010)
        assert pe.get_string_at_rva(0x2010) == b""
        # The library has no name, and pefile drops it, as it does for a name past the end of the file.
        assert _imports(z) == _imports(_gap(z)) == []
        # pefile reads the file at that offset, so a gap takes the name away.
        _with_pefile(monkeypatch)
        assert _imports(z) == [(b"USER32.dll", 1)] != _imports(_gap(z))

    def test_headers_are_read(self) -> None:
        pe = pefile.PE(data=_far_name())
        assert pe.get_data(0, 2) == b"MZ"
        assert pe.get_offset_from_rva(HEADERS - 1) == HEADERS - 1
        with pytest.raises(pefile.PEFormatError):
            pe.get_offset_from_rva(HEADERS)

    def test_headers_end_at_the_first_section(self) -> None:
        # Headers declared past the first section's address do not map the addresses between the sections.
        z = bytearray(_far_name())
        struct.pack_into("<I", z, OPTIONAL + 60, 0x3000)
        pe = pefile.PE(data=bytes(z))
        assert features.headers_end(pe) == 0x1000
        assert pe.get_string_at_rva(0x2010) == b""

    def test_no_sections(self) -> None:
        # Without sections pefile's reads stay.
        z = bytearray(_far_name())
        struct.pack_into("<H", z, STUB + 6, 0)
        pe = pefile.PE(data=bytes(z))
        assert not pe.sections and pe.get_string_at_rva(0x2010) == b"USER32.dll"

    @pytest.mark.parametrize("content", [b"\0", b"\xff", b"Ab\0\0", bytes(16) + struct.pack("<II", 0x2100, 0) + bytes(4072)])
    def test_table_with_an_unmapped_read_is_dropped(self, content: bytes, monkeypatch: pytest.MonkeyPatch) -> None:
        # The function's lookup table lies past the last section, its address table is fine, and pefile falls back on
        # that one. A section added over the first makes pefile use it: a table with one nameless function there (the
        # last content) takes the import away.
        data = {0x400: struct.pack("<IIIII", 0x2010, 0, 0, 0x1300, 0x1100), 0x500: struct.pack("<II", 0x1200, 0),
                0x600: b"\0\0Beep\0", 0x700: b"USER32.dll\0"}
        z = _file([(0x400, 0x1000, 0x1000)], {IMPORTS: (0x1000, 40)}, data)
        added = write_section(z, b".pvt", (content * 4096)[:4096], DATA_CHARACTERISTICS, False)
        assert added is not None
        count = {data: sum(n for _, n in _imports(data)) for data in (z, added.new)}
        assert count[z] == 0 <= count[added.new]
        if len(content) == 4096:
            for name in features.TABLE_PARSERS:
                monkeypatch.setattr(pefile.PE, name, getattr(pefile.PE, name).__wrapped__)
            assert _imports(z) == [(b"USER32.dll", 1)] and not _imports(added.new)

    def test_file_with_a_dropped_table_is_incomplete(self) -> None:
        # An added section supplies the table, whose pointers can lead into the headers: the incomplete files' argument.
        extractor = fix_quirks(PEFeatureExtractor())
        for z, complete in ((_relocs(0x1000), True), (_relocs(0x1000, address=0x2010), False)):
            pe = pefile.PE(data=z)
            assert table_past_sections(pe) != complete
            assert precondition(pe, extractor.item_table(z), loose=True) == complete
            assert precondition(pe, extractor.item_table(z), fill=True, image=True)
            assert clauses(z, extractor)["category_loose"] == ("population" if complete else "incomplete")

    def test_read_stops_at_the_next_section(self, monkeypatch: pytest.MonkeyPatch) -> None:
        z = _long_section()
        pe = pefile.PE(data=z)
        assert len(pe.get_data(0x1FF0, 32)) == len(pe.get_data(0x1FF0)) == 16
        assert len(pe.get_data(0x2000, 32)) == 32
        addresses = [s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]
        assert addresses == [*range(0x1300, 0x1304), None, None, None, None]
        _with_pefile(monkeypatch)
        pe = pefile.PE(data=z)
        assert len(pe.get_data(0x1FF0, 32)) == 32
        assert [s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols] == [*range(0x1300, 0x1308)]


################################################################################
# The record of the reads, and what rests on it
################################################################################


class TestTableReads:

    def test_every_read_is_recorded(self, monkeypatch: pytest.MonkeyPatch) -> None:
        z = _far_name()
        seen: set[int] = set()

        def spy(read: Callable[..., Any]) -> Callable[..., Any]:
            def spied(self: pefile.PE, rva: int, *args: Any) -> Any:
                seen.add(rva)
                return read(self, rva, *args)
            return spied

        for name in ("get_data", "get_string_at_rva"):
            monkeypatch.setattr(pefile.PE, name, spy(getattr(pefile.PE, name)))
        reads = table_reads(pefile.PE(data=z, fast_load=True))
        assert seen and {r.rva for r in reads} == seen
        assert {r.rva: r for r in reads}[0x2010] == features.TableRead(0x2010, None, 0)
        # An ordinary parse records nothing.
        assert "_table_reads" not in pefile.PE(data=z).__dict__

    def test_failed_lookup_is_recorded(self) -> None:
        # The export's array of names at 0x700, past the headers: pefile gives up when it asks for the file offset. Grown
        # headers would hold that address.
        directory = struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, 0x1200, 1, 1, 1, 0x1100, 0x700, 0x1180)
        z = _file([(0x400, 0x1000, 0x1000)], {EXPORTS: (0x1000, 40)}, {0x400: directory, 0x500: struct.pack("<I", 0x1300)})
        assert features.TableRead(0x700, None, 0) in table_reads(pefile.PE(data=z))
        assert table_in_headers(pefile.PE(data=z))

    def test_empty_name_is_recorded(self) -> None:
        assert features.TableRead(0x80, 0x80, 1) in table_reads(pefile.PE(data=_stub_name(b"")))

    @pytest.mark.parametrize("name,second", [(b"\x01", 9), (b"", 1)])
    def test_overwrites_leave_out_what_is_read(self, name: bytes, second: int) -> None:
        # A valid name written over a junk one makes pefile drop the export directory, as on 0319da1dc4; one written
        # over an empty name, which no item records, renames an export.
        z = _stub_name(name, second)
        assert len(_exports(z)) == 3 and _exports(_stub_name(b"First", second)) != _exports(z)
        extractor = SumsExportsFeatureExtractor()
        stub = regions(pefile.PE(data=z), z, extractor.item_table(z))["dos"]
        assert stub and not any(lo <= 0x80 < hi for lo, hi in stub)
        written = bytearray(z)
        for lo, hi in stub:
            written[lo:hi] = b"A" * (hi - lo)
        assert _exports(bytes(written)) == _exports(z)

    def test_import_table_that_runs_into_the_header(self) -> None:
        # Descriptors in the DOS stub, read on into the PE header; the directory declares one entry only.
        descriptor = struct.pack("<IIIII", 0x1100, 0, 0, 0x1300, 0x1100)
        data = {0x500: struct.pack("<II", 0x1200, 0), 0x600: b"\0\0Beep\0", 0x700: b"USER32.dll\0"}
        inside = _file([(0x400, 0x1000, 0x1000)], {IMPORTS: (0x80, 20)}, {0x80: descriptor, **data})
        across = _file([(0x400, 0x1000, 0x1000)], {IMPORTS: (STUB - 20, 20)}, {STUB - 20: descriptor, **data})
        # The header's bytes, read as a descriptor, point nowhere, which drops the table that runs into it.
        assert _imports(inside) == [(b"USER32.dll", 1)] and not _imports(across)
        assert not table_in_headers(pefile.PE(data=inside))
        assert table_in_headers(pefile.PE(data=across))

    def test_functions_read_from_the_headers(self) -> None:
        # The array of functions at address 0, as on 0cdf591107: the headers are read as addresses, and a gap adds some.
        directory = struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, 0x1200, 1, 5000, 0, 0, 0, 0)
        z = _file([(0x400, 0x1000, 0x1000)], {EXPORTS: (0x1000, 40)}, {0x400: directory, 0x600: b"lib.dll\0"})
        assert table_in_headers(pefile.PE(data=z))

    @pytest.mark.parametrize("declared", [0, None])
    def test_load_configuration_of_size_zero(self, declared: Optional[int]) -> None:
        # pefile reads every field when the declared size is 0. The dynamic table lies before a declared start.
        layout = pefile.Structure(getattr(pefile.PE, "__IMAGE_LOAD_CONFIG_DIRECTORY_format__"))
        config = bytearray(layout.sizeof())
        struct.pack_into("<I", config, 0, layout.sizeof() if declared is None else declared)
        struct.pack_into("<I", config, layout.get_field_relative_offset("DynamicValueRelocTableOffset"), 0x10)
        struct.pack_into("<H", config, layout.get_field_relative_offset("DynamicValueRelocTableSection"), 2)
        table = struct.pack("<IIIIIIHH", 1, 20, 6, 12, 0x1000, 12, 1, 0)
        z = _file([(0x400, 0x1000, 0x1000), (0x15C0, 0xE40, 0x2000)], {LOAD_CONFIG: (0x1100, len(config))},
                  {0x500: bytes(config), 0x1410: table})
        pe = pefile.PE(data=z)
        assert pe.has_dynamic_relocs() and table_before_data(pe)

    def test_relocations_in_no_section(self) -> None:
        # As on 24b21a5961: the table lay past the headers and in no section, and a gap took it away.
        z = _file([(0x400, 0x1000, 0x1000), (0x1400, 0x1000, 0x4000)], {RELOCS: (0x2010, 12)},
                  {0x2010: struct.pack("<IIHH", 0x1000, 12, 0x3004, 0)})
        assert not pefile.PE(data=z).has_relocs() and not pefile.PE(data=_gap(z)).has_relocs()


################################################################################
# The relocations and SizeOfImage
################################################################################


def _relocs(page: int, address: int = 0x1100) -> bytes:
    """A file of image size 0x2000 whose one block of relocations, at `address`, is for the page `page`."""
    # NOTE: with a string, since the engine recognizes strings only on a file that has one.
    return _file([(0x400, 0x1000, 0x1000)], {RELOCS: (address, 12)},
                 {0x500: struct.pack("<IIHH", page, 12, 0x3004, 0), 0x800: b"a string"})


def _relocs_of(z: bytes) -> bool:
    return bool(pefile.PE(data=z).has_relocs())


class TestRelocations:

    @pytest.mark.parametrize("page,content,before,after", [
        (0x1000, 100, True, True), (0x3000, 100, False, True), (0x9000, 100, False, False), (0x9000, 0x8000, False, True)])
    def test_added_section(self, page: int, content: int, before: bool, after: bool) -> None:
        """An added section raises SizeOfImage, and the block for a page past it becomes readable: predicted exactly."""
        extractor = fix_quirks(PEFeatureExtractor())
        z = _relocs(page)
        assert _relocs_of(z) == before
        for data in (z, z + b"overlay" * 100):
            for before_overlay in (False, True):
                p = predict_add_section(extractor, extractor.item_table(data), data, b".pvt", b"\1" * content,
                                        DATA_CHARACTERISTICS, before_overlay)
                assert p is not None and p.table is not None
                assert _relocs_of(p.new) == after
                x = np.asarray(extractor.feature_vector(p.new))  # type: ignore[no-untyped-call]
                y = np.asarray(p.features(extractor.readouts))
                # pefile's warnings are outside the model.
                wrong = [n for n, a, b in zip(extractor.feature_names, x, y, strict=True)
                         if a != b and not np.isnan(b) and not n.startswith("pefilewarnings:")]
                assert not wrong

    def test_image_that_shrinks(self) -> None:
        # An image larger than needed: the section's recomputed one is smaller, and the relocations disappear.
        extractor = fix_quirks(PEFeatureExtractor())
        z = bytearray(_relocs(0x9000))
        struct.pack_into("<I", z, OPTIONAL + 56, 0x20000)
        data = bytes(z)
        p = predict_add_section(extractor, extractor.item_table(data), data, b".pvt", b"\1" * 100, DATA_CHARACTERISTICS, False)
        assert p is not None and p.table is not None
        assert _relocs_of(data) and not _relocs_of(p.new)
        i = extractor.feature_names.index("datadirectories:has_relocs")
        assert np.asarray(p.features(extractor.readouts))[i] == 0

    def test_section_over_an_address_read_before(self) -> None:
        # The relocations lie past the last section, where the added one then is: the prediction declines.
        extractor = fix_quirks(PEFeatureExtractor())
        z = _relocs(0x1000, address=0x2010)
        content = bytes(16) + struct.pack("<IIHH", 0x1000, 12, 0x3004, 0)
        p = predict_add_section(extractor, extractor.item_table(z), z, b".pvt", content, DATA_CHARACTERISTICS, False)
        assert p is not None and p.table is None
        assert not _relocs_of(z) and _relocs_of(p.new)

    @pytest.mark.parametrize("image,expected", [(False, frozenset("+")), (True, frozenset("+-"))])
    def test_declared_direction(self, image: bool, expected: frozenset[str]) -> None:
        extractor = SumsExportsFeatureExtractor()
        vocabulary = Vocabulary()
        for data in (_relocs(0x1000) + b"overlay" * 100, _far_name(), _long_section()):
            vocabulary.add(extractor.item_table(data))
        profiles, sizes = vocabulary.finish()
        changes = declared_changes(profiles, [False] * sizes["strings:regex"], strict=False, loose=True, image=image)
        relocs = [c for c in changes["sec"] if c.kind == "relocs"]
        signs = directions(extractor.readouts, {"sec": relocs, "app": [c for c in changes["app"] if c.kind == "relocs"]},
                           profiles, sizes)
        i = extractor.feature_names.index("datadirectories:has_relocs")
        assert signs["sec"][i] == expected and not signs["app"][i]
        assert not signs["sec"][i + 1]  # the dynamic ones


################################################################################
# The two real files
################################################################################


class TestRealFiles:

    @pytest.mark.parametrize("name", ["0319da1dc4", "8117fe4e36"])
    def test_tables_do_not_move(self, name: str, monkeypatch: pytest.MonkeyPatch) -> None:
        found = sorted(PARSER_FILES.glob(name + "*"))
        if not found:
            pytest.skip(f"{name} is not in {PARSER_FILES.as_posix()}.")
        z = found[0].read_bytes()
        extractor = SumsExportsFeatureExtractor()
        types = [f for f in extractor.features if f.name in ("imports", "exports")]

        def tables(data: bytes) -> np.ndarray:
            pe = pefile.PE(data=data)
            return np.concatenate([np.asarray(f.feature_vector(data, pe)) for f in types])

        table = extractor.item_table(z)
        gap = _gap(z, 0x10000, b"Fn1\0")

        def overwritten(op: str, holes: bool) -> bytes:
            written = bytearray(z)
            with monkeypatch.context() as m:
                if not holes:
                    m.setattr("provexp.featuresets.ember2024.catalogue.table_reads", lambda pe: set())
                region = regions(pefile.PE(data=z), z, table)[op]
            for lo, hi in region:
                written[lo:hi] = (b"Fn1\0" * ((hi - lo) // 4 + 1))[:hi - lo]
            return bytes(written)

        added = write_section(z, b".pvt", b"Fn1\0" * 1000, DATA_CHARACTERISTICS, False)
        edited = [gap, overwritten("dos", True), overwritten("slk", True)] + ([added.new] if added is not None else [])
        for data in edited:
            assert np.array_equal(tables(data), tables(z))
        # Each file broke before: 0319da1dc4 by an overwrite of bytes the parser reads, 8117fe4e36 by the gap.
        if name == "0319da1dc4":
            assert not np.array_equal(tables(overwritten("dos", False)), tables(z))
        else:
            _with_pefile(monkeypatch)
            assert not np.array_equal(tables(gap), tables(z))


################################################################################
# The fifth review's cases (2026-12-22)
################################################################################


def _late_lookup(extra: bytes) -> bytes:
    """
    Eight imports whose lookup table has a higher address than the descriptor and a lower file offset, then `extra`:
    pefile reads as many bytes of the table as the file holds past the descriptor, here 32.
    """
    names = b"".join(struct.pack("<I", 0x1200 + 16 * (i % 2)) for i in range(8))
    return _file([(0x400, 0x1000, 0x1000), (0x2400, 0x200, 0x2000), (0x1400, 0x1000, 0x3000)], {IMPORTS: (0x21E0, 32)},
                 {0x500: b"USER32.dll\0", 0x600: b"\0\0Beep\0", 0x610: b"\0\0Boop\0", 0x1400: names + extra,
                  0x25E0: struct.pack("<IIIII", 0x3000, 0, 0, 0x1100, 0x3000)})


def _same(extractor: PEFeatureExtractor, prediction: Prediction) -> None:
    """The prediction equals re-extraction on every feature it predicts (it leaves out pefile's warnings)."""
    predicted = np.asarray(prediction.features(extractor.readouts))
    actual = np.asarray(extractor.feature_vector(prediction.new))  # type: ignore[no-untyped-call]
    known = np.array([not name.startswith("pefilewarnings") for name in extractor.feature_names])
    np.testing.assert_array_equal(predicted[known], actual[known])


def _cut(tables: dict[int, tuple[int, int]], data: dict[int, bytes]) -> bytes:
    """A file whose second section is cut by the end of the file, 0x200 bytes into it."""
    return _file([(0x400, 0x1000, 0x1000), (0x1400, 0x1000, 0x2000)], tables, data)[:0x1600]


def _half_import_table(second: bool) -> bytes:
    """A library whose arrays lie past the end of the file, then (with `second`) one that is whole."""
    names = struct.pack("<II", 0x1200, 0)
    table = struct.pack("<IIIII", 0x2800, 0, 0, 0x1100, 0x2900)
    table += struct.pack("<IIIII", 0x1300, 0, 0, 0x1110, 0x1320) if second else b""
    return _cut({IMPORTS: (0x1000, 60)}, {0x400: table, 0x500: b"USER32.dll\0", 0x510: b"KERNEL32.dll\0",
                                          0x600: b"\0\0Beep\0", 0x700: names, 0x720: names})


class TestImportLimit:

    @pytest.mark.parametrize("extra", [struct.pack("<I", 0x80FFFFFF), struct.pack("<II", 0x1200, 0)])
    def test_append_does_not_move_the_imports(self, extra: bytes, monkeypatch: pytest.MonkeyPatch) -> None:
        z = _late_lookup(extra)
        assert _imports(z) == _imports(z + bytes(600))
        monkeypatch.setattr(pefile.PE, "parse_imports", features.PEFILE_PARSE_IMPORTS)
        assert _imports(z) == [(b"USER32.dll", 8)] != _imports(z + bytes(600))

    def test_only_the_limit_from_the_file_goes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        limits = []
        original = features.PEFILE_PARSE_IMPORTS

        def spy(pe: pefile.PE, ilt: int, iat: int, chain: int, max_length: Optional[int], addresses: bool) -> Any:
            limits.append(max_length)
            return original(pe, ilt, iat, chain, max_length, addresses)

        monkeypatch.setattr(features, "PEFILE_PARSE_IMPORTS", spy)
        _imports(_late_lookup(bytes(4)))  # both arrays past the descriptor
        # Both before it: at most the distance to the descriptor's end.
        before = _file([(0x400, 0x1000, 0x1000)], {IMPORTS: (0x1800, 40)}, {
            0x400: struct.pack("<II", 0x1200, 0), 0xC00: struct.pack("<IIIII", 0x1000, 0, 0, 0x1100, 0x1000),
            0x500: b"USER32.dll\0", 0x600: b"\0\0Beep\0"})
        assert _imports(before) == [(b"USER32.dll", 1)]
        assert limits == [None, 0x814]


class TestKeptTableCut:

    def _covered(self, z: bytes) -> bool:
        return bool(clauses(z, fix_quirks(PEFeatureExtractor()))["in_population_fill_image"])

    def test_library_past_the_end_next_to_one_kept(self) -> None:
        z = _half_import_table(second=True)
        filled = z + bytes(0x1C00 - len(z)) + struct.pack("<II", 0x7000000, 0)
        assert _imports(z) == [(b"KERNEL32.dll", 1)] and _imports(filled) == []
        assert kept_table_cut(pefile.PE(data=z)) and not self._covered(z)

    def test_nothing_kept_nothing_to_lose(self) -> None:
        z = _half_import_table(second=False)
        assert _imports(z) == []
        assert not kept_table_cut(pefile.PE(data=z)) and self._covered(z)

    def test_export_name_past_the_end(self) -> None:
        directory = struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, 0x1200, 1, 2, 2, 0x1100, 0x1140, 0x1180)
        z = _cut({EXPORTS: (0x1000, 40)}, {
            0x400: directory, 0x500: struct.pack("<II", 0x1300, 0x1310), 0x540: struct.pack("<II", 0x1210, 0x2900),
            0x580: struct.pack("<HH", 0, 1), 0x600: b"lib.dll\0", 0x610: b"First\0"})
        assert _exports(z) == [(b"First", 1), (b"", 2)]
        assert kept_table_cut(pefile.PE(data=z)) and not self._covered(z)


class TestNoSectionData:

    def test_outside_the_population(self) -> None:
        z = bytearray(_file([(0x400, 0x1000, 0x1000)], {}, {}))
        extractor = fix_quirks(PEFeatureExtractor())
        assert clauses(bytes(z), extractor)["in_population_fill_image"]
        struct.pack_into("<I", z, OPTIONAL + 0xE0 + 16, 0)  # SizeOfRawData
        row = clauses(bytes(z), extractor)
        assert row["no_section_data"] and not row["in_population_fill_image"] and not row["in_population_loose"]


class TestRelocationsPastTheImage:

    def test_incomplete_and_predicted(self) -> None:
        block = struct.pack("<II", 0x1000, 24) + struct.pack("<8H", *(0x3000 + 4 * i for i in range(8)))
        z = _file([(0x400, 0x1000, 0x1000), (0x1400, 0x1000, 0x2000)], {RELOCS: (0x2000, 0x5800)},
                  {0x1400: block + struct.pack("<II", 0x3001, 0x2800)})
        extractor = fix_quirks(PEFeatureExtractor())
        assert relocations_stop_at_image(pefile.PE(data=z))
        assert not clauses(z, extractor)["in_population_loose"] and clauses(z, extractor)["in_population_fill_image"]
        prediction = predict_add_section(extractor, extractor.item_table(z), z, b".n", b"\x01" * 64, DATA_CHARACTERISTICS, False)
        assert prediction is not None and prediction.table is not None
        assert pefile.PE(data=z).has_relocs() and not pefile.PE(data=prediction.new).has_relocs()
        _same(extractor, prediction)


class TestFirstString:

    def test_append_creates_the_first_string(self) -> None:
        z = bytes(300)
        extractor = fix_quirks(PEFeatureExtractor())
        prediction = predict(extractor.item_table(z), z, ByteEdit(300, 300, b"A" * 64), extractor.recognizers)
        assert prediction.table is not None
        _same(extractor, prediction)

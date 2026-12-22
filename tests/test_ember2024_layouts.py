"""
Tests of the population and the parser fix on odd layouts (the sixth review, decision 37): one generated file per bug,
and a fuzzer. The fuzzer builds random small 32-bit files whose tables lie across every boundary (a section's end, the
end of the file, an address in no section), applies random hostile edits, and checks what the guarantee rests on:
    - no import or export feature falls, from the original to the final file;
    - a complete file stays complete after each edit (closure);
    - the declared prediction of one edit equals re-extraction, unless it is flagged.
NOTE: it covers the tables only, not the whole direction table, 64-bit files, or pefile's limit on symbols.
"""

import random
import struct
from typing import Optional

import numpy as np
import pefile
import pytest

from provexp.featuresets.ember2024.catalogue import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.catalogue import FILL_PAST_END
from provexp.featuresets.ember2024.catalogue import cut_section_overlaps
from provexp.featuresets.ember2024.catalogue import dynamic_relocations_open
from provexp.featuresets.ember2024.catalogue import imports_past_limit
from provexp.featuresets.ember2024.catalogue import kept_table_cut
from provexp.featuresets.ember2024.catalogue import new_section_slot
from provexp.featuresets.ember2024.catalogue import least_image
from provexp.featuresets.ember2024.catalogue import precondition
from provexp.featuresets.ember2024.catalogue import predict_add_imports
from provexp.featuresets.ember2024.catalogue import predict_add_section
from provexp.featuresets.ember2024.catalogue import predict_header_growth
from provexp.featuresets.ember2024.catalogue import predict_insert_gap
from provexp.featuresets.ember2024.catalogue import predict_rename
from provexp.featuresets.ember2024.catalogue import relocations_stop_at_image
from provexp.featuresets.ember2024.catalogue import section_data_starts
from provexp.featuresets.ember2024.catalogue import table_before_data
from provexp.featuresets.ember2024.catalogue import table_past_sections
from provexp.featuresets.ember2024.catalogue import write_gap
from provexp.featuresets.ember2024.catalogue import write_header_growth
from provexp.featuresets.ember2024.catalogue import write_imports
from provexp.featuresets.ember2024.catalogue import write_section
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.features import table_reads
from provexp.featuresets.ember2024.sums import SumsExportsFeatureExtractor
from provexp.reach import ByteEdit
from provexp.reach import Prediction
from provexp.reach import predict

EXPORTS, IMPORTS, RELOCS, LOAD_CONFIG = 0, 1, 5, 10
STUB, HEADERS, PAGE = 0x100, 0x400, 0x1000
FAR = 0x7FFFF000  # an address no file here maps
EXTRACTOR = fix_quirks(PEFeatureExtractor())
SPLIT = SumsExportsFeatureExtractor()
# The import and export features the direction table lets only rise: all but EMBER's signed export hashes.
TABLES = np.array([n.split(":")[0] in ("imports", "exports", "exports_split") and not n.startswith("exports:export_hash")
                   for n in SPLIT.feature_names])
KNOWN = np.array([not n.startswith("pefilewarnings") for n in EXTRACTOR.feature_names])

Section = tuple[int, int, int, int]  # address, virtual size, raw offset, raw size


################################################################################
# Generated files
################################################################################


def _build(sections: list[Section], tables: dict[int, tuple[int, int]], data: dict[int, bytes], size: int = 0) -> bytes:
    """
    A 32-bit file.

    Args:
        sections: (address, virtual size, raw offset, raw size) of each.
        tables: Data directory entries: index to (address, size).
        data: Bytes by file offset.
        size: The least length of the file (its sections can make it longer).
    """
    z = bytearray(max([offset + raw for _, _, offset, raw in sections] + [HEADERS, size]))
    optional = STUB + 24
    z[:2] = b"MZ"
    struct.pack_into("<I", z, 0x3C, STUB)
    z[STUB:optional] = b"PE\0\0" + struct.pack("<HHIIIHH", 0x14C, len(sections), 1, 0, 0, 0xE0, 0x102)
    image = -(-max(address + max(virtual, raw) for address, virtual, _, raw in sections) // PAGE) * PAGE
    struct.pack_into("<HBBIIIIII", z, optional, 0x10B, 14, 0, 512, 512, 0, sections[0][0], PAGE, PAGE)
    struct.pack_into("<IIIHHHHHHIIIIHHIIIIII", z, optional + 28, 0x400000, PAGE, 0x200, 6, 0, 0, 0, 6, 0, 0, image,
                     HEADERS, 0, 3, 0, 0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    for index, entry in tables.items():
        struct.pack_into("<II", z, optional + 96 + 8 * index, *entry)
    for i, (address, virtual, offset, raw) in enumerate(sections):
        header = (b".s%d" % i).ljust(8, b"\0") + struct.pack("<IIII", virtual, address, raw, offset)
        z[optional + 0xE0 + 40 * i:optional + 0x108 + 40 * i] = header + bytes(12) + struct.pack("<I", 0x60000020)
    for offset, content in data.items():
        z[offset:offset + len(content)] = content
    return bytes(z)


def _descriptor(lookup: int, name: int, address: Optional[int] = None) -> bytes:
    return struct.pack("<IIIII", lookup, 0, 0, name, lookup if address is None else address)


def _load_config(offset: int, section: int) -> bytes:
    """A load configuration whose dynamic relocations lie at `offset` of the section with the number `section`."""
    parsed = pefile.PE(data=_build([(PAGE, 0x200, HEADERS, 0x200)], {}, {}), fast_load=True)
    structure = pefile.Structure(getattr(parsed, "__IMAGE_LOAD_CONFIG_DIRECTORY_format__"))
    config = bytearray(structure.sizeof())
    structure.__unpack__(bytes(config))
    fields = structure.__field_offsets__
    struct.pack_into("<I", config, 0, len(config))
    struct.pack_into("<I", config, fields["DynamicValueRelocTableOffset"], offset)
    struct.pack_into("<H", config, fields["DynamicValueRelocTableSection"], section)
    return bytes(config)


def _imports(z: bytes) -> list[tuple[bytes, int]]:
    return [(e.dll, len(e.imports)) for e in getattr(pefile.PE(data=z), "DIRECTORY_ENTRY_IMPORT", [])]


def _groups(z: bytes) -> tuple[bool, bool]:
    """Whether the file is a complete one of the population, and whether it is in the population at all."""
    pe, table = pefile.PE(data=z), EXTRACTOR.item_table(z)
    return precondition(pe, table, loose=True, image=True), precondition(pe, table, fill=True, image=True)


def _tables(z: bytes) -> np.ndarray:
    vector: np.ndarray = np.asarray(SPLIT.feature_vector(z))  # type: ignore[no-untyped-call]
    constrained: np.ndarray = vector[TABLES]
    return constrained


def _exact(prediction: Optional[Prediction]) -> bool:
    """Whether a prediction equals re-extraction (pefile's warnings aside), or is flagged, or does not apply."""
    if prediction is None or prediction.table is None:
        return True
    predicted = np.asarray(prediction.features(EXTRACTOR.readouts))[KNOWN]
    return np.array_equal(predicted, np.asarray(EXTRACTOR.feature_vector(prediction.new))[KNOWN], equal_nan=True)  # type: ignore[no-untyped-call]


def _with_section(z: bytes, content: bytes = b"\x01" * 64) -> bytes:
    written = write_section(z, b".n", content, DATA_CHARACTERISTICS, False)
    assert written is not None
    return written.new


def _with_imports(z: bytes) -> bytes:
    written = write_imports(z, b"a.dll", [b"b"], False)
    assert written is not None
    return written.new


################################################################################
# The sixth review's cases (2026-12-22)
################################################################################


class TestSixthReview:

    def test_read_ends_with_the_last_sections_pages(self) -> None:
        # The section starts unaligned, so 16 of its bytes lie past its last page, and the import's name runs into them.
        data = {0x600: _descriptor(0x1300, 0x1400), 0x700: struct.pack("<II", 0x1FF4, 0), 0x800: b"USER32.dll\0",
                0x13F4: b"\0\0GetSomethingLong\0"}
        z = _build([(0x1000, 0x1000, 0x410, 0x1000)], {IMPORTS: (0x1200, 40)}, data)
        assert _groups(z)[0] and _imports(z) == [(b"USER32.dll", 1)]
        for new in (_with_section(z), _with_imports(z)):
            assert (_tables(new) >= _tables(z)).all()

    def test_added_imports_do_not_lengthen_an_array(self) -> None:
        # The array runs into its own descriptor, two bytes out of step: pefile's limit ended it before a bad entry.
        array = struct.pack("<IH", 0x80000007, 5) + struct.pack("<IIIII", 0x8000, 0x18000, 0x28000, 0x18000, 0x8000)
        array += struct.pack("<HI", 0x8000, 0x80010000)
        z = _build([(0x8000, 0x11000, 0x400, 0x11000)], {IMPORTS: (0x8006, 60)}, {0x400: array, 0x10400: b"USER32.dll\0"})
        assert _groups(z)[0]
        assert (_tables(_with_imports(z)) >= _tables(z)).all()
        assert _exact(predict_add_imports(EXTRACTOR, EXTRACTOR.item_table(z), z, b"a.dll", [b"b"], False))

    def test_symbol_limit(self) -> None:
        def ordinals(n: int) -> bytes:
            return b"".join(struct.pack("<I", 0x80000001 + i % 5000) for i in range(n)) + struct.pack("<I", 0x80FFFFFF)

        # The first library's array is damaged and skipped, but its symbols count.
        data = {0x400: _descriptor(0x2000, 0x1100, 0x10F00) + _descriptor(0xB000, 0x1110, 0x10F00), 0x500: b"USER32.dll\0",
                0x510: b"KERNEL32.dll\0", 0x1400: ordinals(8000), 0xA400: ordinals(300)}
        z = _build([(0x1000, 0x11000, 0x400, 0x11000)], {IMPORTS: (0x1000, 60)}, data)
        assert not (_tables(_with_imports(z)) >= _tables(z)).all()
        assert imports_past_limit(pefile.PE(data=z)) and _groups(z) == (False, False)

    def test_section_without_data_and_an_unaligned_pointer(self) -> None:
        # The descriptor is read through the second section, from the 0x110 bytes below its pointer.
        data = {0x700: struct.pack("<II", 0x80000007, 0), 0x800: b"USER32.dll\0", 0x1220: _descriptor(0x1300, 0x1400)}
        z = _build([(0x1000, 0x1000, 0x400, 0x1000), (0x2000, 0x1000, 0x1310, 0)], {IMPORTS: (0x2020, 40)}, data)
        gap = write_gap(z, False, bytes(0x200))
        assert gap is not None and _imports(z) == [(b"USER32.dll", 1)] and _imports(gap.new) == []
        assert table_before_data(pefile.PE(data=z)) and _groups(z) == (False, False)

    def test_first_of_two_sections_at_one_address(self) -> None:
        sections = [(0x1000, 0x1000, 0x400, 0x1000), (0x1000, 0x1800, 0x1400, 0x1800)]
        pe = pefile.PE(data=_build(sections, {}, {}), fast_load=True)
        assert pe.get_section_by_rva(0x2100) is pe.sections[1]  # pefile would now look there first
        assert pe.get_section_by_rva(0x1100) is pe.sections[0]

    @pytest.mark.parametrize("names", [True, False])
    def test_export_array_cut_by_the_end(self, names: bool) -> None:
        directory = struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, 0x3200, 1, 20, 20 if names else 0,
                                0x3300 if names else 0x11C0, 0x11C0 if names else 0, 0x3400 if names else 0)
        array = struct.pack("<16I", *(0x3500 + 5 * i for i in range(16)))
        data = {0x400: directory, 0x600: b"lib.dll\0", 0x700: struct.pack("<20I", *range(0x3800, 0x3814)),
                0x800: struct.pack("<20H", *range(20)), 0x900: b"".join(b"Fn%02d\0" % i for i in range(20)), 0x15C0: array}
        z = _build([(0x1000, 0x1000, 0x1400, 0x1000), (0x3000, 0x1000, 0x400, 0x1000)], {EXPORTS: (0x3000, 40)}, data)[:0x1600]
        assert hasattr(pefile.PE(data=z), "DIRECTORY_ENTRY_EXPORT")
        assert kept_table_cut(pefile.PE(data=z)) and _groups(z) == (False, False)

    def test_cut_section_grows_over_another(self) -> None:
        data = {0x600: _descriptor(0x1300, 0x1400), 0x700: struct.pack("<II", 0x1500, 0), 0x800: b"USER32.dll\0",
                0x900: b"\0\0Beep\0"}
        sections = [(0x1000, 0x100, 0x1400, 0x2000), (0x1000, 0x1000, 0x400, 0x1000)]
        z = _build(sections, {IMPORTS: (0x1200, 40)}, data)[:0x1600]
        assert _imports(z) and not _imports(z + bytes(0x1E00))
        assert cut_section_overlaps(pefile.PE(data=z)) and _groups(z) == (False, False)

    def test_dynamic_relocations_past_the_image(self) -> None:
        config = _load_config(0x800, 1)
        relocations = struct.pack("<IIIIII", 1, 0x20, 6, 0x4000, 0x2001, 0x1800)
        z = _build([(0x1000, 0x1000, 0x400, 0x1000)], {LOAD_CONFIG: (0x1100, len(config))}, {0x500: config, 0xC00: relocations})
        assert pefile.PE(data=z).has_dynamic_relocs() and not pefile.PE(data=_with_section(z)).has_dynamic_relocs()
        assert dynamic_relocations_open(pefile.PE(data=z)) and _groups(z) == (False, True)
        assert _exact(predict_add_section(EXTRACTOR, EXTRACTOR.item_table(z), z, b".n", bytes(64), DATA_CHARACTERISTICS, False))

    def test_dynamic_relocations_in_a_missing_section(self) -> None:
        config = _load_config(0x10, 2)
        z = _build([(0x1000, 0x1000, 0x400, 0x1000)], {LOAD_CONFIG: (0x1100, len(config))}, {0x500: config})
        assert dynamic_relocations_open(pefile.PE(data=z)) and _groups(z) == (False, True)

    def test_missing_table_at_an_empty_last_section(self) -> None:
        z = _build([(0x1000, 0x1000, 0x400, 0x1000), (0x2000, 0, 0, 0)], {IMPORTS: (0x2000, 40)}, {})
        assert table_past_sections(pefile.PE(data=z)) and _groups(z) == (False, True)

    def test_empty_section_does_not_count_as_a_table_before_data(self) -> None:
        # The added section takes the empty one's address, and the import table is read through it.
        z = _build([(0x1000, 0x1000, 0x410, 0x1000), (0x2000, 0, 0x1410, 0)], {}, {})
        assert _groups(z)[0] and _groups(_with_imports(z))[0]

    def test_reads_of_no_bytes_are_not_in_the_headers(self) -> None:
        # The table lies in a section without data: nothing is read, whatever its offset would be.
        z = _build([(0x1000, 0x1000, 0x400, 0x1000), (0x2000, 0x1000, 0, 0)], {EXPORTS: (0x24C8, 40)}, {})
        grown = write_header_growth(z, bytes(0x200))
        assert grown is not None and _groups(z)[0] and _groups(grown.new)[0]


################################################################################
# The fuzzer
################################################################################


class _Layout:
    """A random file: `z`, its sections, and the addresses where something ends."""

    def __init__(self, r: random.Random) -> None:
        self.r = r
        self.sections = self._sections()
        end = max(offset + raw for _, _, offset, raw in self.sections)
        self.image = max(address + max(virtual, raw) for address, virtual, _, raw in self.sections)
        cut = None
        if r.random() < 0.35:
            _, _, offset, raw = r.choice([s for s in self.sections if s[3]])
            cut = offset + r.randrange(0, raw, 4)
        self.edges = []
        for address, virtual, offset, raw in self.sections:
            self.edges += [address, address + virtual, address + raw, -(-(address + max(virtual, raw)) // PAGE) * PAGE]
            if cut is not None and offset <= cut < offset + raw:
                self.edges.append(address + cut - offset)
        self.data = bytearray(end + 0x40)
        tables: dict[int, tuple[int, int]] = {}
        for index, share, write in ((IMPORTS, 0.7, self._import_table), (EXPORTS, 0.5, self._export_table),
                                    (RELOCS, 0.4, self._relocations), (LOAD_CONFIG, 0.25, self._dynamic_relocations)):
            if r.random() < share:
                tables[index] = write()
        z = _build(self.sections, tables, {HEADERS: bytes(self.data[HEADERS:end])}, size=end + r.choice([0, 0, 0x30, 0x300]))
        self.z = z if cut is None else z[:max(cut, HEADERS)]

    def _sections(self) -> list[Section]:
        r, sections, address, pointer = self.r, [], PAGE, HEADERS
        for i in range(r.choice([1, 1, 2, 2, 3, 4])):
            raw = r.choice([0, 0x200, 0x400, 0x600, 0x1000, 0x1200] if i else [0x400, 0x600, 0x1000])
            virtual = r.choice([raw, raw, max(raw - r.randrange(1, 0x200), 1), raw + r.choice([0x10, 0x800, 0x1000]), 0x80])
            unaligned = r.choice([0x10, 0x100, 0x1F4]) if r.random() < 0.15 else 0
            offset = pointer + unaligned if raw or r.random() < 0.5 else 0
            sections.append((address, virtual, offset, raw))
            if raw:
                pointer = offset + raw + r.choice([0, 0, 0, 0x200])
            if r.random() > 0.08:  # else the next one has the same address
                address += -(-max(raw, virtual, 1) // PAGE) * PAGE + r.choice([0, 0, 0, PAGE])
        return sections

    def _spot(self, size: int) -> int:
        """An address next to an edge, or anywhere in a section."""
        if self.r.random() < 0.15:
            return max(self.r.choice(self.edges) - self.r.choice([0, 1, 2, 4, 8, size // 2, size, size + 4]), PAGE)
        address, virtual, _, raw = self.r.choice(self.sections)
        return address + 4 * self.r.randrange(max(max(virtual, raw) // 4, 1))

    def _put(self, content: bytes) -> int:
        """Write `content` at a random address, if the file holds data there. Returns the address."""
        rva = self._spot(len(content))
        for address, _, offset, raw in self.sections:
            at = offset // 512 * 512 + rva - address
            if raw and address <= rva and HEADERS <= at and at + len(content) <= offset + raw:
                self.data[at:at + len(content)] = content
                break
        return rva

    def _pointer(self) -> int:
        return self.r.choice([self._spot(8), self._spot(8), FAR, self.r.choice(self.edges), self.image + 0x1800, 0x80])

    def _import_table(self) -> tuple[int, int]:
        r, descriptors = self.r, b""
        for _ in range(r.choice([1, 1, 2, 3])):
            array = b""
            for _ in range(r.choice([1, 2, 3, 6])):
                name = b"\0\0" + r.choice([b"Beep", b"GetProcAddress", b"Sleep", b"A"]) + b"\0"
                entry = self._put(name) if r.random() < 0.75 else r.choice([0x80000001 + r.randrange(400), 0x80FFFFFF, self._pointer()])
                array += struct.pack("<I", entry)
            array += bytes(4) if r.random() < 0.85 else b""
            lookup = self._put(array)
            address = self._put(array) if r.random() < 0.5 else lookup
            library = self._put(r.choice([b"USER32.dll\0", b"KERNEL32.dll\0", b"b.dll\0"]))
            descriptors += _descriptor(lookup if r.random() < 0.8 else 0, library, address)
        return self._put(descriptors + bytes(20)), len(descriptors) + 20

    def _export_table(self) -> tuple[int, int]:
        r = self.r
        functions = r.choice([1, 3, 12, 20])
        names = r.choice([0, functions, functions // 2])
        addresses = [r.choice([0x1100 + i, 0x1200 + 16 * i]) if r.random() < 0.97 else self._pointer() for i in range(functions)]
        directory = struct.pack(
            "<IIHHIIIIIII", 0, 0, 0, 0, self._put(b"l.dll\0"), 1, functions, names, self._put(struct.pack(f"<{functions}I", *addresses)),
            self._put(struct.pack(f"<{names}I", *(self._put(b"Fn%d\0" % i) for i in range(names)))), self._put(struct.pack(f"<{names}H", *range(names))))
        return self._put(directory), r.choice([40, 0x100, 0x2000])

    def _relocations(self) -> tuple[int, int]:
        r, past = self.r, -(-self.image // PAGE) * PAGE + 1
        blocks = b"".join(struct.pack("<IIHH", r.choice([PAGE, PAGE, self.image, past]), r.choice([12, 16, 0x1800]), 0x3001, 0x3005)
                          for _ in range(r.choice([1, 2, 3])))
        return self._put(blocks), r.choice([len(blocks), len(blocks) + 8, 0x3000])

    def _dynamic_relocations(self) -> tuple[int, int]:
        r, past, i = self.r, -(-self.image // PAGE) * PAGE + 1, self.r.randrange(len(self.sections))
        _, _, offset, raw = self.sections[i]
        at = r.choice([0x10, 0x100, 0x180])
        if at + 28 <= raw:
            table = struct.pack("<IIIIIIHH", 1, r.choice([0x18, 0x20, 0x800]), 6, r.choice([12, 0x4000]), r.choice([PAGE, past]),
                                r.choice([12, 0x1800]), 0x3001, 0)
            self.data[offset // 512 * 512 + at:offset // 512 * 512 + at + 28] = table
        config = _load_config(at, r.choice([i + 1, i + 1, i + 1, len(self.sections) + 1]))
        return self._put(config), len(config)


def _content(r: random.Random) -> bytes:
    """What an edit writes: pointers to nowhere and into the first section, names, ordinals, junk, or zeros."""
    return r.choice([
        b"\xff" * 64, b"Aaaa\0" * 8, bytes(r.randrange(0x40, 0x1800)), r.randbytes(64), struct.pack("<I", FAR) * 4 + bytes(8),
        struct.pack("<I", 0x1010) * 2 + bytes(8), _descriptor(FAR, FAR) + bytes(20), _descriptor(0x1010, 0x1020) + bytes(20),
        struct.pack("<8I", *range(0x80000001, 0x80000009)) + bytes(4)])


def _edit(r: random.Random, z: bytes) -> Optional[bytes]:
    """One random edit (None if it does not apply). Appends and added sections aim at the reads the parser could not make."""
    op, pe, content = r.choice(["app", "app", "sec", "sec", "imp", "shf", "hgr", "ext"]), pefile.PE(data=z, fast_load=True), _content(r)
    written = None
    if op == "app":
        gaps = sorted({max(t.offset + t.size - len(z), 0) for t in table_reads(pe) if t.offset is not None and t.offset + t.size >= len(z)})
        gap = r.choice(gaps[:12]) if gaps and r.random() < 0.7 else 0
        return z + bytes(gap) + content if gap <= 1 << 20 else None
    if op == "sec":
        missing, slot = [t.rva for t in table_reads(pe) if t.offset is None], new_section_slot(pe, z)
        if missing and slot is not None and slot[1] <= min(missing) < slot[1] + 0x4000 and r.random() < 0.6:
            content = bytes(min(missing) - slot[1]) + content
        written = write_section(z, b".n", content, DATA_CHARACTERISTICS, r.random() < 0.5, aligned=r.random() < 0.8)
    elif op == "imp":
        written = write_imports(z, b"a.dll", [b"b"], r.random() < 0.5)
    elif op == "shf":
        written = write_gap(z, False, r.choice([b"\xa5", b"\0"]) * 0x200, before=r.choice(section_data_starts(pe)))
    elif op == "hgr":
        written = write_header_growth(z, bytes(0x200))
    else:
        written = write_gap(z, True, bytes(0x200))
    return None if written is None else written.new


def _finds(seed: int) -> list[str]:
    """What goes wrong on the file of `seed`: nothing, unless there is a bug."""
    r = random.Random(seed)
    z = _Layout(r).z
    complete, covered = _groups(z)
    if not covered:
        return []
    found, original = [], _tables(z)
    if complete:
        table, content = EXTRACTOR.item_table(z), _content(r)
        predictions = {
            "sec": predict_add_section(EXTRACTOR, table, z, b".n", content, DATA_CHARACTERISTICS, r.random() < 0.5),
            "imp": predict_add_imports(EXTRACTOR, table, z, b"a.dll", [b"b"], False),
            "app": predict(table, z, ByteEdit(len(z), len(z), content), EXTRACTOR.recognizers)}
        found += [f"{seed}: the prediction of {op} is wrong" for op, p in predictions.items() if not _exact(p)]
    for _ in range(3):
        new, inside = z, complete
        for _ in range(r.choice([1, 1, 2, 3])):
            edited = _edit(r, new)
            if edited is None:
                continue
            new = edited
            if inside and not _groups(new)[0]:
                found.append(f"{seed}: a complete file left its group")
                inside = False
        if (_tables(new) < original).any():
            found.append(f"{seed}: an import or export feature fell")
    return found


class TestFuzz:

    @pytest.mark.parametrize("block", range(8))
    def test_random_layouts(self, block: int) -> None:
        assert [f for seed in range(1000 * block, 1000 * block + 150) for f in _finds(seed)] == []


################################################################################
# The layout search's finds (2026-12-22, decision 38)
################################################################################


class TestLayoutSearch:

    ENTRY = np.array([n.startswith("section:entry_name_hash") for n in EXTRACTOR.feature_names])

    @pytest.mark.parametrize("sections", [1, 2])
    def test_entry_section_without_a_name(self, sections: int) -> None:
        # Of two sections at one address, the last one counts. If it has no name, the extractor looks for the first
        # executable section with one, which the added section can become.
        z = bytearray(_build([(0x1000, 0x1000, 0x400, 0x200), (0x1000, 0x1000, 0x600, 0x200)][-sections:], {}, {}))
        header = STUB + 24 + 0xE0 + 40 * (sections - 1)
        z[header:header + 8] = bytes(8)
        if sections == 2:
            struct.pack_into("<I", z, STUB + 24 + 0xE0 + 36, 0x40000040)  # the first one is not executable
        old = bytes(z)
        assert _groups(old)[1]
        assert _exact(predict_add_section(EXTRACTOR, EXTRACTOR.item_table(old), old, b".n", bytes(64), 0x60000020, False))

    def test_filled_section_takes_the_entry_point(self) -> None:
        # The second section is cut and holds its 0x80 virtual bytes only, not the entry point; filled, it does.
        z = bytearray(_build([(0x1000, 0x200, 0x400, 0x200), (0x2000, 0x80, 0x600, 0x600)], {}, {}))
        struct.pack_into("<I", z, STUB + 24 + 16, 0x2200)
        cut = bytes(z[:0x900])
        assert _groups(cut) == (False, True)
        before, after = (np.asarray(EXTRACTOR.feature_vector(x))[self.ENTRY] for x in (cut, cut + bytes(0x300)))  # type: ignore[no-untyped-call]
        assert not np.array_equal(before, after)
        assert FILL_PAST_END["section", "entry"] == ("modify",)

    def test_added_section_lowers_the_image(self) -> None:
        # SizeOfImage is far too large, and the second block's page lies below it. An added section corrects it.
        blocks = struct.pack("<IIHH", 0x1000, 12, 0x3001, 0) + struct.pack("<IIHH", 0x50000, 12, 0x3001, 0)
        z = bytearray(_build([(0x1000, 0x1000, 0x400, 0x1000)], {RELOCS: (0x1100, 24)}, {0x500: blocks}))
        assert not _groups(bytes(z))[0]
        struct.pack_into("<I", z, STUB + 24 + 56, 0x100000)
        pe = pefile.PE(data=bytes(z))
        assert least_image(pe) == 0x2000 and relocations_stop_at_image(pe) and _groups(bytes(z)) == (False, True)

    def test_certificate_offset_does_not_wrap(self) -> None:
        z = _build([(0x1000, 0x1000, 0x400, 0x200)], {4: (0xFFFFFFFC, 0x200)}, {}, size=0x700)
        section = write_section(z, b".n", bytes(64), DATA_CHARACTERISTICS, True)
        gaps = [write_gap(z, True, bytes(0x200)), write_header_growth(z, bytes(0x200)), section]
        for written in gaps:
            assert written is not None
            assert pefile.PE(data=written.new).OPTIONAL_HEADER.DATA_DIRECTORY[4].VirtualAddress == 0xFFFFFFFC

    def test_section_over_the_section_table(self) -> None:
        # The section's data starts at 0x200, before the section table (0x1F8 to 0x248) ends: it holds its own header.
        z = _build([(0x1000, 0x1000, 0x200, 0x400), (0x2000, 0x1000, 0x600, 0x200)], {}, {0x400: b"\x08UPX" * 64})
        assert _groups(z)[0]
        table = EXTRACTOR.item_table(z)
        assert _exact(predict_insert_gap(EXTRACTOR, table, z, True, bytes(0x600)))
        assert _exact(predict_header_growth(EXTRACTOR, table, z, bytes(0x600)))
        assert all(_exact(predict_rename(EXTRACTOR, table, z, i, b"UPX1")) for i in range(2))

    def test_directory_past_the_sections(self) -> None:
        # The resources start past the only section, at an address below the file's length. The added section takes it.
        z = _build([(0x1000, 0x1000, 0x400, 0x2000)], {2: (0x3010, 0x400)}, {}, size=0x4000)
        assert _groups(z) == (False, True)

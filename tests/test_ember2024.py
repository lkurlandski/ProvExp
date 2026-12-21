"""
Tests for the EMBER-2024 feature set (featuresets/ember2024/features.py).

Most of these tests need real executables in tests/data/ (see pipeline/setup/make_fixtures.py) and are skipped without them.
"""

import collections
import inspect
import struct
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import warnings

from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st
import numpy as np
import pefile
import pytest
from sklearn.feature_extraction import FeatureHasher

from provexp.boxmatrix import Pieces
from provexp.featuresets.ember2024 import features
from provexp.featuresets.ember2024.features import ExportsInfo
from provexp.featuresets.ember2024.features import HeaderFileInfo
from provexp.featuresets.ember2024.features import ImportsInfoMerged
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import field_range
from provexp.featuresets.ember2024.features import hash_indices
from provexp.featuresets.ember2024.features import DataDirectoriesReserved
from provexp.featuresets.ember2024.features import StringExtractorFixed
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.features import merge_import_descriptors
from provexp.featuresets.ember2024.features import rva_string_range
from provexp.provenance import Provenance

from tests.reference.thrember_features import PEFeatureExtractor as ReferenceExtractor

warnings.filterwarnings("ignore", category=SyntaxWarning)


ROOT = Path(__file__).parent.parent
DATA = ROOT / "tests" / "data"
FILES = sorted(f for f in DATA.glob("*/*") if f.is_file())

EXTRACTOR = PEFeatureExtractor()
REFERENCE = ReferenceExtractor()
NAMES = EXTRACTOR.feature_names
INDEX = {n: i for i, n in enumerate(NAMES)}

# Features whose value is a count (or sum) of exactly the units of contribution they receive.
COUNT_FEATURES = [
    "general:size",
    "strings:numstrings",
    "strings:printables",
    "section:num_sections",
    "section:num_zero_size",
    "section:num_empty_name",
    "section:num_rx",
    "section:num_w",
    "section:overlay_size",
    "richheader:num_pairs",
]
COUNT_FEATURES += [n for n in NAMES if n.startswith("strings:regex_")]


def needs_files() -> None:
    if not FILES:
        pytest.skip(f"No test files found in {DATA.as_posix()} (see pipeline/setup/make_fixtures.py).")


@lru_cache(maxsize=4)
def _contribution_pieces(prov: Provenance) -> Pieces:
    """The canonical form of the raw contributions, computed once per (module-scoped) sample."""
    return prov.contributions.pieces()


def column_ranges(prov: Provenance, col: int) -> list[tuple[int, int]]:
    """The byte ranges with nonzero raw contributions to a feature."""
    pieces = _contribution_pieces(prov)
    mask = pieces.col == col
    return list(zip(pieces.lo[mask].tolist(), pieces.hi[mask].tolist()))


@pytest.fixture(scope="module", params=FILES, ids=[f.name[:16] for f in FILES])
def sample(request: pytest.FixtureRequest) -> tuple[bytes, np.ndarray, Provenance]:
    data = Path(request.param).read_bytes()
    x, prov = EXTRACTOR.feature_vector_with_provenance(data)
    return data, x, prov


################################################################################
# Feature Names and Hashing
################################################################################


def test_feature_names() -> None:
    assert len(NAMES) == EXTRACTOR.dim == 2568
    assert len(set(NAMES)) == len(NAMES)
    for fe in EXTRACTOR.features:
        assert len(fe.feature_names) == fe.dim


@given(st.lists(st.text(min_size=0, max_size=12), min_size=1, max_size=16), st.sampled_from([10, 32, 50, 128, 1024]))
@settings(max_examples=100, deadline=None)
def test_hash_indices(items: list[str], n: int) -> None:
    """The bucket of each item matches FeatureHasher, for both input types and either sign convention."""
    buckets = hash_indices(n, items)
    for item, b in zip(items, buckets, strict=True):
        for alternate_sign in (True, False):
            for X in (
                FeatureHasher(n, input_type="string", alternate_sign=alternate_sign).transform([[item]]),
                FeatureHasher(n, input_type="pair", alternate_sign=alternate_sign).transform([[(item, 7.0)]]),
            ):
                assert X.tocsr().indices.tolist() == [b]


################################################################################
# Equivalence with thrember
################################################################################


def test_feature_vector_is_identical(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    data, x, _ = sample
    reference = REFERENCE.feature_vector(data)  # type: ignore[no-untyped-call]
    assert np.array_equal(x, reference, equal_nan=True)
    assert np.array_equal(EXTRACTOR.feature_vector(data), reference, equal_nan=True)  # type: ignore[no-untyped-call]


################################################################################
# Provenance
################################################################################


def test_shape_and_axioms(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    data, _, prov = sample
    assert prov.shape == (len(data) + 1, EXTRACTOR.dim)  # The null element is the last row.
    assert prov.feature_names == NAMES
    prov.check_axioms()
    Provenance(prov.contributions, empty="ignore").check_axioms()


def test_count_features(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    """Count features receive exactly as many units of contribution as their value."""
    _, x, prov = sample
    for name in COUNT_FEATURES:
        i = INDEX[name]
        assert np.isclose(prov.colsum[i], x[i]), name


def test_histograms(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    """Every histogram bin receives one unit of contribution per counted byte."""
    data, _, prov = sample
    raw = REFERENCE.raw_features(data)
    for group, counts in [
        ("histogram", raw["histogram"]),
        ("byteentropy", raw["byteentropy"]),
        ("strings", [raw["strings"]["printabledist"]]),
    ]:
        cols = [i for i, n in enumerate(NAMES) if n.startswith(f"{group}:")]
        if group == "strings":
            cols = [i for i in cols if NAMES[i].startswith("strings:printable_")]
            counts = counts[0]
        assert np.allclose(prov.colsum[cols], counts), group


def test_histogram_support(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    """The provenance of each byte histogram bin is exactly the positions of that byte value."""
    data, _, prov = sample
    a = np.frombuffer(data, dtype=np.uint8)
    for v in np.unique(a)[:8]:
        positions = np.concatenate([np.arange(lo, hi) for lo, hi in column_ranges(prov, INDEX[f"histogram:byte_{v:02x}"])])
        assert np.array_equal(positions, np.flatnonzero(a == v))


def test_header_fields(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    """Each header feature's provenance is exactly the bytes of the field it is read from."""
    data, _, prov = sample
    pe = _parse(data)
    if pe is None:
        pytest.skip("Not a PE file.")
    for header_name, field in HeaderFileInfo._fields:
        structure = getattr(pe, header_name)
        lo, hi = field_range(structure, field)
        assert column_ranges(prov, INDEX[f"header:{header_name.lower()}_{field}"]) == [(lo, hi)]
        assert int.from_bytes(data[lo:hi], "little") == getattr(structure, field)


def test_import_and_export_names(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    """The byte ranges used for imported and exported names contain those names."""
    data, _, _ = sample
    pe = _parse(data)
    if pe is None:
        pytest.skip("Not a PE file.")
    for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
        r = rva_string_range(pe, entry.struct.Name, len(entry.dll))
        if r is not None:
            assert data[r[0]:r[1]] == entry.dll
        for imp in entry.imports:
            if imp.name and imp.name_offset is not None:
                assert data[imp.name_offset:imp.name_offset + len(imp.name)] == imp.name
    if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
        for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if exp.name and exp.name_offset is not None:
                assert data[exp.name_offset:exp.name_offset + len(exp.name)] == exp.name


def test_non_pe_features_are_empty(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    """If the file does not parse, only the format-agnostic feature types receive contributions."""
    data, _, prov = sample
    if _parse(data) is not None:
        pytest.skip("A PE file.")
    agnostic = ("general:", "histogram:", "byteentropy:", "strings:")
    for i, name in enumerate(NAMES):
        if not name.startswith(agnostic):
            assert prov.is_empty[i], name


def test_pullback_completeness(sample: tuple[bytes, np.ndarray, Provenance]) -> None:
    _, _, prov = sample
    a = np.random.default_rng(0).normal(size=prov.num_features)
    assert np.isclose(prov.pullback(a).sum(), a.sum())
    ignore = Provenance(prov.contributions, empty="ignore")
    assert np.isclose(ignore.pullback(a).sum(), a[~ignore.is_empty].sum())


def test_ordinal_only_exports() -> None:
    """pefile omits the address offset of exports found only by ordinal; their provenance is the address table entry."""
    exp = pefile.ExportData(ordinal=7, address=0x1234, name=None, forwarder=None)
    assert getattr(exp, "address_offset", None) is None
    directory = SimpleNamespace(struct=SimpleNamespace(AddressOfFunctions=0x2000, Base=5))
    pe = SimpleNamespace(DIRECTORY_ENTRY_EXPORT=SimpleNamespace(symbols=[exp], struct=directory.struct), get_offset_from_rva=lambda rva: rva - 0x1C00)
    feature = ExportsInfo()  # type: ignore[no-untyped-call]
    C = feature.provenance(bytes(0x1000), pe)
    col = 1 + hash_indices(128, ["ordinal7"])[0]
    pieces = C.pieces()
    assert list(zip(pieces.col.tolist(), pieces.lo.tolist(), pieces.hi.tolist())) == [(col, 0x408, 0x40C)]


def _parse(data: bytes) -> pefile.PE | None:
    try:
        return pefile.PE(data=data)
    except (pefile.PEFormatError, AttributeError):
        return None


################################################################################
# Speed-up of the string features (an exact replacement added on top of thrember)
################################################################################


class TestSpeedups:

    @pytest.mark.parametrize("text", [
        b"",
        b"short",
        b"C:/Windows\x00https://example.com/a?b=c\x00\x01.click(here)\x00x.clickme now\x00",
        b"HKCU\\Software\x00\x00KHLMstart\x00192.168.001.010 and 10.0.0.1\x00aa:bb:cc:dd:ee:ff\x00",
        b"!This program cannot be run in DOS mode.\r\n$\x00Invoke-Expression powershell GET /index POST /x",
        b"1BoatSLRHtKNngkdXEeobR76b53LETtpyT\x00fe80::1 and 2001:db8:0:0:0:0:2:1\x00/dev/null /proc/self",
        b"PASSWORD password Password\x00\x00\x00mutexmutex\x00ftp://host/x ftp: html<script>\x7f\x7f\x7f\x7f\x7f",
        b"HtMl hTML\x00JAVASCRIPTjavascript PowerShell\x00mutexmutexmutex\x00crypTcrypt\x00GET /GET /\x00\xff",
        b"\x7f\x7f\x7f\x7fhtml\x80http://a\x1fabcd\x00abcde\x00/tmp//tmp/x\x0a/usr/bin/\x20\x20\x20\x20\x20",
    ], ids=range(9))
    def test_strings_raw_features_match_original(self, text: bytes) -> None:
        """Every regex count, at string boundaries included, equals the original per-string search."""
        extractor = features.StringExtractor()  # type: ignore[no-untyped-call]
        original = features._strings_raw_features_original(extractor, text, None)  # type: ignore[no-untyped-call]
        assert features._strings_raw_features(extractor, text, None) == original
        fixed = features.StringExtractorFixed()
        assert features._strings_raw_features(fixed, text, None) == features._strings_raw_features_original(fixed, text, None)  # type: ignore[no-untyped-call]
        assert features._printable_runs(text) == extractor._allstrings.findall(text)

    def test_literal_patterns(self) -> None:
        """The plain words are found by str.find; every other pattern by its regex."""
        literal = {k for k, r in features.StringExtractor()._regexes.items() if features._literal(r) is not None}  # type: ignore[no-untyped-call]
        assert {"html", "powershell", "dos_msg", "get"} <= literal
        assert not {"url", "ipv4_addr", "base64string", ".click(", "registry_key"} & literal

    def test_strings_on_files(self, sample: tuple[bytes, np.ndarray, Provenance]) -> None:
        data, _, _ = sample
        extractor = features.StringExtractor()  # type: ignore[no-untyped-call]
        original = features._strings_raw_features_original(extractor, data, None)  # type: ignore[no-untyped-call]
        assert features._strings_raw_features(extractor, data, None) == original
        assert features._printable_runs(data) == extractor._allstrings.findall(data)


################################################################################
# Speed-up of the byte counts (an exact replacement of collections.Counter, added on top of thrember and pefile)
################################################################################


def _late_values() -> bytes:
    """Bytes whose last values first appear well beyond the first chunk of byte_counter."""
    rng = np.random.default_rng(0)
    return bytes(rng.integers(0, 40, size=3 * (1 << 16), dtype=np.uint8)) + bytes(range(255, 39, -1))


class TestByteCounter:

    @pytest.mark.parametrize("data", [
        b"",
        b"a",
        b"\x00" * 1000,
        bytes(range(256)),
        bytes(range(255, -1, -1)) * 3,
        bytes(np.random.default_rng(1).integers(0, 256, size=100_000, dtype=np.uint8)),
        _late_values(),
        bytearray(b"MZ\x90\x00\x03\x00\x00\x00\x04\x00"),
    ], ids=range(8))
    def test_matches_counter(self, data: bytes) -> None:
        """The same counts in the same order, as a Counter."""
        counts = features.byte_counter(data)
        assert isinstance(counts, collections.Counter)
        assert list(counts.items()) == list(collections.Counter(data).items())

    @pytest.mark.parametrize("data", [[3, 1, 3, 2], "hello", memoryview(b"abca")], ids=["list", "str", "memoryview"])
    def test_other_inputs_fall_back(self, data: object) -> None:
        assert list(features.byte_counter(data).items()) == list(collections.Counter(data).items())  # type: ignore[call-overload]

    def test_installed(self) -> None:
        assert getattr(features, "Counter") is features.byte_counter
        assert getattr(pefile, "Counter") is features.byte_counter

    def test_pefile_on_files(self, sample: tuple[bytes, np.ndarray, Provenance], monkeypatch: pytest.MonkeyPatch) -> None:
        """pefile's warnings and section entropies are the same with and without the replacement."""
        needs_files()
        data, _, _ = sample
        patched = _parse(data)
        monkeypatch.setattr(pefile, "Counter", collections.Counter)
        original = _parse(data)
        if original is None:
            assert patched is None
            return
        assert patched is not None
        assert patched.get_warnings() == original.get_warnings()
        assert [s.get_entropy() for s in patched.sections] == [s.get_entropy() for s in original.sections]


################################################################################
# Guard for the directory parsers (a fix added on top of thrember and pefile)
################################################################################


def _pe_with_debug_entry(debug_type: int, pointer: int, size: int) -> bytes:
    """A minimal PE32 file with one section holding one debug entry of the given type, payload offset, and size."""
    dos = b"MZ" + bytes(0x3A) + struct.pack("<I", 0x40)
    coff = b"PE\0\0" + struct.pack("<HHIIIHH", 0x14C, 1, 0, 0, 0, 0xE0, 0x0102)
    optional = struct.pack(
        "<HBBIIIIIIIIIHHHHHHIIIIHHIIIIII",
        0x10B, 0, 0, 0x200, 0, 0, 0x1000, 0x1000, 0x1000, 0x400000, 0x1000, 0x200,
        6, 0, 0, 0, 6, 0, 0, 0x2000, 0x200, 0, 2, 0, 0x100000, 0x1000, 0x100000, 0x1000, 0, 16,
    )
    directories = bytearray(16 * 8)
    directories[6 * 8:7 * 8] = struct.pack("<II", 0x1000, 28)  # DEBUG: one entry at the start of the section
    section = b".text\0\0\0" + struct.pack("<IIIIIIHHI", 0x200, 0x1000, 0x200, 0x200, 0, 0, 0, 0, 0x60000020)
    headers = (dos + coff + optional + bytes(directories) + section).ljust(0x200, b"\0")
    entry = struct.pack("<IIHHIIII", 0, 0, 0, 0, debug_type, size, 0, pointer)
    return headers + entry.ljust(0x200, b"\0")


class TestDirectoryGuard:

    @pytest.mark.parametrize("pointer,size", [(0x10000, 4), (0x200, 2)])
    def test_crashing_directory_is_skipped(self, pointer: int, size: int) -> None:
        pe = pefile.PE(data=_pe_with_debug_entry(20, pointer, size))
        assert not hasattr(pe, "DIRECTORY_ENTRY_DEBUG")
        assert any("parse_debug_directory failed (AttributeError" in w for w in pe.get_warnings())

    def test_unguarded_pefile_crashes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        for name, parse in features.UNGUARDED_PARSERS.items():
            monkeypatch.setattr(pefile.PE, name, parse)
        with pytest.raises(AttributeError):
            pefile.PE(data=_pe_with_debug_entry(20, 0x10000, 4))

    def test_readable_directory_unchanged(self) -> None:
        data = _pe_with_debug_entry(20, 0x210, 4)
        data = data[:0x210] + struct.pack("<I", 0x41) + data[0x214:]
        (entry,) = pefile.PE(data=data).DIRECTORY_ENTRY_DEBUG
        assert entry.entry.ExDllCharacteristics == 0x41

    def test_extractor_keeps_the_file_a_pe(self) -> None:
        extractor = PEFeatureExtractor()
        x = extractor.feature_vector(_pe_with_debug_entry(20, 0x10000, 4))  # type: ignore[no-untyped-call]
        assert x[extractor.feature_names.index("general:is_pe")] == 1.0

    def test_installed(self) -> None:
        for name, parse in features.UNGUARDED_PARSERS.items():
            # The tables' parsers are wrapped once more (`features.TABLE_PARSERS`).
            assert inspect.unwrap(getattr(pefile.PE, name)) is parse


################################################################################
# Overlay Rule
################################################################################


class TestOverlayRule:

    @staticmethod
    def _with_overlay(debug_size: int) -> pefile.PE:
        """The minimal PE (one section ending at 0x400) with 0x100 bytes appended and the debug extent set to
        `debug_size` (it starts at file offset 0x200)."""
        pe = pefile.PE(data=_pe_with_debug_entry(2, 0, 0) + bytes(range(256)))
        pe.OPTIONAL_HEADER.DATA_DIRECTORY[6].Size = debug_size
        return pe

    def test_installed(self) -> None:
        assert pefile.PE.get_overlay_data_start_offset is features.overlay_data_start_offset

    def test_overlay_after_the_last_section(self) -> None:
        pe = self._with_overlay(28)
        assert pe.get_overlay_data_start_offset() == 0x400
        assert pe.get_overlay() == bytes(range(256))

    @pytest.mark.parametrize("debug_size", [0x201, 0x2F0, 0x2FF])
    def test_debug_extent_does_not_move_the_overlay(self, debug_size: int) -> None:
        pe = self._with_overlay(debug_size)
        assert features.PEFILE_OVERLAY_START(pe) == 0x200 + debug_size
        assert pe.get_overlay_data_start_offset() == 0x400

    def test_section_past_the_end_leaves_no_overlay(self) -> None:
        pe = self._with_overlay(28)
        pe.sections[0].SizeOfRawData = 0x400
        assert features.PEFILE_OVERLAY_START(pe) is not None
        assert pe.get_overlay_data_start_offset() is None

    @pytest.mark.parametrize("path", FILES, ids=[f.name[:16] for f in FILES])
    def test_matches_lief(self, path: Path) -> None:
        lief = pytest.importorskip("lief")
        lief.logging.disable()
        data = path.read_bytes()
        pe, binary = _parse(data), lief.PE.parse(list(data))
        if pe is None or binary is None or not pe.sections:
            pytest.skip("Not a PE file with sections.")
        overlay = len(binary.overlay)
        assert pe.get_overlay_data_start_offset() == (len(data) - overlay if overlay else None)


################################################################################
# Merged Import Descriptors
################################################################################


class TestImportsInfoMerged:

    @staticmethod
    def _duplicate_descriptor(path: Path, out: Path) -> bytes:
        """The file with a second import descriptor for its largest DLL, importing `Sleep` (written by LIEF to `out`)."""
        lief = pytest.importorskip("lief")
        binary = lief.PE.parse(path.as_posix())
        if binary is None or not binary.imports:
            pytest.skip("No imports.")
        dll = max(binary.imports, key=lambda i: len(i.entries)).name
        binary.add_import(dll).add_entry("Sleep")
        config = lief.PE.Builder.config_t()
        config.imports = True
        binary.write(out.as_posix(), config)
        return out.read_bytes()

    def test_merge_replaces_imports(self) -> None:
        extractor = merge_import_descriptors(PEFeatureExtractor())
        assert sum(isinstance(fe, ImportsInfoMerged) for fe in extractor.features) == 1
        assert extractor.feature_names == NAMES
        with pytest.raises(ValueError):
            merge_import_descriptors(extractor)

    def test_same_without_duplicates(self, sample: tuple[bytes, np.ndarray, Provenance]) -> None:
        """On files with one descriptor per DLL, the features and provenance equal thrember's."""
        needs_files()
        data, x, prov = sample
        pe = _parse(data)
        dlls = [e.dll for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])] if pe is not None else []
        if len(dlls) != len(set(dlls)):
            pytest.skip("The file repeats a DLL.")
        x_m, prov_m = merge_import_descriptors(PEFeatureExtractor()).feature_vector_with_provenance(data)
        assert np.array_equal(x, x_m)
        assert np.array_equal(prov.contributions.pieces().col, prov_m.contributions.pieces().col)
        assert np.array_equal(prov.contributions.pieces().lo, prov_m.contributions.pieces().lo)

    def test_duplicate_descriptor_keeps_functions(self, tmp_path: Path) -> None:
        """thrember drops the earlier descriptor's functions; the merged version keeps all of them plus the new one."""
        needs_files()
        malware = sorted(f for f in (DATA / "malware").glob("*") if f.is_file())
        data = self._duplicate_descriptor(malware[0], tmp_path / "duplicate.exe")
        original = EXTRACTOR.feature_vector(data)  # type: ignore[no-untyped-call]
        merged = merge_import_descriptors(PEFeatureExtractor()).feature_vector(data)  # type: ignore[no-untyped-call]
        pe = _parse(data)
        assert pe is not None
        total = sum(len(e.imports) for e in pe.DIRECTORY_ENTRY_IMPORT)
        assert merged[INDEX["imports:num_imports"]] == total
        assert original[INDEX["imports:num_imports"]] < total


################################################################################
# The RESERVED Directory and the String Patterns (fixes added on top of thrember)
################################################################################


def _fewer_directories(data: bytes, n: int) -> bytes:
    """The file with `n` data directories declared, and a nonzero Size in the last one kept (written in place)."""
    pe = _parse(data)
    if pe is None or len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) != 16:
        pytest.skip("Not a PE file with 16 data directories.")
    out = bytearray(data)
    lo, hi = field_range(pe.OPTIONAL_HEADER, "NumberOfRvaAndSizes")
    out[lo:hi] = struct.pack("<I", n)
    lo, hi = field_range(pe.OPTIONAL_HEADER.DATA_DIRECTORY[n - 1], "Size")
    out[lo:hi] = struct.pack("<I", 0x48)
    return bytes(out)


class TestFixQuirks:

    def test_installs_every_fix(self) -> None:
        extractor = fix_quirks(PEFeatureExtractor())
        kinds = [type(fe) for fe in extractor.features]
        assert ImportsInfoMerged in kinds and DataDirectoriesReserved in kinds and StringExtractorFixed in kinds
        assert extractor.feature_names == NAMES
        with pytest.raises(ValueError):
            fix_quirks(extractor)

    def test_same_with_sixteen_directories(self, sample: tuple[bytes, np.ndarray, Provenance]) -> None:
        """With 16 directories declared, the entry skipped is the RESERVED one either way."""
        needs_files()
        data, x, prov = sample
        pe = _parse(data)
        if pe is None or len(pe.OPTIONAL_HEADER.DATA_DIRECTORY) != 16:
            pytest.skip("Not a PE file with 16 data directories.")
        original, fixed = features.DataDirectories(), DataDirectoriesReserved()  # type: ignore[no-untyped-call]
        raw = original.raw_features(data, pe)  # type: ignore[no-untyped-call]
        assert np.array_equal(original.process_raw_features(raw), fixed.process_raw_features(raw))  # type: ignore[no-untyped-call]
        assert np.array_equal(original.provenance(data, pe).pieces().lo, fixed.provenance(data, pe).pieces().lo)

    @pytest.mark.parametrize("n,name", [(15, "com_descriptor"), (3, "resource")])
    def test_fewer_directories_keep_the_last(self, n: int, name: str) -> None:
        """thrember drops the last declared directory; the fix reads it, and its provenance and items record it."""
        needs_files()
        data = _fewer_directories(FILES[0].read_bytes(), n)
        col = INDEX[f"datadirectories:{name}_size"]
        assert EXTRACTOR.feature_vector(data)[col] == 0  # type: ignore[no-untyped-call]
        extractor = fix_quirks(PEFeatureExtractor())
        x, prov = extractor.feature_vector_with_provenance(data)
        assert x[col] == 0x48
        pe = _parse(data)
        assert pe is not None
        lo, hi = field_range(pe.OPTIONAL_HEADER.DATA_DIRECTORY[n - 1], "Size")
        assert column_ranges(prov, col) == [(lo, hi)]
        fields = [i for i in extractor.item_table(data).items if i.kind == "field" and i.group == "datadirectories"]
        assert len(fields) == 2 * n

    @pytest.mark.parametrize("text,regex,original,fixed", [
        (b"SOFTWARE\\HKEY_LOCAL_MACHINE\x00HKLM\\Run\x00", "registry_key", 0, 2),
        (b"KHEY_typo\x00HKCU\\Software\x00", "registry_key", 2, 1),
        (b"mail admin@example.com now\x00aa:bb:cc:dd:ee:ff\x00", "email_addr", 1, 1),
        (b"no mail here\x00a.b@c\x00x@y.zz\x00", "email_addr", 0, 1),
        (b"button.click()\x00xxclick\x00", ".click(", 2, 1),
    ])
    def test_string_patterns(self, text: bytes, regex: str, original: int, fixed: int) -> None:
        """Each fixed pattern counts what its name says (here the strings containing it), and agrees with the slow path."""
        thrember, ours = features.StringExtractor(), StringExtractorFixed()  # type: ignore[no-untyped-call]
        assert thrember.regex_idxs == ours.regex_idxs
        assert thrember.raw_features(text, None)["string_counts"].get(regex, 0) == original  # type: ignore[no-untyped-call]
        assert ours.raw_features(text, None)["string_counts"].get(regex, 0) == fixed  # type: ignore[no-untyped-call]
        assert features._strings_raw_features_original(ours, text, None) == ours.raw_features(text, None)  # type: ignore[no-untyped-call]

    def test_email_pattern_is_linear(self) -> None:
        """A long run of address characters with no @ is searched quickly (every repeat is bounded)."""
        ours = StringExtractorFixed()
        ours.raw_features(b"a" * 200_000, None)  # type: ignore[no-untyped-call]


"""
Tests for the layer-2 re-encodings of EMBER v3 (featuresets/ember2024/sums.py).

Most of these tests need real executables in tests/data/ (see pipeline/setup/make_fixtures.py) and are skipped without them.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
import warnings

import numpy as np
import pefile
import pytest

from provexp.featuresets.ember2024.catalogue import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.catalogue import section_data_starts
from provexp.featuresets.ember2024.catalogue import written_add_section
from provexp.featuresets.ember2024.edits import insert_gap
from provexp.featuresets.ember2024.features import ExportsInfo
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.features import fix_quirks
from provexp.featuresets.ember2024.features import field_range
from provexp.featuresets.ember2024.features import section_table_end
from provexp.featuresets.ember2024.sums import SUMS_GROUPS
from provexp.featuresets.ember2024.sums import BodyByteEntropyHistogram
from provexp.featuresets.ember2024.sums import ExportsSplit
from provexp.featuresets.ember2024.sums import SumsExportsFeatureExtractor
from provexp.featuresets.ember2024.sums import SumsFeatureExtractor
from provexp.featuresets.ember2024.sums import body_layout
from provexp.featuresets.ember2024.sums import body_regions
from provexp.featuresets.ember2024.sums import signed_bucket
from provexp.items import evaluate

warnings.filterwarnings("ignore", category=SyntaxWarning)


ROOT = Path(__file__).parent.parent
DATA = ROOT / "tests" / "data"
FILES = sorted(f for f in DATA.glob("*/*") if f.is_file())[:12]

SUMS = SumsFeatureExtractor()
BASE = fix_quirks(PEFeatureExtractor())
NAMES = SUMS.feature_names
INDEX = {n: i for i, n in enumerate(NAMES)}
SUMS_COLUMNS = np.array([i for i, n in enumerate(NAMES) if n.split(":")[0] in SUMS_GROUPS])


def needs_files() -> None:
    if not FILES:
        pytest.skip(f"No test files found in {DATA.as_posix()} (see pipeline/setup/make_fixtures.py).")


def _parse(data: bytes) -> Optional[pefile.PE]:
    try:
        return pefile.PE(data=data)
    except Exception:
        return None


@pytest.fixture(scope="module", params=FILES, ids=[f.name[:12] for f in FILES])
def sample(request: pytest.FixtureRequest) -> tuple[bytes, np.ndarray]:
    data = request.param.read_bytes()
    return data, SUMS.feature_vector(data)  # type: ignore[no-untyped-call]


################################################################################
# Extractor
################################################################################


class TestItems:

    def test_g1(self, sample: tuple[bytes, np.ndarray]) -> None:
        # The readouts over the item table reproduce the re-encoded groups bit for bit (G1 for sums).
        data, x = sample
        y = evaluate(SUMS.item_table(data), SUMS.readouts)
        np.testing.assert_array_equal(y[SUMS_COLUMNS], x[SUMS_COLUMNS])

    def test_body_items_in_regions(self, sample: tuple[bytes, np.ndarray]) -> None:
        data, _ = sample
        layout = body_layout(data, _parse(data))
        table = SUMS.item_table(data)
        for item in table.items:
            if item.kind.startswith("body_"):
                assert item.locating
                assert any(r.range[0] <= lo and hi <= r.range[1] for lo, hi in item.members for r in layout)


class TestSumsFeatureExtractor:

    def test_layout(self) -> None:
        assert NAMES[:BASE.dim] == BASE.feature_names
        assert SUMS.dim == len(NAMES) == BASE.dim + 256 + 256 + (2 + 96 + 77) + 400
        assert len(set(NAMES)) == len(NAMES)

    def test_prefix_is_merged_extractor(self, sample: tuple[bytes, np.ndarray]) -> None:
        needs_files()
        data, x = sample
        assert np.array_equal(x[:BASE.dim], BASE.feature_vector(data))  # type: ignore[no-untyped-call]

    @pytest.mark.parametrize("kind", ["size", "vsize", "entropy", "characteristics"])
    def test_split_buckets_sum_to_original(self, sample: tuple[bytes, np.ndarray], kind: str) -> None:
        needs_files()
        _, x = sample
        original = x[[INDEX[f"section:{kind}_hash_{i}"] for i in range(50)]]
        pos = x[[INDEX[f"section_split:{kind}_hash_{i}_pos"] for i in range(50)]]
        neg = x[[INDEX[f"section_split:{kind}_hash_{i}_neg"] for i in range(50)]]
        assert np.all(pos >= 0) and np.all(neg >= 0)
        np.testing.assert_allclose(pos - neg, original, rtol=1e-5, atol=1e-2)

    def test_body_histogram_counts_regions(self, sample: tuple[bytes, np.ndarray]) -> None:
        needs_files()
        data, x = sample
        regions = body_regions(data, _parse(data))
        total = x[[INDEX[f"body_histogram:byte_{b:02x}"] for b in range(256)]].sum()
        assert total == sum(hi - lo for lo, hi in regions)

    def test_body_strings_at_most_file_strings(self, sample: tuple[bytes, np.ndarray]) -> None:
        """Strings of the body regions are (pieces of) the file's strings, so there are no more printables."""
        needs_files()
        _, x = sample
        assert x[INDEX["body_strings:printables"]] <= x[INDEX["strings:printables"]]


################################################################################
# Body regions
################################################################################


def _upx_like(data: bytes) -> bytes:
    """The file with SizeOfHeaders raised to 4,096, so that section data starts below it, as in UPX's output."""
    pe = _parse(data)
    if pe is None or pe.OPTIONAL_HEADER.SectionAlignment < 0x1000 or pe.OPTIONAL_HEADER.FileAlignment != 0x200:
        pytest.skip("Needs a PE with sections aligned to pages and data to 512 bytes.")
    if len(section_data_starts(pe)) < 2 or section_data_starts(pe)[0] >= 0x1000:
        pytest.skip("Needs two sections with data, the first in the first page.")
    lo, hi = field_range(pe.OPTIONAL_HEADER, "SizeOfHeaders")
    return data[:lo] + (0x1000).to_bytes(4, "little") + data[hi:]


def _body_sums(data: bytes) -> np.ndarray:
    """The body groups' features, without the regexes that end in a word boundary (two-sided by design)."""
    boundary = {"body_strings:regex_" + k for k in ("ipv4_addr", "ipv6_addr", "mac_addr", "email_addr")}
    x = SUMS.feature_vector(data)  # type: ignore[no-untyped-call]
    body: np.ndarray = x[[j for j in SUMS_COLUMNS if NAMES[j].startswith("body_") and NAMES[j] not in boundary]]
    return body


class TestBodyRegions:

    def test_not_a_pe(self) -> None:
        assert body_regions(b"not a PE file", None) == []

    def test_within_file_and_out_of_headers(self, sample: tuple[bytes, np.ndarray]) -> None:
        needs_files()
        data, _ = sample
        pe = _parse(data)
        if pe is None:
            pytest.skip("Not a PE.")
        headers = pe.OPTIONAL_HEADER.SizeOfHeaders
        starts = section_data_starts(pe)
        for lo, hi in body_regions(data, pe):
            assert lo < hi <= len(data)
            # Past the headers, or in section data that starts inside them, but never in the section table.
            assert lo >= headers or (starts[0] <= lo and lo >= section_table_end(pe))

    def test_data_below_size_of_headers(self, sample: tuple[bytes, np.ndarray]) -> None:
        """
        On a file whose section data starts below SizeOfHeaders (as UPX's output), that data is body, and gaps before
        the first section (where the published attacks insert), before the second, and before both lower no body sum.
        """
        needs_files()
        data = _upx_like(sample[0])
        pe = _parse(data)
        assert pe is not None
        first, second = section_data_starts(pe)[:2]
        assert first < pe.OPTIONAL_HEADER.SizeOfHeaders
        assert min(lo for lo, _ in body_regions(data, pe)) == first
        gap = np.random.default_rng(0).integers(0, 256, 0x200, dtype=np.uint8).tobytes()
        before = _body_sums(data)
        for at in (first, second):
            for k in (1, 2, 4, 8):
                once = insert_gap(data, False, gap * k, at)
                assert once is not None
                # The windows step by 1,024 bytes, so an odd number of 512-byte units moves the tiling if a cut stays.
                assert np.all(_body_sums(once) >= before)
                again = insert_gap(once, False, gap * 3)
                assert again is not None
                assert np.all(_body_sums(again) >= _body_sums(once))

    def test_section_after_overlay_keeps_body(self, sample: tuple[bytes, np.ndarray]) -> None:
        """
        A section added after the overlay turns it into a gap between sections (pefile finds no overlay), which stays
        body: no re-encoded body count falls (G7), except the regexes that end in a word boundary.
        """
        needs_files()
        from provexp.featuresets.ember2024.edits import DATA_CHARACTERISTICS
        from provexp.featuresets.ember2024.edits import add_section
        data, x = sample
        pe = _parse(data)
        if pe is None or pe.get_overlay_data_start_offset() is None:
            pytest.skip("Not a PE with an overlay.")
        added = add_section(data, b".pv0", bytes(range(256)) * 8, DATA_CHARACTERISTICS, before_overlay=False)
        if added is None:
            pytest.skip("No room for another section header.")
        x_new = SUMS.feature_vector(added[0])  # type: ignore[no-untyped-call]
        body = [j for j in SUMS_COLUMNS if NAMES[j].startswith("body_")]
        lowered = [NAMES[j] for j in body if x_new[j] < x[j]]
        boundary = {"body_strings:regex_" + k for k in ("ipv4_addr", "ipv6_addr", "mac_addr", "email_addr")}
        assert set(lowered) <= boundary


    def test_unaligned_section_keeps_body(self, sample: tuple[bytes, np.ndarray]) -> None:
        """
        A section that starts where the file ends, unaligned (MAB-Malware's), shares the bytes before it with the
        overlay and takes none: no body sum falls when it is added, nor under the edits that follow it.
        """
        needs_files()
        rng = np.random.default_rng(0)
        fill = [rng.integers(0, 256, 3 * 1024 + 7, dtype=np.uint8).tobytes() for _ in range(3)]
        data = sample[0] + fill[0]
        pe = _parse(data)
        if pe is None or pe.OPTIONAL_HEADER.SectionAlignment < 0x1000:
            pytest.skip("Needs a PE with sections aligned to pages.")
        data += b"\xff" * ((300 - len(data)) % 512)
        added = written_add_section(data, b".pvu", fill[1], DATA_CHARACTERISTICS, False, aligned=False)
        if added is None:
            pytest.skip("No room for another section header.")
        assert np.all(_body_sums(added) >= _body_sums(data))
        longer = added + fill[2]
        assert np.all(_body_sums(longer) >= _body_sums(added))
        for before in (False, True):
            for aligned in (False, True):
                again = written_add_section(longer, b".pv2", fill[1], DATA_CHARACTERISTICS, before, aligned=aligned)
                if again is not None:
                    assert np.all(_body_sums(again) >= _body_sums(longer))
        gap = insert_gap(longer, False, fill[1][:512] * ((pe.OPTIONAL_HEADER.FileAlignment or 512) // 512))
        if gap is not None:
            assert np.all(_body_sums(gap) >= _body_sums(longer))
        # Right before the unaligned section, whose first 512-byte block then holds the gap's last bytes.
        before_it = insert_gap(added, False, b"\x00" * (pe.OPTIONAL_HEADER.FileAlignment or 512), len(data))
        if before_it is not None:
            assert np.all(_body_sums(before_it) >= _body_sums(added))


################################################################################
# Directions: appending only raises the sums
################################################################################


class TestAppendRaises:

    @pytest.mark.parametrize("seed", [0, 1])
    def test_append_never_lowers(self, sample: tuple[bytes, np.ndarray], seed: int) -> None:
        """
        Appending content (random bytes with printable runs, which can extend a string at the end of the file) never
        lowers a re-encoded feature, except the regexes that end in a word boundary (two-sided by design).
        """
        needs_files()
        data, x = sample
        if _parse(data) is None:
            pytest.skip("Not a PE.")
        rng = np.random.default_rng(seed)
        block = rng.integers(0, 256, 5000, dtype=np.uint8)
        block[:40] = rng.integers(0x41, 0x5b, 40, dtype=np.uint8)
        x_new = SUMS.feature_vector(data + block.tobytes())  # type: ignore[no-untyped-call]
        lowered = [NAMES[j] for j in SUMS_COLUMNS if x_new[j] < x[j]]
        boundary = {"body_strings:regex_" + k for k in ("ipv4_addr", "ipv6_addr", "mac_addr", "email_addr")}
        assert set(lowered) <= boundary

    def test_byteentropy_full_windows_only(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Extending a region keeps every existing window, so the counts only grow."""
        import provexp.featuresets.ember2024.sums as sums
        bh = BodyByteEntropyHistogram()
        data = np.random.default_rng(0).integers(0, 256, 9000, dtype=np.uint8).tobytes()
        counts = []
        for n in (1000, 3000, 6000, 9000):
            # One region spanning the first n bytes.
            monkeypatch.setattr(sums, "body_regions", lambda bytez, pe, n=n: [(0, n)])
            counts.append(np.asarray(bh.raw_features(data, None)))
        assert counts[0].sum() == 0
        for prev, nxt in zip(counts, counts[1:]):
            assert np.all(nxt >= prev)


################################################################################
# Hashing
################################################################################


class TestSignedBucket:

    @pytest.mark.parametrize("key", [".text", ".rsrc", "", "upx0", ".text:MEM_READ"])
    def test_matches_feature_hasher(self, key: str) -> None:
        from sklearn.feature_extraction import FeatureHasher
        x = FeatureHasher(50, input_type="pair").transform([[(key, 2.5)]]).toarray()[0]
        b, sign = signed_bucket(50, key)
        assert x[b] == 2.5 * sign and np.count_nonzero(x) == 1


################################################################################
# The exports split by sign
################################################################################


class TestExportsSplit:

    def test_split(self, sample: tuple[bytes, np.ndarray]) -> None:
        # The sums extractor's features come first, unchanged; positive minus negative part is the signed bucket; and
        # the readouts over the items reproduce the group.
        data, x = sample
        split = SumsExportsFeatureExtractor()
        y = split.feature_vector(data)  # type: ignore[no-untyped-call]
        np.testing.assert_array_equal(y[: len(x)], x)
        parts = y[len(x):].reshape(2, 128)
        assert (parts >= 0).all()
        np.testing.assert_array_equal(parts[0] - parts[1], x[INDEX["exports:export_hash_0"]:][:128])
        np.testing.assert_array_equal(evaluate(split.item_table(data), split.readouts)[len(x):], y[len(x):])

    def test_process(self) -> None:
        # Names of both hash signs, one repeated, and an ordinal: the parts count each once, and their difference is
        # thrember's signed hash.
        names = ["Run", "Start", "Run", "DllMain", "ordinal7", "Stop", "Zlast"]
        parts = ExportsSplit().process_raw_features(names).reshape(2, 128)
        assert parts.sum() == len(names) and (parts.sum(axis=1) > 0).all()
        signed = ExportsInfo().process_raw_features(names)  # type: ignore[no-untyped-call]
        np.testing.assert_array_equal(parts[0] - parts[1], signed[1:])
        assert not ExportsSplit().process_raw_features([]).any()

"""
Tests for provexp.featuresets.ember2024.smoothing and the attack's smoothed engine: the deletions
touch only the region, the region is where Bostani et al. put it, and the smoothed score is the
mean over the copies.

The tests on executables need tests/data/ (see pipeline/setup/make_fixtures.py) and are skipped
without them.
"""

from pathlib import Path
from typing import Any
import warnings

import numpy as np
import pefile
import pytest

from provexp.attacks.adaptive import SmoothedBooster
from provexp.featuresets.ember2024.smoothing import SmoothingConfig
from provexp.featuresets.ember2024.smoothing import delete_suffix
from provexp.featuresets.ember2024.smoothing import deletion_start
from provexp.featuresets.ember2024.smoothing import smoothed_probability
from provexp.featuresets.ember2024.smoothing import smoothed_vectors

warnings.filterwarnings("ignore", category=SyntaxWarning)

ROOT = Path(__file__).parent.parent
DATA = ROOT / "tests" / "data"
FILES = sorted(f for f in DATA.glob("*/*") if f.is_file())[:8]


@pytest.fixture(scope="module", params=FILES, ids=[f.name[:12] for f in FILES])
def sample(request: pytest.FixtureRequest) -> bytes:
    data: bytes = request.param.read_bytes()
    try:
        pefile.PE(data=data, fast_load=True)
    except pefile.PEFormatError:
        pytest.skip("pefile cannot parse this file.")
    return data


class _Extractor:
    """Two features: the length and the byte sum."""

    dim = 2

    def feature_vector(self, data: bytes) -> list[float]:
        return [float(len(data)), float(sum(data))]


class _Booster:
    """Probability = the first feature, scaled."""

    def predict(self, X: Any) -> Any:
        return np.asarray(X)[:, 0] / 1000.0


################################################################################
# The deletions
################################################################################


class TestDeleteSuffix:

    def test_nothing_deleted(self) -> None:
        data = bytes(range(256))
        assert delete_suffix(data, 100, 0.0, np.random.default_rng(0)) == data

    def test_everything_deleted(self) -> None:
        data = bytes(range(256))
        assert delete_suffix(data, 100, 1.0, np.random.default_rng(0)) == data[:100]

    def test_prefix_kept_and_order_kept(self) -> None:
        data = bytes(range(256))
        out = delete_suffix(data, 100, 0.5, np.random.default_rng(0))
        assert out[:100] == data[:100]
        assert list(out[100:]) == sorted(out[100:])
        assert 100 < len(out) < 256

    def test_seeded(self) -> None:
        data = bytes(range(256))
        a = delete_suffix(data, 10, 0.5, np.random.default_rng(3))
        b = delete_suffix(data, 10, 0.5, np.random.default_rng(3))
        assert a == b

    @pytest.mark.parametrize("p, start", [(-0.1, 0), (1.1, 0), (0.5, -1), (0.5, 300)])
    def test_bad_arguments(self, p: float, start: int) -> None:
        with pytest.raises(ValueError):
            delete_suffix(bytes(256), start, p, np.random.default_rng(0))


################################################################################
# The region
################################################################################


class TestDeletionStart:

    def test_not_a_pe(self) -> None:
        assert deletion_start(b"not a PE file") == len(b"not a PE file")

    def test_after_the_last_sections_start(self, sample: bytes) -> None:
        t = deletion_start(sample)
        pe = pefile.PE(data=sample, fast_load=True)
        raw = [s for s in pe.sections if s.SizeOfRawData > 0]
        assert 0 <= t <= len(sample)
        if raw:
            last = max(raw, key=lambda s: s.PointerToRawData + s.SizeOfRawData)
            assert t >= min(len(sample), last.PointerToRawData)

    def test_overlay_in_region(self, sample: bytes) -> None:
        t = deletion_start(sample)
        if t >= len(sample):
            assert deletion_start(sample + b"\x00" * 64) == len(sample)
        assert deletion_start(sample + b"\x00" * 64) == t


################################################################################
# The smoothed score
################################################################################


class TestSmoothed:

    def test_empty_region_one_vector(self) -> None:
        X = smoothed_vectors(_Extractor(), b"not a PE file", 5, 0.99, 0)  # type: ignore[arg-type]
        assert X.shape == (5, 2)
        assert (X == X[0]).all()

    def test_copies_seeded(self, sample: bytes) -> None:
        a = smoothed_vectors(_Extractor(), sample, 4, 0.5, 7)  # type: ignore[arg-type]
        b = smoothed_vectors(_Extractor(), sample, 4, 0.5, 7)  # type: ignore[arg-type]
        assert (a == b).all()
        assert (a[:, 0] <= len(sample)).all()

    def test_probability_is_the_mean(self, sample: bytes) -> None:
        config = SmoothingConfig(6, 0.5, 2)
        X = smoothed_vectors(_Extractor(), sample, 6, 0.5, 2)  # type: ignore[arg-type]
        p = smoothed_probability(_Booster(), _Extractor(), sample, config)  # type: ignore[arg-type]
        assert p == pytest.approx(float(np.mean(X[:, 0] / 1000.0)))

    def test_booster_splits_rows(self) -> None:
        rows = np.array([[1000.0, 0.0, 3000.0, 0.0], [2000.0, 0.0, 2000.0, 0.0]])
        assert SmoothedBooster(_Booster(), 2, 2).predict(rows) == pytest.approx([2.0, 2.0])
        with pytest.raises(ValueError):
            SmoothedBooster(_Booster(), 3, 2).predict(rows)

    @pytest.mark.parametrize("copies, p", [(0, 0.5), (1, 1.5)])
    def test_bad_config(self, copies: int, p: float) -> None:
        with pytest.raises(ValueError):
            SmoothingConfig(copies, p, 0)

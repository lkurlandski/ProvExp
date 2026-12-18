"""
Tests for provexp.models.density: the compression against the authors' code, the sparse draws and
the GPU loop's parts against theirs, the detector, tiny runs of both trainers, and the loaders.
"""

from contextlib import redirect_stdout
import io
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import torch

from provexp.models.density import Compression
from provexp.models.density import DensityDetector
from provexp.models.density import build_network
from provexp.models.density import fit_compression
from provexp.models.density import is_density
from provexp.models.density import load_compression
from provexp.models.density import margins
from provexp.models.density import sparse_draws
from provexp.models.density import standardizer
from provexp.models.density import train_gpu
from provexp.models.density import train_theirs
from provexp.models.density import vendored
from provexp.models.density import write_density


ROWS = 1200


def _rows(seed: int = 0, rows: int = ROWS) -> tuple[np.ndarray, np.ndarray]:
    """Continuous, count, constant, and rare hashed features, as in our extractor."""
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, rows)
    dense = rng.normal(size=(rows, 4)) * [1, 10, 100, 0.1] + y[:, None]
    tailed = np.exp(rng.normal(size=(rows, 3)) * 3)
    counts = rng.poisson([0.5, 2, 6], (rows, 3)).astype(float)
    rare = np.where(rng.random((rows, 14)) < np.linspace(0.01, 0.4, 14),
                    rng.normal(size=(rows, 14)) * 5, 0)
    X = np.concatenate([dense, tailed, counts, np.full((rows, 1), 3.0), rare], axis=1)
    return X.astype(np.float32), y.astype(np.int64)


def _theirs(X: np.ndarray, y: np.ndarray, X_new: np.ndarray, h: float
            ) -> tuple[np.ndarray, np.ndarray]:
    """Their released pipeline: the compressed training matrix, and new rows through `Processor`."""
    with vendored():
        from core import utils  # type: ignore[import-not-found]
        from core.data_utils import Processor  # type: ignore[import-not-found]
        import process_data_bundle as pdb  # type: ignore[import-not-found]
    low, high, bins, parts, rules, kept = [], [], [], [], [], []
    for j in range(X.shape[1]):
        x, (lo, hi, _) = pdb.box_based_outlier(X[:, j].astype(np.float64))
        low.append(lo if lo == hi else x.min())
        high.append(hi if lo == hi else x.max())
        if len(set(x)) > 100:
            x, edges = utils.process_column_histogram(x, 100)
        else:
            edges = sorted(set(x)) + [float("inf")]
        bins.append(edges)
        out, _, rule, left = pdb.compress_values(x, y, x[:2].copy(), j, edges, h, 0)
        parts.append(out)
        rules.append(rule)
        kept.append(left)
    with redirect_stdout(io.StringIO()):
        Z, bundled = pdb.bundle(np.concatenate(parts, axis=1), h)
    processor = Processor(high, low, bins, rules, kept, "bundle", bundled)
    return Z, processor.process(X_new.astype(np.float64))


class TestCompression:

    @pytest.mark.parametrize("seed", range(4))
    @pytest.mark.parametrize("h", [0.08, 0.16])
    def test_same_matrix_as_theirs(self, seed: int, h: float) -> None:
        X, y = _rows(seed)
        compression, L = fit_compression(X, h)
        theirs, _ = _theirs(X, y, X[:5], h)
        np.testing.assert_allclose(L / compression.sizes, theirs, atol=1e-12)
        assert len(compression.rules) > 0

    def test_training_rows_encode_to_the_fitted_matrix(self) -> None:
        X, _ = _rows()
        compression, L = fit_compression(X, 0.08, num_workers=2)
        np.testing.assert_array_equal(compression(X), L)
        np.testing.assert_array_equal(compression(X[:50]), L[:50])  # the one-row path

    def test_new_rows_as_their_processor(self) -> None:
        X, y = _rows(1)
        new, _ = _rows(2, 300)
        compression, _ = fit_compression(X, 0.08)
        _, theirs = _theirs(X, y, new, 0.08)
        np.testing.assert_allclose(compression(new) / compression.sizes, theirs, atol=1e-12)

    def test_save_and_load(self, tmp_path: Path) -> None:
        X, _ = _rows()
        compression, L = fit_compression(X, 0.08)
        compression.save(tmp_path / "c.npz")
        np.testing.assert_array_equal(load_compression(tmp_path / "c.npz")(X), L)

    def test_rejects_bad_arguments(self) -> None:
        X, _ = _rows()
        with pytest.raises(ValueError, match="h must be"):
            fit_compression(X, 0.6)
        compression, _ = fit_compression(X, 0.08)
        with pytest.raises(ValueError, match="Expected"):
            compression(X[:, :3])


class TestLoop:

    def test_draws_as_theirs(self) -> None:
        X, _ = _rows()
        compression, L = fit_compression(X, 0.08)
        with vendored():
            from core import utils
        core = utils.get_coredict(L / compression.sizes)
        utils.transform_as_prob(core)
        draws, usable = sparse_draws(torch.from_numpy(np.ascontiguousarray(L)))
        np.testing.assert_array_equal(usable, np.flatnonzero(core["available_indicies"]))
        for j in range(L.shape[1]):
            levels = np.rint(np.array(core["key"][j]) * compression.sizes[j]).astype(int)
            np.testing.assert_allclose(draws[j].numpy()[levels], core["prob"][j])

    def test_standardizer_as_theirs(self) -> None:
        from sklearn.preprocessing import StandardScaler

        X, _ = _rows()
        _, L = fit_compression(X, 0.08)
        mean, std = standardizer(torch.from_numpy(np.ascontiguousarray(L)))
        s = StandardScaler().fit(L.astype(np.float64))
        np.testing.assert_allclose(mean, s.mean_, atol=1e-12)
        np.testing.assert_allclose(std, s.scale_)

    def test_network_as_theirs(self) -> None:
        with vendored():
            from core.nn import NN  # type: ignore[import-not-found]
        torch.manual_seed(0)
        theirs = NN(20, "ember").net
        torch.manual_seed(0)
        ours = build_network(20)
        assert str(ours) == str(theirs)
        for k, v in theirs.state_dict().items():
            torch.testing.assert_close(ours.state_dict()[k], v)
        assert ours.state_dict().keys() == theirs.state_dict().keys()

    @pytest.mark.skipif(not torch.cuda.is_available(), reason="their trainer needs a GPU")
    def test_same_weights_as_theirs_given_the_same_draws(self, monkeypatch: pytest.MonkeyPatch
                                                         ) -> None:
        """Both loops from one seed, with the order and the sparse draws replaced by one recorded
        stream: initialization, dropout, the batches, the steps and the kept epoch must agree."""
        X, y = _rows(rows=6000)
        compression, L = fit_compression(X, 0.08)
        gap = 1.0 / compression.sizes
        plain = L * gap
        mean, scale = plain.mean(0), plain.std(0)
        scale[scale < 1e-12] = 1
        draws, usable = sparse_draws(torch.from_numpy(np.ascontiguousarray(L)))
        most = int(0.15 * len(usable))

        class Stream:
            """The draws both loops read, in the order they ask for them."""

            def __init__(self) -> None:
                self.gen = torch.Generator().manual_seed(7)

            def order(self, n: int) -> torch.Tensor:
                return real_randperm(n, generator=self.gen)

            def size(self) -> int:
                return int(real_randint(0, most + 1, (), generator=self.gen))

            def levels(self, f: torch.Tensor, n: int) -> torch.Tensor:
                return real_multinomial(draws[f], n, replacement=True, generator=self.gen)

        real_randperm, real_randint = torch.randperm, torch.randint
        real_multinomial = torch.multinomial
        stream = Stream()
        with monkeypatch.context() as m:
            m.setattr(torch, "randperm", lambda n, device=None: stream.order(n).to(device))
            m.setattr(torch, "randint", lambda low, high, size: torch.tensor(stream.size()))
            m.setattr(torch, "multinomial", lambda q, n, replacement: real_multinomial(
                q.cpu(), n, replacement=replacement, generator=stream.gen).to(q.device))
            ours, *_ = train_gpu(L, y, L[:500], y[:500], 4, True, seed=3)

        other = Stream()

        def data_iter(size: int, features: Any, labels: Any = None, shuffle: bool = True) -> Any:
            order = (other.order(len(features)).numpy() if labels is not None
                     else np.arange(len(features)))
            for i in range(0, len(order), size):
                j = order[i:i + size]
                x = torch.FloatTensor(features[j])
                yield x if labels is None else (x, torch.LongTensor(labels[j]))

        def fill(x: torch.Tensor, core: Any, ratio: float) -> torch.Tensor:
            size = other.size()
            if len(x) and size:
                f = usable[other.order(len(usable))[:size]]
                v = other.levels(f, len(x)).T.numpy() * gap[f]
                x[:, f] = torch.FloatTensor((v - mean[f]) / scale[f])
            return x

        with vendored():
            from core.nn import NN
        shared = NN.fit.__globals__["utils"]
        torch.manual_seed(3)
        model = NN(L.shape[1], "ember")
        monkeypatch.setattr(shared, "data_iter", data_iter)
        monkeypatch.setattr(shared, "fill_density", fill)
        model.fit(plain, y, plain[:500], y[:500], 4, "density0")
        for k, v in model.net.state_dict().items():
            np.testing.assert_allclose(ours[k], v.cpu(), atol=2e-3, err_msg=k)

    @pytest.mark.parametrize("boost", [False, True])
    def test_tiny_run(self, boost: bool) -> None:
        X, y = _rows()
        _, L = fit_compression(X, 0.08)
        state, mean, std, log = train_gpu(L, y, L, y, 3, boost, batch_size=256, device="cpu")
        assert len(log) == 3
        m = margins(state, mean, std, L, device="cpu")
        assert np.mean((m > 0) == (y == 1)) > 0.7

    def test_boosting_needs_levels(self) -> None:
        X, y = _rows()
        with pytest.raises(ValueError, match="uint8"):
            train_gpu(X, y, X, y, 1, True, device="cpu")

    @pytest.mark.skipif(not torch.cuda.is_available(), reason="their trainer needs a GPU")
    def test_their_trainer(self) -> None:
        X, y = _rows()
        compression, L = fit_compression(X, 0.08)
        state, mean, std, _ = train_theirs(L, y, L, y, compression.sizes, 3, True)
        assert np.mean((margins(state, mean, std, L) > 0) == (y == 1)) > 0.7


class TestDetector:

    def _write(self, tmp_path: Path) -> tuple[np.ndarray, np.ndarray, list[str], Compression]:
        X, y = _rows()
        compression, L = fit_compression(X, 0.08)
        state, mean, std, _ = train_gpu(L, y, L, y, 2, True, batch_size=256, device="cpu")
        m = margins(state, mean, std, L, device="cpu")
        offset = float(np.quantile(m, 0.6))
        names = [f"f{j}" for j in range(X.shape[1])]
        write_density(tmp_path, state, mean, std, compression, names, offset, m, {})
        return X, m - offset, names, compression

    def test_flags_at_the_threshold(self, tmp_path: Path) -> None:
        X, m, _, _ = self._write(tmp_path)
        assert is_density(tmp_path)
        d = DensityDetector(tmp_path)
        np.testing.assert_allclose(d.logit(X), m, atol=1e-5)
        np.testing.assert_array_equal(d.predict(X) > 0.5, d.logit(X) > 0)

    def test_wider_layout(self, tmp_path: Path) -> None:
        X, _, names, _ = self._write(tmp_path)
        Xw = np.concatenate([np.zeros((len(X), 1)), X[:, ::-1]], axis=1)
        d = DensityDetector(tmp_path, ["extra"] + names[::-1])
        assert d.num_feature() == X.shape[1] + 1
        np.testing.assert_allclose(d.predict(Xw), DensityDetector(tmp_path).predict(X))

    def test_sensitivity(self, tmp_path: Path) -> None:
        X, _, _, compression = self._write(tmp_path)
        s = DensityDetector(tmp_path).sensitivity(X)
        assert s.shape == (X.shape[1],)
        assert np.all(s[compression.sizes == 1] == 0) and s.max() > 0

    def test_loaders(self, tmp_path: Path) -> None:
        from provexp.attacks.adaptive import padded_booster
        from provexp.attacks.adaptive import target_buckets
        from provexp.models.erdalt import load_detector

        X, _, names, _ = self._write(tmp_path)
        assert isinstance(load_detector(tmp_path, names), DensityDetector)
        d: Any = padded_booster(tmp_path, X.shape[1], names)
        assert isinstance(d, DensityDetector)
        assert len(target_buckets(d, names, 3, X)) == 3


class TestVendored:

    def test_restores_other_core_modules(self) -> None:
        from provexp.models import pad

        with pad.vendored():
            import core.defense  # type: ignore[import-not-found]  # noqa: F401
        import sys
        before = sys.modules["core"]
        with vendored():
            from core import nn
        assert sys.modules["core"] is before
        assert "density_boosting" in str(nn.__file__)

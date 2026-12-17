"""
Tests for provexp.models.pad: the scales, the forward pass against the authors' modules, the move
rule and rounding switches of the vendored attack, the shared thresholds, the detector, and a tiny
training run of their trainer.
"""

from pathlib import Path
from typing import Any

import numpy as np
import pytest
import torch

from provexp.models.pad import PADDetector
from provexp.models.pad import PADSettings
from provexp.models.pad import fit_offsets
from provexp.models.pad import fit_scale
from provexp.models.pad import is_pad
from provexp.models.pad import load_scale
from provexp.models.pad import margins
from provexp.models.pad import observed_moves
from provexp.models.pad import pad_logits
from provexp.models.pad import train_pad
from provexp.models.pad import vendored
from provexp.models.pad import write_pad


D = 12


def _model(width: int = D, seed: int = 0) -> Any:
    torch.manual_seed(seed)
    with vendored():
        from core.defense import AdvMalwareDetectorICNN  # type: ignore[import-not-found]
        from core.defense import MalwareDetectionDNN

        kw = dict(dense_hidden_units=[16, 16], dropout=0.6, alpha_=0.2, smooth=False,
                  proc_number=1)
        net = MalwareDetectionDNN(width, 2, device="cpu", name="t", **kw)
        model = AdvMalwareDetectorICNN(net, input_size=width, n_classes=2, device="cpu",
                                       name="t", **kw)
    model = model.double()
    for name, module in model.named_modules():  # their constraint, after random init
        if "non_neg_layer" in name:
            module.weight.data.clamp_(min=0.0)
    return model.eval()


def _attack(removable: np.ndarray, move_rule: str, rounding: bool) -> Any:
    with vendored():
        from core.attack import StepwiseMax  # type: ignore[import-not-found]

        return StepwiseMax(is_attacker=False, device="cpu", manipulation_x=removable.astype(np.int64),
                           omega=[0], api_flag=[False] * len(removable), move_rule=move_rule,
                           rounding=rounding)


class TestScale:

    def test_rank_ends_and_order(self) -> None:
        rng = np.random.default_rng(0)
        X = np.concatenate([np.zeros((60, 3)), rng.exponential(5.0, (40, 3))]).astype(np.float32)
        s = fit_scale(X, "rank")
        Z = s(X)
        assert Z.min() == 0.0 and Z.max() == 1.0
        assert np.all(Z[:60] == 0.0)  # the most common value, the smallest, is 0
        for j in range(3):
            o = np.argsort(X[:, j], kind="stable")
            assert np.all(np.diff(Z[o, j]) >= 0)

    def test_rank_beyond_reference_clips(self) -> None:
        s = fit_scale(np.arange(10, dtype=np.float32).reshape(-1, 1), "rank")
        assert s(np.array([[-5.0], [100.0]])).ravel().tolist() == [0.0, 1.0]

    def test_rank_knots_capped(self) -> None:
        X = np.random.default_rng(1).random((10000, 1))
        s = fit_scale(X, "rank")
        assert s.knots[0].size <= 4098
        assert s(X).min() == 0.0 and s(X).max() == 1.0

    def test_minmax(self) -> None:
        X = np.array([[0.0, 3.0], [10.0, 3.0], [5.0, 3.0]])
        s = fit_scale(X, "minmax")
        assert s(X).tolist() == [[0.0, 0.0], [1.0, 0.0], [0.5, 0.0]]

    def test_save_load(self, tmp_path: Path) -> None:
        X = np.random.default_rng(2).exponential(1.0, (200, 4))
        s = fit_scale(X, "rank")
        s.save(tmp_path / "s.npz")
        t = load_scale(tmp_path / "s.npz")
        assert t.kind == "rank"
        np.testing.assert_array_equal(s(X), t(X))

    def test_slope_matches_difference(self) -> None:
        X = np.random.default_rng(3).exponential(1.0, (300, 2))
        s = fit_scale(X, "rank")
        x = np.array([[0.5, 1.5]])
        h = 1e-7
        np.testing.assert_allclose(s.slope(x), (s(x + h) - s(x)) / h, rtol=1e-4)


class TestObservedMoves:

    def test_raised_and_lowered(self) -> None:
        o = np.array([[1.0, 2.0, 3.0], [1.0, 2.0, 3.0]])
        e = np.array([[2.0, 2.0, 3.0], [1.0, 1.0, 3.0]])
        raised, lowered = observed_moves(o, e)
        assert raised.tolist() == [True, False, False]
        assert lowered.tolist() == [False, True, False]


class TestForward:

    def test_matches_their_modules(self) -> None:
        model = _model()
        Z = torch.rand(50, D, dtype=torch.float64)
        f, g = pad_logits(model.state_dict(), Z)
        with torch.no_grad():
            lf, lg = model.forward(Z)
        torch.testing.assert_close(f, lf[:, 1] - lf[:, 0])
        torch.testing.assert_close(g, lg)

    def test_dnn_alone(self) -> None:
        model = _model()
        Z = torch.rand(20, D, dtype=torch.float64)
        state = {k[len("md_nn_model."):]: v for k, v in model.state_dict().items()
                 if k.startswith("md_nn_model.")}
        f, g = pad_logits(state, Z)
        with torch.no_grad():
            lf = model.forward_f(Z)
        torch.testing.assert_close(f, lf[:, 1] - lf[:, 0])
        assert torch.all(g == 0)


class TestMoveRule:

    def _run(self, move_rule: str, removable: np.ndarray) -> tuple[torch.Tensor, torch.Tensor]:
        model = _model()
        attack = _attack(removable, move_rule, rounding=False)
        x = torch.rand(30, D, dtype=torch.float64)
        y = torch.ones(30, dtype=torch.long)
        l1, l2, linf = attack._perturb(model, x, y, steps=5, lambda_=1.0)
        return x, torch.stack([l1, l2, linf])

    def test_binary_never_moves_high_values_of_unremovable_features(self) -> None:
        x, adv = self._run("binary", np.zeros(D, dtype=bool))
        high = (x > 0.5).expand_as(adv)
        assert torch.all(adv[high] == x.expand_as(adv)[high])

    def test_box_only_raises_unremovable_features(self) -> None:
        x, adv = self._run("box", np.zeros(D, dtype=bool))
        assert torch.all(adv >= x - 1e-12)
        assert torch.any(adv[(x > 0.5).expand_as(adv)] > x.expand_as(adv)[(x > 0.5).expand_as(adv)])

    def test_box_lowers_only_removable_features(self) -> None:
        removable = np.zeros(D, dtype=bool)
        removable[:4] = True
        x, adv = self._run("box", removable)
        fell = adv < x - 1e-12
        assert not torch.any(fell[..., 4:])

    def test_rounding_off_keeps_values_continuous(self) -> None:
        model = _model()
        x = torch.rand(10, D, dtype=torch.float64)
        y = torch.ones(10, dtype=torch.long)
        for rounding in (True, False):
            attack = _attack(np.ones(D, dtype=bool), "box", rounding)
            attack.is_attacker = True
            out = attack.perturb(model, x, y, steps=3, min_lambda_=1.0, max_lambda_=1.0)
            binary = bool(torch.all((out == 0) | (out == 1)))
            assert binary == rounding


class TestOffsets:

    def test_union_within_budget(self) -> None:
        rng = np.random.default_rng(4)
        f, g = rng.normal(size=20000), rng.normal(size=20000)
        a_f, a_g, rate = fit_offsets(f, g, 0.01)
        union = ((f > a_f) | (g > a_g)).mean()
        assert union <= 0.01 and rate > 0.005


class TestDetector:

    def _write(self, tmp_path: Path) -> tuple[Path, Any, np.ndarray]:
        model = _model()
        X = np.random.default_rng(5).exponential(3.0, (400, D))
        scale = fit_scale(X, "rank")
        f, g = margins(model.state_dict(), scale(X), device="cpu")
        offsets = (float(np.quantile(f, 0.9)), float(np.quantile(g, 0.9)))
        names = [f"f{j}" for j in range(D)]
        write_pad(tmp_path, model.state_dict(), scale, names, offsets, 1.0, {})
        return tmp_path, (f, g, offsets), X

    def test_flags_where_either_flags(self, tmp_path: Path) -> None:
        mdir, (f, g, (a_f, a_g)), X = self._write(tmp_path)
        assert is_pad(mdir)
        d = PADDetector(mdir)
        p = d.predict(X)
        np.testing.assert_array_equal(p > 0.5, (f > a_f) | (g > a_g))

    def test_wider_layout(self, tmp_path: Path) -> None:
        mdir, _, X = self._write(tmp_path)
        names = [f"f{j}" for j in range(D)]
        wide = ["extra"] + names[::-1]
        Xw = np.concatenate([np.zeros((len(X), 1)), X[:, ::-1]], axis=1)
        d = PADDetector(mdir, wide)
        assert d.num_feature() == D + 1
        np.testing.assert_allclose(d.predict(Xw), PADDetector(mdir).predict(X))

    def test_sensitivity_shape(self, tmp_path: Path) -> None:
        mdir, _, X = self._write(tmp_path)
        s = PADDetector(mdir).sensitivity(X[:20])
        assert s.shape == (D,) and np.all(s >= 0)


class TestTraining:

    @pytest.mark.parametrize("undefended,precision", [(False, "float64"), (True, "float64"),
                                                      (False, "float32")])
    def test_tiny_run(self, tmp_path: Path, undefended: bool, precision: str) -> None:
        rng = np.random.default_rng(6)
        y = rng.integers(0, 2, 96)
        Z = np.clip(rng.random((96, D)) * 0.5 + y[:, None] * 0.3, 0, 1).astype(np.float32)
        s = PADSettings(epochs=6, batch_size=32, steps=2, hidden=(8, 8), precision=precision)
        state = train_pad(Z, y, Z[:32], y[:32], np.ones(D, dtype=bool), s, tmp_path,
                          device="cpu", undefended=undefended)
        f, _ = pad_logits({k: v.double() for k, v in state.items()},
                          torch.from_numpy(Z.astype(np.float64)))
        assert torch.all(torch.isfinite(f))


class TestLoaders:

    def test_attacks_load_a_pad_directory(self, tmp_path: Path) -> None:
        from provexp.attacks.adaptive import padded_booster
        from provexp.attacks.adaptive import target_buckets
        from provexp.models.erdalt import load_detector

        model = _model()
        X = np.random.default_rng(7).exponential(3.0, (100, D))
        names = [f"f{j}" for j in range(D)]
        write_pad(tmp_path, model.state_dict(), fit_scale(X, "rank"), names, (0.0, 0.0), 1.0, {})
        assert isinstance(load_detector(tmp_path, names), PADDetector)
        d = padded_booster(tmp_path, D, names)
        assert isinstance(d, PADDetector)
        assert len(target_buckets(d, names, 3, X)) == 3

"""Tests for provexp.models.loader: which detector a directory holds, and the layouts it scores."""

from __future__ import annotations

import json
from pathlib import Path

import lightgbm
import numpy as np
import pytest

from provexp.models.either import EitherDetector
from provexp.models.loader import MARKERS
from provexp.models.loader import GBDTDetector
from provexp.models.loader import load_detector

NAMES = ["a", "b", "c"]


def _gbdt(mdir: Path, neutralized: list[int] | None = None, seed: int = 0) -> np.ndarray:
    """Train a small model in `mdir`, the neutralized columns zero; returns its rows."""
    mdir.mkdir(parents=True, exist_ok=True)
    X = np.random.default_rng(seed).normal(size=(400, 3))
    X[:, neutralized or []] = 0.0
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    booster = lightgbm.train({"objective": "binary", "verbose": -1, "num_threads": 1},
                             lightgbm.Dataset(X, y), num_boost_round=5)
    booster.save_model((mdir / "model.txt").as_posix())
    (mdir / "metrics.json").write_text(json.dumps({"neutralized": neutralized}))
    return X


class TestGBDT:

    def test_scores_as_lightgbm(self, tmp_path: Path) -> None:
        X = _gbdt(tmp_path)
        d = load_detector(tmp_path, NAMES)
        booster = lightgbm.Booster(model_file=str(tmp_path / "model.txt"))
        np.testing.assert_array_equal(d.predict(X), np.asarray(booster.predict(X)))
        gain = booster.feature_importance("gain").tolist()
        assert d.importance(NAMES) == dict(zip(NAMES, gain))

    def test_pads_neutralized_columns(self, tmp_path: Path) -> None:
        X = _gbdt(tmp_path, neutralized=[2])
        d = load_detector(tmp_path, NAMES[:2])
        assert d.num_feature() == 2
        np.testing.assert_array_equal(d.predict(X[:, :2]), load_detector(tmp_path).predict(X))

    def test_refuses_other_layouts(self, tmp_path: Path) -> None:
        _gbdt(tmp_path)
        with pytest.raises(RuntimeError):
            load_detector(tmp_path, NAMES[:2])
        with pytest.raises(RuntimeError):
            load_detector(tmp_path, [*NAMES, "d"])


class TestLoadDetector:

    def test_either(self, tmp_path: Path) -> None:
        X = _gbdt(tmp_path / "m0")
        _gbdt(tmp_path / "m1", seed=1)
        (tmp_path / "e").mkdir()
        (tmp_path / "e" / "either.json").write_text(
            json.dumps({"members": ["m0", "m1"], "offsets": [0.0, 0.0]}))
        d = load_detector(tmp_path / "e", NAMES)
        assert isinstance(d, EitherDetector)
        assert d.predict(X).shape == (400,) and set(d.importance(NAMES)) == set(NAMES)

    def test_smoothed_needs_asking(self, tmp_path: Path) -> None:
        _gbdt(tmp_path)
        (tmp_path / "smoothing.json").write_text("{}")
        with pytest.raises(ValueError):
            load_detector(tmp_path, NAMES)
        assert isinstance(load_detector(tmp_path, NAMES, smoothed_base=True), GBDTDetector)

    def test_two_kinds_are_an_error(self, tmp_path: Path) -> None:
        for marker in list(MARKERS)[:2]:
            (tmp_path / marker).write_text("{}")
        with pytest.raises(ValueError):
            load_detector(tmp_path, NAMES)

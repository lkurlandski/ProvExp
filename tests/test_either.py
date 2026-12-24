"""
Tests for provexp.models.either: the combination flags where a member flags, its thresholds share
the false-positive budget equally, and a directory loads its sibling members.
"""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from provexp.models.either import CONFIG_NAME
from provexp.models.either import EitherDetector
from provexp.models.either import equal_share_rate
from provexp.models.either import load_either
from provexp.models.either import member_threshold


class _Column:
    """A detector whose probability is one column of the input."""

    def __init__(self, j: int) -> None:
        self.j = j

    def predict(self, X: Any) -> Any:
        return np.asarray(X)[:, self.j]


def _logit(p: float) -> float:
    return float(np.log(p / (1 - p)))


class TestEitherDetector:

    def test_flags_where_a_member_flags(self) -> None:
        X = np.random.default_rng(0).random((500, 2))
        taus = (0.7, 0.4)
        d = EitherDetector([_Column(0), _Column(1)], [_logit(t) for t in taus])
        flagged = d.predict(X) > 0.5
        expected = (X[:, 0] > taus[0]) | (X[:, 1] > taus[1])
        assert (flagged == expected).all()

    def test_three_members(self) -> None:
        X = np.random.default_rng(3).random((500, 3))
        taus = np.array([0.9, 0.8, 0.7])
        d = EitherDetector([_Column(j) for j in range(3)], [_logit(t) for t in taus])
        assert ((d.predict(X) > 0.5) == (X > taus).any(axis=1)).all()

    def test_flagged_while_one_member_holds(self) -> None:
        # Edits may lower the other members at will: the file a held member flags stays flagged.
        d = EitherDetector([_Column(j) for j in range(3)], [_logit(0.5)] * 3)
        X = np.array([[0.99, 0.9, 0.6], [0.01, 0.2, 0.6]])
        assert (d.predict(X) > 0.5).all()

    def test_needs_two_members(self) -> None:
        with pytest.raises(ValueError):
            EitherDetector([_Column(0)], [0.0])
        with pytest.raises(ValueError):
            EitherDetector([_Column(0), _Column(1)], [0.0])

    def test_num_feature_is_the_members_width(self) -> None:
        class _Wide(_Column):
            def __init__(self, j: int, width: int) -> None:
                super().__init__(j)
                self.width = width

            def num_feature(self) -> int:
                return self.width

        assert EitherDetector([_Wide(0, 3), _Wide(1, 3)], [0.0, 0.0]).num_feature() == 3
        with pytest.raises(RuntimeError):
            EitherDetector([_Wide(0, 3), _Wide(1, 4)], [0.0, 0.0]).num_feature()


class TestEqualShare:

    def test_union_within_budget(self) -> None:
        rng = np.random.default_rng(1)
        benign = [rng.random(20000), rng.random(20000)]
        rate = equal_share_rate(benign, 0.01)
        union = np.zeros(20000, dtype=bool)
        for b in benign:
            union |= b > member_threshold(b, rate)
        assert union.mean() < 0.01
        assert 0.004 < rate <= 0.01

    def test_identical_members_get_the_whole_budget(self) -> None:
        b = np.random.default_rng(2).random(10000)
        assert equal_share_rate([b, b], 0.01) == pytest.approx(0.01, abs=1e-4)


    def test_three_members_share_the_budget(self) -> None:
        rng = np.random.default_rng(4)
        benign = [rng.random(20000) for _ in range(3)]
        rate = equal_share_rate(benign, 0.01)
        union = np.zeros(20000, dtype=bool)
        for b in benign:
            union |= b > member_threshold(b, rate)
        assert union.mean() < 0.01
        assert 0.003 < rate < 0.004


class TestLoad:

    def test_siblings(self, tmp_path: Path) -> None:
        (tmp_path / "either").mkdir()
        (tmp_path / "either" / CONFIG_NAME).write_text(
            json.dumps({"members": ["a", "b"], "offsets": [0.0, 1.0]}))
        seen: list[Path] = []

        def loader(m: Path) -> _Column:
            seen.append(m)
            return _Column(len(seen) - 1)

        d = load_either(tmp_path / "either", loader)
        assert seen == [tmp_path / "a", tmp_path / "b"]
        assert d.offsets.tolist() == [0.0, 1.0]

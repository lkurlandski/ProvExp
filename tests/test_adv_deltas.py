"""
Tests for provexp.attacks.toolkit.adv_deltas: the perturbation vectors ERDALT learns from, read
from the toolkit's rows (one per file and attack) and from the adaptive search's (no attack named).
"""

import json
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from provexp.attacks.toolkit import adv_deltas

NAMES = ["a", "b", "c"]


@pytest.fixture
def store(tmp_path: Path) -> Path:
    """A store whose training split holds two files."""
    root = tmp_path / "store"
    (root / "tr").mkdir(parents=True)
    (root / "manifest.json").write_text(json.dumps({"feature_names": NAMES}))
    np.save(root / "tr" / "X.npy", np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float32))
    pl.DataFrame({"name": ["f0", "f1"], "row": [0, 1]}).write_parquet(root / "tr" / "meta.parquet")
    return root


def _rows(path: Path, X: list[list[float]], **columns: list[str]) -> Path:
    path.mkdir()
    np.save(path / "X.npy", np.array(X, dtype=np.float32))
    pl.DataFrame(columns).write_parquet(path / "files.parquet")
    return path


class TestAdvDeltas:

    def test_toolkit_rows_keep_the_named_attacks(self, tmp_path: Path, store: Path) -> None:
        rows = _rows(tmp_path / "toolkit", [[1, 2, 9], [0, 5, 6]], name=["f0", "f1"],
                     attack=["padding", "gamma_api"])
        assert adv_deltas(rows, store, ["padding"], ["c", "a"]).tolist() == [[6, 0]]

    def test_search_rows_are_all_kept(self, tmp_path: Path, store: Path) -> None:
        rows = _rows(tmp_path / "search", [[0, 5, 6], [1, 2, 9]], name=["f1", "f0"],
                     ops=["sec,ent", "dbg"])
        assert adv_deltas(rows, store, ["padding"], NAMES).tolist() == [[-4, 0, 0], [0, 0, 6]]

    def test_unknown_file(self, tmp_path: Path, store: Path) -> None:
        rows = _rows(tmp_path / "search", [[0, 0, 0]], name=["other"], ops=["app"])
        with pytest.raises(RuntimeError, match="not in"):
            adv_deltas(rows, store, [], NAMES)

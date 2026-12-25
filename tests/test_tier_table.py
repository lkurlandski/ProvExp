"""Table 3's counts (pipeline/6-results/tier_table.py) on small hand-made results."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType
from typing import Any
from typing import Optional

import numpy as np
import polars as pl
import pytest


def _load() -> ModuleType:
    path = Path(__file__).parents[1] / "pipeline" / "6-results" / "tier_table.py"
    spec = importlib.util.spec_from_file_location("tier_table", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["tier_table"] = module
    spec.loader.exec_module(module)
    return module


T = _load()


def _result(done: str, evaded: str = "", lost: str = "", unreadable: str = "") -> dict[str, set[str]]:
    return {"done": set(done), "evaded": set(evaded), "lost": set(lost), "unreadable": set(unreadable)}


def _rows(detector: str, flags: dict[str, set[str]], results: dict[str, Optional[dict[str, set[str]]]],
          ) -> dict[str, dict[str, Any]]:
    rows = T.tier_rows(detector, flags, results, complete=set("abc"), incomplete=set("d"), num_malware=10)
    return {r["tier"]: r for r in rows}


class TestTierRows:
    def test_guarantee_reaches_its_own_tier_only(self) -> None:
        rows = _rows("shifts-only", {"": set("abde")}, {})
        # `e` is in neither population: detected, never guaranteed.
        assert [(rows[t]["guaranteed_complete"], rows[t]["guaranteed_incomplete"]) for t in T.TIERS] == \
            [(2, 1), (2, 1), (0, 0), (0, 0)]

    def test_evasions_carry_to_deeper_tiers(self) -> None:
        rows = _rows("unconstrained", {"": set("abcd")},
                     {"M_add": _result("abcd", evaded="a"), "M_full": _result("abcd", evaded="b")})
        assert rows["M_add"]["still_detected"] == 3
        assert rows["M_shift"]["still_detected"] is None and rows["M_unused"]["still_detected"] is None
        assert rows["M_full"]["still_detected"] == 2

    def test_lost_and_unreadable_files_leave_the_count(self) -> None:
        rows = _rows("unconstrained", {"": set("abcd")},
                     {"M_add": _result("ab", lost="c", unreadable="dz"),
                      "M_full": _result("abc", evaded="c", unreadable="dz")})
        assert (rows["M_add"]["still_detected"], rows["M_add"]["left_out"]) == (2, 2)
        assert rows["M_add"]["share"] == pytest.approx(2 / 8)
        # Evaded at a deeper tier, `c` counts again.
        assert (rows["M_full"]["still_detected"], rows["M_full"]["left_out"]) == (2, 1)

    def test_missing_shard_is_an_error(self) -> None:
        with pytest.raises(RuntimeError, match="no result"):
            _rows("unconstrained", {"": set("ab")}, {"M_add": _result("a")})

    def test_a_search_of_the_uncovered_files_counts_deeper_only(self) -> None:
        # `a` to `d` are covered at Tier I and need no result there; `e` was searched and evaded.
        rows = _rows("content", {"": set("abcde")},
                     {"M_add": _result("e", evaded="e") | {"partial": set()}, "M_unused": _result("abcde")})
        assert rows["M_add"]["ran"] is False and rows["M_add"]["still_detected"] is None
        assert rows["M_unused"]["still_detected"] == 4 and rows["M_unused"]["broken"] == []
        with pytest.raises(RuntimeError, match="no result"):
            _rows("content", {"": set("ae")}, {"M_add": _result("") | {"partial": set()}})

    def test_broken_guarantee_is_reported(self) -> None:
        rows = _rows("content", {"": set("abe")}, {"M_unused": _result("abe", evaded="ae")})
        # `e` carries no guarantee, so its evasion breaks none.
        assert rows["M_unused"]["broken"] == ["a"]

    def test_combination_is_guaranteed_by_its_members(self) -> None:
        flags = {"": set("abc"), "unconstrained": set("abc"), "shifts-only": set("ab"), "content": set("a")}
        rows = _rows("combined", flags, {})
        assert [rows[t]["guaranteed_complete"] for t in T.TIERS] == [2, 2, 1, 1]


class TestStored:
    def _model(self, root: Path, name: str, probs: list[float]) -> Path:
        d = root / name
        d.mkdir()
        frame = pl.DataFrame({"name": list("abcd"), "label": [1, 1, 0, 0], "prob": probs})
        for split in ("vl", "ts"):
            frame.write_parquet(d / f"{split}_predictions.parquet")
        return d

    def test_members_are_held_to_their_share(self, tmp_path: Path) -> None:
        self._model(tmp_path, "unconstrained", [0.9, 0.9, 0.1, 0.1])
        self._model(tmp_path, "content", [0.9, 0.3, 0.1, 0.1])
        mdir = self._model(tmp_path, "combined", [0.9, 0.9, 0.5, 0.1])
        (mdir / "either.json").write_text(json.dumps(
            {"members": ["unconstrained", "content"], "offsets": [0.0, float(np.log(0.5 / 0.5))], "fpr": 0.01}))
        flags = T.flagged(mdir, ["a", "b"], 0.01)
        assert flags == {"": {"a", "b"}, "unconstrained": {"a", "b"}, "content": {"a"}}
        with pytest.raises(ValueError, match="built for"):
            T.flagged(mdir, ["a", "b"], 0.001)

    def test_shards_are_joined_and_repeats_refused(self, tmp_path: Path) -> None:
        for k, name in enumerate("ab"):
            d = tmp_path / "5-attacks" / "adaptive" / "M_unused" / "none" / f"shard-{k}-x"
            d.mkdir(parents=True)
            (d / "adaptive.json").write_text(json.dumps({"threat_model": "M_unused", "defenses": {"content": {}}}))
            pl.DataFrame({"defense": ["content"], "name": [name], "tau": [0.5], "p_adv_real": [0.4 + k],
                          "valid": [True]}).write_parquet(d / "adaptive.parquet")
        found = T.attack_results(tmp_path, "content", "M_unused")
        assert found["done"] == {"a", "b"} and found["evaded"] == {"a"}
        assert T.attack_results(tmp_path, "content", "M_full") is None
        assert T.attack_results(tmp_path, "unconstrained", "M_unused") is None
        assert T.attack_results(tmp_path, "content", "M_unused", "no-clone") is None
        pl.DataFrame({"defense": ["content"], "name": ["a"], "tau": [0.5], "p_adv_real": [0.4], "valid": [True]}
                     ).write_parquet(d / "adaptive.parquet")
        with pytest.raises(RuntimeError, match="two results"):
            T.attack_results(tmp_path, "content", "M_unused")

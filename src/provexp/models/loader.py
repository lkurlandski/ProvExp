"""
One loader for every kind of detector. A model directory is recognized by the file it holds
(`MARKERS`), and one without any is a LightGBM model (`model.txt`).

To add a kind: a module with a class that follows `Detector`, and its line in `MARKERS`.
"""

from __future__ import annotations

from collections.abc import Callable
from collections.abc import Sequence
import json
from pathlib import Path
from typing import Any
from typing import Optional
from typing import Protocol

import lightgbm
import numpy as np
from numpy import typing as npt

from provexp.featuresets.ember2024.smoothing import CONFIG_NAME as SMOOTHING
from provexp.models import density
from provexp.models import either
from provexp.models import erdalt
from provexp.models import pad

__all__ = ["Detector", "GBDTDetector", "MARKERS", "load_detector"]


class Detector(Protocol):
    """What the attacks and the tables ask of a detector."""

    def predict(self, data: Any, *args: Any, **kwargs: Any) -> Any:
        """The malware probability of each feature row."""

    def num_feature(self) -> int:
        """The row width `predict` accepts."""

    def importance(self, feature_names: Sequence[str], X: Optional[npt.NDArray[Any]] = None
                   ) -> dict[str, float]:
        """How much the detector relies on each feature; `feature_names` names the first columns of
        its rows, and `X` holds rows to measure it on, for the kinds that need them."""


class GBDTDetector:
    """
    A LightGBM model, which may read more features than the rows it is given.

    `train_classic.py --neutralize` sets dropped columns to zero in every split. A model whose
    columns past the rows' layout are all neutralized therefore scores the rows padded with zeros
    exactly as it was trained (e.g. the `seed-0-s10-*` models, on rows without the sums).
    """

    def __init__(self, mdir: Path, feature_names: Optional[Sequence[str]] = None) -> None:
        """
        Args:
            mdir: The model directory (`model.txt`; `metrics.json` if the rows are narrower).
            feature_names: The layout of the rows it will score (default: the model's).
        """
        self.booster = lightgbm.Booster(model_file=str(Path(mdir) / "model.txt"))
        n = self.booster.num_feature()
        self.width = n if feature_names is None else len(feature_names)
        self.pad = n - self.width
        if self.pad != 0:
            metrics = json.loads((Path(mdir) / "metrics.json").read_text())
            neutralized = set(metrics.get("neutralized") or [])
            missing = set(range(self.width, n)) - neutralized
            if self.pad < 0 or missing:
                raise RuntimeError(f"{Path(mdir).as_posix()}: {n} features, of which "
                                   f"{len(missing)} past the rows' {self.width} are not "
                                   "neutralized; it cannot score them.")

    def predict(self, data: Any, *args: Any, **kwargs: Any) -> Any:
        """LightGBM's `predict`, on rows padded with zeros where the model reads more features."""
        if self.pad:
            x = np.asarray(data, dtype=np.float64)
            data = np.hstack([x, np.zeros((x.shape[0], self.pad))])
        return self.booster.predict(data, *args, **kwargs)

    def num_feature(self) -> int:
        """The row width `predict` accepts."""
        return self.width

    def feature_importance(self, importance_type: str = "gain") -> npt.NDArray[Any]:
        """LightGBM's importance of every feature the model reads."""
        return np.asarray(self.booster.feature_importance(importance_type))

    def importance(self, feature_names: Sequence[str], X: Optional[npt.NDArray[Any]] = None
                   ) -> dict[str, float]:
        """The split gain of each feature (`X` is not needed)."""
        return dict(zip(feature_names, self.feature_importance("gain").tolist()))


def _load_either(mdir: Path, feature_names: Optional[Sequence[str]]) -> Detector:
    return either.load_either(mdir, lambda member: load_detector(member, feature_names))


MARKERS: dict[str, Callable[[Path, Optional[Sequence[str]]], Detector]] = {
    either.CONFIG_NAME: _load_either,
    erdalt.CONFIG_NAME: erdalt.ERDALTDetector,
    pad.CONFIG_NAME: pad.PADDetector,
    density.CONFIG_NAME: density.DensityDetector,
}


def load_detector(mdir: Path, feature_names: Optional[Sequence[str]] = None,
                  smoothed_base: bool = False) -> Detector:
    """
    The detector of a model directory.

    Args:
        mdir: The model directory.
        feature_names: The layout of the rows it will score (default: the model's own).
        smoothed_base: For a smoothed detector, return the base it averages over copies of a file.
            The caller does the averaging (provexp.featuresets.ember2024.smoothing).

    Returns:
        The detector.
    """
    mdir = Path(mdir)
    if (mdir / SMOOTHING).exists() and not smoothed_base:
        # NOTE: a smoothed detector scores files, not feature rows. Refuse rather than score its
        # base unsmoothed.
        raise ValueError(f"{mdir.as_posix()} is smoothed; its scores need the files.")
    found = [marker for marker in MARKERS if (mdir / marker).exists()]
    if len(found) > 1:
        raise ValueError(f"{mdir.as_posix()} holds more than one kind of detector: {found}.")
    return MARKERS[found[0]](mdir, feature_names) if found else GBDTDetector(mdir, feature_names)

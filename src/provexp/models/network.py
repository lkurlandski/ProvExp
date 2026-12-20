"""
What the neural detectors (ERDALT, PAD, density boosting) share behind LightGBM's `predict`
interface: the choice of their own columns from a wider feature layout, and the ranking of features
that the adaptive attack aims at.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any
from typing import Optional

import numpy as np
from numpy import typing as npt

__all__ = ["NetworkDetector"]


class NetworkDetector:
    """
    A neural detector over named features. A subclass adds `predict` and `sensitivity`.

    Rows may be in the model's own feature layout, or in a wider layout whose `feature_names`
    select the model's columns by name.
    """

    def __init__(self, own_names: Sequence[str],
                 feature_names: Optional[Sequence[str]] = None) -> None:
        """
        Args:
            own_names: The model's features, in order.
            feature_names: The layout of the rows it will score (default: its own).
        """
        self.feature_names: list[str] = list(own_names)
        self.width = len(self.feature_names)
        self.columns: Optional[npt.NDArray[np.int64]] = None
        if feature_names is not None and list(feature_names) != self.feature_names:
            index = {name: j for j, name in enumerate(feature_names)}
            missing = [n for n in self.feature_names if n not in index]
            if missing:
                raise ValueError(f"{len(missing)} of the model's features are not in the given "
                                 f"layout: {missing[:5]}")
            self.columns = np.array([index[n] for n in self.feature_names], dtype=np.int64)
            self.width = len(feature_names)

    def own_columns(self, data: Any, dtype: npt.DTypeLike = np.float64) -> npt.NDArray[Any]:
        """The rows in the model's own layout, as `dtype`."""
        x = np.asarray(data, dtype=dtype)
        if x.ndim != 2:
            raise ValueError(f"Expected a 2-D array, got shape {x.shape}.")
        if x.shape[1] == len(self.feature_names):
            return x
        if self.columns is not None and x.shape[1] == self.width:
            return x[:, self.columns]
        raise ValueError(f"Rows have {x.shape[1]} features; the model takes "
                         f"{len(self.feature_names)}"
                         f"{f' or {self.width}' if self.columns is not None else ''}.")

    def num_feature(self) -> int:
        """The row width `predict` accepts in the given layout (LightGBM's name)."""
        return self.width

    def sensitivity(self, data: Any) -> npt.NDArray[np.float64]:
        """How much the score depends on each feature over the rows, in the model's layout."""
        raise NotImplementedError

    def importance(self, feature_names: Sequence[str], X: Optional[npt.NDArray[Any]] = None
                   ) -> dict[str, float]:
        """The `sensitivity` over `X` by feature name (a network has no split gain)."""
        if X is None:
            raise ValueError("A neural defense needs X to rank its features.")
        return dict(zip(self.feature_names, self.sensitivity(X).tolist()))

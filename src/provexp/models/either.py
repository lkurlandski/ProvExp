"""
A detector that flags an input when any of its members does (Incer et al., 2018, section 6).

Each member flags at its own threshold, and the thresholds share the false-positive budget equally:
every member is set to the same false-positive rate, the largest at which their union stays
within the budget on the benign validation files. The combination's score is the largest margin
of a member's logit over its threshold's logit, mapped back through the sigmoid, so a file is
flagged where the score exceeds one half, and the score can be thresholded and attacked like any
detector's.

A directory holding `either.json` is such a detector: its members are sibling directories, named
in the file with the logits of their thresholds.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Sequence

import numpy as np

__all__ = [
    "CONFIG_NAME",
    "EitherDetector",
    "equal_share_rate",
    "load_either",
    "member_threshold",
]


CONFIG_NAME = "either.json"
EPS = 1e-15


def _logit(p: Any) -> np.ndarray:
    q = np.clip(np.asarray(p, dtype=np.float64), EPS, 1 - EPS)
    return np.asarray(np.log(q / (1 - q)))


def _sigmoid(s: np.ndarray) -> np.ndarray:
    return np.asarray(1.0 / (1.0 + np.exp(-s)))


class EitherDetector:
    """Flags an input when any member's probability exceeds that member's threshold."""

    def __init__(self, members: Sequence[Any], offsets: Sequence[float]) -> None:
        """
        Args:
            members: Detectors with LightGBM's `predict` (malware probabilities), on one layout.
            offsets: The logit of each member's threshold.
        """
        if len(members) < 2 or len(members) != len(offsets):
            raise ValueError(f"Expected two or more members with one offset each, got "
                             f"{len(members)} and {len(offsets)}.")
        self.members = list(members)
        self.offsets = np.asarray(offsets, dtype=np.float64)

    def margins(self, X: Any) -> np.ndarray:
        """Each member's logit minus its threshold's, shape (rows, members)."""
        return np.stack([_logit(m.predict(X)) - a for m, a in zip(self.members, self.offsets)],
                        axis=1)

    def predict(self, data: Any, *args: Any, **kwargs: Any) -> Any:
        """The sigmoid of the largest margin: above one half where some member flags."""
        return _sigmoid(self.margins(data).max(axis=1))

    def num_feature(self) -> int:
        """The row width `predict` accepts, which every member shares (LightGBM's name)."""
        widths = {int(m.num_feature()) for m in self.members}
        if len(widths) != 1:
            raise RuntimeError(f"The members read rows of different widths: {sorted(widths)}.")
        return widths.pop()

    def feature_importance(self, importance_type: str = "gain") -> np.ndarray:
        """The members' importances, each normalized to sum to one, added (for attacks that aim
        at the features a detector weighs most)."""
        total: np.ndarray | None = None
        for m in self.members:
            g = np.asarray(m.feature_importance(importance_type), dtype=np.float64)
            g = g / g.sum() if g.sum() > 0 else g
            total = g if total is None else total + g
        assert total is not None
        return total

    def importance(self, feature_names: Sequence[str], X: np.ndarray | None = None
                   ) -> dict[str, float]:
        """`feature_importance` by feature name (`X` is not needed)."""
        return dict(zip(feature_names, self.feature_importance("gain").tolist()))


def equal_share_rate(benign: Sequence[np.ndarray], fpr: float, steps: int = 50) -> float:
    """
    The false-positive rate per member at which the union of members stays within `fpr`.

    Args:
        benign: Each member's probabilities on the same benign validation files.
        fpr: The combination's false-positive budget.
        steps: Bisection steps.

    Returns:
        The largest rate (to the bisection's precision) whose union rate is below `fpr`.
    """
    if not 0.0 < fpr < 1.0:
        raise ValueError(f"fpr must lie in (0, 1), got {fpr}.")
    lo, hi = 0.0, fpr
    for _ in range(steps):
        mid = (lo + hi) / 2
        union = np.zeros(len(benign[0]), dtype=bool)
        for p in benign:
            union |= p > member_threshold(p, mid)
        lo, hi = (mid, hi) if union.mean() < fpr else (lo, mid)
    return lo


def member_threshold(benign: np.ndarray, rate: float) -> float:
    """The threshold at which a member flags `rate` of the benign files (as calibrate_threshold)."""
    good = np.sort(np.asarray(benign))[::-1]
    return float(good[min(int(rate * good.size), good.size - 1)])


def load_either(mdir: Path, loader: Callable[[Path], Any]) -> EitherDetector:
    """
    The combination of a directory, its members loaded by `loader` from the sibling directories.

    Args:
        mdir: The combination's directory.
        loader: Loads a member's detector from its directory.

    Returns:
        The detector.
    """
    raw = json.loads((Path(mdir) / CONFIG_NAME).read_text())
    members = [loader(Path(mdir).parent / name) for name in raw["members"]]
    return EitherDetector(members, raw["offsets"])

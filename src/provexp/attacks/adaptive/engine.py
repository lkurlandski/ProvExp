"""
The scoring engines: each caches one file's state so every candidate of a step scores from it.
"""

from __future__ import annotations

from typing import Any
from typing import Callable
from typing import Optional

import numpy as np

from provexp.featuresets.ember2024 import catalogue
from provexp.featuresets.ember2024.features import PEFeatureExtractor
from provexp.featuresets.ember2024.smoothing import SmoothingConfig
from provexp.featuresets.ember2024.smoothing import smoothed_vectors
from provexp.items import ItemTable
from provexp.reach import ByteEdit
from provexp.reach import Prediction
from provexp.reach import predict



# An edit the search can try: its name, the C1 predictor of its declared effect phi(z'), the function that
# materializes exactly that edit on the bytes, and the bytes it adds (for the byte budget).
Operation = tuple[str, Callable[[PEFeatureExtractor, bytes], np.ndarray], Callable[[bytes], bytes], int]


# The (append, add-section) C1 predictors: (extractor, z, blob) and (extractor, z, name, content, props).
PredictorSet = tuple[Callable[..., np.ndarray], Callable[..., np.ndarray]]


# The properties of an added data section, as the extractor reads them from add_section(..., code=False), and its
# characteristics as the byte-level edit writes them.
DATA_PROPS = ["CNT_INITIALIZED_DATA", "MEM_READ", "MEM_WRITE"]


DATA_CHARACTERISTICS = 0xC0000040


def engine_predictors(extractor: PEFeatureExtractor) -> PredictorSet:
    """
    The (append, add-section) C1 predictors from the engine, over `extractor`'s item table.

    Each step of the search predicts every candidate from the same state, so the item table of the last state is kept.
    A flagged prediction raises RuntimeError (`Prediction.features`), which the search counts as a query and skips.
    The features no readout models (pefile's warnings) are NaN in the engine's vector; they keep the state's values,
    as in the hand predictors.

    Args:
        extractor: The instrumented extractor whose feature vectors the defense scores.

    Returns:
        The two predictors, with the signatures `menu` calls.
    """
    last: dict[str, Any] = {}

    def _table(z: bytes) -> ItemTable:
        if last.get("z") is not z:
            last["z"], last["table"], last["x"] = z, extractor.item_table(z), None
        table: ItemTable = last["table"]
        return table

    def _fill(z: bytes, y: np.ndarray) -> np.ndarray:
        # NOTE: a NaN would read as a missing value, which a GBDT sends down its default branch: the unmodeled warning
        # features then moved the unconstrained model's declared score by up to ~3 in logit (run 108's first try).
        missing = np.isnan(y)
        if missing.any():
            if last["x"] is None:
                last["x"] = extractor.feature_vector(z)  # type: ignore[no-untyped-call]
            y = np.where(missing, last["x"], y)
        return y

    def _append(ext: PEFeatureExtractor, z: bytes, blob: bytes) -> np.ndarray:
        table = _table(z)
        return _fill(z, predict(table, z, ByteEdit(len(z), len(z), blob), ext.recognizers).features(ext.readouts))

    def _section(ext: PEFeatureExtractor, z: bytes, name: str, content: bytes, props: list[str]) -> np.ndarray:
        table = _table(z)
        return _fill(z, catalogue.add_section(ext, table, z, name, content, props).features(ext.readouts))

    return _append, _section


# A candidate edit: its operation name, an upper bound on the bytes it adds (checked against the byte budget before it
# is scored), and a thunk that, given the current file, returns (predicted feature vector, written file, bytes added)
# or raises to skip (the operation does not apply, or its prediction was flagged).
Candidate = tuple[str, int, Callable[[bytes], tuple[np.ndarray, bytes, int]]]


class Engine:
    """Caches the current file's item table and feature vector so every candidate of a step scores from one state."""

    def __init__(self, extractor: PEFeatureExtractor) -> None:
        self.ext = extractor
        self._z: bytes | None = None
        self._table: ItemTable | None = None
        self._x: np.ndarray | None = None
        # The rest of each table a fill cut, keyed by the bytes from the table's start to the file's end: an edit
        # elsewhere in the file leaves the key as it is, so the table can still be completed.
        self.pending: dict[bytes, bytes] = {}

    def table(self, z: bytes) -> ItemTable:
        """The item table of `z` (recomputed only when the file changes)."""
        if self._z is not z:
            self._z, self._table, self._x = z, self.ext.item_table(z), None
        assert self._table is not None
        return self._table

    def _fill(self, z: bytes, y: np.ndarray) -> np.ndarray:
        # The features no readout models (pefile's warnings) are NaN in a prediction; keep the state's values, as a
        # NaN would read as missing and send a GBDT down its default branch (run 108).
        missing = np.isnan(y)
        if missing.any():
            self.table(z)
            if self._x is None:
                self._x = np.asarray(self.ext.feature_vector(z))  # type: ignore[no-untyped-call]
            y = np.where(missing, self._x, y)
        return y

    @property
    def dim(self) -> int:
        """The length of `score`'s vectors."""
        return int(self.ext.dim)

    @property
    def feature_names(self) -> list[str]:
        """The names of `score`'s columns."""
        return list(self.ext.feature_names)

    def score(self, z: bytes) -> np.ndarray:
        """The feature vector of a written file, by extraction."""
        return np.asarray(self.ext.feature_vector(z))  # type: ignore[no-untyped-call]

    def append(self, z: bytes, blob: bytes) -> tuple[np.ndarray, bytes, int]:
        """Score and write an append (`reach.predict`; the prediction matches re-extraction, run 107)."""
        p = predict(self.table(z), z, ByteEdit(len(z), len(z), blob), self.ext.recognizers)
        return self._fill(z, p.features(self.ext.readouts)), z + blob, len(blob)

    def declared(self, z: bytes, p: Optional[Prediction]) -> tuple[np.ndarray, bytes, int]:
        """Score and write a declared structural operation (`catalogue.predict_*`); raise if it abstains or is flagged."""
        if p is None or p.table is None:
            raise RuntimeError("the declaration does not apply or was flagged")
        return self._fill(z, p.features(self.ext.readouts)), p.new, max(0, len(p.new) - len(z))

    def structural(self, z: bytes, predict: Callable[[], Optional[Prediction]],
                   write: Callable[[], Optional[bytes]]) -> tuple[np.ndarray, bytes, int]:
        """A declared structural operation, given as its `catalogue.predict_*` and its `catalogue.written_*`."""
        return self.declared(z, predict())

    def inplace(self, z: bytes, edits: list[ByteEdit]) -> tuple[np.ndarray, bytes, int]:
        """Score and write a chain of in-place overwrites (`reach.predict`); raise if any step is flagged."""
        table, old, p = self.table(z), z, None
        for e in edits:
            p = predict(table, old, e, self.ext.recognizers)
            if p.table is None:
                raise RuntimeError(f"flagged: {p.reason}")
            old, table = p.new, p.table
        if p is None:
            raise RuntimeError("no edits")
        return self._fill(z, p.features(self.ext.readouts)), old, max(0, len(old) - len(z))


def _apply(z: bytes, edits: list[ByteEdit]) -> bytes:
    for e in edits:
        z = e.apply(z)
    return z


class RealEngine(Engine):
    """
    Scores every candidate by extracting the file our writer produces, with `vector` (the defenses' store), and never
    declines one: for files outside the population, where the computed effects do not hold (meta-review 2026-11-12, R7),
    and for the edits the computation declines (the header-field overwrites, most DOS-region overwrites).
    The item table is still used, but only to locate the regions the in-place operations write.
    """

    def __init__(self, extractor: PEFeatureExtractor, vector: PEFeatureExtractor) -> None:
        super().__init__(extractor)
        self.vector = vector

    @property
    def dim(self) -> int:
        """The length of `score`'s vectors (the defenses' store)."""
        return int(self.vector.dim)

    @property
    def feature_names(self) -> list[str]:
        """The names of `score`'s columns (the defenses' store)."""
        return list(self.vector.feature_names)

    def score(self, z: bytes) -> np.ndarray:
        """The defenses' feature vector of `z`, by extraction."""
        return np.asarray(self.vector.feature_vector(z))  # type: ignore[no-untyped-call]

    def append(self, z: bytes, blob: bytes) -> tuple[np.ndarray, bytes, int]:
        """Write and extract an append."""
        return self.score(z + blob), z + blob, len(blob)

    def declared(self, z: bytes, p: Optional[Prediction]) -> tuple[np.ndarray, bytes, int]:
        """Write and extract a structural operation, flagged or not (the prediction carries the written file)."""
        if p is None:
            raise RuntimeError("the operation does not apply")
        return self.score(p.new), p.new, max(0, len(p.new) - len(z))

    def structural(self, z: bytes, predict: Callable[[], Optional[Prediction]],
                   write: Callable[[], Optional[bytes]]) -> tuple[np.ndarray, bytes, int]:
        """Write and extract a structural operation; only the written file is needed, so nothing is predicted."""
        new = write()
        if new is None:
            raise RuntimeError("the operation does not apply")
        return self.score(new), new, max(0, len(new) - len(z))

    def inplace(self, z: bytes, edits: list[ByteEdit]) -> tuple[np.ndarray, bytes, int]:
        """Write and extract a chain of in-place overwrites."""
        if not edits:
            raise RuntimeError("no edits")
        new = _apply(z, edits)
        return self.score(new), new, max(0, len(new) - len(z))


class SmoothedEngine(RealEngine):
    """
    A `RealEngine` for a smoothed detector (provexp.featuresets.ember2024.smoothing): `score` returns
    the vectors of `copies` smoothing copies of the file, concatenated into one row, which
    `SmoothedBooster` splits and averages. The copies are drawn with the attack's own seed, so the
    attacker compares candidates under common noise; the defender's copies are drawn with its own.
    """

    # NOTE: the copies travel as one concatenated row so that the searches, which score a candidate
    # as `booster.predict(engine.score(z).reshape(1, -1))`, need no change for smoothing.

    def __init__(self, extractor: PEFeatureExtractor, vector: PEFeatureExtractor, copies: int,
                 p: float, seed: int) -> None:
        super().__init__(extractor, vector)
        self.smoothing = SmoothingConfig(copies, p, seed)

    def score(self, z: bytes) -> np.ndarray:
        """The vectors of the file's smoothing copies, concatenated."""
        s = self.smoothing
        return smoothed_vectors(self.vector, z, s.copies, s.p, s.seed).ravel()


class SmoothedBooster:
    """A base detector scored on `SmoothedEngine` rows: the mean probability over the copies."""

    def __init__(self, booster: Any, copies: int, dim: int) -> None:
        self.booster = booster
        self.copies = copies
        self.dim = dim

    def predict(self, data: Any, *args: Any, **kwargs: Any) -> Any:
        """The smoothed probability of each row (copies x dim values)."""
        x = np.asarray(data, dtype=np.float64)
        if x.shape[1] != self.copies * self.dim:
            raise ValueError(f"Expected rows of {self.copies} x {self.dim} values, got {x.shape[1]}.")
        p = np.asarray(self.booster.predict(x.reshape(-1, self.dim), *args, **kwargs))
        return p.reshape(x.shape[0], self.copies).mean(axis=1)

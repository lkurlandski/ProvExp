"""
Randomized deletion smoothing of a PE detector, as Bostani et al. (2026) port RS-Del to EMBER.

Their restricted setting deletes bytes only in a suffix of the file: the slack of the last section
(its raw data past its virtual size) and the overlay after it. Each byte of the suffix is deleted
independently with probability `p` (0.99 in the setting they attack), no other byte is touched,
and the copies are not validated. The smoothed detector's score is the mean of the base detector's
malware probabilities over the copies (soft voting). The base detector is not retrained.

A defense directory holding `smoothing.json` is a smoothed detector: its `model.txt` is the base
detector, and its `vl_predictions.parquet` and `ts_predictions.parquet` hold smoothed scores of a
sample of each split (pipeline/4-detectors/smoothing).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Iterable
from typing import Sequence

import numpy as np
import pefile
import polars as pl

from provexp.featuresets.ember2024.features import PEFeatureExtractor

__all__ = [
    "CONFIG_NAME",
    "SmoothingConfig",
    "deletion_start",
    "delete_suffix",
    "load_config",
    "stored_scores",
    "smoothed_probability",
    "smoothed_vectors",
]


CONFIG_NAME = "smoothing.json"


################################################################################
# The deleted region
################################################################################


def deletion_start(data: bytes) -> int:
    """
    The first byte of Bostani et al.'s restricted region, t(x): the start of the last section's
    slack, or of the overlay if that section has none.

    The last section is the one whose raw data ends furthest into the file, where the overlay
    begins. Its slack starts after its virtual size when that is smaller than its raw size.

    Args:
        data: The file's bytes.

    Returns:
        The region's first offset; len(data) when the region is empty.
    """
    # NOTE: a file pefile cannot parse, or one without raw section data, is left unsmoothed (an
    # empty region): the region is defined by the section table, and there is none to read.
    try:
        pe = pefile.PE(data=data, fast_load=True)
    except pefile.PEFormatError:
        return len(data)
    sections = [s for s in pe.sections if s.SizeOfRawData > 0]
    if not sections:
        return len(data)
    last = max(sections, key=lambda s: s.PointerToRawData + s.SizeOfRawData)
    end = min(len(data), last.PointerToRawData + last.SizeOfRawData)
    used = last.SizeOfRawData
    if 0 < last.Misc_VirtualSize < last.SizeOfRawData:
        used = last.Misc_VirtualSize
    return int(max(0, min(end, last.PointerToRawData + used)))


def delete_suffix(data: bytes, start: int, p: float, rng: np.random.Generator) -> bytes:
    """
    One smoothing copy: each byte from `start` on deleted independently with probability `p`.

    Args:
        data: The file's bytes.
        start: The region's first offset (`deletion_start`).
        p: The deletion probability.
        rng: The source of the deletions.

    Returns:
        The bytes before `start`, followed by the region's surviving bytes in order.
    """
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"p must lie in [0, 1], got {p}.")
    if not 0 <= start <= len(data):
        raise ValueError(f"start must lie in [0, {len(data)}], got {start}.")
    region = np.frombuffer(data, dtype=np.uint8, offset=start)
    keep = rng.random(region.size) >= p
    return data[:start] + region[keep].tobytes()


################################################################################
# The smoothed score
################################################################################


class SmoothingConfig:
    """The smoothing's parameters: copies per score, the deletion probability, and the seed."""

    def __init__(self, copies: int, p: float, seed: int) -> None:
        if copies < 1:
            raise ValueError(f"copies must be positive, got {copies}.")
        if not 0.0 <= p <= 1.0:
            raise ValueError(f"p must lie in [0, 1], got {p}.")
        self.copies = copies
        self.p = p
        self.seed = seed

    def to_dict(self) -> dict[str, Any]:
        """The parameters as JSON."""
        return {"copies": self.copies, "p": self.p, "seed": self.seed}


def load_config(model_dir: Path) -> SmoothingConfig | None:
    """The smoothing of a defense directory, or None if it is not smoothed."""
    path = Path(model_dir) / CONFIG_NAME
    if not path.exists():
        return None
    raw = json.loads(path.read_text())
    return SmoothingConfig(int(raw["copies"]), float(raw["p"]), int(raw["seed"]))


def stored_scores(model_dir: Path, names: Sequence[str]) -> np.ndarray:
    """
    A smoothed detector's scores of test files, from its stored test predictions.

    Args:
        model_dir: The detector's directory (`ts_predictions.parquet`).
        names: The files' names.

    Returns:
        The scores, in the order of `names`.
    """
    stored = pl.read_parquet(Path(model_dir) / "ts_predictions.parquet")
    score = dict(zip(stored["name"].to_list(), stored["prob"].to_list()))
    missing = [n for n in names if n not in score]
    if missing:
        raise RuntimeError(f"{Path(model_dir).as_posix()}: no stored smoothed score for "
                           f"{len(missing)} files.")
    return np.array([score[n] for n in names], dtype=np.float64)


def smoothed_vectors(extractor: PEFeatureExtractor, data: bytes, copies: int, p: float,
                     seed: int,
                     vectors: Callable[[list[bytes]], Iterable[Any]] | None = None) -> np.ndarray:
    """
    The feature vectors of `copies` smoothing copies of a file.

    The copies are drawn from a generator seeded with `seed` alone, so the same file always gets
    the same copies (an attacker scoring candidates compares them under common noise). A file
    with an empty region has one distinct copy, extracted once.

    Args:
        extractor: The base detector's extractor.
        data: The file's bytes.
        copies: The number of copies.
        p: The deletion probability.
        seed: Seeds the deletions.
        vectors: Extracts a list of copies (e.g. over a pool of processes; by default, here, one
            after another with `extractor`).

    Returns:
        The vectors, shape (copies, extractor.dim).
    """
    start = deletion_start(data)
    if start >= len(data) or p == 0.0:
        x = np.asarray(extractor.feature_vector(data))  # type: ignore[no-untyped-call]
        return np.tile(x, (copies, 1))
    rng = np.random.default_rng(seed)
    blobs = [delete_suffix(data, start, p, rng) for _ in range(copies)]
    if vectors is None:
        out = [extractor.feature_vector(b) for b in blobs]  # type: ignore[no-untyped-call]
    else:
        out = list(vectors(blobs))
    return np.stack([np.asarray(v) for v in out])


def smoothed_probability(booster: Any, extractor: PEFeatureExtractor, data: bytes,
                         config: SmoothingConfig,
                         vectors: Callable[[list[bytes]], Iterable[Any]] | None = None) -> float:
    """
    The smoothed detector's score: the base detector's malware probability averaged over copies.

    Args:
        booster: The base detector (a `predict` returning malware probabilities).
        extractor: Its extractor.
        data: The file's bytes.
        config: The smoothing.
        vectors: As in `smoothed_vectors`.

    Returns:
        The mean probability.
    """
    X = smoothed_vectors(extractor, data, config.copies, config.p, config.seed, vectors)
    return float(np.mean(booster.predict(X)))

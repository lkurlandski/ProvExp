"""
Density boosting (Tian et al., "Density Boosts Everything: A One-stop Strategy for Improving
Performance, Robustness, and Sustainability of Malware Detectors", NDSS 2025): a network trained on
compressed features (their SCBNN-DB).

1. Compression (their `process_data_bundle.py`), fitted on the training rows. Each feature is
   clipped to [Q1 - 3 IQR, Q3 + 3 IQR], or, where Q1 = Q3, replaced by whether it differs from that
   value. It is cut into at most 100 bins, and the rarest bin is merged into its rarer neighbor
   until every bin holds a share `h` of the rows or two are left. A two-valued feature still below
   `h` is then bundled into the rarest value of the feature it conflicts with least, and zeroed.
2. Density boosting (their `core/utils.train`): each batch is trained on with a copy in which 1 to
   15% of the features take values drawn with probability inverse to their frequency.

`fit_compression` works on the count of each distinct value instead of rescanning the rows, and
gives the same matrix and bundles as their code (tests/test_density.py). `train_theirs` runs their
trainer; `train_gpu` is the same loop with the data and the draws on the GPU.

Their trainer keeps the epoch with the best F1 on the test set; here it is the validation split.
Their threshold is 0.5; ours is set at a false-positive rate on validation, as for every detector.

A model directory holding `density.json` is such a detector (`DensityDetector`).
"""

from __future__ import annotations

from collections.abc import Iterator
from collections.abc import Sequence
from contextlib import contextmanager
import json
from multiprocessing import get_context
from pathlib import Path
import sys
import time
from typing import Any
from typing import Optional

import numpy as np
from numpy import typing as npt
import torch
from torch import Tensor
from torch import nn

from provexp.models.erdalt import fit_temperature

__all__ = [
    "CONFIG_NAME",
    "Compression",
    "DensityDetector",
    "build_network",
    "fit_compression",
    "is_density",
    "load_compression",
    "margins",
    "sparse_draws",
    "standardizer",
    "train_gpu",
    "train_theirs",
    "vendored",
    "write_density",
]

CONFIG_NAME = "density.json"
VENDORED = Path(__file__).resolve().parents[3] / "third_party" / "density_boosting"
HIDDEN = (1024, 512, 256)
MAX_BINS = 100
BATCH = 2048

Levels = npt.NDArray[np.uint8]


################################################################################
# The authors' code
################################################################################

@contextmanager
def vendored() -> Iterator[None]:
    """Import their modules (`core`, `logger`, `process_data_bundle`) inside this block.

    NOTE: `third_party/pad4amd` also has a top-level `core`, so modules of these names are taken
    out of `sys.modules` on entry and put back on exit; what was imported keeps working.
    """
    def _ours(name: str) -> bool:
        return name.split(".")[0] in ("core", "logger", "process_data_bundle")

    saved = {k: sys.modules.pop(k) for k in list(sys.modules) if _ours(k)}
    sys.path.insert(0, str(VENDORED))
    try:
        yield
    finally:
        sys.path.remove(str(VENDORED))
        for k in [k for k in sys.modules if _ours(k)]:
            del sys.modules[k]
        sys.modules.update(saved)


################################################################################
# Compression
################################################################################

class Compression:
    """
    A fitted compression: raw rows in, the level of each feature out (0, 1, ... in value order).

    Attributes:
        h: The density threshold.
        binary: Per feature, whether it became "differs from `low`" (Q1 = Q3).
        low, high: The clipping bounds.
        edges: Lower edge of each bin, shape (features, bins), padded with infinity.
        levels: The level of each bin after the merges, same shape.
        sizes: Levels per feature before bundling; their value of level k is k / size.
        rules: Bundles in order: (feature, its rare level, target, the level the target takes).
    """

    def __init__(self, h: float, binary: npt.NDArray[np.bool_], low: npt.NDArray[np.float64],
                 high: npt.NDArray[np.float64], edges: npt.NDArray[np.float64], levels: Levels,
                 sizes: npt.NDArray[np.int64], rules: npt.NDArray[np.int64]) -> None:
        self.h = h
        self.binary = binary
        self.low = low
        self.high = high
        self.edges = edges
        self.levels = levels
        self.sizes = sizes
        self.rules = rules

    def bin(self, X: npt.NDArray[np.floating]) -> Levels:
        """The levels before bundling."""
        if X.ndim != 2 or X.shape[1] != len(self.low):
            raise ValueError(f"Expected (rows, {len(self.low)}), got shape {X.shape}.")
        out = np.empty(X.shape, dtype=np.uint8, order="F" if len(X) > 1000 else "C")
        if len(X) <= 1000:
            every = np.arange(X.shape[1])
            for i, row in enumerate(np.asarray(X, dtype=np.float64)):
                v = np.where(self.binary, row != self.low, np.clip(row, self.low, self.high))
                k = np.maximum((self.edges <= v[:, None]).sum(axis=1) - 1, 0)
                out[i] = self.levels[every, k]
            return out
        for j in range(X.shape[1]):
            x = np.asarray(X[:, j], dtype=np.float64)
            v = ((x != self.low[j]).astype(np.float64) if self.binary[j]
                 else np.clip(x, self.low[j], self.high[j]))
            k = np.maximum(np.searchsorted(self.edges[j], v, side="right") - 1, 0)
            out[:, j] = self.levels[j, k]
        return out

    def bundle(self, L: Levels) -> Levels:
        """Apply the bundles to levels from `bin`, in place."""
        for f, a, target, b in self.rules.tolist():
            if target >= 0:
                L[L[:, f] == a, target] = b
            L[:, f] = 0
        return L

    def __call__(self, X: npt.NDArray[np.floating]) -> Levels:
        return self.bundle(self.bin(X))

    def save(self, path: Path) -> None:
        np.savez(path, h=self.h, binary=self.binary, low=self.low, high=self.high,
                 edges=self.edges, levels=self.levels, sizes=self.sizes, rules=self.rules)


def load_compression(path: Path) -> Compression:
    """Read what `Compression.save` wrote."""
    with np.load(path) as f:
        return Compression(float(f["h"]), f["binary"], f["low"], f["high"], f["edges"],
                           f["levels"], f["sizes"], f["rules"])


def _merge(counts: Sequence[int], rows: int, h: float) -> tuple[Levels, int]:
    """Their `compress_values` (alpha = 0) on the bins' counts: each bin's level, and how many."""
    if len(counts) == 1:
        return np.zeros(1, dtype=np.uint8), 1
    ids = list(range(len(counts)))
    count = list(counts)
    density = [k / float(rows) for k in count]
    owner = np.arange(len(counts))
    while True:
        rarest = min(density)
        i = density.index(rarest)
        if rarest >= h or (len(density) <= 2 and count[i] >= 3):
            break
        if i == 0:
            t = 1
        elif i == len(ids) - 1:
            t = i - 1
        elif count[i - 1] == 0 or count[i] == 0:
            t = i + 1
        else:
            both = count[i - 1] + count[i + 1]
            t = i - 1 if count[i - 1] / both < count[i + 1] / both else i + 1
        owner[owner == ids[i]] = ids[t]
        density[t] += density[i]
        count[t] += count[i]
        del ids[i], density[i], count[i]
    rank = {b: k for k, b in enumerate(sorted(ids))}
    return np.array([rank[b] for b in owner.tolist()], dtype=np.uint8), len(ids)


_FIT: dict[str, Any] = {}


def _fit_feature(j: int) -> tuple[int, bool, float, float, npt.NDArray[np.float64], Levels, int]:
    """Steps 1 and 2 for one feature: (index, binary, low, high, edges, levels, size)."""
    x = np.asarray(_FIT["X"][:, j], dtype=np.float64)
    values, count = np.unique(x, return_counts=True)
    q1, q3 = np.percentile(x, [25, 75])
    iqr = q3 - q1
    low, high = float(q1 - 3 * iqr), float(q3 + 3 * iqr)
    binary = bool(iqr == 0)
    v = (values != low).astype(np.float64) if binary else np.clip(values, low, high)
    distinct, where = np.unique(v, return_inverse=True)
    n = np.bincount(where, weights=count).astype(np.int64)
    if len(distinct) > MAX_BINS:
        bins = _FIT["find_bin"](list(distinct), n.tolist(), MAX_BINS, len(x))
        edges = np.array([distinct[0], *bins])[:-1]  # their last upper bound is infinity
    else:
        edges = distinct
    held = np.bincount(np.searchsorted(edges, distinct, side="right") - 1, weights=n,
                       minlength=len(edges)).astype(np.int64)
    levels, size = _merge(held.tolist(), len(x), _FIT["h"])
    return j, binary, low, high, edges, levels, size


def _bundle(L: Levels, h: float) -> npt.NDArray[np.int64]:
    """Their `bundle` on a level matrix (Fortran order, changed in place): the rules."""
    rows, d = L.shape
    k = int(L.max()) + 1
    C = np.stack([np.bincount(L[:, j], minlength=k) for j in range(d)])

    def rarest_level(j: int) -> int:
        held = np.flatnonzero(C[j])
        return int(held[np.argsort(C[j, held], kind="stable")[0]])

    density = np.array([C[j, rarest_level(j)] / rows for j in range(d)])
    # NOTE: as in their code, a feature's main value stays the one it had before any bundling.
    main = np.array([k - 1 - int(np.argmax(C[j, ::-1])) for j in range(d)], dtype=np.uint8)
    rules = []
    while True:
        order = density.argsort()
        f = int(order[-1])
        for j in order:
            if np.count_nonzero(C[j]) == 2 and density[j] < h:
                f = int(j)
                break
        if density[f] >= h:
            break
        a = rarest_level(f)
        idx = np.flatnonzero(L[:, f] == a)
        conflicts = []
        for j in order:
            if j != f and density[j] < 1:
                conflicts.append((int(np.count_nonzero(L[idx, j] != main[j])), int(j)))
                if conflicts[-1][0] == 0:
                    break
        rule = (f, a, -1, -1)
        for _, t in sorted(conflicts, key=lambda c: c[0]):
            b = rarest_level(t)
            moved = np.bincount(L[idx, t], minlength=k)
            if all(v == b or (C[t, v] - moved[v]) / rows >= h for v in np.flatnonzero(moved)):
                L[idx, t] = b
                C[t] = np.bincount(L[:, t], minlength=k)
                density[t] = C[t, rarest_level(t)] / rows
                rule = (f, a, t, b)
                break
        rules.append(rule)
        L[:, f] = 0
        C[f] = 0
        C[f, 0] = rows
        density[f] = 1.0
    return np.array(rules, dtype=np.int64).reshape(-1, 4)


def fit_compression(X: npt.NDArray[np.floating], h: float,
                    num_workers: int = 1) -> tuple[Compression, Levels]:
    """
    Fit the compression on training rows.

    Args:
        X: Raw rows (Fortran order is faster).
        h: The share of the rows each remaining value must hold (theirs: 0.08).
        num_workers: Processes for the binning; the bundling is one process.

    Returns:
        (the compression, the levels of `X` under it).
    """
    if not 0 < h < 0.5:
        raise ValueError(f"h must be in (0, 0.5), got {h}.")
    if num_workers < 1:
        raise ValueError(f"num_workers must be >= 1, got {num_workers}.")
    d = X.shape[1]
    with vendored():
        from core.utils import greedy_find_bin  # type: ignore[import-not-found]
    _FIT.update(X=X, h=h, find_bin=greedy_find_bin)
    try:
        if num_workers == 1:
            fits = [_fit_feature(j) for j in range(d)]
        else:
            with get_context("fork").Pool(num_workers) as pool:  # fork: the rows are not copied
                fits = pool.map(_fit_feature, range(d), chunksize=8)
    finally:
        _FIT.clear()
    width = max(len(f[4]) for f in fits)
    edges = np.full((d, width), np.inf)
    levels = np.zeros((d, width), dtype=np.uint8)
    for j, _, _, _, e, lv, _ in fits:
        edges[j, :len(e)] = e
        levels[j, :len(lv)] = lv
        levels[j, len(lv):] = lv[-1]
    compression = Compression(h, np.array([f[1] for f in fits]), np.array([f[2] for f in fits]),
                              np.array([f[3] for f in fits]), edges, levels,
                              np.array([f[6] for f in fits], dtype=np.int64),
                              np.zeros((0, 4), dtype=np.int64))
    L = np.asfortranarray(compression.bin(X))
    compression.rules = _bundle(L, h)
    return compression, L


################################################################################
# Training
################################################################################

def build_network(width: int) -> nn.Sequential:
    """Their network (`core/nn.NN`): the same layers, names and initialization."""
    layers: list[nn.Module] = []
    previous = width
    for size in HIDDEN:
        layers += [nn.Linear(previous, size), nn.ReLU(), nn.BatchNorm1d(size), nn.Dropout(0.5)]
        previous = size
    layers.append(nn.Linear(previous, 2))
    for m in layers:
        if isinstance(m, nn.Linear):
            nn.init.xavier_normal_(m.weight)
            nn.init.zeros_(m.bias)
    return nn.Sequential(*layers)


def standardizer(X: Tensor) -> tuple[Tensor, Tensor]:
    """Mean and standard deviation per column (scikit-learn's StandardScaler: 1 if constant)."""
    parts = [(c.double().mean(0), c.double().std(0, unbiased=False)) for c in torch.split(X, 128, dim=1)]
    mean = torch.cat([p[0] for p in parts])
    std = torch.cat([p[1] for p in parts])
    return mean, torch.where(std < 1e-12, torch.ones_like(std), std)


def sparse_draws(L: Tensor) -> tuple[Tensor, Tensor]:
    """(Per feature, the probability of each level, inverse to its frequency; the features with
    more than one level.)"""
    k = int(L.max()) + 1
    count = torch.stack([torch.bincount(L[:, j].long(), minlength=k) for j in range(L.shape[1])])
    inverse = torch.where(count > 0, 1.0 / count.clamp(min=1).double(), 0.0)
    return inverse / inverse.sum(1, keepdim=True), torch.nonzero((count > 0).sum(1) > 1).ravel()


def _f1(m: Tensor, y: Tensor) -> float:
    hit = float(((m > 0) & (y == 1)).sum())
    return 2 * hit / max(float((m > 0).sum() + (y == 1).sum()), 1.0)


State = dict[str, Tensor]


def train_gpu(X: npt.NDArray[Any], y: npt.NDArray[np.int64], X_vl: npt.NDArray[Any],
              y_vl: npt.NDArray[np.int64], epochs: int, boost: bool, seed: int = 0,
              batch_size: int = BATCH, lr: float = 0.01, weight_decay: float = 1e-5,
              device: str = "cuda") -> tuple[State, Tensor, Tensor, list[dict[str, float]]]:
    """
    Their training loop, with the data and the random draws on the device.

    Args:
        X: Training rows: levels (uint8), or raw features for the plain network.
        y: Their labels (1 malware).
        X_vl: Validation rows, as `X`.
        y_vl: Their labels.
        epochs: Passes over the rows (theirs: 300 over 600K).
        boost: Add to each batch its copy with sparse values (`X` must be levels).
        seed: Seeds the initialization, the order and the draws.
        batch_size: Rows per batch, before the copy.
        lr: AdamW's learning rate.
        weight_decay: AdamW's weight decay.
        device: The torch device.

    Returns:
        (the weights of the epoch with the best validation F1 at 0.5, mean, std, the log).
    """
    if boost and X.dtype != np.uint8:
        raise ValueError(f"Boosting draws levels (uint8), got {X.dtype}.")
    torch.manual_seed(seed)
    A = torch.from_numpy(np.ascontiguousarray(X)).to(device)
    V = torch.from_numpy(np.ascontiguousarray(X_vl)).to(device)
    labels, labels_vl = (torch.from_numpy(np.asarray(v, dtype=np.int64)).to(device)
                         for v in (y, y_vl))
    mean, std = standardizer(A)
    if boost:
        draws, usable = sparse_draws(A)
        fewest, most = int(0.01 * len(usable)), int(0.15 * len(usable))
    net = build_network(A.shape[1]).to(device)
    optimizer = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=weight_decay)
    loss = nn.CrossEntropyLoss()
    best, state, log = -1.0, {}, []
    start = time.time()
    for epoch in range(1, epochs + 1):
        net.train()
        order = torch.split(torch.randperm(len(A), device=device), batch_size)
        total = torch.zeros((), device=device)
        for idx in order:
            x, t = A[idx], labels[idx]
            if boost:
                xs, ts = [x], [t]
                for c in (0, 1):  # theirs draws a number of features and the features per class
                    z = x[t == c]
                    size = int(torch.randint(fewest, most + 1, ()))
                    if len(z) and size:
                        f = usable[torch.randperm(len(usable), device=device)[:size]]
                        z[:, f] = torch.multinomial(draws[f], len(z), replacement=True).T.to(z.dtype)
                    xs.append(z)
                    ts.append(t[t == c])
                x, t = torch.cat(xs), torch.cat(ts)
            optimizer.zero_grad(set_to_none=True)
            value = loss(net(((x.double() - mean) / std).float()), t)
            value.backward()
            optimizer.step()
            total += value.detach()
        f1 = _f1(_forward(net, V, mean, std), labels_vl)
        log.append({"epoch": epoch, "loss": float(total) / len(order), "f1": f1})
        if f1 >= best:
            best = f1
            state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
        if epoch <= 3 or epoch % 25 == 0 or epoch == epochs:
            print(f"epoch {epoch}: loss {log[-1]['loss']:.4f}, validation F1 {f1:.5f} (best "
                  f"{best:.5f}), {(time.time() - start) / epoch:.2f} s per epoch", flush=True)
    return state, mean.cpu(), std.cpu(), log


def train_theirs(L: Levels, y: npt.NDArray[np.int64], L_vl: Levels, y_vl: npt.NDArray[np.int64],
                 sizes: npt.NDArray[np.int64], epochs: int, boost: bool, seed: int = 0
                 ) -> tuple[State, Tensor, Tensor, list[dict[str, float]]]:
    """
    Their trainer (`core/nn.NN.fit`, on their values level / size), on the GPU. With `boost`, their
    "density0": 1 to 15% of the features.

    Returns:
        As `train_gpu`, in level units; the log is empty, since their trainer logs to stderr.
    """
    import random

    torch.manual_seed(seed)
    np.random.seed(seed)
    random.seed(seed)
    with vendored():
        from core.nn import NN  # type: ignore[import-not-found]
    gap = 1.0 / sizes
    model = NN(L.shape[1], "ember")
    model.fit(L * gap, np.asarray(y), L_vl * gap, np.asarray(y_vl), epochs,
              "density0" if boost else "")
    state = {k: v.detach().cpu().clone() for k, v in model.net.state_dict().items()}
    return (state, torch.from_numpy(model.normal.mean_ / gap),
            torch.from_numpy(model.normal.scale_ / gap), [])


################################################################################
# Scoring
################################################################################

def _forward(net: nn.Module, X: Tensor, mean: Tensor, std: Tensor, batch: int = 16384) -> Tensor:
    """The malware log-odds of rows on the network's device, in evaluation mode."""
    net.eval()
    with torch.no_grad():
        out = [net(((x.double() - mean) / std).float()).double() for x in torch.split(X, batch)]
    logits = torch.cat(out)
    return logits[:, 1] - logits[:, 0]


def margins(state: State, mean: Tensor, std: Tensor, X: npt.NDArray[Any], device: str = "cuda",
            chunk: int = 100_000) -> npt.NDArray[np.float64]:
    """The malware log-odds of many rows (levels, or raw for the plain network), on `device`."""
    net = build_network(X.shape[1])
    net.load_state_dict(state)
    net.to(device)
    mean, std = mean.to(device), std.to(device)
    out = [_forward(net, torch.from_numpy(np.ascontiguousarray(X[i:i + chunk])).to(device), mean,
                    std).cpu().numpy() for i in range(0, len(X), chunk)]
    return np.concatenate(out)


def is_density(mdir: Path) -> bool:
    """Whether a model directory holds a density-boosting detector."""
    return (Path(mdir) / CONFIG_NAME).exists()


class DensityDetector:
    """
    The detector behind the `predict` interface of a LightGBM booster: raw feature rows in, scores
    out, on the CPU in one thread. The score is sigmoid((margin - offset) / T), above one half where
    it flags at its threshold; T only rescales (as ERDALT's temperature).

    Rows may be in the model's own feature layout, or in a wider layout whose `feature_names`
    select the model's columns by name. Without `compression.npz` it is the plain network.
    """

    def __init__(self, mdir: Path, feature_names: Optional[Sequence[str]] = None) -> None:
        config = json.loads((Path(mdir) / CONFIG_NAME).read_text())
        self.feature_names: list[str] = config["feature_names"]
        self.offset = float(config["offset"])
        self.temperature = float(config["temperature"])
        saved = torch.load(Path(mdir) / "model.pt", map_location="cpu", weights_only=True)
        self.mean, self.std = saved["mean"], saved["std"]
        self.net = build_network(len(self.feature_names))
        self.net.load_state_dict(saved["state"])
        self.net.eval()
        self.state: State = saved["state"]
        path = Path(mdir) / "compression.npz"
        self.compression = load_compression(path) if path.exists() else None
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

    def _select(self, data: Any) -> npt.NDArray[np.float64]:
        x = np.asarray(data, dtype=np.float64)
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

    def encode(self, data: Any) -> npt.NDArray[Any]:
        """What the network takes: the levels, or the raw rows for the plain network."""
        x = self._select(data)
        return x if self.compression is None else self.compression(x)

    def _margin(self, encoded: npt.NDArray[Any]) -> npt.NDArray[np.float64]:
        torch.set_num_threads(1)
        m = _forward(self.net, torch.from_numpy(np.ascontiguousarray(encoded)), self.mean, self.std)
        return np.asarray(m.numpy(), dtype=np.float64)

    def logit(self, data: Any) -> npt.NDArray[np.float64]:
        """The margin above the threshold, before the temperature."""
        return self._margin(self.encode(data)) - self.offset

    def predict(self, data: Any, *args: Any, **kwargs: Any) -> npt.NDArray[np.float64]:
        """sigmoid((margin - offset) / temperature)."""
        z = self.logit(data) / self.temperature
        return np.asarray(1.0 / (1.0 + np.exp(-z)))

    def sensitivity(self, data: Any, max_rows: int = 32) -> npt.NDArray[np.float64]:
        """
        Mean |change of the margin| when each feature moves to a neighboring level (the larger of
        the two directions, before bundling), over at most `max_rows` rows. The score is a step
        function of the raw features, so its gradient, which ranks the features of ERDALT and PAD,
        is zero; this is its analogue.
        """
        if self.compression is None:
            raise ValueError("The plain network has no levels to move between.")
        L = self.compression.bin(self._select(data)[:max_rows])
        base = self._margin(self.compression.bundle(L.copy()))
        out = np.zeros(L.shape[1])
        for j in np.flatnonzero(self.compression.sizes > 1):
            moved = np.concatenate([L, L])
            level = L[:, j].astype(np.int64)
            moved[:, j] = np.clip(np.concatenate([level - 1, level + 1]), 0,
                                  self.compression.sizes[j] - 1)
            change = np.abs(self._margin(self.compression.bundle(moved)) - np.tile(base, 2))
            out[j] = change.reshape(2, -1).max(axis=0).mean()
        return out


def write_density(outdir: Path, state: State, mean: Tensor, std: Tensor,
                  compression: Optional[Compression], feature_names: Sequence[str], offset: float,
                  margins_vl: npt.NDArray[np.float64], summary: dict[str, Any]) -> float:
    """Write `model.pt`, `compression.npz` and `density.json`; returns the temperature, set on the
    validation margins so that no score saturates."""
    outdir.mkdir(parents=True, exist_ok=True)
    temperature = fit_temperature(margins_vl - offset)
    torch.save({"state": state, "mean": mean, "std": std}, outdir / "model.pt")
    if compression is not None:
        compression.save(outdir / "compression.npz")
    config = {"feature_names": list(feature_names), "offset": offset, "temperature": temperature,
              "training": summary}
    (outdir / CONFIG_NAME).write_text(json.dumps(config, indent=2))
    return temperature

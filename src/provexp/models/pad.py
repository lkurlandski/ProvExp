"""
PAD (Li et al., "PAD: Towards Principled Adversarial Malware Detection Against Evasion Attacks",
TDSC 2023): a malware detector f and an input-convex adversary detector g, trained together
against a stepwise mixture of PGD attacks in feature space (their `AMalwareDetectionPAD`).

Training runs the authors' code (`third_party/pad4amd`, at 79a900a) with their Malscan settings
(`run-malscan.sh`). Their features are binary; ours are not, which forces four changes, each a
switch here so that the pilot can show none of them weakens PAD (decision 27):

- `scale`: features are mapped to [0, 1], by min-max (the literal port) or by rank (the share of
  reference rows strictly below a value, divided by that share at the largest value, so the
  smallest value maps to 0 and the largest to 1).
- `move_rule`: which values the inner attack may move; `binary` is theirs (a value <= 0.5 may
  rise, a value > 0.5 of a removable feature may fall), `box` reads their Eq. (8b)'s box for
  values in [0, 1] (any value below 1 may rise, any value above 0 of a removable feature fall).
  As in their code, every feature may rise. The removable features are those that edits we
  observed on training malware lowered (`observed_moves`).
- `rounding`: their attack and trainer round perturbations to {0, 1}; on features that are not
  binary that replaces the whole row, so it can be switched off.
- Thresholds: they reject the 5% of validation files g scores highest and flag by f's argmax.
  Table 3 is at fixed false-positive rates, so f and g share the budget equally on the benign
  validation files, as in Either flags (`provexp.models.either.equal_share_rate`). A file is
  flagged when either flags; the score is the sigmoid of the larger margin.

A model directory holding `pad.json` is a PAD detector (`PADDetector`).
"""

from __future__ import annotations

from collections.abc import Iterator
from collections.abc import Sequence
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from typing import Any
from typing import Optional

import numpy as np
from numpy import typing as npt
import torch
from torch import Tensor
from torch.nn import functional as F

from provexp.models.either import equal_share_rate
from provexp.models.either import member_threshold
from provexp.models.erdalt import fit_temperature

__all__ = [
    "CONFIG_NAME",
    "PADDetector",
    "PADSettings",
    "Scale",
    "fit_scale",
    "fit_offsets",
    "is_pad",
    "load_scale",
    "margins",
    "observed_moves",
    "pad_logits",
    "train_pad",
    "temperature_for",
    "vendored",
    "write_pad",
]


CONFIG_NAME = "pad.json"
VENDORED = Path(__file__).resolve().parents[3] / "third_party" / "pad4amd"
KNOTS = 4097


################################################################################
# Scaling to [0, 1]
################################################################################

class Scale:
    """A monotone map of each feature to [0, 1], piecewise linear between knots."""

    def __init__(self, kind: str, knots: Sequence[npt.NDArray[np.float64]],
                 levels: Sequence[npt.NDArray[np.float64]]) -> None:
        """
        Args:
            kind: "minmax" or "rank".
            knots: Per feature, increasing raw values.
            levels: Per feature, the scaled value at each knot, nondecreasing in [0, 1].
        """
        if kind not in ("minmax", "rank"):
            raise ValueError(f"kind must be 'minmax' or 'rank', got {kind!r}.")
        if len(knots) != len(levels):
            raise ValueError(f"Got {len(knots)} knot arrays and {len(levels)} level arrays.")
        self.kind = kind
        self.knots = [np.asarray(k, dtype=np.float64) for k in knots]
        self.levels = [np.asarray(v, dtype=np.float64) for v in levels]

    @property
    def width(self) -> int:
        return len(self.knots)

    def __call__(self, X: Any) -> npt.NDArray[np.float64]:
        """Scale rows (shape (n, width)); values beyond the knots clip to 0 or 1."""
        X = np.asarray(X)
        if X.ndim != 2 or X.shape[1] != self.width:
            raise ValueError(f"Expected rows of {self.width} features, got shape {X.shape}.")
        Z = np.empty(X.shape, dtype=np.float64)
        for j in range(self.width):
            Z[:, j] = np.interp(X[:, j], self.knots[j], self.levels[j])
        return Z

    def slope(self, X: Any) -> npt.NDArray[np.float64]:
        """d scaled / d raw at each value (the right-hand slope; 0 outside the knots)."""
        X = np.asarray(X, dtype=np.float64)
        S = np.zeros(X.shape, dtype=np.float64)
        for j in range(self.width):
            k, v = self.knots[j], self.levels[j]
            if k.size < 2:
                continue
            i = np.clip(np.searchsorted(k, X[:, j], side="right") - 1, 0, k.size - 2)
            inside = (X[:, j] >= k[0]) & (X[:, j] < k[-1])
            S[:, j] = np.where(inside, (v[i + 1] - v[i]) / (k[i + 1] - k[i]), 0.0)
        return S

    def save(self, path: Path) -> None:
        """Write the knots and levels to an .npz file."""
        lengths = np.array([k.size for k in self.knots], dtype=np.int64)
        np.savez(path, kind=np.array(self.kind), lengths=lengths,
                 knots=np.concatenate(self.knots), levels=np.concatenate(self.levels))


def load_scale(path: Path) -> Scale:
    """Read a `Scale` written by `Scale.save`."""
    z = np.load(path)
    cuts = np.cumsum(z["lengths"])[:-1]
    return Scale(str(z["kind"]), np.split(z["knots"], cuts), np.split(z["levels"], cuts))


def fit_scale(X: npt.NDArray[np.floating], kind: str) -> Scale:
    """
    Fit a scale on reference rows.

    Args:
        X: Reference rows (the training rows, or a seeded draw of them).
        kind: "minmax": the reference's minimum to 0 and maximum to 1, linear between. "rank": a
            value maps to the share of reference rows strictly below it, divided by that share at
            the largest value (so the smallest maps to 0, the largest to 1), linear between
            reference values; at most `KNOTS` knots per feature, kept at evenly spaced levels.

    Returns:
        The scale.
    """
    knots: list[npt.NDArray[np.float64]] = []
    levels: list[npt.NDArray[np.float64]] = []
    for j in range(X.shape[1]):
        col = np.sort(np.asarray(X[:, j], dtype=np.float64))
        lo, hi = col[0], col[-1]
        if kind == "minmax":
            k = np.array([lo, hi]) if hi > lo else np.array([lo])
            v = np.array([0.0, 1.0]) if hi > lo else np.array([0.0])
        elif kind == "rank":
            k = np.unique(col)
            c = np.searchsorted(col, k, side="left") / col.size
            v = c / c[-1] if c[-1] > 0 else c
            if k.size > KNOTS:
                keep = np.unique(np.concatenate([
                    np.searchsorted(v, np.linspace(0.0, 1.0, KNOTS), side="left"), [k.size - 1]]))
                k, v = k[keep], v[keep]
        else:
            raise ValueError(f"kind must be 'minmax' or 'rank', got {kind!r}.")
        knots.append(k)
        levels.append(v)
    return Scale(kind, knots, levels)


################################################################################
# What the edits we observed move
################################################################################

def observed_moves(originals: npt.NDArray[np.floating], edited: npt.NDArray[np.floating]
                   ) -> tuple[npt.NDArray[np.bool_], npt.NDArray[np.bool_]]:
    """
    The features some observed edit raised, and those some edit lowered.

    Args:
        originals: Feature rows of files before an edit.
        edited: The same files' rows after it, in the same order.

    Returns:
        (raised, lowered), one flag per feature.
    """
    if originals.shape != edited.shape:
        raise ValueError(f"Shapes differ: {originals.shape} and {edited.shape}.")
    o = np.asarray(originals, dtype=np.float64)
    e = np.asarray(edited, dtype=np.float64)
    return (e > o).any(axis=0), (e < o).any(axis=0)


################################################################################
# The authors' code
################################################################################

@contextmanager
def vendored() -> Iterator[None]:
    """Put `third_party/pad4amd` first on the import path while its modules are imported.

    NOTE: its top-level names (`core`, `tools`, `config`) stay in `sys.modules`, and its `config`
    sets the root logger to INFO at import; only the training scripts import it (`PADDetector`
    does not), so nothing else in those processes can clash with them.
    """
    sys.path.insert(0, str(VENDORED))
    try:
        yield
    finally:
        sys.path.remove(str(VENDORED))


class PADSettings:
    """Their Malscan settings (`run-malscan.sh`), and the four switches (module docstring)."""

    def __init__(self, scale: str = "rank", move_rule: str = "box", rounding: bool = False,
                 epochs: int = 80, batch_size: int = 128, lr: float = 1e-3,
                 beta_1: float = 0.01, beta_2: float = 1.0, lmda: float = 1.0,
                 hidden: Sequence[int] = (200, 200), dropout: float = 0.6, steps: int = 50,
                 sl_l1: float = 1.0, sl_l2: float = 0.5, sl_linf: float = 0.02,
                 weight_decay: float = 0.0, seed: int = 0, precision: str = "float64") -> None:
        if scale not in ("minmax", "rank"):
            raise ValueError(f"scale must be 'minmax' or 'rank', got {scale!r}.")
        if precision not in ("float64", "float32"):
            raise ValueError(f"precision must be 'float64' or 'float32', got {precision!r}.")
        if move_rule not in ("binary", "box"):
            raise ValueError(f"move_rule must be 'binary' or 'box', got {move_rule!r}.")
        self.scale = scale
        self.move_rule = move_rule
        self.rounding = rounding
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.beta_1 = beta_1
        self.beta_2 = beta_2
        self.lmda = lmda
        self.hidden = list(hidden)
        self.dropout = dropout
        self.steps = steps
        self.sl_l1 = sl_l1
        self.sl_l2 = sl_l2
        self.sl_linf = sl_linf
        self.weight_decay = weight_decay
        self.seed = seed
        self.precision = precision

    def as_dict(self) -> dict[str, Any]:
        return dict(vars(self))


class _Batches:
    """Their trainer's data producer: (x, y) tensors per batch, with `len`; shuffled each pass
    from a seeded generator when `shuffle`."""

    def __init__(self, Z: npt.NDArray[np.float32], y: npt.NDArray[np.int64], batch_size: int,
                 shuffle: bool, seed: int = 0) -> None:
        self.Z = torch.from_numpy(np.ascontiguousarray(Z, dtype=np.float32))
        self.y = torch.from_numpy(np.asarray(y, dtype=np.int64))
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.gen = torch.Generator().manual_seed(seed)

    def __len__(self) -> int:
        return (len(self.y) + self.batch_size - 1) // self.batch_size

    def __iter__(self) -> Iterator[tuple[Tensor, Tensor]]:
        n = len(self.y)
        order = torch.randperm(n, generator=self.gen) if self.shuffle else torch.arange(n)
        for i in range(0, n, self.batch_size):
            idx = order[i:i + self.batch_size]
            yield self.Z[idx], self.y[idx]


def _build(width: int, settings: PADSettings, device: str, name: str) -> Any:
    """Their f (MalwareDetectionDNN, smooth=False as in run-malscan.sh) inside their
    AdvMalwareDetectorICNN, in double precision as their driver builds it, or in single
    (`settings.precision`; their trainer follows the model's dtype, a vendored patch)."""
    from core.defense import AdvMalwareDetectorICNN  # type: ignore[import-not-found]
    from core.defense import MalwareDetectionDNN

    kw = dict(dense_hidden_units=list(settings.hidden), dropout=settings.dropout, alpha_=0.2,
              smooth=False, proc_number=1)
    net = MalwareDetectionDNN(width, 2, device=device, name=name, **kw)
    model = AdvMalwareDetectorICNN(net, input_size=width, n_classes=2, device=device, name=name,
                                   **kw)
    model = model.to(device)
    return model.double() if settings.precision == "float64" else model.float()


def train_pad(Z_tr: npt.NDArray[np.float32], y_tr: npt.NDArray[np.int64],
              Z_vl: npt.NDArray[np.float32], y_vl: npt.NDArray[np.int64],
              removable: npt.NDArray[np.bool_], settings: PADSettings, workdir: Path,
              device: str = "cuda", undefended: bool = False) -> dict[str, Tensor]:
    """
    Train PAD with the authors' trainer (`AMalwareDetectionPAD.fit`), or, with `undefended`, their
    f alone with its own trainer (`MalwareDetectionDNN.fit`, their "DNN" baseline).

    Args:
        Z_tr: Scaled training rows, in [0, 1].
        y_tr: Their labels (1 malware).
        Z_vl: Scaled validation rows for their model selection (accuracy, and accuracy under
            their attack, every epoch).
        y_vl: Their labels.
        removable: The features the inner attack may lower.
        settings: The settings.
        workdir: Where their trainer saves its checkpoints.
        device: The torch device.
        undefended: Train their f alone.

    Returns:
        The selected model's state dict (theirs: the epoch with the best validation score).
    """
    torch.manual_seed(settings.seed)
    np.random.seed(settings.seed)
    workdir.mkdir(parents=True, exist_ok=True)
    width = Z_tr.shape[1]
    train = _Batches(Z_tr, y_tr, settings.batch_size, shuffle=True, seed=settings.seed)
    valid = _Batches(Z_vl, y_vl, settings.batch_size, shuffle=False)
    with vendored():
        if undefended:
            from core.defense import MalwareDetectionDNN

            kw = dict(dense_hidden_units=list(settings.hidden), dropout=settings.dropout,
                      alpha_=0.2, smooth=False, proc_number=1)
            net = MalwareDetectionDNN(width, 2, device=device, name="dnn", **kw).to(device).double()
            net.model_save_path = str(workdir / "model.pth")
            net.fit(train, valid, epochs=settings.epochs, lr=settings.lr,
                    weight_decay=settings.weight_decay)
            state = torch.load(net.model_save_path, map_location="cpu", weights_only=True)
            return {k: v.cpu() for k, v in state.items()}
        from core.attack import StepwiseMax  # type: ignore[import-not-found]
        from core.defense import AMalwareDetectionPAD

        model = _build(width, settings, device, "pad")
        attack = StepwiseMax(is_attacker=False, device=device,
                             manipulation_x=removable.astype(np.int64), omega=[0],
                             api_flag=[False] * width, move_rule=settings.move_rule,
                             rounding=settings.rounding)
        param = dict(steps=settings.steps, sl_l1=settings.sl_l1, sl_l2=settings.sl_l2,
                     sl_linf=settings.sl_linf, is_score_round=True, verbose=False)
        pad = AMalwareDetectionPAD(model, attack, param)
        pad.model_save_path = str(workdir / "model.pth")
        model.model_save_path = pad.model_save_path
        pad.fit(train, valid, adv_epochs=settings.epochs, beta_1=settings.beta_1,
                beta_2=settings.beta_2, lmda_lower_bound=settings.lmda,
                lmda_upper_bound=settings.lmda, use_continuous_pert=True, lr=settings.lr,
                under_sampling_ratio=1.0, weight_decay=settings.weight_decay, verbose=True)
        pad.load()
        return {k: v.cpu() for k, v in model.state_dict().items()}


################################################################################
# Scoring
################################################################################

def pad_logits(state: dict[str, Tensor], Z: Tensor) -> tuple[Tensor, Tensor]:
    """
    f's malware log-odds (logit 1 minus logit 0) and g's output, from a state dict, in eval mode
    (their forward: f's hidden layers with ReLU, since smooth=False leaves F.relu in place; g's
    layers summed and passed through SELU, the last one too). Checked against their modules in
    tests/test_pad.py.

    Args:
        state: The state dict of their AdvMalwareDetectorICNN, or of their MalwareDetectionDNN
            alone (g is then zero).
        Z: Scaled rows.

    Returns:
        (f, g), each of shape (rows,).
    """
    prefix = "md_nn_model." if any(k.startswith("md_nn_model.") for k in state) else ""
    n_f = sum(1 for k in state if k.startswith(f"{prefix}nn_model_layer_") and k.endswith("weight"))
    x = Z
    for i in range(n_f):
        x = x @ state[f"{prefix}nn_model_layer_{i}.weight"].T + state[f"{prefix}nn_model_layer_{i}.bias"]
        if i < n_f - 1:
            x = F.relu(x)
    f = x[:, 1] - x[:, 0]
    if not prefix:
        return f, torch.zeros_like(f)
    n_g = sum(1 for k in state if k.startswith("layer_") and k.endswith("weight"))
    prev: Optional[Tensor] = None
    for i in range(n_g):
        h = Z @ state[f"layer_{i}.weight"].T + state[f"layer_{i}.bias"]
        if prev is not None:
            h = h + prev @ state[f"non_neg_layer_{i - 1}.weight"].T
        prev = F.selu(h)
    assert prev is not None
    return f, prev.reshape(-1)


def fit_offsets(f_benign: npt.NDArray[np.float64], g_benign: npt.NDArray[np.float64],
                fpr: float) -> tuple[float, float, float]:
    """
    The thresholds of f and g that share `fpr` equally on benign validation files (as Either).

    Returns:
        (f's threshold, g's threshold, the rate each flags alone).
    """
    rate = equal_share_rate([f_benign, g_benign], fpr)
    return member_threshold(f_benign, rate), member_threshold(g_benign, rate), rate


def is_pad(mdir: Path) -> bool:
    """Whether a model directory holds a PAD detector."""
    return (Path(mdir) / CONFIG_NAME).exists()


class PADDetector:
    """
    A PAD model behind the `predict` interface of a LightGBM booster: raw feature rows in, scores
    out, on the CPU in one thread. The score is sigmoid(max(f - a_f, g - a_g) / T), above one half
    where f or g flags at its threshold; T only rescales (as ERDALT's temperature).

    Rows may be in the model's own feature layout, or in a wider layout whose `feature_names`
    select the model's columns by name.
    """

    def __init__(self, mdir: Path, feature_names: Optional[Sequence[str]] = None) -> None:
        config = json.loads((Path(mdir) / CONFIG_NAME).read_text())
        self.feature_names: list[str] = config["feature_names"]
        self.offsets = (float(config["offset_f"]), float(config["offset_g"]))
        self.temperature = float(config.get("temperature", 1.0))
        self.undefended = bool(config.get("undefended", False))
        state = torch.load(Path(mdir) / "model.pt", map_location="cpu", weights_only=True)
        self.state = {k: v.double() for k, v in state.items()}
        self.scale = load_scale(Path(mdir) / "scale.npz")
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

    def _margin(self, Z: Tensor) -> Tensor:
        f, g = pad_logits(self.state, Z)
        mf = f - self.offsets[0]
        if self.undefended:
            return mf
        return torch.maximum(mf, g - self.offsets[1])

    def logit(self, data: Any) -> npt.NDArray[np.float64]:
        """The larger margin, before the temperature."""
        torch.set_num_threads(1)
        with torch.no_grad():
            Z = torch.from_numpy(self.scale(self._select(data)))
            return np.asarray(self._margin(Z).numpy(), dtype=np.float64)

    def predict(self, data: Any, *args: Any, **kwargs: Any) -> npt.NDArray[np.float64]:
        """sigmoid(larger margin / temperature)."""
        z = self.logit(data) / self.temperature
        return np.asarray(1.0 / (1.0 + np.exp(-z)))

    def sensitivity(self, data: Any) -> npt.NDArray[np.float64]:
        """Mean |d margin / d z_j| over the rows, z the scaled features (a white-box importance,
        in the units the networks see; as ERDALT's, which is in standardized units)."""
        Z = torch.from_numpy(self.scale(self._select(data))).requires_grad_(True)
        self._margin(Z).sum().backward()  # type: ignore[no-untyped-call]
        assert Z.grad is not None
        return np.asarray(Z.grad.abs().mean(dim=0).numpy(), dtype=np.float64)


def write_pad(outdir: Path, state: dict[str, Tensor], scale: Scale,
              feature_names: Sequence[str], offsets: tuple[float, float],
              temperature: float, summary: dict[str, Any], undefended: bool = False) -> None:
    """Write `model.pt`, `scale.npz` and `pad.json` (features, thresholds, settings)."""
    outdir.mkdir(parents=True, exist_ok=True)
    torch.save(state, outdir / "model.pt")
    scale.save(outdir / "scale.npz")
    config = {"feature_names": list(feature_names), "offset_f": offsets[0],
              "offset_g": offsets[1], "temperature": temperature, "undefended": undefended,
              "training": summary}
    (outdir / CONFIG_NAME).write_text(json.dumps(config, indent=2))


def margins(state: dict[str, Tensor], Z: npt.NDArray[np.floating], device: str = "cuda",
            batch_size: int = 65536) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
    """f and g (`pad_logits`) on many scaled rows, in batches on `device`."""
    st = {k: v.to(device).double() for k, v in state.items()}
    fs, gs = [], []
    with torch.no_grad():
        for i in range(0, len(Z), batch_size):
            z = torch.from_numpy(np.asarray(Z[i:i + batch_size], dtype=np.float64)).to(device)
            f, g = pad_logits(st, z)
            fs.append(f.cpu().numpy())
            gs.append(g.cpu().numpy())
    return np.concatenate(fs), np.concatenate(gs)


def temperature_for(f: npt.NDArray[np.float64], g: npt.NDArray[np.float64],
                    offsets: tuple[float, float], undefended: bool = False) -> float:
    """The temperature (`fit_temperature`) for the larger margin on the given rows."""
    m = f - offsets[0] if undefended else np.maximum(f - offsets[0], g - offsets[1])
    return fit_temperature(m)

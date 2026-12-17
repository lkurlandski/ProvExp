"""
Compare PAD's pilot versions (pilot.sh) on three measures, each at the version's 1% FPR thresholds
(f and g sharing the budget equally on the benign validation files):

- clean: the share of validation malware flagged;
- edited rows: of the training malware whose original row a version flags, the share whose
  edited row it still flags, for the toolkit attacks' outputs (4-detectors/material/sums) and the
  adaptive search's (4-detectors/retraining/round-*/rows/*). The rows do not depend on any
  version's move rule;
- SMA: their own attack (StepwiseMax as attacker, knowing g; their evaluation's settings: 100
  steps, step lengths 0.5 for l2 and 0.02 for linf, lambda from 1e-5 to 1e5) on `--sma_rows`
  validation malware each version flags, in its own scaled space, with the box rule, the
  removable features of moves.json and no rounding, the same for every version. The share still
  flagged. Their paper reports 94-97% against SMA; far less means training did not take.

Outputs: `{pilot}/pilot.json`, and a table on stdout.

Usage:
    python pipeline/4-detectors/pad/pilot_eval.py --features artifacts/scaleup/2-features/sums \
        --detectors artifacts/scaleup/4-detectors \
        --moves artifacts/scaleup/4-detectors/pad-moves/moves.json \
        --pilot artifacts/scaleup/4-detectors/pad-pilot --versions A B C D dnn
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
import torch
from torch import Tensor
from torch import nn

from provexp.data.tabular import load_features
from provexp.models.pad import PADDetector
from provexp.models.pad import margins
from provexp.models.pad import pad_logits
from provexp.models.pad import vendored

__all__: list[str] = []

EMBER = 2568


class _AtThresholds(nn.Module):
    """A PAD detector as their attack expects one: f's two logits shifted so that the argmax is
    malware exactly where f flags at our threshold, and g with our threshold as `tau`."""

    def __init__(self, d: PADDetector, device: str) -> None:
        super().__init__()
        self.state = {k: v.to(device) for k, v in d.state.items()}
        self.a_f, self.a_g = d.offsets
        self.undefended = d.undefended
        self.device = device
        self.is_detector_enabled = True
        self.tau = torch.tensor([self.a_g], dtype=torch.float64, device=device)

    def forward(self, x: Tensor) -> tuple[Tensor, Tensor]:
        f, g = pad_logits(self.state, x)
        if self.undefended:
            g = torch.full_like(f, -1e9)
        return torch.stack([torch.zeros_like(f), f - self.a_f], dim=1), g

    def get_tau_sample_wise(self, y_pred: Any = None) -> Tensor:
        return self.tau


def _flags(d: PADDetector, X: np.ndarray, device: str) -> np.ndarray:
    f, g = margins(d.state, d.scale(X), device=device)
    m = f - d.offsets[0] if d.undefended else np.maximum(f - d.offsets[0], g - d.offsets[1])
    return np.asarray(m > 0)


def _edited(detectors: Path, tr_index: dict[str, int], X_tr: np.ndarray
            ) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Per source, (originals, edited rows), EMBER's features."""
    dirs = {"toolkit": [detectors / "material" / "sums"],
            "adaptive": sorted(detectors.glob("retraining/round-*/rows/*"))}
    out = {}
    for source, ds in dirs.items():
        o, e = [], []
        for d in ds:
            names = pl.read_parquet(d / "files.parquet")["name"].to_list()
            X = np.load(d / "X.npy", mmap_mode="r")
            keep = np.array([j for j, n in enumerate(names) if n in tr_index], dtype=np.int64)
            o.append(np.asarray(X_tr[[tr_index[names[j]] for j in keep]])[:, :EMBER])
            e.append(np.asarray(X[keep])[:, :EMBER])
        out[source] = (np.concatenate(o), np.concatenate(e))
    return out


def _sma(d: PADDetector, X: np.ndarray, removable: np.ndarray, device: str) -> float:
    """The share of rows (all flagged) still flagged after their SMA attack."""
    with vendored():
        from core.attack import StepwiseMax  # type: ignore[import-not-found]

        attack = StepwiseMax(is_attacker=True, oblivion=False, device=device,
                             manipulation_x=removable.astype(np.int64), omega=[0],
                             api_flag=[False] * EMBER, move_rule="box", rounding=False)
    model = _AtThresholds(d, device)
    kept = 0
    for i in range(0, len(X), 256):
        x = torch.from_numpy(d.scale(X[i:i + 256])).to(device)
        y = torch.ones(len(x), dtype=torch.long, device=device)
        adv = attack.perturb(model, x, y, steps=100, sl_l1=1.0, sl_l2=0.5, sl_linf=0.02,
                             min_lambda_=1e-5, max_lambda_=1e5, verbose=False)
        with torch.no_grad():
            lf, g = model(adv)
            flagged = (lf[:, 1] > 0) | (g > model.tau)
        kept += int(flagged.sum().item())
    return kept / len(X)


def main() -> None:
    parser = ArgumentParser(description="Compare PAD's pilot versions.")
    parser.add_argument("--features", type=Path, required=True, help="2-features/sums.")
    parser.add_argument("--detectors", type=Path, required=True, help="4-detectors/.")
    parser.add_argument("--moves", type=Path, required=True)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--versions", nargs="+", required=True)
    parser.add_argument("--sma_rows", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()

    names = json.loads((args.features / "manifest.json").read_text())["feature_names"][:EMBER]
    lowered = set(json.loads(args.moves.read_text())["lowered"])
    removable = np.array([n in lowered for n in names], dtype=bool)
    X_tr, m_tr = load_features(args.features, "tr")
    edited = _edited(args.detectors, {n: i for i, n in enumerate(m_tr["name"].to_list())}, X_tr)
    X_vl, m_vl = load_features(args.features, "vl")
    ok = ((m_vl["status"] == "ok") & ~m_vl["truncated"]).to_numpy()
    mal = np.flatnonzero(ok & (m_vl["label"].to_numpy() == 1))
    rng = np.random.default_rng(args.seed)
    pool = np.sort(rng.choice(mal, min(len(mal), 20 * args.sma_rows), replace=False))
    X_pool = np.asarray(X_vl[pool])[:, :EMBER]

    results: dict[str, dict[str, Any]] = {}
    for v in args.versions:
        d = PADDetector(args.pilot / v)
        vl = pl.read_parquet(args.pilot / v / "vl_predictions.parquet")
        prob, label = vl["prob"].to_numpy(), vl["label"].to_numpy()
        r: dict[str, Any] = {"clean_tpr": float(np.mean(prob[label == 1] > 0.5)),
                             "clean_fpr": float(np.mean(prob[label == 0] > 0.5))}
        for source, (o, e) in edited.items():
            fo = _flags(d, o, args.device)
            fe = _flags(d, e, args.device)
            r[f"{source}_originals_flagged"] = float(fo.mean())
            r[f"{source}_edited_kept"] = float(fe[fo].mean()) if fo.any() else 0.0
        flagged = X_pool[_flags(d, X_pool, args.device)][: args.sma_rows]
        r["sma_rows"] = int(len(flagged))
        r["sma_kept"] = _sma(d, flagged, removable, args.device)
        results[v] = r
        print(f"{v:4s} clean TPR {r['clean_tpr']:.4f} (FPR {r['clean_fpr']:.4f}) | edited kept: "
              f"toolkit {r['toolkit_edited_kept']:.4f}, adaptive {r['adaptive_edited_kept']:.4f}"
              f" | SMA kept {r['sma_kept']:.4f} of {r['sma_rows']}", flush=True)
    (args.pilot / "pilot.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

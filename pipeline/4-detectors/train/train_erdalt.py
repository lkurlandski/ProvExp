"""
Train an ERDALT detector (Gimenez et al.'s empirically robust architecture; `provexp.models.erdalt`) for Table 7.

The model reads the store's features minus the neutralized ones (for the 10% sums store: thrember's 2,568, as the
reference and PV-seen rows read them). Its perturbation vectors come from three sources, the first two restricted to `--attacks`:

    --deltas        a parquet of perturbation vectors with named feature columns (pipeline/5-attacks/toolkit/pv_attacks.py: the pilot
                    malware, the same vectors PV-seen is selected from)
    --adv_dir       one or more directories of attacked training malware (pipeline/4-detectors/adversarial-training/attack_training.py: X.npy +
                    files.parquet), in the layout of `--adv_features`, whose training rows of the same names are the
                    clean vectors
    --step_dir      one or more directories of the adaptive search's single edits (adaptive.py --save_rows, steps/): one
                    vector per edit, from the file before it to the file after it. Gimenez et al.'s Proposition 3 asks
                    for these: it covers a chain of edits because it knows the vector of each

Outputs, in `{outdir}/erdalt/seed-{seed}{suffix}/` (or `--model_dir`): model.pt and erdalt.json (provexp.models.erdalt.save_erdalt),
metrics.json (as train_classic.py, plus the ERDALT training summary and history), ts_predictions.parquet and
vl_predictions.parquet. With `--complete_only`, every split keeps only the files below 4,000,000 bytes (the scale-up).

Usage (smoke): PYTHONHASHSEED=0 python pipeline/4-detectors/train/train_erdalt.py --features artifacts/features/ember2024-sums-10-v2 \
    --neutralize artifacts/experiments/a_directions_sums/reencoded.neutralize.txt \
    --deltas artifacts/experiments/a_pv/deltas.parquet --attacks padding gamma_sections gamma_shift content_shift \
    --suffix=-smoke --limit 20000 --epochs 3
"""

from __future__ import annotations
from argparse import ArgumentParser
import json
from pathlib import Path
import time
from typing import Optional

import numpy as np
from numpy import typing as npt
import polars as pl
import torch

from provexp.attacks.toolkit import adv_deltas
from provexp.attacks.toolkit import pv_deltas
from provexp.attacks.toolkit import step_deltas
from provexp.data.paths import ROOT
from provexp.data.tabular import load_features
from provexp.data.tabular import load_manifest
from provexp.metrics import compute_metrics
from provexp.models.erdalt import fit_temperature
from provexp.models.erdalt import save_erdalt
from provexp.models.erdalt import train_erdalt


__all__: list[str] = []



################################################################################
# Perturbation vectors
################################################################################


################################################################################
# Main
################################################################################

def main() -> None:
    parser = ArgumentParser(description="Train an ERDALT detector (Gimenez et al.) on a feature store.")
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--neutralize", type=Path, default=None, help="Feature names the model does not read.")
    parser.add_argument("--deltas", type=Path, default=None, help="Named-column perturbation vectors (a_pv_attacks).")
    parser.add_argument("--adv_dir", type=Path, nargs="+", default=None,
                        help="Directories of attacked training malware (a_advtrain).")
    parser.add_argument("--step_dir", type=Path, nargs="+", default=None,
                        help="Directories of the adaptive search's single edits (adaptive.py --save_rows).")
    parser.add_argument("--adv_features", type=Path, default=ROOT / "artifacts" / "features" / "ember2024")
    parser.add_argument("--attacks", nargs="+", required=True, help="The seen attacks whose vectors ERDALT learns.")
    parser.add_argument("--outdir", type=Path, default=ROOT / "artifacts" / "models")
    parser.add_argument("--suffix", type=str, default=None)
    parser.add_argument("--model_dir", type=Path, default=None, help="The output directory itself, instead of "
                        "{outdir}/erdalt/seed-{seed}{suffix} (the scale-up: 4-detectors/<registry name>).")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", type=str, default="cuda")
    parser.add_argument("--batch_size", type=int, default=256)
    parser.add_argument("--epochs", type=int, default=310)
    parser.add_argument("--limit", type=int, default=None, help="At most this many samples per split (smoke tests).")
    parser.add_argument("--complete_only", action="store_true", help="Only files below 4,000,000 bytes, in every split.")
    parser.add_argument("--train_subsample", type=int, default=None,
                        help="Train on a seeded random sample of this many training files (diagnosis runs).")
    parser.add_argument("--deltas_per_step", type=int, default=None, help="Perturbation vectors drawn per step for "
                        "the penalty (default: all; their code: at most 2,432).")
    parser.add_argument("--schedule_epochs", type=int, default=None,
                        help="Length of the loss weights' schedule (default --epochs).")
    parser.add_argument("--free_output", action="store_true", help="Leave the output layer unconstrained (their code).")
    parser.add_argument("--schedule_per_step", action="store_true",
                        help="Interpolate the loss weights within each epoch instead of holding them (theirs).")
    parser.add_argument("--no_lr_scheduler", action="store_true", help="Keep the learning rate fixed.")
    parser.add_argument("--penalty_scale", type=float, default=1.0, help="A factor on the penalty weight w2 (diagnosis).")
    parser.add_argument("--post_init", choices=("identity", "pv"), default="identity",
                        help="L's start: the identity (theirs) or PV's mask, zero on every lowered feature (diagnosis).")
    parser.add_argument("--freeze_post", action="store_true", help="Keep L at its start; train only the network.")
    parser.add_argument("--deltas_subsample", type=int, default=None,
                        help="Train on a fixed seeded draw of this many perturbation vectors (diagnosis).")
    parser.add_argument("--input_scale", choices=("std", "quantile"), default="std",
                        help="Divide by the std (theirs) or a high quantile of |x - mean| (ours at scale).")
    parser.add_argument("--max_violations", type=int, default=5,
                        help="The selection criterion: an epoch qualifies with fewer violated entries (theirs: 5).")
    parser.add_argument("--reference_vectors", type=int, default=None,
                        help="Their number of perturbation vectors (1,033): w2 is multiplied by it over ours, so the "
                        "penalty, a sum over every vector, weighs per step what it did in their training.")
    parser.add_argument("--scale_criterion", action="store_true",
                        help="With --reference_vectors: --max_violations times ours over theirs (the same rate of "
                        "violated entries per vector).")
    parser.add_argument("--lr_patience", type=int, default=20,
                        help="Epochs without a better validation ROC-AUC before the learning rate halves (theirs: 20).")
    args = parser.parse_args()
    if args.deltas is None and args.adv_dir is None and args.step_dir is None:
        raise ValueError("Give at least one of --deltas, --adv_dir and --step_dir.")

    if (args.suffix is None) == (args.model_dir is None):
        raise ValueError("Give exactly one of --suffix and --model_dir.")
    outdir = args.model_dir if args.model_dir is not None else args.outdir / "erdalt" / f"seed-{args.seed}{args.suffix}"
    store_names: list[str] = load_manifest(args.features)["feature_names"]
    dropped: set[str] = set()
    if args.neutralize is not None:
        dropped = {line.strip() for line in args.neutralize.read_text().splitlines() if line.strip()}
        unknown = sorted(dropped - set(store_names))
        if unknown:
            raise ValueError(f"Unknown features in {args.neutralize.as_posix()}: {unknown[:5]}")
    keep = np.array([j for j, n in enumerate(store_names) if n not in dropped], dtype=np.int64)
    names = [store_names[j] for j in keep]
    print(f"The model reads {len(names)} of the store's {len(store_names)} features.", flush=True)

    t_0 = time.time()
    parts: list[npt.NDArray[np.float32]] = []
    sources: dict[str, int] = {}
    if args.deltas is not None:
        parts.append(pv_deltas(args.deltas, args.attacks, names))
        sources["deltas"] = int(parts[-1].shape[0])
    if args.adv_dir is not None:
        for adv_dir in args.adv_dir:
            parts.append(adv_deltas(adv_dir, args.adv_features, args.attacks, names))
            sources[adv_dir.name] = int(parts[-1].shape[0])
    for step_dir in args.step_dir or []:
        parts.append(step_deltas(step_dir, args.adv_features, names))
        sources[f"steps/{step_dir.name}"] = int(parts[-1].shape[0])
    D = np.concatenate(parts)
    print(f"Perturbation vectors: {sources} ({D.shape[0]} in all).", flush=True)
    n_seen = D.shape[0] if args.deltas_subsample is None else min(args.deltas_subsample, D.shape[0])
    penalty_scale = args.penalty_scale
    max_violations = args.max_violations
    if args.scale_criterion and args.reference_vectors is None:
        raise ValueError("--scale_criterion needs --reference_vectors.")
    if args.reference_vectors is not None:
        if args.reference_vectors < 1:
            raise ValueError(f"--reference_vectors must be positive, got {args.reference_vectors}.")
        penalty_scale *= args.reference_vectors / n_seen
        if args.scale_criterion:
            max_violations = max(1, round(args.max_violations * n_seen / args.reference_vectors))
        print(f"Their {args.reference_vectors} vectors against our {n_seen}: w2 x {penalty_scale:.6g}, "
              f"criterion < {max_violations} violations.", flush=True)

    data = {}
    for split in ("tr", "vl", "ts"):
        X, meta = load_features(args.features, split, only_ok=True, complete_only=args.complete_only)
        if args.limit is not None:
            X, meta = X[:args.limit], meta.head(args.limit)
        data[split] = (np.ascontiguousarray(np.asarray(X)[:, keep]), meta["label"].to_numpy().astype(np.int64), meta)
        print(f"Loaded {split}: {data[split][0].shape}", flush=True)
    (X_tr, y_tr, _), (X_vl, y_vl, meta_vl), (X_ts, y_ts, meta_ts) = data["tr"], data["vl"], data["ts"]
    if args.train_subsample is not None and args.train_subsample < X_tr.shape[0]:
        rows = np.sort(np.random.default_rng(args.seed).choice(X_tr.shape[0], args.train_subsample, replace=False))
        X_tr, y_tr = np.ascontiguousarray(X_tr[rows]), y_tr[rows]
        print(f"Training on a random {X_tr.shape[0]} of the training files.", flush=True)

    device = torch.device(args.device)
    model, summary = train_erdalt(X_tr, y_tr, X_vl, y_vl, D, seed=args.seed, device=device,
                                  batch_size=args.batch_size, epochs=args.epochs,
                                  deltas_per_step=args.deltas_per_step, schedule_epochs=args.schedule_epochs,
                                  monotone_output=not args.free_output, lr_scheduler=not args.no_lr_scheduler,
                                  penalty_scale=penalty_scale, post_init=args.post_init,
                                  freeze_post=args.freeze_post, deltas_subsample=args.deltas_subsample,
                                  input_scale=args.input_scale, schedule_per_step=args.schedule_per_step,
                                  max_violations=max_violations, lr_patience=args.lr_patience)
    summary["reference_vectors"] = args.reference_vectors
    def _logits(X: npt.NDArray[np.float32]) -> npt.NDArray[np.float64]:
        with torch.no_grad():
            Xd = torch.from_numpy(X).to(device)
            z = torch.cat([model(Xd[i:i + 8192]) for i in range(0, Xd.shape[0], 8192)])
        return np.asarray(z.double().cpu().numpy(), dtype=np.float64)

    z_vl = _logits(X_vl)
    summary["temperature"] = fit_temperature(z_vl)
    print(f"Temperature {summary['temperature']:.4g} (validation logits up to +-{30 * summary['temperature']:.4g}).",
          flush=True)
    save_erdalt(model, outdir, names, summary)
    z_ts = _logits(X_ts)
    probs = 1.0 / (1.0 + np.exp(-z_ts / summary["temperature"]))

    metrics = compute_metrics(y_ts, probs)
    print(f"Test metrics: {json.dumps(metrics)}", flush=True)
    report: dict[str, Optional[object]] = {
        "learner": "erdalt",
        "seed": args.seed,
        "features": args.features.resolve().as_posix(),
        "neutralize": args.neutralize.resolve().as_posix() if args.neutralize else None,
        "num_features": len(names),
        "num_samples": {split: int(d[0].shape[0]) for split, d in data.items()},
        "train_subsample": args.train_subsample,
        "attacks": args.attacks,
        "deltas": sources,
        "training": summary,
        "complete_only": args.complete_only,
        "ts_metrics": metrics,
        "minutes": (time.time() - t_0) / 60,
    }
    (outdir / "metrics.json").write_text(json.dumps(report, indent=2))
    meta_ts.select("name", "label").with_columns(pl.Series("prob", probs)).write_parquet(outdir / "ts_predictions.parquet")
    probs_vl = 1.0 / (1.0 + np.exp(-z_vl / summary["temperature"]))
    meta_vl.select("name", "label").with_columns(pl.Series("prob", probs_vl)).write_parquet(outdir / "vl_predictions.parquet")
    print(f"Wrote {outdir.as_posix()}.", flush=True)


if __name__ == "__main__":
    main()

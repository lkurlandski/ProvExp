"""
The smoothed detector (Bostani et al., 2026; provexp.featuresets.ember2024.smoothing): the
unconstrained detector, not retrained, scored as the mean of its probabilities over copies of each
file with a random share `p` of the last section's slack and the overlay deleted.

Smoothing every file of the validation and test splits would cost about 100 extractions per file,
so the step scores a seeded sample of each: benign validation files (for the threshold), test
malware and test goodware (for the detection rates), and the audit set's malware (the files the
attacks start from). The scores are written in the layout the scale-up's readers expect.

Outputs, in `{model_dir}/`:
    vl_predictions.parquet, ts_predictions.parquet   name, label, prob (the smoothed score)
    model.txt, metrics.json                          the base detector's, copied
    smoothing.json                                   copies, p, seed (makes the directory smoothed)
    report.json                                      the samples, the time, the share of files
                                                     whose region is empty
    files.sqlite                                     the sampled files' bytes (kept for reruns)

Usage:
    PYTHONHASHSEED=0 python pipeline/4-detectors/smoothing/smooth.py \
        --base artifacts/scaleup/4-detectors/unconstrained \
        --model_dir artifacts/scaleup/4-detectors/smoothing \
        --features artifacts/scaleup/2-features/sums \
        --audit artifacts/scaleup/2-features/files/ts.parquet
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from multiprocessing import get_context
from pathlib import Path
import shutil
import time
from typing import Any

import lightgbm
import numpy as np
import polars as pl

from provexp.data.filestore import FileStore
from provexp.data.filestore import build_store
from provexp.data.paths import EMBER2024_DATA
from provexp.detectors import make_extractor
from provexp.featuresets.ember2024.smoothing import CONFIG_NAME
from provexp.featuresets.ember2024.smoothing import SmoothingConfig
from provexp.featuresets.ember2024.smoothing import deletion_start
from provexp.featuresets.ember2024.smoothing import smoothed_probability

__all__: list[str] = []


################################################################################
# The samples
################################################################################


def draw(meta: pl.DataFrame, label: int, n: int, seed: int) -> list[str]:
    """
    A seeded sample of `n` complete files with `label` (all of them if there are fewer).

    Args:
        meta: A split's feature-store metadata (name, label, status, truncated).
        label: 0 (goodware) or 1 (malware).
        n: The sample's size.
        seed: Seeds the draw.

    Returns:
        The names, in the order drawn.
    """
    pool = meta.filter((pl.col("label") == label) & (pl.col("status") == "ok")
                       & ~pl.col("truncated")).sort("name")
    if n >= pool.height:
        return list(pool["name"].to_list())
    rows = np.random.default_rng(seed).choice(pool.height, size=n, replace=False)
    return list(pool[rows.tolist()]["name"].to_list())


################################################################################
# Scoring (one process per worker)
################################################################################


_W: dict[str, Any] = {}


def _init(base: str, store: str, features: str, config: dict[str, Any]) -> None:
    _W.update(booster=lightgbm.Booster(model_file=base), store=FileStore(Path(store)),
              extractor=make_extractor(Path(features)),
              config=SmoothingConfig(int(config["copies"]), float(config["p"]),
                                     int(config["seed"])))


def _score(name: str) -> tuple[str, float, bool, float]:
    data = _W["store"].get(name)
    t0 = time.time()
    prob = smoothed_probability(_W["booster"], _W["extractor"], data, _W["config"])
    return name, prob, deletion_start(data) >= len(data), time.time() - t0


################################################################################
# Main
################################################################################


def main() -> None:
    parser = ArgumentParser(description="Score samples of the splits with the smoothed detector.")
    parser.add_argument("--base", type=Path, required=True, help="The base detector's directory.")
    parser.add_argument("--model_dir", type=Path, required=True, help="The smoothed detector's.")
    parser.add_argument("--features", type=Path, required=True,
                        help="The sums store, whose metadata the samples are drawn from.")
    parser.add_argument("--audit", type=Path, required=True,
                        help="The audit list (2-features/files/ts.parquet); its malware is scored.")
    parser.add_argument("--data", type=Path, default=EMBER2024_DATA, help="The SimpleDB root.")
    parser.add_argument("--num_vl_benign", type=int, default=10000)
    parser.add_argument("--num_ts", type=int, default=10000,
                        help="Test malware, and as many test goodware.")
    parser.add_argument("--copies", type=int, default=100)
    parser.add_argument("--p", type=float, default=0.99)
    parser.add_argument("--seed", type=int, default=1,
                        help="The detector's deletions (the attacks use their own seed).")
    parser.add_argument("--sample_seed", type=int, default=0)
    parser.add_argument("--num_workers", type=int, default=1)
    args = parser.parse_args()
    config = SmoothingConfig(args.copies, args.p, args.seed)
    args.model_dir.mkdir(parents=True, exist_ok=True)

    vl_meta = pl.read_parquet(args.features / "vl" / "meta.parquet")
    ts_meta = pl.read_parquet(args.features / "ts" / "meta.parquet")
    audit = pl.read_parquet(args.audit).filter(pl.col("label") == 1)["name"].to_list()
    vl = draw(vl_meta, 0, args.num_vl_benign, args.sample_seed)
    ts_mal = draw(ts_meta, 1, args.num_ts, args.sample_seed)
    ts_ben = draw(ts_meta, 0, args.num_ts, args.sample_seed + 1)
    ts = list(dict.fromkeys(ts_mal + audit + ts_ben))
    print(f"Samples: {len(vl)} validation goodware; {len(ts)} test files ({len(ts_mal)} malware, "
          f"{len(audit)} audit malware, {len(ts_ben)} goodware).", flush=True)

    store = args.model_dir / "files.sqlite"
    if store.exists() and set(FileStore(store).names()) >= set(vl) | set(ts):
        print(f"The store {store} holds every sampled file; reusing it.", flush=True)
    else:
        t0 = time.time()
        n = build_store(store, [(vl, args.data / "vl"), (ts, args.data / "ts")], args.num_workers)
        print(f"Stored {n} files in {time.time() - t0:.0f} s: {store}", flush=True)

    t0 = time.time()
    names = vl + ts
    out: dict[str, tuple[float, bool, float]] = {}
    with get_context("spawn").Pool(args.num_workers, initializer=_init,
                                   initargs=(str(args.base / "model.txt"), str(store),
                                             str(args.features), config.to_dict())) as pool:
        for i, (name, prob, empty, seconds) in enumerate(
                pool.imap_unordered(_score, names, chunksize=4)):
            out[name] = (prob, empty, seconds)
            if (i + 1) % max(1, len(names) // 20) == 0:
                print(f"  {i + 1}/{len(names)} files in {time.time() - t0:.0f} s", flush=True)
    elapsed = time.time() - t0

    labels = dict(zip(vl_meta["name"].to_list(), vl_meta["label"].to_list()))
    labels |= dict(zip(ts_meta["name"].to_list(), ts_meta["label"].to_list()))
    for split, members in (("vl", vl), ("ts", ts)):
        pl.DataFrame({"name": members, "label": [int(labels[n]) for n in members],
                      "prob": [out[n][0] for n in members]},
                     schema={"name": pl.Utf8, "label": pl.Int64, "prob": pl.Float64}
                     ).write_parquet(args.model_dir / f"{split}_predictions.parquet")
    shutil.copy(args.base / "model.txt", args.model_dir / "model.txt")
    metrics = json.loads((args.base / "metrics.json").read_text())
    metrics["smoothing"] = {"base": args.base.resolve().as_posix(), **config.to_dict()}
    (args.model_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (args.model_dir / CONFIG_NAME).write_text(json.dumps(config.to_dict(), indent=2))
    seconds = np.array([v[2] for v in out.values()])
    report = {"smoothing": config.to_dict(), "base": args.base.resolve().as_posix(),
              "samples": {"vl_goodware": len(vl), "ts_malware": len(ts_mal),
                          "audit_malware": len(audit), "ts_goodware": len(ts_ben)},
              "region_empty": int(sum(v[1] for v in out.values())), "files": len(out),
              "cpu_seconds": float(seconds.sum()), "wall_seconds": elapsed,
              "seconds_per_file": {"median": float(np.median(seconds)),
                                   "p90": float(np.quantile(seconds, 0.9)),
                                   "max": float(seconds.max())}}
    (args.model_dir / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()

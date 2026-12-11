"""
The test malware one detector detects, as a file list for the population check.

Certified detection on the whole test set (docs/evaluation-plan.md): a file is certified when the
detector detects it and it is in the population. This script lists the first half: the test
malware with p > tau, tau set at the false-positive rate on the validation goodware
(provexp.detectors.model_threshold), from the detector's stored test predictions. The population
check (population_clauses.py) then reads the second half from the binaries.

Outputs, in `{out}` (a parquet): name, label, truncated (from the feature store's metadata), prob,
and the threshold in `{out}.json` with the counts.

Usage:
    python pipeline/1-audit/population/detected.py \
        --model_dir artifacts/scaleup/4-detectors/monotone-sums \
        --meta artifacts/scaleup/2-features/sums/ts/meta.parquet \
        --out artifacts/scaleup/1-audit/population/detected-monotone-sums/files.parquet
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path

import polars as pl

from provexp.detectors import model_threshold


################################################################################
# Main
################################################################################

def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[1])
    parser.add_argument("--model_dir", type=Path, required=True)
    parser.add_argument("--meta", type=Path, required=True, help="The test split's metadata.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fpr", type=float, default=0.01)
    parser.add_argument("--num_files", type=int, default=None, help="Smoke tests: keep the first "
                        "N files in the binaries' order, so that the check reads few shards.")
    args = parser.parse_args()

    tau = model_threshold(args.model_dir, args.fpr, "vl")
    pred = pl.read_parquet(args.model_dir / "ts_predictions.parquet")
    meta = pl.read_parquet(args.meta).select("name", "truncated", "shard", "position")
    malware = pred.filter(pl.col("label") == 1)
    detected = malware.filter(pl.col("prob") > tau).join(meta, on="name", how="left")
    if detected["truncated"].null_count():
        raise RuntimeError(f"{detected['truncated'].null_count()} detected files are not in "
                           f"{args.meta}.")
    detected = detected.sort("shard", "position")
    if args.num_files is not None:
        detected = detected.head(args.num_files)
    out = detected.select("name", "label", "truncated", "prob").sort("name")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out.write_parquet(args.out)
    report = {
        "model_dir": args.model_dir.as_posix(),
        "fpr": args.fpr,
        "tau": tau,
        "test_malware": malware.height,
        "detected": int((malware["prob"] > tau).sum()),
        "listed": out.height,
        "listed_truncated": int(out["truncated"].sum()),
    }
    args.out.with_suffix(".json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()

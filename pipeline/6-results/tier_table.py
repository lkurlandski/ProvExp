"""
Table 3 of the rerun (docs/evaluation-plan.md, A3): per detector, the test set's false-positive rate, the evaluation
malware it detects, and for each threat model (Tiers I-IV) the malware guaranteed to stay detected next to the malware
still detected after our attack. All at one false-positive rate. Runs no attack.

FOR ACADEMIC SECURITY RESEARCH ONLY. Reads stored outputs of our attack against our own detectors.

    guaranteed   the detected malware that no edit of the tier can evade: the detector (or, for a combination, a member
                 that flags the file at its own share) carries the guarantee for that tier or a deeper one
                 (provexp.registry.GUARANTEES), and the file is in the population. Complete files and incomplete ones
                 are counted apart: the evidence for the second is weaker (tested, not derived).
    attacked     the detected malware that our attack evaded at no tier up to this one, since the deeper attacker may
                 make the shallower one's edits. A tier that was not run against the detector is left empty (our own
                 detectors and the retrained ones are attacked at their own tier and deeper). Below their own tier,
                 ours are searched only on the files outside the population (adaptive.py --uncovered_only): such a
                 tier is left empty too, and its evasions count at the deeper ones.

`--variant` reads another run of the search, kept in its own directory (no-clone: without signature cloning; queries-N:
another budget), for the detectors it was run against.

A file the parsers do not read, or whose search was given up without evading at any tier so far, leaves the attacked
count and its denominator, as in scaleup_tables.py. A detected file with no result at all stops the script: a shard is
missing. An evaded file that is guaranteed is reported (`broken`) and makes the script exit with 1.

Outputs, in `{outdir}/`: tiers.csv (one row per detector and tier), population.parquet (name, complete, incomplete; kept
and reused), report.json.

Usage:
    python pipeline/6-results/tier_table.py --root artifacts/scaleup --outdir artifacts/scaleup/6-results/tiers
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from multiprocessing import Pool
from pathlib import Path
from typing import Any
from typing import Optional

import numpy as np
from numpy import typing as npt
import polars as pl

from provexp.data.files import read_files
from provexp.detectors import detection_at
from provexp.featuresets.ember2024.catalogue import passes_precondition
from provexp.featuresets.ember2024.sums import SumsExportsFeatureExtractor
from provexp.models.either import CONFIG_NAME
from provexp.models.either import EitherDetector
from provexp.registry import GUARANTEES
from provexp.registry import scaleup_models

__all__ = ["TIERS", "attack_results", "flagged", "guaranteed", "tier_rows"]

# The threat models from the shallowest to the deepest (each contains the one before it), with the directory of the
# search's plain runs (pipeline/5-attacks/adaptive/run.sh).
TIERS = {"M_add": "M_add/none", "M_shift": "M_shift/none", "M_full": "none", "M_unused": "M_unused/none"}

# The paper's rows, in its order; a detector without a trained model is left out.
DETECTORS = ("unconstrained", *(f"retraining-t{t}-20" for t in range(1, 5)), "smoothing", "pad", "density",
             "erdalt", "additions-only", "shifts-only", "monotone-sums", "content", "combined")


################################################################################
# What the stored outputs say
################################################################################

class _Stored:
    """A member's stored probabilities, as a detector."""

    def __init__(self, probs: npt.NDArray[np.float64]) -> None:
        self.probs = probs

    def predict(self, rows: Any) -> npt.NDArray[np.float64]:
        return self.probs


def flagged(model_dir: Path, malware: list[str], fpr: float) -> dict[str, set[str]]:
    """The malware a detector flags, and for a combination also those each member flags at its own share.

    Args:
        model_dir: The detector's directory (its test predictions hold the evaluation malware).
        malware: The evaluation set's malware.
        fpr: The false-positive rate of the threshold.

    Returns:
        "" -> the files the detector flags; for a combination, member name -> the files that member flags.
    """
    def scores(d: Path) -> pl.DataFrame:
        pred = pl.read_parquet(d / "ts_predictions.parquet").filter(pl.col("name").is_in(malware))
        if pred["name"].n_unique() != len(set(malware)) or pred.height != len(set(malware)):
            raise RuntimeError(f"{d.as_posix()}: {pred.height} test predictions for {len(set(malware))} malware.")
        return pred

    tau = detection_at(model_dir, fpr, "vl")["tau"]
    out = {"": set(scores(model_dir).filter(pl.col("prob") > tau)["name"].to_list())}
    if (model_dir / CONFIG_NAME).exists():
        config = json.loads((model_dir / CONFIG_NAME).read_text())
        if config["fpr"] != fpr:
            raise ValueError(f"{model_dir.as_posix()} was built for a rate of {config['fpr']}, not {fpr}.")
        for member, offset in zip(config["members"], config["offsets"]):
            # The member alone, scored as the combination scores it and held to the combination's threshold.
            pred = scores(model_dir.parent / member)
            alone = EitherDetector([_Stored(pred["prob"].to_numpy())] * 2, [offset] * 2).predict(None)
            out[member] = set(pred.filter(pl.Series(alone > tau))["name"].to_list())
    return out


def guaranteed(detector: str, flags: dict[str, set[str]], tier: str) -> set[str]:
    """The flagged files whose flag the edits of `tier` cannot lower, if they are in the population."""
    order = list(TIERS)
    parts = {detector: flags[""]} if len(flags) == 1 else {m: f for m, f in flags.items() if m}
    held: set[str] = set()
    for member, files in parts.items():
        if member in GUARANTEES and order.index(GUARANTEES[member]) >= order.index(tier):
            held |= files
    return held & flags[""]


def attack_results(root: Path, detector: str, tier: str, variant: str = "") -> Optional[dict[str, set[str]]]:
    """What the search's plain run at `tier` found for a detector, or None if it was not run.

    Args:
        root: The output root.
        detector: The detector's name.
        tier: The threat model.
        variant: The run's directory under 5-attacks/adaptive ("": the main run).

    Returns:
        done (files with a result), evaded (a valid output at or below the threshold), lost (searches given up) and
        unreadable (files the parsers do not read). `partial` is there, empty, if only the files outside the
        population were searched.
    """
    base = root / "5-attacks" / "adaptive" / variant / TIERS[tier]
    done: list[str] = []
    out: dict[str, set[str]] = {"evaded": set(), "lost": set(), "unreadable": set()}
    partial: set[bool] = set()
    for d in [base, *sorted(base.glob("shard-*"))]:
        if not (d / "adaptive.json").exists():
            continue
        report = json.loads((d / "adaptive.json").read_text())
        if detector not in report["defenses"]:
            continue
        partial.add(bool(report.get("uncovered_only", False)))
        if report["threat_model"] != tier:
            raise RuntimeError(f"{d.as_posix()} holds {report['threat_model']}, not {tier}.")
        rows = pl.read_parquet(d / "adaptive.parquet").filter(pl.col("defense") == detector)
        if (d / "lost.parquet").exists():
            lost = pl.read_parquet(d / "lost.parquet")
            out["lost"] |= set(lost.filter(pl.col("defense") == detector)["name"].to_list()) if lost.height else set()
        if (d / "unreadable.parquet").exists():
            out["unreadable"] |= set(pl.read_parquet(d / "unreadable.parquet")["name"].to_list())
        if not rows.height:  # nothing to attack in this shard; the frame has no other column
            continue
        done += rows["name"].to_list()
        # Against a smoothed detector the search scores its own few copies; the end file's score is the detector's.
        score = pl.col("p_adv_real")
        if "p_smoothed" in rows.columns:
            score = pl.coalesce(pl.col("p_smoothed"), score)
        out["evaded"] |= set(rows.filter(pl.col("valid") & (score <= pl.col("tau")))["name"].to_list())
    if not partial:
        return None
    if len(partial) > 1:
        raise RuntimeError(f"{detector}, {tier}: some shards searched every file, others only the uncovered ones.")
    if partial == {True}:
        out["partial"] = set()
    if len(done) != len(set(done)):
        raise RuntimeError(f"{detector}, {tier}: {len(done) - len(set(done))} files have two results.")
    out["done"] = set(done)
    return out


################################################################################
# The table
################################################################################

def tier_rows(detector: str, flags: dict[str, set[str]], results: dict[str, Optional[dict[str, set[str]]]],
              complete: set[str], incomplete: set[str], num_malware: int) -> list[dict[str, Any]]:
    """One detector's row per tier.

    Args:
        detector: The detector's name.
        flags: The files it flags (`flagged`).
        results: Per tier, the search's results (`attack_results`), or None where it was not run.
        complete: The evaluation malware in the population of complete files.
        incomplete: Those the population admits only as incomplete files.
        num_malware: The evaluation set's malware.

    Returns:
        Per tier: detected, guaranteed (complete and incomplete), ran, attacked, evaded, still_detected and its share
        (None at a tier that was not run), and the evaded files that are guaranteed (`broken`).
    """
    detected = flags[""]
    evaded: set[str] = set()
    away: set[str] = set()
    rows: list[dict[str, Any]] = []
    for tier in TIERS:
        held = guaranteed(detector, flags, tier)
        r = results.get(tier)
        ran = r is not None and "partial" not in r
        row: dict[str, Any] = {"detector": detector, "tier": tier, "malware": num_malware, "detected": len(detected),
                               "guaranteed_complete": len(held & complete),
                               "guaranteed_incomplete": len(held & incomplete), "ran": ran}
        if r is not None:
            missing = detected - r["done"] - r["lost"] - r["unreadable"]
            if not ran:
                missing -= held & (complete | incomplete)
            if missing:
                raise RuntimeError(f"{detector}, {tier}: {len(missing)} detected files have no result, e.g. "
                                   f"{sorted(missing)[0]}; is a shard missing?")
            evaded |= r["evaded"] & detected
            away |= (r["lost"] | r["unreadable"]) & detected
        gone = away - evaded
        still = len(detected - evaded - gone)
        row |= {"evaded": len(evaded) if row["ran"] else None, "left_out": len(gone) if row["ran"] else None,
                "still_detected": still if row["ran"] else None,
                "share": still / (num_malware - len(gone)) if row["ran"] else None,
                "broken": sorted(evaded & held & (complete | incomplete))}
        rows.append(row)
    return rows


################################################################################
# Main
################################################################################

_EXTRACTOR: list[SumsExportsFeatureExtractor] = []


def _population(item: tuple[str, bytes]) -> tuple[str, bool, bool]:
    """Whether a file is in the population as a complete file, and as an incomplete one only."""
    if not _EXTRACTOR:
        _EXTRACTOR.append(SumsExportsFeatureExtractor())
    name, z = item
    complete = passes_precondition(_EXTRACTOR[0], z, loose=True, image=True)
    return name, complete, not complete and passes_precondition(_EXTRACTOR[0], z, fill=True, image=True)


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, required=True, help="The output root (OUT_ROOT).")
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--files", type=Path, default=None, help="The evaluation set (default: the root's).")
    parser.add_argument("--detectors", nargs="+", default=list(DETECTORS))
    parser.add_argument("--variant", default="", help="Another run of the search: no-clone, or queries-<N>.")
    parser.add_argument("--fpr", type=float, default=0.01)
    parser.add_argument("--num_workers", type=int, default=4)
    args = parser.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)
    files = args.files or args.root / "2-features" / "files" / "ts.parquet"
    malware = pl.read_parquet(files).filter(pl.col("label") == 1)["name"].to_list()

    cache = args.outdir / "population.parquet"
    if not cache.exists() or set(pl.read_parquet(cache)["name"].to_list()) != set(malware):
        with Pool(args.num_workers) as pool:
            found = list(pool.imap_unordered(_population, read_files(malware), chunksize=4))
        pl.DataFrame(found, schema=["name", "complete", "incomplete"], orient="row").sort("name").write_parquet(cache)
    population = pl.read_parquet(cache)
    complete = set(population.filter("complete")["name"].to_list())
    incomplete = set(population.filter("incomplete")["name"].to_list())
    print(f"{len(malware)} evaluation malware: {len(complete)} complete, {len(incomplete)} incomplete, "
          f"{len(malware) - len(complete) - len(incomplete)} in neither population.", flush=True)

    models = scaleup_models(args.root.as_posix())
    rows: list[dict[str, Any]] = []
    for detector in args.detectors:
        mdir = Path(models[detector].model)
        if not (mdir / "vl_predictions.parquet").exists():
            print(f"{detector}: not trained; left out.", flush=True)
            continue
        fpr_ts = detection_at(mdir, args.fpr, "vl")["fpr_ts"]
        results = {t: attack_results(args.root, detector, t, args.variant) for t in TIERS}
        if args.variant and not any(results.values()):
            continue
        mine = tier_rows(detector, flagged(mdir, malware, args.fpr), results, complete, incomplete, len(malware))
        rows += [{"test_fpr": fpr_ts, **row} for row in mine]
        cells = "  ".join(f"{r['guaranteed_complete']}+{r['guaranteed_incomplete']}/"
                          f"{r['still_detected'] if r['ran'] else '-'}"
                          for r in mine)
        print(f"{detector:16s} FPR {fpr_ts:.4f}  detected {mine[0]['detected']:4d}  {cells}", flush=True)
    print("Cells, Tiers I to IV: guaranteed complete+incomplete / still detected after the attack "
          "(- not run at this tier).", flush=True)

    broken = [r for r in rows if r["broken"]]
    for r in broken:
        print(f"GUARANTEE BROKEN: {r['detector']}, {r['tier']}: {r['broken']}", flush=True)
    pl.DataFrame([r | {"broken": len(r["broken"])} for r in rows]).write_csv(args.outdir / "tiers.csv")
    (args.outdir / "report.json").write_text(json.dumps(
        {"files": files.as_posix(), "variant": args.variant, "malware": len(malware), "fpr": args.fpr,
         "complete": len(complete),
         "incomplete": len(incomplete), "rows": rows}, indent=2))
    print(f"Wrote {args.outdir.as_posix()}/{{tiers.csv,population.parquet,report.json}}", flush=True)
    if broken:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

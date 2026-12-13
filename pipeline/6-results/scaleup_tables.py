"""
The scale-up's reporting duties (PLAN.md step 3 (g) and session 63's list), read from the stored models and attack
outputs under one output root; runs no attack.

FOR ACADEMIC SECURITY RESEARCH ONLY. Reads stored outputs of attacks run against our own detectors.

Per detector of the registry's `scaleup` set whose model exists:

    detection         AUC, and the test split's TPR and FPR at the thresholds set at 1% and 0.1% FPR on the validation
                      split's goodware; the evaluation set's malware detected at each threshold
    margins (R3)      the detected evaluation malware whose logit lies within the hand table's maximum drop (0.56 logits at scale)
                      above the threshold: the only ones the hand table's errors could carry below it
    still detected    after each attack (each toolkit attack, the adaptive search, MAB-Malware) and after any of them,
                      at 1% and 0.1% FPR: the evaluation malware detected on the original and not evaded, over ALL the
                      evaluation set's malware (files outside the population counted; undetected ones count as not
                      detected), except the files an attack is not applicable to: the two GAMMA attacks, which rebuild
                      the file through LIEF, are not applicable to the detected files LIEF cannot rebuild (no run; the
                      toolkit job's lief_check.parquet), the two that extend the DOS header to files whose PE header
                      starts inside it (dos_check.parquet), no attack to files one of the two parsers does not read
                      (unreadable.parquet; provexp.attacks.validity), and those leave that attack's denominator and are reported
                      beside it (`not_applicable`). After any attack the denominator stays all the malware. A run
                      given up after an hour without progress (map_watchdog; the toolkit's `LostTask` rows, the
                      adaptive search's lost.parquet) is discarded: its file leaves the detected files and the
                      denominator unless another counted output evades it, and is reported (`discarded`; user,
                      session 85). An output counts only if it is valid and within the byte budget, as each attack's own
                      `evaded`; at 0.1% FPR evasion is re-read from the stored scores (each attack lowers the score, and
                      one that stopped at the 1% threshold is below the 0.1% one too). Escapes: the same, per escape,
                      for the adaptive search and the toolkit attacks after the escape write.
    fixed-feature gain (R15)   for the monotone detectors, the share of the model's split gain on features no edit of
                      the threat model moves (the derived table's free features)
    settings          the adaptive search's other runs, each reported apart (`setting`): M_add (the additions
                      column's threat model) and queries-10000 (the doubled budget); a TAG run's outputs
                      (shard-<k>-<TAG>/, toolkit/escape/<escape>-<TAG>/, mab-malware/ours-<TAG>/) are read beside
                      the first run's
    main table        the evaluation plan's: per detector and threshold, the malware still detected after the
                      Additions column (adaptive M_add; padding, GAMMA sections and imports), all 14 operations
                      (adaptive; the eight toolkit attacks) and other edits too (MAB-Malware; the adaptive search
                      and the toolkit after the image_size escape), each column including the ones before it and
                      counting the attacks run against the detector (`ran`)
    doubled budget    the adaptive search's evaded files at 5,000 and 10,000 candidates, and those only the
                      larger budget evades
    certified, test set   the test malware a detector detects that are in the population (1-audit/population/
                      detected-<detector>/)
A smoothed detector scores files, not feature vectors: its scores of the evaluation malware are read from its test
predictions (4-detectors/smoothing/smooth.py scores the audit malware).

Outputs, in `{outdir}/`: report.json (with doubled_budget and certified_test_set), detection.csv,
still_detected.csv (detector, setting, escape, fpr, attack, malware, not_applicable, discarded, detected, attacked,
evaded, still_detected, share), main_table.csv (detector, fpr, column, ran, and the same counts).

Usage:
    python pipeline/6-results/scaleup_tables.py --root artifacts/scaleup --outdir artifacts/scaleup/6-results/tables
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
from typing import Any

import lightgbm
import numpy as np
from numpy import typing as npt
import polars as pl
from sklearn.metrics import roc_auc_score

from provexp.attacks.lief_check import DOS_ATTACKS
from provexp.attacks.lief_check import LIEF_ATTACKS
from provexp.data.tabular import load_features
from provexp.data.tabular import load_manifest
from provexp.detectors import detection_at
from provexp.detectors import model_threshold
from provexp.models.erdalt import load_detector
from provexp.registry import ESCAPES
from provexp.registry import TOOLKIT_ATTACKS
from provexp.registry import scaleup_models

__all__ = ["attack_outputs", "certified_test_set", "doubled_budget", "fixed_gain_share", "lost_runs", "main_table",
           "not_applicable", "still_detected"]

FPRS = (0.01, 0.001)

# The adaptive search's runs (pipeline/5-attacks/adaptive/run.sh): main (adaptive/<escape>/, beside every other
# attack), the additions column's threat model (adaptive/M_add/<escape>/), the doubled budget
# (adaptive/queries-10000/<escape>/).
SETTINGS = ("main", "M_add", "queries-10000")

# The toolkit attacks the main table's Additions column counts (docs/evaluation-plan.md): they only add.
ADDITIONS = ("padding", "gamma_sections", "gamma_api")

# The escape the main table's last column reruns the attacks after (the header's image size raised).
OTHER_ESCAPE = "image_size"

# The direction table each monotone detector was trained on (4-detectors/train/run.sh): its free features are those
# no edit of the threat model moves.
STEMS = {"monotone-features": "M_full-pre-control", "monotone-sums": "M_full-pre", "additions-only": "M_add-pre"}


################################################################################
# Attack outputs
################################################################################

def _read(paths: list[Path]) -> pl.DataFrame | None:
    """The concatenation of the parquets that exist (shards), or None."""
    frames = [pl.read_parquet(p) for p in paths if p.exists()]
    return pl.concat(frames, how="diagonal_relaxed") if frames else None


def _toolkit_dirs(att: Path, escape: str, setting: str = "main") -> list[Path]:
    """The toolkit's job directories of a setting and escape (none outside the main setting)."""
    if setting != "main":
        return []
    if escape == "none":
        # The detectors' jobs and the leave-one-out folds (their defenses have names of their own); R19's donor
        # control (toolkit/donors-0) reuses the name `erdalt` and is read apart.
        return [*sorted((att / "toolkit" / "main").glob("*")), *sorted((att / "toolkit" / "loo").glob("*"))]
    # A TAG run of some detectors writes escape/<escape>-<TAG>/ beside the first run's escape/<escape>/.
    esc = att / "toolkit" / "escape"
    return [esc / escape, *sorted(esc.glob(f"{escape}-*"))]


def _adaptive_dir(att: Path, escape: str, setting: str = "main") -> Path:
    """The adaptive search's directory of a setting and escape (pipeline/5-attacks/adaptive/run.sh)."""
    return att / "adaptive" / escape if setting == "main" else att / "adaptive" / setting / escape


def attack_outputs(root: Path, escape: str = "none", setting: str = "main") -> pl.DataFrame:
    """Every stored attack output as (defense, attack, name, p_adv, usable): usable means valid and within budget.

    Args:
        root: The scale-up's output root.
        escape: `none` for the plain attacks, or an escape write (the adaptive search and the toolkit after it).
        setting: `main`, or one of the adaptive search's other runs (SETTINGS), which read no other attack.

    Returns:
        One row per (defense, attack, file); `p_adv` is the score of the attack's end file (NaN when it has none).
    """
    att = root / "5-attacks"
    parts: list[pl.DataFrame] = []
    tk = _read([d / "results.parquet" for d in _toolkit_dirs(att, escape, setting)])
    if tk is not None:
        parts.append(tk.select("defense", "attack", "name", pl.col("p_adv").cast(pl.Float64),
                               (pl.col("ok") & pl.col("valid") & ~pl.col("over_budget")).alias("usable")))
    ad_dir = _adaptive_dir(att, escape, setting)
    ad = _read([ad_dir / "adaptive.parquet", *sorted(ad_dir.glob("shard-*/adaptive.parquet"))])
    if ad is not None:
        # The search keeps only candidates within the byte budget; its end file is extracted (--score real).
        # Its end file counts only if it passes the validity rule (`valid`; outputs before session 85 lack it).
        usable = pl.col("valid") if "valid" in ad.columns else pl.lit(True)
        # Against a smoothed detector the search scores its own few copies; the end file's score is the
        # detector's, on its own copies (`p_smoothed`).
        p_adv = pl.col("p_adv_real").cast(pl.Float64)
        if "p_smoothed" in ad.columns:
            p_adv = pl.coalesce(pl.col("p_smoothed").cast(pl.Float64), p_adv)
        parts.append(ad.select("defense", pl.lit("adaptive").alias("attack"), "name", p_adv.alias("p_adv"),
                               usable.alias("usable")))
    if escape == "none" and setting == "main":
        mab = _read([att / "mab-malware" / "results.parquet", att / "mab-malware" / "expert" / "results.parquet",
                     *sorted((att / "mab-malware").glob("ours-*/results.parquet"))])
        if mab is not None:
            parts.append(mab.select("defense", pl.lit("mab-malware").alias("attack"), "name",
                                    pl.col("p_adv").cast(pl.Float64),
                                    (pl.col("has_output") & pl.col("ok") & pl.col("valid") & ~pl.col("over_budget"))
                                    .alias("usable")))
    if not parts:
        return pl.DataFrame(schema={"defense": pl.Utf8, "attack": pl.Utf8, "name": pl.Utf8, "p_adv": pl.Float64,
                                    "usable": pl.Boolean})
    out = pl.concat(parts)
    # A detector run twice (e.g. in a main run and a TAG run, session 82) would count its files twice.
    dup = out.filter(pl.struct("defense", "attack", "name").is_duplicated())
    if dup.height:
        raise RuntimeError(f"{dup.height} attack outputs appear more than once, e.g. "
                           f"{dup.head(3).select('defense', 'attack', 'name').rows()}; a detector was run twice.")
    return out


def not_applicable(root: Path, escape: str = "none", setting: str = "main") -> pl.DataFrame:
    """The (defense, attack, name) triples the toolkit did not run because the attack is not applicable to the file.

    The two GAMMA attacks are not applicable to the start files whose headers cannot hold their new section headers even
    after growing them (`room_check.parquet`, per attack; `provexp.attacks.toolkit.gamma_start`; before session 103, to
    those LIEF could not rebuild, `lief_check.parquet`), the two that extend the DOS header to those whose PE header
    starts inside it (`provexp.attacks.lief_check`), and no attack to the start files one of the two parsers does not
    read (`unreadable.parquet`, `provexp.attacks.validity`). The checks run once per toolkit job on the start files every
    defense of that job attacks, so each name in a job's check files pairs with each defense in its `results.parquet`.

    Args:
        root: The scale-up's output root.
        escape: `none` for the plain attacks, or an escape write.
        setting: `main`, or one of the adaptive search's other runs (SETTINGS).

    Returns:
        One row per (defense, attack, file) not run; empty when no job recorded any.
    """
    att = root / "5-attacks" / "toolkit"
    parts: list[pl.DataFrame] = []
    for d in _toolkit_dirs(att.parent, escape, setting):
        if not (d / "results.parquet").exists():
            continue
        results = pl.read_parquet(d / "results.parquet", columns=["defense", "attack"]).unique()
        every = tuple(results["attack"].unique().to_list())  # no attack applies to a file unreadable.parquet lists
        for check, attacks in (("lief_check.parquet", LIEF_ATTACKS), ("dos_check.parquet", DOS_ATTACKS),
                               ("unreadable.parquet", every)):
            if (d / check).exists():
                names = pl.read_parquet(d / check).select("name")
                parts.append(results.filter(pl.col("attack").is_in(attacks)).join(names, how="cross"))
        if (d / "room_check.parquet").exists():
            parts.append(results.join(pl.read_parquet(d / "room_check.parquet").select("name", "attack"), on="attack")
                         .select("defense", "attack", "name"))
    # The adaptive search and MAB-Malware leave out the start files the parsers do not read (unreadable.parquet beside
    # their results); each such file is not applicable to that attack for every defense of the run.
    ad_dir = _adaptive_dir(att.parent, escape, setting)
    runs = [(d / "adaptive.parquet", d, "adaptive") for d in [ad_dir, *sorted(ad_dir.glob("shard-*"))]]
    if escape == "none" and setting == "main":
        mab = att.parent / "mab-malware"
        runs += [(d / "results.parquet", d, "mab-malware") for d in [mab, mab / "expert", *sorted(mab.glob("ours-*"))]]
    for results_file, d, attack in runs:
        if (d / "unreadable.parquet").exists() and results_file.exists():
            defenses = pl.read_parquet(results_file, columns=["defense"]).unique()
            names = pl.read_parquet(d / "unreadable.parquet").select("name")
            parts.append(defenses.with_columns(attack=pl.lit(attack)).select("defense", "attack")
                         .join(names, how="cross"))
    if not parts:
        return pl.DataFrame(schema={"defense": pl.Utf8, "attack": pl.Utf8, "name": pl.Utf8})
    return pl.concat(parts).unique()


def lost_runs(root: Path, escape: str = "none", setting: str = "main") -> pl.DataFrame:
    """The (defense, attack, name) runs the watchdog gave up: the toolkit's `LostTask` rows, the adaptive search's lost.

    Args:
        root: The scale-up's output root.
        escape: `none` for the plain attacks, or an escape write.
        setting: `main`, or one of the adaptive search's other runs (SETTINGS).

    Returns:
        One row per lost run; empty when none was lost.
    """
    att = root / "5-attacks"
    parts: list[pl.DataFrame] = []
    tk = _read([d / "results.parquet" for d in _toolkit_dirs(att, escape, setting)])
    if tk is not None and "error" in tk.columns:
        parts.append(tk.filter(pl.col("error").str.starts_with("LostTask")).select("defense", "attack", "name"))
    ad_dir = _adaptive_dir(att, escape, setting)
    ad = _read([ad_dir / "lost.parquet", *sorted(ad_dir.glob("shard-*/lost.parquet"))])
    if ad is not None:
        parts.append(ad.select("defense", pl.lit("adaptive").alias("attack"), "name"))
    if not parts:
        return pl.DataFrame(schema={"defense": pl.Utf8, "attack": pl.Utf8, "name": pl.Utf8})
    return pl.concat(parts).unique()


def still_detected(p_orig: dict[str, float], tau: float, outputs: pl.DataFrame, num_malware: int,
                   excluded: frozenset[str] = frozenset(), discarded: frozenset[str] = frozenset()) -> dict[str, Any]:
    """The malware detected on the original and evaded by no usable output, over the malware the attack applies to.

    Args:
        p_orig: The detector's score of each evaluation malware (originals).
        tau: The threshold.
        outputs: This detector's outputs of one attack or a group of attacks (name, p_adv, usable).
        num_malware: The evaluation set's malware.
        excluded: The files the attack is not applicable to (not run); the detected ones among them leave both the
            detected files and the denominator.
        discarded: The files whose run was given up (lost_runs); the detected ones among them that no counted output
            evades leave both the detected files and the denominator.

    Returns:
        not_applicable, discarded, detected, attacked (files with an output row), evaded, still_detected, and share
        (still_detected over num_malware less not_applicable and discarded).
    """
    detected = {n for n, p in p_orig.items() if p > tau}
    skipped = detected & excluded
    detected -= skipped
    evaded = set(outputs.filter(pl.col("usable") & (pl.col("p_adv") <= tau))["name"].to_list()) & detected
    dropped = (detected & discarded) - evaded
    detected -= dropped
    still = len(detected) - len(evaded)
    denominator = num_malware - len(skipped) - len(dropped)
    return {"not_applicable": len(skipped), "discarded": len(dropped), "detected": len(detected),
            "attacked": outputs["name"].n_unique(),
            "evaded": len(evaded), "still_detected": still, "share": still / denominator if denominator else None}


################################################################################
# The main table (docs/evaluation-plan.md)
################################################################################

def _columns() -> dict[str, list[str]]:
    """Each attack column's (setting/escape/attack) labels; each column includes the one before it."""
    additions = ["M_add/none/adaptive", *(f"main/none/{a}" for a in ADDITIONS)]
    full = [*additions, "main/none/adaptive", *(f"main/none/{a}" for a in TOOLKIT_ATTACKS)]
    other = [*full, "main/none/mab-malware", f"main/{OTHER_ESCAPE}/adaptive",
             *(f"main/{OTHER_ESCAPE}/{a}" for a in TOOLKIT_ATTACKS)]
    return {"additions": additions, "all_operations": list(dict.fromkeys(full)),
            "other_edits": list(dict.fromkeys(other))}


def main_table(detector: str, fpr: float, p_orig: dict[str, float], tau: float, mine: dict[str, pl.DataFrame],
               num_malware: int) -> list[dict[str, Any]]:
    """The main table's row of one detector at one threshold: the malware still detected after each column's attacks.

    A column counts the attacks of its own and of the columns before it that were run against the detector (`ran`
    lists them: smoothing has no toolkit attack, for instance). As after any attack in still_detected.csv, a file
    leaves the count only if no attack of the column applies to it, and a lost run only if no counted output evades
    its file.

    Args:
        detector: The detector's name.
        fpr: The false-positive rate of the threshold.
        p_orig: The detector's score of each evaluation malware.
        tau: The threshold.
        mine: The detector's labelled `outputs`, `skipped` (not applicable) and `lost` runs; `attack` is the
            setting/escape/attack label.
        num_malware: The evaluation set's malware.

    Returns:
        One row per column, `none` (no attack) first.
    """
    detected = sum(p > tau for p in p_orig.values())
    rows = [{"detector": detector, "fpr": fpr, "column": "none", "ran": "", "not_applicable": 0, "discarded": 0,
             "detected": detected, "attacked": 0, "evaded": 0, "still_detected": detected,
             "share": detected / num_malware}]
    present = set(mine["outputs"]["attack"].unique().to_list())
    for column, labels in _columns().items():
        ran = [a for a in labels if a in present]
        excluded = frozenset(mine["skipped"].filter(pl.col("attack").is_in(ran)).group_by("name").len()
                             .filter(pl.col("len") >= len(ran))["name"].to_list()) if ran else frozenset()
        discarded = frozenset(mine["lost"].filter(pl.col("attack").is_in(ran))["name"].to_list())
        outputs = mine["outputs"].filter(pl.col("attack").is_in(ran))
        rows.append({"detector": detector, "fpr": fpr, "column": column, "ran": " ".join(ran),
                     **still_detected(p_orig, tau, outputs, num_malware, excluded, discarded)})
    return rows


def doubled_budget(p_orig: dict[str, float], tau: float, plain: pl.DataFrame,
                   doubled: pl.DataFrame) -> dict[str, Any] | None:
    """The adaptive search at 5,000 and at 10,000 candidates: the detected malware each evades, and those only the
    larger budget evades (the plan doubles every row's budget if more than ten).

    Args:
        p_orig: The detector's score of each evaluation malware.
        tau: The threshold.
        plain: The detector's outputs of the main setting (the adaptive search's are used).
        doubled: Its outputs of the doubled budget's run (queries-10000).

    Returns:
        detected, evaded at each budget, evaded only at the larger and only at the smaller; None if no doubled run.
    """
    if doubled.height == 0:
        return None
    detected = {n for n, p in p_orig.items() if p > tau}

    def evaded(x: pl.DataFrame) -> set[str]:
        return set(x.filter((pl.col("attack") == "adaptive") & pl.col("usable") & (pl.col("p_adv") <= tau))
                   ["name"].to_list()) & detected

    small, large = evaded(plain), evaded(doubled)
    return {"detected": len(detected), "attacked_5000": plain.filter(pl.col("attack") == "adaptive").height,
            "attacked_10000": doubled.height, "evaded_5000": len(small), "evaded_10000": len(large),
            "only_10000": len(large - small), "only_5000": len(small - large)}


def certified_test_set(root: Path) -> dict[str, Any]:
    """Certified detection on the whole test set: the test malware a detector detects that are in the population.

    Reads 1-audit/population/detected-<detector>/ (pipeline/1-audit/population/run.sh with DETECTOR): files.json
    (the test malware and those detected) and clauses/files.parquet (the population check of each detected file).

    Args:
        root: The scale-up's output root.

    Returns:
        Per detector with a finished check: the threshold, the test malware, the detected, those in the population, and
        the shares of the test malware and of the detected.
    """
    out: dict[str, Any] = {}
    for d in sorted((root / "1-audit" / "population").glob("detected-*")):
        if not (d / "clauses" / "files.parquet").exists():
            continue
        listing = json.loads((d / "files.json").read_text())
        check = pl.read_parquet(d / "clauses" / "files.parquet", columns=["name", "in_population"])
        if check.height != listing["listed"]:
            raise RuntimeError(f"{d.as_posix()}: {check.height} files checked, {listing['listed']} listed.")
        certified = int(check["in_population"].sum())
        out[d.name.removeprefix("detected-")] = {
            "fpr": listing["fpr"], "tau": listing["tau"], "test_malware": listing["test_malware"],
            "detected": listing["detected"], "listed": listing["listed"], "certified": certified,
            "share_of_test_malware": certified / listing["test_malware"],
            "share_of_detected": certified / listing["detected"]}
    return out


################################################################################
# R15 and R3
################################################################################

def fixed_gain_share(model_dir: Path, names: list[str], directions_dir: Path, stem: str) -> dict[str, Any]:
    """The share of a monotone GBDT's split gain on the features its table leaves free (no edit moves them)."""
    dropped = set((directions_dir / f"{stem}.neutralize.txt").read_text().splitlines()) - {""}
    constrained = {line.split("\t")[0] for line in (directions_dir / f"{stem}.monotone.tsv").read_text().splitlines()
                   if line.strip()}
    free = [j for j, n in enumerate(names) if n not in dropped and n not in constrained]
    gain = np.asarray(lightgbm.Booster(model_file=str(model_dir / "model.txt")).feature_importance("gain"), float)
    if gain.shape[0] != len(names):
        raise RuntimeError(f"{model_dir.as_posix()} has {gain.shape[0]} features, the store {len(names)}.")
    total = float(gain.sum())
    return {"stem": stem, "free_features": len(free), "gain_share": float(gain[free].sum()) / total if total else None}


def _logit(p: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    q = np.clip(p, 1e-15, 1 - 1e-15)
    out: npt.NDArray[np.float64] = np.log(q) - np.log1p(-q)
    return out


################################################################################
# Main
################################################################################

def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, required=True, help="The scale-up's output root (OUT_ROOT).")
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--files", type=Path, default=None, help="The evaluation set (default: the root's).")
    # NOTE: 0.56 is the hand-overlay detector's largest drop at scale (5-attacks/adaptive/none, s114); the pilot's was 1.57.
    parser.add_argument("--max_drop", type=float, default=0.56, help="The hand table's maximum drop, in logits (R3).")
    args = parser.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)
    files = args.files or args.root / "2-features" / "files" / "ts.parquet"
    malware = pl.read_parquet(files).filter(pl.col("label") == 1)["name"].to_list()
    models = {n: d for n, d in scaleup_models(args.root.as_posix()).items()
              if (Path(d.model) / "vl_predictions.parquet").exists()}
    print(f"{len(malware)} evaluation malware; {len(models)} trained detectors: {sorted(models)}", flush=True)

    # The originals' scores, from each detector's store (the rows its attacks were scored from).
    stores: dict[str, tuple[npt.NDArray[np.float32], list[str]]] = {}
    for store in sorted({d.features for d in models.values()}):
        X, meta = load_features(Path(store), "ts")
        row = dict(zip(meta["name"].to_list(), range(meta.height)))
        missing = [n for n in malware if n not in row]
        if missing:
            raise RuntimeError(f"{len(missing)} evaluation malware are not in {store}/ts: {missing[:3]}")
        stores[store] = (np.asarray(X[[row[n] for n in malware]], dtype=np.float32),
                         list(load_manifest(Path(store))["feature_names"]))

    keys = [(s, e) for s in SETTINGS for e in ("none", *ESCAPES)]
    outputs = {k: attack_outputs(args.root, k[1], k[0]) for k in keys}
    skipped = {k: not_applicable(args.root, k[1], k[0]) for k in keys}
    lost = {k: lost_runs(args.root, k[1], k[0]) for k in keys}
    for (s, e), x in lost.items():
        if x.height:
            print(f"  {s}, escape {e}: {x.height} runs given up (discarded): "
                  f"{x.group_by('defense', 'attack').len().rows()}", flush=True)
    # Every (setting, escape, attack) labelled, for the main table's columns.
    labelled = {kind: pl.concat([x.with_columns(attack=pl.lit(f"{s}/{e}/") + pl.col("attack"))
                                 for (s, e), x in frames.items()])
                for kind, frames in (("outputs", outputs), ("skipped", skipped), ("lost", lost))}
    report: dict[str, Any] = {"files": files.as_posix(), "malware": len(malware), "max_drop": args.max_drop,
                              "detectors": {}, "doubled_budget": {},
                              "certified_test_set": certified_test_set(args.root)}
    detection_rows: list[dict[str, Any]] = []
    still_rows: list[dict[str, Any]] = []
    table_rows: list[dict[str, Any]] = []
    for name, det in models.items():
        mdir = Path(det.model)
        X, names = stores[det.features]
        if (mdir / "smoothing.json").exists():
            # A smoothed detector scores files: its scores of the audit malware are in its test predictions.
            smoothed = pl.read_parquet(mdir / "ts_predictions.parquet")
            score = dict(zip(smoothed["name"].to_list(), smoothed["prob"].to_list()))
            missing = [n for n in malware if n not in score]
            if missing:
                raise RuntimeError(f"{len(missing)} evaluation malware are not scored in {mdir.as_posix()}.")
            p = np.array([score[n] for n in malware], dtype=np.float64)
        else:
            p = np.asarray(load_detector(mdir, names).predict(X), dtype=np.float64)
        p_orig = dict(zip(malware, p.tolist()))
        pred = pl.read_parquet(mdir / "ts_predictions.parquet")
        entry: dict[str, Any] = {"auc": float(roc_auc_score(pred["label"].to_numpy(), pred["prob"].to_numpy()))}
        for fpr in FPRS:
            d = detection_at(mdir, fpr, "vl")
            tau = d["tau"]
            margin = _logit(p) - _logit(np.array([tau]))
            det_mask = p > tau
            row = {"detector": name, "fpr": fpr, "tau": tau, "test_tpr": d["tpr"], "test_fpr": d["fpr_ts"],
                   "auc": entry["auc"], "eval_detected": int(det_mask.sum()),
                   "eval_within_max_drop": int((det_mask & (margin <= args.max_drop)).sum()),
                   "eval_margin_median": float(np.median(margin[det_mask])) if det_mask.any() else None}
            detection_rows.append(row)
            entry[str(fpr)] = row
            for (setting, escape), out in outputs.items():
                mine = out.filter(pl.col("defense") == name)
                if (setting, escape) != ("main", "none") and mine.height == 0:
                    continue
                na = skipped[setting, escape].filter(pl.col("defense") == name)
                gone = lost[setting, escape].filter(pl.col("defense") == name)
                groups = {a: mine.filter(pl.col("attack") == a) for a in sorted(set(mine["attack"].to_list()))}
                groups["any"] = mine
                for attack, rows in groups.items():
                    # After any attack, a file some attacks do not apply to still faces the others; only a file no
                    # attack applies to (e.g. one the parsers do not read) leaves the count.
                    if attack == "any":
                        faced = [a for a in groups if a != "any"]
                        excluded = frozenset(na.filter(pl.col("attack").is_in(faced)).group_by("name").len()
                                             .filter(pl.col("len") >= len(faced))["name"].to_list())
                    else:
                        excluded = frozenset(na.filter(pl.col("attack") == attack)["name"].to_list())
                    # A lost run leaves the count unless another counted output evades the file (also after any).
                    discarded = frozenset((gone if attack == "any" else gone.filter(pl.col("attack") == attack))
                                          ["name"].to_list())
                    still_rows.append({"detector": name, "setting": setting, "escape": escape, "fpr": fpr,
                                       "attack": attack, "malware": len(malware),
                                       **still_detected(p_orig, tau, rows, len(malware), excluded, discarded)})
            mine_all = {kind: x.filter(pl.col("defense") == name) for kind, x in labelled.items()}
            table_rows += main_table(name, fpr, p_orig, tau, mine_all, len(malware))
            doubled = doubled_budget(p_orig, tau, outputs["main", "none"].filter(pl.col("defense") == name),
                                     outputs["queries-10000", "none"].filter(pl.col("defense") == name))
            if doubled is not None:
                report["doubled_budget"].setdefault(name, {})[str(fpr)] = doubled
        mine = outputs["main", "none"].filter(pl.col("defense") == name)
        # A check, not a result: the toolkit's own clean scores (from the bytes, at attack time) against the store's.
        # They differ only if the store was built by another extractor than the attacks used.
        tk = _read([args.root / "5-attacks" / "toolkit" / "main" / name / "results.parquet"])
        if tk is not None and tk.height:
            clean = tk.unique("name").select("name", "p_clean")
            gap = np.abs(np.array([p_orig[n] for n in clean["name"].to_list()]) - clean["p_clean"].to_numpy())
            entry["clean_score_gap"] = float(gap.max())
            if gap.max() > 1e-4:
                print(f"  WARNING {name}: the store's scores differ from the attacks' by up to {gap.max():.4g}; was "
                      "the store built by the attacks' extractor?", flush=True)
        if name in STEMS:
            entry["fixed_gain"] = fixed_gain_share(mdir, names, args.root / "3-directions" / "loose", STEMS[name])
        report["detectors"][name] = entry
        print(f"{name:22s} AUC {entry['auc']:.4f}  TPR@1% {entry['0.01']['test_tpr']:.3f}  "
              f"TPR@0.1% {entry['0.001']['test_tpr']:.3f}  attack outputs {mine.height}", flush=True)

    pl.DataFrame(detection_rows).write_csv(args.outdir / "detection.csv")
    still = pl.DataFrame(still_rows) if still_rows else pl.DataFrame()
    still.write_csv(args.outdir / "still_detected.csv")
    pl.DataFrame(table_rows).write_csv(args.outdir / "main_table.csv")
    if still.height:
        report["still_detected_after_any"] = (still.filter((pl.col("attack") == "any") & (pl.col("escape") == "none")
                                                           & (pl.col("setting") == "main"))
                                              .select("detector", "fpr", "detected", "evaded", "still_detected",
                                                      "share").to_dicts())
    (args.outdir / "report.json").write_text(json.dumps(report, indent=2))
    print(f"Wrote {args.outdir.as_posix()}/{{report.json,detection.csv,still_detected.csv,main_table.csv}}",
          flush=True)


if __name__ == "__main__":
    main()

"""
R18, the trial competitor: audit the evasions of a real-scored adaptive beam (run 144). For each evaded (defense, file)
pair, replay the search (it is deterministic: one seed, the pilot goodware as donors), take the best file it found, and
explain the score's drop by the defense's per-feature contributions (LightGBM `pred_contrib`) before and after: which
features carried it, their values, and how the trial table treated each (dropped, monotone, or free).

FOR ACADEMIC SECURITY RESEARCH ONLY. Replays our own search against our own detectors on the pilot test malware; the
adversarial files live in memory only.

A replay that does not reproduce the stored row (operations or final score) is reported with `!!`: the search, its
donors, or the defense changed since the run.

With `--mab`, explains MAB-Malware's evasions instead (no replay: the minimal evasive file MAB-Malware kept under
`{mab}/work/{defense}/output/minimal`, scored against the original); a score that differs from the stored one is
reported with `!!`.

Usage (after run 144):
    PYTHONHASHSEED=0 OMP_NUM_THREADS=1 python pipeline/6-results/trial_audit.py --defense trial trial-toolkit
    PYTHONHASHSEED=0 OMP_NUM_THREADS=1 python pipeline/6-results/trial_audit.py --mab

With `--rows` (the scale-up, session 114), no replay: the adaptive search's saved rows (`--save_rows`: the best file's
feature row per (defense, file), `{rows}/rows/<defense>/{X.npy,files.parquet}`) against the clean rows of the test
split's store, and a JSON summary per defense: how often the feature carrying the largest drop is dropped, monotone or
free in the defense's table (`--table name=stem`: `{stem}.neutralize.txt` and `{stem}.monotone.tsv`), and which
features lead most often. `--mab_rows` does the same for MAB-Malware's evasions from their stored minimal files
(`--defense` names the defenses; default those given a --table).

    python pipeline/6-results/trial_audit.py --rows $OUT_ROOT/6-results/trial-audit/search/none \
        --store $OUT_ROOT/2-features/sums --models $OUT_ROOT/4-detectors \
        --table trial=$OUT_ROOT/3-directions/trial/trial --out $OUT_ROOT/6-results/trial-audit/audit.json
"""

from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
from typing import Any
from typing import cast

import json

import lightgbm
import numpy as np
import polars as pl

import provexp.attacks.adaptive as A
from provexp.data.files import load_pilot
from provexp.data.paths import EMBER2024_DATA
from provexp.data.paths import ROOT
from provexp.data.tabular import load_features
from provexp.data.tabular import load_manifest
from provexp.detectors import MAX_LENGTH
from provexp.detectors import make_extractor
from provexp.models.loader import load_detector

__all__ = ["Recorder", "audit_rows", "explain", "mab_rows", "marking", "saved_rows", "table_marking"]

T = ROOT / "artifacts/experiments/r18_trial"
MODELS = ROOT / "artifacts/models/gbdt"
DEFENSES = {"trial": MODELS / "seed-0-s10-mfull-feat-trial",
            "trial-toolkit": MODELS / "seed-0-s10-mfull-feat-trial-toolkit",
            "mfull-feat": MODELS / "seed-0-s10-mfull-feat-loose"}
TABLES = {"trial": "trial-final", "trial-toolkit": "trial-final-toolkit"}


################################################################################
# Replay
################################################################################

class Recorder:
    """Delegates to the engine and remembers every file the search re-extracts (the beam's kept files)."""

    def __init__(self, engine: Any) -> None:
        self._e = engine
        self.seen: list[tuple[bytes, np.ndarray]] = []

    def score(self, x: bytes) -> np.ndarray:
        """The engine's feature row, recorded with its file."""
        phi: np.ndarray = self._e.score(x)
        self.seen.append((x, phi))
        return phi

    def __getattr__(self, k: str) -> Any:
        return getattr(self._e, k)


def marking(defense: str) -> dict[str, str]:
    """Feature -> "dropped" or "monotone+1" under the defense's trial table (absent: free); empty for other defenses."""
    tag = TABLES.get(defense)
    if tag is None:
        return {}
    out = {f: "dropped" for f in (T / f"{tag}.neutralize.txt").read_text().split()}
    for line in (T / f"{tag}.monotone.tsv").read_text().splitlines():
        f, s = line.rsplit("\t", 1)
        out[f] = f"monotone{int(s):+d}"
    return out


def explain(booster: Any, x0: np.ndarray, x1: np.ndarray, dim: int, names: list[str], mark: dict[str, str],
            top: int) -> None:
    """Print the features whose per-feature contribution fell most from `x0` to `x1`, with their trial marking."""
    delta = (booster.predict(x1, pred_contrib=True)[0][:-1] - booster.predict(x0, pred_contrib=True)[0][:-1])[:dim]
    for i in np.argsort(delta)[:top]:
        if delta[i] >= -1e-6:
            break
        print(f"    {delta[i]:+.2f}  {names[i]:40s} {x0[0, i]:.4g} -> {x1[0, i]:.4g}  [{mark.get(names[i], 'free')}]")


################################################################################
# Saved rows (the scale-up)
################################################################################

def table_marking(stem: Path) -> dict[str, str]:
    """Feature -> "dropped" or "monotone+1"/"monotone-1" under a table's training inputs (absent: free)."""
    out = {f: "dropped" for f in Path(f"{stem}.neutralize.txt").read_text().split()}
    for line in Path(f"{stem}.monotone.tsv").read_text().splitlines():
        f, sign = line.rsplit("\t", 1)
        out[f] = f"monotone{int(sign):+d}"
    return out


def saved_rows(rows_dir: Path) -> dict[str, tuple[pl.DataFrame, np.ndarray]]:
    """The adaptive search's evasions with their saved rows: defense -> (files with name and ops, rows)."""
    out: dict[str, tuple[pl.DataFrame, np.ndarray]] = {}
    for ddir in sorted((rows_dir / "rows").iterdir()):
        files = pl.read_parquet(ddir / "files.parquet").with_row_index("i").filter(pl.col("evaded"))
        out[ddir.name] = (files.select("name", "ops"), np.load(ddir / "X.npy")[files["i"].to_numpy()])
    return out


def mab_rows(mab_dir: Path, store: Path, defenses: list[str]) -> dict[str, tuple[pl.DataFrame, np.ndarray]]:
    """MAB-Malware's valid evasions, each minimal file re-extracted: defense -> (files with name and ops, rows)."""
    extractor = make_extractor(store)
    res = pl.read_parquet(mab_dir / "results.parquet").filter(pl.col("evaded") & pl.col("valid"))
    out: dict[str, tuple[pl.DataFrame, np.ndarray]] = {}
    for d in defenses:
        mine = res.filter(pl.col("defense") == d)
        rows = []
        for name, minimal in mine.select("name", "minimal").iter_rows():
            path = mab_dir / "work" / d / "output" / "minimal" / f"{name}.{minimal.replace(',', '.')}"
            if not path.is_file():
                raise RuntimeError(f"{d} {name[:12]}: no minimal file {path.as_posix()}.")
            v = extractor.feature_vector(path.read_bytes())  # type: ignore[no-untyped-call]
            rows.append(np.asarray(v, dtype=np.float32))
        X1 = np.stack(rows) if rows else np.zeros((0, len(extractor.feature_names)), dtype=np.float32)
        out[d] = (mine.select("name", pl.col("minimal").alias("ops")), X1)
    return out


def audit_rows(evasions: dict[str, tuple[pl.DataFrame, np.ndarray]], store: Path, models: Path,
               tables: dict[str, Path], top: int) -> dict[str, Any]:
    """
    Explain each evasion by the features whose contribution fell most, per defense.

    Args:
        evasions: defense -> (the evaded files, with name and ops; their end files' rows in the store's layout).
        store: The feature store of the clean test rows.
        models: The directory holding <defense>/model.txt.
        tables: defense -> the stem of its table's training inputs (for the marking).
        top: Features to record per evasion.

    Returns:
        Per defense: the evasions, the marking of each one's leading feature (counts), the leading features (counts),
        and per evasion its top features with their drops and markings.
    """
    X, meta = load_features(store, "ts")
    row_of = dict(zip(meta["name"].to_list(), meta["row"].to_list()))
    names: list[str] = load_manifest(store)["feature_names"]
    out: dict[str, Any] = {}
    for d, (files, X1) in evasions.items():
        if files.is_empty():
            continue
        X0 = np.asarray(X[[row_of[n] for n in files["name"].to_list()]], dtype=np.float32)
        booster = lightgbm.Booster(model_file=str(models / d / "model.txt"))
        if booster.num_feature() != X0.shape[1] or X1.shape != X0.shape:
            raise RuntimeError(f"{d}: the model reads {booster.num_feature()} features; clean rows {X0.shape}, "
                               f"end rows {X1.shape}.")
        c0 = np.asarray(booster.predict(X0, pred_contrib=True))[:, :-1]
        c1 = np.asarray(booster.predict(X1, pred_contrib=True))[:, :-1]
        mark = table_marking(tables[d]) if d in tables else {}
        lead_mark: dict[str, int] = {}
        lead_feat: dict[str, int] = {}
        per: list[dict[str, Any]] = []
        for k, (name, ops) in enumerate(files.iter_rows()):
            delta = c1[k] - c0[k]
            order = [int(j) for j in np.argsort(delta)[:top] if delta[j] < -1e-6]
            if not order:
                continue
            lead = names[order[0]]
            lead_mark[mark.get(lead, "free")] = lead_mark.get(mark.get(lead, "free"), 0) + 1
            lead_feat[lead] = lead_feat.get(lead, 0) + 1
            per.append({"name": name, "ops": ops,
                        "top": [{"feature": names[j], "drop": float(delta[j]), "before": float(X0[k, j]),
                                 "after": float(X1[k, j]), "marking": mark.get(names[j], "free")} for j in order]})
        out[d] = {"evasions": files.height, "explained": len(per), "lead_marking": lead_mark,
                  "lead_features": dict(sorted(lead_feat.items(), key=lambda kv: -kv[1])[:20]), "evasions_detail": per}
        print(f"{d}: {files.height} evasions; leading feature's marking {lead_mark}; most often "
              f"{list(out[d]['lead_features'].items())[:5]}", flush=True)
    return out


################################################################################
# Main
################################################################################

def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=T / "attacks/adaptive/adaptive.parquet")
    parser.add_argument("--defense", nargs="*", default=None, help="Only these defenses (default: all evaded).")
    parser.add_argument("--names", nargs="*", default=None, help="Only these files.")
    parser.add_argument("--queries", type=int, default=2000, help="The run's budget (run 144: 2,000).")
    parser.add_argument("--top", type=int, default=6, help="Features to list per evasion.")
    parser.add_argument("--mab", nargs="?", type=Path, const=T / "attacks/mab", default=None,
                        help="Explain MAB-Malware's evasions from this output directory (default: run 144's).")
    parser.add_argument("--rows", type=Path, default=None, help="An adaptive output directory with saved rows (rows/).")
    parser.add_argument("--mab_rows", type=Path, default=None,
                        help="A scale-up MAB-Malware output directory: its valid evasions' minimal files, re-extracted.")
    parser.add_argument("--store", type=Path, default=None, help="With --rows: the clean rows' feature store.")
    parser.add_argument("--models", type=Path, default=None, help="With --rows: the directory of <defense>/model.txt.")
    parser.add_argument("--table", nargs="*", default=[], help="With --rows: defense=stem of its table's inputs.")
    parser.add_argument("--out", type=Path, default=None, help="With --rows: the JSON summary.")
    args = parser.parse_args()

    if args.rows is not None or args.mab_rows is not None:
        if args.store is None or args.models is None or args.out is None:
            raise ValueError("--rows and --mab_rows need --store, --models and --out.")
        tables = {k: Path(v) for k, v in (t.split("=", 1) for t in args.table)}
        if args.rows is not None:
            evasions = saved_rows(args.rows)
        else:
            evasions = mab_rows(args.mab_rows, args.store, args.defense or sorted(tables))
        summary = audit_rows(evasions, args.store, args.models, tables, args.top)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, indent=1))
        return

    if args.mab is not None:
        args.results = args.mab / "results.parquet"
    res = pl.read_parquet(args.results).filter(pl.col("evaded"))
    if args.defense:
        res = res.filter(pl.col("defense").is_in(args.defense))
    if args.names:
        res = res.filter(pl.col("name").is_in(args.names))
    # run 144's configuration (a1_adaptive.py's defaults where it passes none)
    config = {"ops": A.THREAT["M_full"], "pilot_files": ROOT / "artifacts/experiments/e1/seed-0/zeros/files.parquet",
              "db": EMBER2024_DATA / "ts", "search": "beam", "queries": args.queries, "seed": 0,
              "max_size": MAX_LENGTH, "beam": 3, "draws": 2, "patience": 3,
              "checkpoints": (200, 1000, 2000), "score": "real"}
    malware, goodware = load_pilot(config["pilot_files"], config["db"])
    data_of = dict(malware)
    A._init_worker(config, malware=malware, goodware=goodware)
    engine = A._W["engine"]
    names = engine.vector.feature_names
    if args.mab is not None:
        for row in res.iter_rows(named=True):
            d, name = row["defense"], row["name"]
            booster = load_detector(DEFENSES[d], engine.feature_names)
            found = [p for p in (args.mab / "work" / d / "output/minimal").iterdir() if p.name.startswith(name)]
            if len(found) != 1:
                print(f"!! {d} {name[:12]}: {len(found)} minimal files")
                continue
            x0 = engine.score(data_of[name]).reshape(1, -1)
            x1 = engine.score(found[0].read_bytes()).reshape(1, -1)
            p1 = float(booster.predict(x1)[0])
            flag = "" if abs(p1 - row["p_adv"]) < 1e-6 else f"  !! stored {row['p_adv']:.4g}"
            print(f"{d:14s} {name[:12]} applied={found[0].name[len(name) + 1:]} in_population={row['precondition']} "
                  f"logit {A._logit(row['p_clean']):+.2f} -> {A._logit(p1):+.2f} (tau {A._logit(row['tau']):+.2f}){flag}")
            explain(booster, x0, x1, engine.dim, names, marking(d), args.top)
        return
    for row in res.iter_rows(named=True):
        d, name = row["defense"], row["name"]
        booster = load_detector(DEFENSES[d], engine.feature_names)
        targets = [(b, s) for b in A.target_buckets(booster, A._W["extractor"].feature_names, 8, None) for s in (-1, 1)]
        rec = Recorder(engine)

        def menu(rng: np.random.Generator, rec: Recorder = rec, targets: list[tuple[int, int]] = targets) -> list[Any]:
            return A.full_menu(cast(A.Engine, rec), A._W["donors"], rng, targets, A._W["names"], config["ops"])

        z = data_of[name]
        cap = max(int(0.05 * len(z)), 512 * 1024)
        r = A.beam_search(booster, cast(A.Engine, rec), z, row["tau"], menu, args.queries, 0, cap, beam=3, draws=2, patience=3,
                          checkpoints=(200, 1000, 2000))
        if r["ops"] != row["ops"] or abs(r["p_adv_real"] - row["p_adv_real"]) > 1e-9:
            print(f"!! {d} {name[:12]}: replay differs ({r['ops']} {r['p_adv_real']:.4g} vs {row['ops']} "
                  f"{row['p_adv_real']:.4g})")
        phis = [phi for _, phi in rec.seen]
        x0 = engine.score(z).reshape(1, -1)
        x1 = phis[int(np.argmin(booster.predict(np.stack(phis))))].reshape(1, -1)
        print(f"{d:14s} {name[:12]} ops={r['ops']} logit {A._logit(row['p_clean']):+.2f} -> "
              f"{A._logit(r['p_adv_real']):+.2f} (tau {row['tau_logit']:+.2f})")
        explain(booster, x0, x1, engine.dim, names, marking(d), args.top)


if __name__ == "__main__":
    main()

"""
The appendix's non-straw-man check (decision 40(d)): per published attack, the detected malware it evades and our
adaptive search does not, the ones only ours evades, and the ones both evade, each published attack set against our
search at the same threat-model level. The GAMMA attacks are split by `header_growth`, because where GAMMA grows the
headers its output is a shift, not an addition (decision 40, 41), so that part belongs against our shifts search and
the rest against our additions search.

FOR ACADEMIC SECURITY RESEARCH ONLY. Reads stored outputs of published secml-malware attacks (toolkit) and of our own
adaptive search, run against our own detectors; runs nothing.

Each attack's level (`LEVELS`): padding, GAMMA sections and GAMMA imports add (`M_add`); the DOS extension, the content
shift and GAMMA's shift insert (`M_shift`); the header-field and format-exploit edits overwrite the header (`M_full`).
A file counts as evaded by an attack when its stored run is both valid and below the threshold (`evaded & valid`); the
comparison is over the files both the published attack and our search were run on (an inner join on the file name),
within one detector.

Inputs, under `--root` (default the scale-up's 5-attacks):
    toolkit/main/<detector>/results.parquet   the published attacks (provexp.attacks.toolkit.ATTACKS)
    adaptive/<level>/none/**/adaptive.parquet  our search at each level (pipeline/5-attacks/adaptive/run.sh)

Outputs, in `{outdir}/`:
    split.json      per (detector, attack, subset, level): compared, only_published, only_ours, both, neither, and
                    for the GAMMA attacks the header-growth share of the only-published files
    split.parquet   the same records as one table

The pass for the appendix (resume-prompt-hierarchy, unit B): at most about ten files are evaded only by a published
attack when it is set against our search at the same level, so our own attack is at least as strong edit for edit.

Usage:
    python pipeline/6-results/published_split.py --outdir artifacts/experiments/published-split
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
from typing import Any
from typing import Optional

import polars as pl

from provexp.attacks.toolkit import ATTACKS
from provexp.attacks.toolkit import GAMMA_ATTACKS
from provexp.data.paths import ROOT


# Each published attack's threat-model level: the one whose edits the attack makes (decision 40, 41).
LEVELS: dict[str, str] = {
    "padding": "M_add",
    "gamma_sections": "M_add",
    "gamma_api": "M_add",
    "gamma_shift": "M_shift",
    "dos_extend": "M_shift",
    "content_shift": "M_shift",
    "header_fields": "M_full",
    "format_exploit": "M_full",
}

# A level's adaptive-search directory under `adaptive/` (pipeline/5-attacks/adaptive/run.sh): the main run (M_full)
# writes to `none/`, the other threat models to `<model>/none/`.
LEVEL_DIRS: dict[str, str] = {"M_full": "none", "M_add": "M_add/none", "M_shift": "M_shift/none",
                              "M_unused": "M_unused/none"}


def our_outputs(root: Path, level: str) -> Optional[pl.DataFrame]:
    """Our adaptive search's outputs at `level` (every detector's shards), as (name, defense, evaded, valid), or None."""
    paths = sorted((root / "adaptive" / LEVEL_DIRS[level]).glob("**/adaptive.parquet"))
    frames = [pl.read_parquet(p) for p in paths]
    if not frames:
        return None
    df = pl.concat(frames, how="diagonal_relaxed")
    return df.select("name", "defense", "evaded", "valid")


def published_outputs(root: Path, detector: str, attack: str) -> Optional[pl.DataFrame]:
    """One published attack's outputs against one detector, as (name, evaded, valid, header_growth), or None."""
    path = root / "toolkit" / "main" / detector / "results.parquet"
    if not path.exists():
        return None
    df = pl.read_parquet(path).filter(pl.col("attack") == attack)
    if df.is_empty():
        return None
    return df.select("name", "evaded", "valid", "header_growth")


def compare(published: pl.DataFrame, ours: pl.DataFrame) -> dict[str, int]:
    """
    Count, over the files both searches ran on, those evaded only by the published attack, only by ours, by both, and
    by neither; and, of the only-published files, those whose published output grew the headers.
    """
    j = published.join(ours.rename({"evaded": "o_evaded", "valid": "o_valid"}), on="name", how="inner")
    pub = j["evaded"] & j["valid"]
    our = j["o_evaded"] & j["o_valid"]
    only_pub = pub & ~our
    return {
        "compared": j.height,
        "only_published": int(only_pub.sum()),
        "only_ours": int((our & ~pub).sum()),
        "both": int((pub & our).sum()),
        "neither": int((~pub & ~our).sum()),
        "only_published_header_growth": int((only_pub & j["header_growth"]).sum()),
    }


def records(root: Path, detectors: list[str]) -> list[dict[str, Any]]:
    """
    One comparison record per (detector, attack, subset, level): the whole attack at its own level, and, for a GAMMA
    attack, its header-growth outputs against our shifts search and the rest against our additions search.
    """
    cache: dict[str, Optional[pl.DataFrame]] = {}

    def ours(level: str) -> Optional[pl.DataFrame]:
        if level not in cache:
            cache[level] = our_outputs(root, level)
        return cache[level]

    out: list[dict[str, Any]] = []
    for detector in detectors:
        for attack in ATTACKS:
            published = published_outputs(root, detector, attack)
            if published is None:
                continue
            tasks = [("all", LEVELS[attack], published)]
            if attack in GAMMA_ATTACKS:
                grown = published.filter(pl.col("header_growth"))
                flat = published.filter(~pl.col("header_growth"))
                tasks += [("no_header_growth", "M_add", flat), ("header_growth", "M_shift", grown)]
            for subset, level, part in tasks:
                row: dict[str, Any] = {"detector": detector, "attack": attack, "subset": subset, "level": level,
                                       "published_outputs": part.height}
                mine = ours(level)
                if mine is None:
                    row["available"] = False
                    out.append(row)
                    continue
                row["available"] = True
                row.update(compare(part, mine.filter(pl.col("defense") == detector)))
                out.append(row)
    return out


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[1])
    parser.add_argument("--root", type=Path, default=ROOT / "artifacts/scaleup/5-attacks",
                        help="The attack outputs' root (toolkit/ and adaptive/).")
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--detectors", nargs="*", default=None,
                        help="Detectors to compare (default: every toolkit/main/<detector> that has results).")
    args = parser.parse_args()

    if args.detectors:
        detectors = list(args.detectors)
    else:
        detectors = sorted(p.name for p in (args.root / "toolkit" / "main").glob("*")
                           if (p / "results.parquet").exists())
    rows = records(args.root, detectors)

    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir / "split.json").write_text(json.dumps({"root": str(args.root), "levels": LEVELS,
                                                         "records": rows}, indent=2))
    pl.DataFrame(rows).write_parquet(args.outdir / "split.parquet")

    worst = sorted((r for r in rows if r.get("available") and r["subset"] != "all"),
                   key=lambda r: r.get("only_published", 0), reverse=True)
    print(f"Wrote {args.outdir}/split.json and split.parquet ({len(rows)} records).")
    print("Most files evaded only by a published attack at its own level (detector/attack/subset -> only_published):")
    for r in worst[:10]:
        print(f"  {r['detector']}/{r['attack']}/{r['subset']} ({r['level']}): {r['only_published']} "
              f"of {r['compared']} compared")


if __name__ == "__main__":
    main()

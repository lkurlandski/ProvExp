"""
Select the explanation set: a fixed, diverse subset of the test split that every explainer explains.

Near-duplicates are removed first, within each label (greedy TLSH deduplication in a seeded random order, computed on
the truncated bytes, as recorded by featurize.py), and the number of samples per malware family is capped (if the
released metadata is available, see build_metadata.py), so that a few prolific families cannot dominate the set and the
samples are closer to independent. Then an equal number of samples is drawn uniformly at random from each label.

The set is deliberately not stratified by size and not selected for dissimilarity, so that statistics computed on it
are representative of the test split within each label. The report compares its size distribution with the
population's; subgroups that turn out too small should be oversampled explicitly and reweighted.

With --complete_only, only the files our copy holds in full (below 4,000,000 bytes, the `truncated` flag false) are
candidates: the scale-up's evaluation set (1,000 malware and 1,000 benign files; decided with the user, session 67).

With --donor_sets K, K disjoint sets of --donors_per_set goodware are also drawn (seeded) from the selected goodware and
written next to the list (`<stem>-donors-<k>.parquet`): on the training split, the attacks' donor files (set 0 for the
learned defenses' training material, set 1 for the attacks on the evaluation set; R19's control swaps them).

With --extra_malware N, `<stem>-rounds.parquet` holds the selected malware and the N drawn next in the same order: the
training malware of adversarial retraining, whose rounds need more than the list has. The list itself is the same with or
without it.

Usage:
    python pipeline/2-features/files/select_files.py --num_samples 2000
    python pipeline/2-features/files/select_files.py --num_samples 2000 --complete_only --outfile <scale-up list>
"""

from argparse import ArgumentParser
import json
from pathlib import Path

import polars as pl

from provexp.data.paths import ROOT
from provexp.data.tabular import META_FILE
from provexp.data.tlsh import greedy_dedup
from provexp.data.tlsh import parse_tlsh


# Upper bounds of the size bins, in bytes. The last bin holds the files truncated to 4,000,000 bytes.
SIZE_BINS = [2 ** 16, 2 ** 19, 4_000_000, 4_000_001]
SIZE_NAMES = ["<64KiB", "64KiB-512KiB", "512KiB-4MB", "truncated"]


def load_meta(features: Path, split: str, partial: bool) -> pl.DataFrame:
    directory = features / split
    if (directory / META_FILE).exists():
        meta = pl.read_parquet(directory / META_FILE)
    elif partial:
        meta = pl.concat([pl.read_parquet(p) for p in sorted((directory / "parts").glob("meta-*.parquet"))])
    else:
        raise FileNotFoundError(f"{directory / META_FILE} does not exist. Use --partial to select from the finished shards.")
    return meta.filter(pl.col("status") == "ok")


def deduplicate(meta: pl.DataFrame, threshold: int, seed: int) -> pl.DataFrame:
    """
    Keep one representative of each group of TLSH near-duplicates within each label, in a seeded random order (which
    is kept). Samples without a TLSH hash are kept.
    """
    meta = meta.sample(fraction=1.0, shuffle=True, seed=seed)
    parts = []
    for label in sorted(meta["label"].unique().to_list()):
        group = meta.filter(pl.col("label") == label)
        hashed = group.filter(pl.col("tlsh") != "")
        kept = greedy_dedup(parse_tlsh(hashed["tlsh"].to_list()), threshold, progress=True)
        parts.extend([hashed.filter(pl.Series(kept)), group.filter(pl.col("tlsh") == "")])
    return pl.concat(parts).sample(fraction=1.0, shuffle=True, seed=seed)


def size_bins(meta: pl.DataFrame) -> pl.DataFrame:
    expr = pl.when(pl.col("size") < SIZE_BINS[0]).then(pl.lit(SIZE_NAMES[0]))
    for upper, name in zip(SIZE_BINS[1:], SIZE_NAMES[1:], strict=True):
        expr = expr.when(pl.col("size") < upper).then(pl.lit(name))
    return meta.with_columns(expr.alias("size_bin"))


def composition(meta: pl.DataFrame) -> dict[str, dict[str, float]]:
    """The fraction of each label's samples in each size bin."""
    counts = meta.group_by(["label", "size_bin"]).len()
    totals = dict(meta.group_by("label").len().iter_rows())
    out: dict[str, dict[str, float]] = {}
    for label, size, n in counts.sort(["label", "size_bin"]).iter_rows():
        out.setdefault(str(label), {})[size] = round(n / totals[label], 4)
    return out


def main() -> None:
    parser = ArgumentParser(description="Select a fixed, diverse subset of the test split to explain.")
    parser.add_argument("--features", type=Path, default=ROOT / "artifacts" / "features" / "ember2024")
    parser.add_argument("--metadata", type=Path, default=ROOT / "artifacts" / "metadata" / "ember2024.parquet")
    parser.add_argument("--split", type=str, default="ts")
    parser.add_argument("--num_samples", type=int, default=2000)
    parser.add_argument("--threshold", type=int, default=30, help="TLSH distance below which samples are near-duplicates.")
    parser.add_argument("--max_per_family", type=int, default=10, help="Requires the released metadata.")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--outfile", type=Path, default=ROOT / "artifacts" / "explanation_set" / "ts.parquet")
    parser.add_argument("--partial", action="store_true", help="Select from the finished shards of an unfinished run.")
    parser.add_argument("--donor_sets", type=int, default=0, help="Disjoint donor sets drawn from the selected goodware.")
    parser.add_argument("--donors_per_set", type=int, default=100)
    parser.add_argument("--complete_only", action="store_true", help="Only files below 4,000,000 bytes (not truncated).")
    parser.add_argument("--extra_malware", type=int, default=0, help="Malware drawn after the selected ones, written "
                        "with them to <stem>-rounds.parquet.")
    args = parser.parse_args()
    if args.extra_malware < 0:
        raise ValueError(f"extra_malware must not be negative, got {args.extra_malware}.")

    meta = size_bins(load_meta(args.features, args.split, args.partial))
    report: dict[str, object] = {"candidates": meta.height, "population": composition(meta)}
    if args.complete_only:
        meta = meta.filter(~pl.col("truncated"))
        report["complete"] = dict(meta.group_by("label").len().sort("label").iter_rows())

    meta = deduplicate(meta, args.threshold, args.seed)
    report["after_dedup"] = dict(meta.group_by("label").len().sort("label").iter_rows())

    if args.metadata.exists():
        released = pl.read_parquet(args.metadata, columns=["name", "file_type", "family", "packer", "behavior"])
        meta = meta.join(released, on="name", how="left", maintain_order="left")
        # Cap each family, keeping the (already shuffled) order.
        meta = meta.with_columns(pl.int_range(pl.len()).over("family").alias("_rank"))
        meta = meta.filter(pl.col("family").is_null() | (pl.col("_rank") < args.max_per_family)).drop("_rank")
        report["after_family_cap"] = dict(meta.group_by("label").len().sort("label").iter_rows())
    else:
        print(f"WARN: {args.metadata.as_posix()} does not exist, so families are not capped.")

    # Sample uniformly at random within each label (the order is already a seeded shuffle).
    groups = meta.partition_by("label", as_dict=True)
    quota = args.num_samples // len(groups)
    for key, group in groups.items():
        if group.height < quota:
            raise RuntimeError(f"Label {key[0]} has only {group.height} candidates; {quota} were requested.")
    selected = pl.concat([group.head(quota) for group in groups.values()]).sort("row")
    report["selected"] = selected.height
    report["selection"] = composition(selected)

    args.outfile.parent.mkdir(parents=True, exist_ok=True)
    selected.write_parquet(args.outfile)
    if args.extra_malware:
        malware = groups[(1,)]
        if malware.height < quota + args.extra_malware:
            raise RuntimeError(f"{quota + args.extra_malware} malware requested, only {malware.height} candidates.")
        rounds = malware.head(quota + args.extra_malware).sort("row")
        rounds.write_parquet(args.outfile.with_name(f"{args.outfile.stem}-rounds.parquet"))
        report["rounds_malware"] = rounds.height
    if args.donor_sets:
        good = selected.filter(pl.col("label") == 0).sample(fraction=1.0, shuffle=True, seed=args.seed)
        need = args.donor_sets * args.donors_per_set
        if good.height < need:
            raise RuntimeError(f"{need} donors requested, only {good.height} goodware selected.")
        for k in range(args.donor_sets):
            donors = good.slice(k * args.donors_per_set, args.donors_per_set).sort("row")
            donors.write_parquet(args.outfile.with_name(f"{args.outfile.stem}-donors-{k}.parquet"))
        report["donor_sets"] = [args.donors_per_set] * args.donor_sets
    args.outfile.with_suffix(".json").write_text(json.dumps(report | vars(args), indent=2, default=str))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

"""
Exploratory: the population files in which an inserted gap lands inside a section's data, and the
gap insertions (`shf`, `hgr`, `ext`) on them against the paper's (loose) table. The population lists
it reads now exclude these files (`catalogue.gap_inside_section`, 2026-12-16), so a rerun finds none.
Run from the repository root (161,376 files, 1 min on 32 workers):
    PYTHONHASHSEED=0 env/bin/python docs/evidence/closure-options/gap_scan.py
"""
from __future__ import annotations
import sys, warnings
from collections import defaultdict
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pefile, polars as pl
sys.path.insert(0, "pipeline/1-audit/catalogue-checks")
import provexp.featuresets.ember2024.instances as cc  # noqa: E402
from provexp.data.simpledb import SimpleDB, SimpleDBIterator
from provexp.featuresets.ember2024.catalogue import write_gap, write_header_growth
from provexp.featuresets.ember2024.features import section_data_range
from provexp.featuresets.ember2024.sums import SumsFeatureExtractor
DB = Path("/shared/datasets/EMBER-2024/data/ts"); SGN = {"both": "+-", "up": "+", "down": "-", "fixed": "", None: ""}
def shard(a):
    warnings.filterwarnings("ignore"); i, names = a; want = set(names); out = []; seen = 0
    sums = None
    for s in SimpleDBIterator(SimpleDB(DB, check=False)).iter(i):
        if s.name not in want: continue
        z = bytes(s.data); seen += 1
        pe = pefile.PE(data=z, fast_load=True); oh = pe.OPTIONAL_HEADER
        H = oh.SizeOfHeaders
        secs = [(x.PointerToRawData, *section_data_range(x)) for x in pe.sections if x.SizeOfRawData]
        at = min((p for p, _, _ in secs if p >= H), default=None)
        sp = at is not None and any(lo < at < hi for _, lo, hi in secs)
        hg = bool(secs) and all(p >= H for p, _, _ in secs) and any(lo < H < hi for _, lo, hi in secs)
        if not (sp or hg): continue
        row = {"name": s.name, "early": sum(p < H for p, _, _ in secs), "at": at, "spans": True, "shf_in": sp, "hgr_in": hg,
               "lowalign": oh.SectionAlignment < 0x1000, "applies": False, "full": 0, "shift": 0, "hgr_applies": False, "ex": []}
        if row["spans"]:
            if sums is None:
                sums = SumsFeatureExtractor(); t = pl.read_csv("artifacts/scaleup/3-directions/loose/directions_sums.csv", infer_schema=False).sort(pl.col("index").cast(pl.Int64))
                T = {m: [SGN[v] for v in t[m + "_pre"].to_list()] for m in ("M_shift", "M_full")}
            fz = np.asarray(sums.feature_vector(z)); rng = np.random.default_rng(0)
            for k in (1, 4, 16):
                gap = rng.integers(0, 256, k * (oh.FileAlignment or 512), dtype=np.uint8).tobytes()
                for op, w in (("shf", write_gap(z, False, gap)), ("hgr", write_header_growth(z, gap)), ("ext", write_gap(z, True, gap))):
                    if w is None: continue
                    if op == "shf": row["applies"] = True
                    if op == "hgr": row["hgr_applies"] = True
                    sg = cc.observed_signs(fz, np.asarray(sums.feature_vector(w.new)))
                    for key, m in (("full", "M_full"), ("shift", "M_shift")):
                        b = cc.violations(sg, T[m]); row[key] = max(row[key], len(b))
                        if key == "full" and b: row["ex"] = [op] + [sums.feature_names[j] + g for j, g, _ in b][:4]
        out.append(row)
    return seen, out
if __name__ == "__main__":
    d = pl.concat([pl.read_parquet("artifacts/scaleup/1-audit/population/" + f).filter(pl.col("category_loose") == "population").select("name") for f in ("files.parquet", "detected-monotone-sums/clauses/files.parquet")]).unique()
    want = set(d["name"]); db = SimpleDB(DB, check=False); by = defaultdict(list)
    for i in range(db.num_shards):
        for n in db.get_size_df(i)["name"].tolist():
            if n in want: by[i].append(n)
    tasks = sorted(by.items()); tasks = tasks[:int(sys.argv[1])] if len(sys.argv) > 1 else tasks
    print("wanted", len(want), "shards", len(by), "running", len(tasks), flush=True)
    rows, seen = [], 0
    with get_context("forkserver").Pool(32) as p:
        for s, r in p.imap_unordered(shard, tasks): seen += s; rows += r
    print("scanned", seen, "sections starting in headers", len(rows))
    if rows:
        o = pl.DataFrame(rows, infer_schema_length=None); o.write_parquet("artifacts/scaleup/1-audit/closure-options/gap-scan.parquet")
        a = pl.read_parquet("artifacts/scaleup/1-audit/population/files.parquet").select("name", "label")
        sp = o.filter(pl.col("spans")); print("spans", sp.height, "applies", sp["applies"].sum(), "violates M_full", (sp["full"] > 0).sum(), "M_shift", (sp["shift"] > 0).sum(), "in audit set", sp.join(a, on="name").height)
        print(sp.group_by("shf_in","hgr_in","lowalign","applies","hgr_applies",pl.col("early")>0,pl.col("full")>0).len().to_dicts()); print(sp.filter(pl.col("full") > 0).head(8).to_dicts())

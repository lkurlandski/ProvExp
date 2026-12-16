"""
Exploratory: on the incomplete detected test malware of the fill population, fill the content past
the end (zeros, text, short names, random bytes) and list the imports and exports that vanish.
Run from the repository root (14,448 files, 35 s on 32 workers):
    env/bin/python docs/evidence/closure-options/inside.py OUT.parquet [NUM_SHARDS]
"""
from __future__ import annotations
import sys, warnings
from collections import Counter, defaultdict
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pefile, polars as pl
from provexp.data.simpledb import SimpleDB, SimpleDBIterator
from provexp.featuresets.ember2024.features import PEFeatureExtractor, fix_quirks
DB = Path("/shared/datasets/EMBER-2024/data/ts")
DIRS = [pefile.DIRECTORY_ENTRY[f"IMAGE_DIRECTORY_ENTRY_{d}"] for d in ("IMPORT", "EXPORT")]
def items(z, M):
    pe = pefile.PE(data=z, fast_load=True); pe.parse_data_directories(directories=DIRS)
    raw = {f.name: f for f in M.features}
    i = raw["imports"].raw_features(z, pe); e = raw["exports"].raw_features(z, pe)
    c = Counter(("lib", k.lower()) for k in {k.lower() for k in i}); c.update(("imp", k.lower(), str(f)) for k, v in i.items() for f in v); c.update(("exp", str(x)) for x in e)
    return c
def shard(a):
    warnings.filterwarnings("ignore"); i, want = a; M = fix_quirks(PEFeatureExtractor()); out = []
    for s in SimpleDBIterator(SimpleDB(DB, check=False)).iter(i):
        if s.name not in want: continue
        z = bytes(s.data); pe = pefile.PE(data=z, fast_load=True)
        need = max([x.PointerToRawData + x.SizeOfRawData for x in pe.sections] + [0]) - len(z); m = min(max(need, 4096), 64 << 20)
        b = items(z, M); rng = np.random.default_rng(int(s.name[:8], 16))
        row = {"name": s.name, "need": need, "imports": sum(v for k, v in b.items() if k[0] != "exp"), "exports": sum(v for k, v in b.items() if k[0] == "exp")}
        for lab, f in (("zeros", bytes(m)), ("AAA0", (b"AAA\0" * (m // 4 + 1))[:m]), ("text", b"A" * m), ("short", (b"\0\0Ab\0\0" * (m // 6 + 1))[:m]), ("random", rng.integers(0, 256, m, dtype=np.uint8).tobytes())):
            try: w = items(z + f, M)
            except Exception as e: row[lab + "_lost"] = [repr(e)[:80]]; row[lab + "_new"] = -1; continue
            row[lab + "_lost"] = ["/".join(k) for k in (b - w)][:5]; row[lab + "_new"] = sum((w - b).values())
        out.append(row)
    return out
if __name__ == "__main__":
    A = "artifacts/scaleup/1-audit/"
    v = pl.read_parquet(A + "closure-options/variants-detected.parquet").filter(pl.col("fill")).join(pl.read_parquet(A + "population/detected-monotone-sums/clauses/files.parquet").filter(~pl.col("gap_inside_section")).select("name"), on="name")
    want = set(v["name"]); db = SimpleDB(DB, check=False); by = defaultdict(set)
    for i in range(db.num_shards):
        for n in db.get_size_df(i)["name"].tolist():
            if n in want: by[i].add(n)
    t = list(by.items())[: int(sys.argv[2]) if len(sys.argv) > 2 else None]
    with get_context("forkserver").Pool(32) as p: rows = [r for x in p.imap_unordered(shard, t) for r in x]
    d = pl.DataFrame(rows, infer_schema_length=None).join(v.select("name", "imp_past", "exp_past"), on="name"); d.write_parquet(sys.argv[1])
    print("files", d.height, "with imports", (d["imports"] > 0).sum(), "with exports", (d["exports"] > 0).sum())
    for l in ("zeros", "AAA0", "text", "short", "random"):
        x = d.filter(pl.col(l + "_lost").list.len() > 0); print(l, "files losing items", x.height, "past-dir among them", x.select(pl.col("imp_past").sum(), pl.col("exp_past").sum()).row(0), "files gaining", (d[l + "_new"] > 0).sum())
        print("   ", x.select("name", l + "_lost").head(4).rows())

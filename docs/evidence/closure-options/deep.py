"""
Exploratory: the net change over sequences of up to nine edits from the incomplete audit files of
the fill population (option c). Run from the repository root (4 min on 16 workers):
    PYTHONHASHSEED=0 env/bin/python docs/evidence/closure-options/deep.py OUT.parquet [NUM_FILES]
Chains: 'random' = a first step of sequences.py, then 6 random catalogue operations;
'chunks' = a whole table appended in 5 random pieces, a random same-length in-place edit between."""
from __future__ import annotations
import os
import sys
sys.path.insert(0, "docs/evidence/closure-options")
from collections import Counter
from multiprocessing import get_context
from pathlib import Path
import numpy as np
import polars as pl
import sequences as sq
from sequences import cc, bad, signs, passes_precondition, past_end_slots, EXPORT_ENTRY, IMPORT_ENTRY
W = sq._W
TABLE = os.environ.get("TABLE", "artifacts/scaleup/3-directions/fill/directions_sums.csv")
SGN = {"both": "+-", "up": "+", "down": "-", "fixed": "", None: ""}

def init():
    sq._init("/shared/datasets/EMBER-2024/data/ts", TABLE)
    d = pl.read_csv(TABLE, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    W["full"] = [SGN[s] for s in d["M_full_pre"].to_list()]

def check(name):
    sums, merged, cols, names = W["sums"], W["merged"], W["cols"], W["sums"].feature_names
    z = W["read"](name); pe = cc.parse_pe(z)
    if pe is None or not passes_precondition(merged, z, fill=True):
        return []
    fz = np.asarray(sums.feature_vector(z))
    slots = {s.entry for s in past_end_slots(pe, len(z), (EXPORT_ENTRY, IMPORT_ENTRY))}
    ix = {g: [i for i, n in enumerate(names) if n.startswith(g + ":")] for g in ("imports", "exports")}
    zero = {"imports": IMPORT_ENTRY not in slots or not fz[ix["imports"]].any(),
            "exports": EXPORT_ENTRY not in slots or not fz[ix["exports"]].any()}
    out = []
    def pick(y, rng, inplace):
        q = cc.parse_pe(y)
        if q is None: return None
        t = merged.item_table(y)
        c = cc.instances(y, q, t, rng) + cc.ent_instances(y, q, rng)
        if not inplace: c += cc.fill_instances(y, q)
        c = [(o, l, w) for o, l, w, _, _ in c if w is not None and w != y and (not inplace or len(w) == len(y))]
        if not c: return None
        ops = sorted({o for o, _, _ in c}); o = ops[rng.integers(len(ops))]
        c = [x for x in c if x[0] == o]; return c[rng.integers(len(c))]
    def record(kind, depth, used, label, prev, w):
        fw = np.asarray(sums.feature_vector(w)); used = sorted(used)
        union = ["".join(c for c in "+-" if any(c in cols[o][i] for o in used)) for i in range(len(names))]
        s = signs(fz, fw); st = signs(prev, fw)
        out.append({"name": name, "kind": kind, "depth": depth, "label": label, "inside": passes_precondition(merged, w, fill=True),
            "net_union": [names[i] + s[i] for i in bad(s, union)], "net_full": [names[i] + s[i] for i in bad(s, W["full"])],
            "step_full": [names[i] + st[i] for i in bad(st, W["full"])], "zero_i": zero["imports"], "zero_e": zero["exports"],
            "slot_i": IMPORT_ENTRY in slots, "slot_e": EXPORT_ENTRY in slots})
        return fw
    for k, (op, label, y, rest) in enumerate(sq.first_steps(z, pe)):
        for rep in range(2):
            rng = np.random.default_rng([7, int(name[:8], 16), k, rep])
            used = {op}; prev = record("random", 1, used, label, fz, y); cur = y
            for d in range(2, 8):
                if rest and d == 2 and rep == 0: o, l, w = "app", "complete", cur + rest
                else:
                    p = pick(cur, rng, False)
                    if p is None: break
                    o, l, w = p
                if len(w) > 200 << 20: break
                used.add(o); prev = record("random", d, used, f"{o}/{l}", prev, w); cur = w
            if "whole" in label:
                cuts = sorted(set(rng.integers(max(len(z) + 1, len(y) - 250), len(y), 4).tolist())) + [len(y)]
                cur, at, used, prev, d = z, len(z), {"app"}, fz, 0
                for c in cuts:
                    w = cur + y[at:c]; at = c; d += 1
                    prev = record("chunks", d, used, "app/chunk", prev, w); cur = w
                    p = pick(cur, rng, True)
                    if p and c != cuts[-1]:
                        used.add(p[0]); d += 1; prev = record("chunks", d, used, f"{p[0]}/{p[1]}", prev, p[2]); cur = p[2]
    return out

if __name__ == "__main__":
    df = pl.read_parquet("artifacts/scaleup/1-audit/population/files.parquet").filter(pl.col("category_loose") == "incomplete").sort("name")
    rows = []
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
    with get_context("forkserver").Pool(16, initializer=init) as pool:
        for r in pool.imap_unordered(check, df["name"].to_list()[:n]): rows += r
    d = pl.DataFrame(rows, infer_schema_length=None); d.write_parquet(sys.argv[1])
    print("files", d["name"].n_unique(), "rows", d.height, "outside", d.filter(~pl.col("inside")).height)
    print("zero at start", d.unique("name").select(pl.col("slot_i").sum(), pl.col("slot_e").sum(), (pl.col("slot_i") & ~pl.col("zero_i")).sum().alias("i_nonzero"), (pl.col("slot_e") & ~pl.col("zero_e")).sum().alias("e_nonzero")).to_dicts())
    for c in ("net_union", "net_full", "step_full"):
        b = d.filter(pl.col(c).list.len() > 0)
        print(c, "violating rows", b.height, b.group_by("kind", "depth").len().sort("kind", "depth").rows(), Counter(x.split(":")[0] + x[-1] for r in b[c] for x in r).most_common(12))
    print(d.group_by("kind", "depth").len().sort("kind", "depth").rows())

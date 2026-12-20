"""Every feature that an action of MAB-Malware moves against the table (input: acts.py's output)."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import os, tempfile, random
from collections import Counter
from multiprocessing import get_context
from pathlib import Path
import numpy as np, polars as pl
import acts
def one(a):
    name, action, draw, rng = a; W = acts.W; arm = W["arm"]
    z = W["read"](name); src = W["dir"]/name; src.write_bytes(z)
    random.seed(rng+draw); np.random.seed((rng+draw) % 2**32)
    m = {"RD": lambda: arm.ArmRD(4), "RC": lambda: arm.ArmRC(5), "SP": lambda: arm.ArmSP(2), "SP1": lambda: arm.ArmSP(2, content=b"\x01"), "CP1": lambda: arm.ArmCP1(12), "SA": lambda: arm.ArmSA(1), "SA1": lambda: arm.ArmSA(1, content=b"\x01"), "SR": lambda: arm.ArmSR(3), "SR1": lambda: arm.ArmSR(3, mutate_one_byte=True), "BC": lambda: arm.ArmBC(6)}[action]()
    p = Path(m.transfer(str(src), str(W["dir"])+"/o.", verbose=False)); new = p.read_bytes(); p.unlink(); src.unlink(missing_ok=True)
    v0, v1 = (np.asarray(W["ext"].feature_vector(x), dtype=float) for x in (z, new)); out = []
    for i in np.where((v0 != v1) & ~(np.isnan(v0) & np.isnan(v1)))[0]:
        s = "+" if v1[i] > v0[i] else "-"
        if i < len(W["full"]) and s not in acts.allowed(W["full"][i]): out.append(W["ext"].feature_names[i])
    return name, action, out
if __name__ == "__main__":
    import hashlib
    d = pl.read_parquet(sys.argv[1]).filter(pl.col("pop") & (pl.col("viol") > 0) & pl.col("action").is_in(["RD","RC","SP","SP1","CP1","SA","SA1","SR","SR1","BC"]))
    t = [(n, a, k, int(hashlib.md5(n.encode()).hexdigest()[:8], 16)) for n, a, k in d.select("name","action","draw").rows()]
    R = acts.ROOT
    with tempfile.TemporaryDirectory() as w:
        dn = Path(w)/"donors"; os.environ["FILE_STORE"] = str(R/"artifacts/scaleup/2-features/files/files.sqlite")
        from provexp.attacks.mab import donor_contents; from provexp.data.files import read_files
        donor_contents(read_files(pl.read_parquet(R/"artifacts/scaleup/2-features/files/tr-donors-1.parquet")["name"].to_list()), dn)
        with get_context("spawn").Pool(16, acts.init, (str(dn), str(R/"artifacts/scaleup/3-directions/fill-exports-image/directions_sums.csv"), str(R/"artifacts/scaleup/4-detectors/seeds/fill-exports-image-seed0"), w)) as p: rows = p.map(one, t, chunksize=4)
    pl.DataFrame([{'name': n, 'action': a, 'feature': f} for n, a, o in rows for f in o]).write_parquet(sys.argv[2])
    for a in ("RD","RC","SP","SP1","CP1","SA","SA1","SR","SR1","BC"):
        c, u = Counter(), {}
        for _, b, out in rows:
            if b == a:
                for g in {f.split(":")[0] for f in out}: c[g] += 1
                for f in out: u.setdefault(f.split(":")[0], set()).add(f)
        print(a, "edits", sum(b == a for _, b, _ in rows), "edits moving each group", dict(c), "distinct features", {g: len(s) for g, s in u.items()})

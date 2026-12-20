"""Debug and certificate removal, as declared (the entry only) and as MAB-Malware writes it (the data zeroed too)."""
import os, sys, tempfile, warnings
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pefile, polars as pl
ROOT = Path(__file__).resolve().parents[3]; TAU = 0.7755388993291145; W = {}

def init(work):
    warnings.filterwarnings("ignore")
    import logging
    from provexp.attacks.mab import write_config, import_upstream
    from provexp.data.files import FileReader
    from provexp.featuresets.ember2024.sums import extractor_for_table
    from provexp.models.loader import load_detector
    t = pl.read_csv(ROOT / "artifacts/scaleup/3-directions/fill-exports-image/directions_sums.csv", infer_schema=False)
    ext = extractor_for_table(t["group"].to_list())
    det = load_detector(ROOT / "artifacts/scaleup/4-detectors/seeds/fill-exports-image-seed0", ext.feature_names)
    W["read"] = FileReader(ROOT / "artifacts/scaleup/2-features/files/files.sqlite").get
    d = Path(work) / str(os.getpid()); d.mkdir(); write_config(d / "conf/configure.ini", 60, 10)
    for s in ("malware", "benign_section_content"): (d / "data" / s).mkdir(parents=True)
    os.chdir(d); import_upstream(); logging.disable(logging.CRITICAL)
    import arm
    W.update(arm=arm, ext=ext, det=det, d=d)

def score(z): return float(W["det"].predict(np.asarray(W["ext"].feature_vector(z), dtype=float).reshape(1, -1))[0])

def run(name):
    from provexp.featuresets.ember2024.catalogue import write_zero_entry
    z = W["read"](name); row = {"name": name, "p0": score(z)}; ours = z
    for i, key in ((6, "ours_debug"), (4, "ours_cert")):
        w = write_zero_entry(pefile.PE(data=z, fast_load=True), z, i)
        row[key] = score(w.new) if w else None
        w = write_zero_entry(pefile.PE(data=ours, fast_load=True), ours, i); ours = w.new if w else ours
    row["ours_both"] = score(ours)
    src = W["d"] / name; src.write_bytes(z); out = str(W["d"]) + "/o."
    a = W["arm"].ArmRD(4).transfer(str(src), out, verbose=False); row["mab_debug"] = score(Path(a).read_bytes())
    b = W["arm"].ArmRC(5).transfer(a, out, verbose=False); row["mab_both"] = score(Path(b).read_bytes())
    c = W["arm"].ArmRC(5).transfer(str(src), out, verbose=False); row["mab_cert"] = score(Path(c).read_bytes())
    for p in {str(src), a, b, c}: Path(p).unlink(missing_ok=True)
    return row

if __name__ == "__main__":
    d = pl.read_parquet(sys.argv[1]).filter(pl.col("pop") & (pl.col("p0") > TAU) & pl.col("action").is_in(["RD", "RC"]) & pl.col("changed"))
    names = sorted(d["name"].unique())
    with tempfile.TemporaryDirectory() as w, get_context("spawn").Pool(16, init, (w,)) as p:
        r = pl.DataFrame(p.map(run, names, chunksize=4), infer_schema_length=None)
    r.write_parquet(sys.argv[2])
    print("detected files with either action", r.height)
    for c in ("ours_debug", "ours_cert", "ours_both", "mab_debug", "mab_cert", "mab_both"):
        print(c, "scored", r[c].is_not_null().sum(), "lower", r.filter(pl.col(c) < pl.col("p0")).height, "evade", r.filter(pl.col(c) <= TAU).height)
    print(r.filter(pl.min_horizontal("mab_debug", "mab_cert", "mab_both") <= TAU).rows(named=True))

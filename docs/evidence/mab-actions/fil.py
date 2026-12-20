"""Is every incomplete-file edit (`fil`) byte for byte an append or an added section, and `img` one field write?"""
from collections import Counter
from multiprocessing import get_context
import sys
import numpy as np, pefile, polars as pl
from provexp.attacks import adaptive as A
from provexp.data.files import read_files, FileReader
from provexp.featuresets.ember2024 import catalogue as C
from provexp.featuresets.ember2024.edits import DATA_CHARACTERISTICS
from provexp.featuresets.ember2024.features import field_range

class E:  # an engine that scores nothing: only the written bytes matter here
    def __init__(self): self.pending = {}
    def score(self, z): return np.zeros(1)
    def inplace(self, z, edits): return np.zeros(1), A._apply(z, edits), 0

def kind(z, new):
    if new[:len(z)] == z: return "append"
    q = pefile.PE(data=new, fast_load=True); s = q.sections[-1]
    r = C.write_section(z, s.Name.rstrip(b"\0"), new[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData][:s.Misc_VirtualSize], s.Characteristics, False)
    if r is not None and r.new == new: return "section"
    if r is not None and new[:len(r.new)] == r.new: return "section then append"
    p = pefile.PE(data=z, fast_load=True); lo, hi = field_range(p.OPTIONAL_HEADER, "SizeOfImage")
    if len(new) == len(z) and z[:lo] + new[lo:hi] + z[hi:] == new: return "image size only"
    return "OTHER"

def one(name):
    z = FileReader().get(name); e = E(); out = Counter(); rng = np.random.default_rng(0)
    cands = []
    for w in (0.0, 0.5, 0.99):
        cands += [A._fill_candidate(e, "kernel32.dll", ["CreateFileW", "WriteFile"], w, c, 4_000_000) for c in (None, 0.2, 0.8)]
        cands += [A._section_fill_candidate(e, w, 4_000_000), A._image_candidate(e, w)]
    for n, _, th in cands:
        try: _, new, _ = th(z)
        except Exception as x: out[(n, "n/a")] += 1; continue
        out[(n, kind(z, new))] += 1
        if e.pending:
            try: _, again, _ = A._complete_candidate(e, 4_000_000)[2](new); out[("app_rest", kind(new, again))] += 1
            except Exception: out[("app_rest", "n/a")] += 1
    return out

if __name__ == "__main__":
    d = pl.read_parquet(sys.argv[1]).filter((pl.col("action") == "ORIGINAL") & (pl.col("loose") == "incomplete") & pl.col("pop"))
    tot = Counter()
    with get_context("spawn").Pool(8) as p:
        for c in p.imap_unordered(one, d["name"].to_list()): tot += c
    print("incomplete files", d.height)
    for k, v in sorted(tot.items()): print(k, v)

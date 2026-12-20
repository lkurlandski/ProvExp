"""Each MAB-Malware action alone (upstream's arm.py) on the audit malware, against our operations."""
from __future__ import annotations
import copy, hashlib, json, os, random, sys, tempfile, time, warnings
from argparse import ArgumentParser
from multiprocessing import get_context
from pathlib import Path
import numpy as np
import pefile
import polars as pl

ROOT = Path(__file__).resolve().parents[3]
OP = {"OA": "app", "OA1": "app", "SA": "sec", "SA1": "sec", "SP": "slk", "SP1": "slk", "CP1": "slk",
      "SR": "ren", "SR1": "ren", "RD": "rdb", "RC": "rsg", "BC": "chk", "NOOP": None}
DRAWS = {"OA": 2, "SA": 2, "SP": 3, "SP1": 1, "SR": 2, "SR1": 1}
W = {}


def init(donors, table, model, work):
    warnings.filterwarnings("ignore")
    import logging
    from provexp.attacks.mab import write_config, import_upstream
    from provexp.featuresets.ember2024.sums import extractor_for_table
    from provexp.featuresets.ember2024.features import PEFeatureExtractor, fix_quirks
    from provexp.models.loader import load_detector
    from provexp.data.files import FileReader
    reader = FileReader(ROOT / "artifacts/scaleup/2-features/files/files.sqlite")
    d = Path(work) / f"w{os.getpid()}"
    d.mkdir()
    write_config(d / "conf/configure.ini", 60, 10)
    (d / "data/malware").mkdir(parents=True)
    (d / "data/benign_section_content").symlink_to(donors, target_is_directory=True)
    t = pl.read_csv(table, infer_schema=False).sort(pl.col("index").cast(pl.Int64))
    ext = extractor_for_table(t["group"].to_list())
    names = [f"{g}:{n}" for g, n in zip(t["group"], t["name"])]
    assert names == ext.feature_names[:len(names)], "table order"
    pad = len(ext.feature_names) - len(names)
    det = load_detector(Path(model), ext.feature_names)
    os.chdir(d)
    import_upstream()
    logging.disable(logging.CRITICAL)
    import arm
    W.update(arm=arm, ext=ext, merged=fix_quirks(PEFeatureExtractor()), det=det, read=reader.get, dir=d,
             full=[s or "" for s in t["M_full_pre"]] + ["both"] * pad, pad=pad,
             ops={o: [s or "" for s in t[f"op_{o}_pre"]] for o in
                  ["app", "sec", "slk", "ren", "rdb", "rsg", "chk"]})


def allowed(x):
    return {"up": "+", "down": "-", "both": "+-", "fixed": ""}.get(x, x)


def ranges(idx):
    if len(idx) == 0:
        return []
    cuts = np.where(np.diff(idx) > 1)[0]
    return [(int(a), int(b) + 1) for a, b in zip(idx[np.r_[0, cuts + 1]], idx[np.r_[cuts, len(idx) - 1]])]


def where(pe, z, off):
    """What a byte of the original is."""
    oh = pe.OPTIONAL_HEADER
    if off < pe.DOS_HEADER.e_lfanew:
        return "before PE header"
    if off < oh.SizeOfHeaders:
        return "headers"
    for s in pe.sections:
        lo, raw, v = s.PointerToRawData, s.SizeOfRawData, s.Misc_VirtualSize
        if lo <= off < lo + raw:
            return "section content" if off < lo + (min(v, raw) if v else raw) else "section slack"
    last = max([s.PointerToRawData + s.SizeOfRawData for s in pe.sections] + [0])
    return "overlay" if off >= last else "between sections"


def score(v):
    p = float(W["det"].predict(v.reshape(1, -1))[0])
    return p, float(np.log(p / (1 - p))) if 0 < p < 1 else float("nan")


def run(name):
    from provexp.attacks.validity import output_invalid, structure
    from provexp.featuresets.ember2024.catalogue import passes_precondition, regions
    from provexp.featuresets.ember2024.population import clauses, LAYOUT, PAST_END
    arm, ext, merged = W["arm"], W["ext"], W["merged"]
    z = W["read"](name)
    try:
        pe = pefile.PE(data=z)
    except Exception as e:
        return [{"name": name, "action": "ORIGINAL", "error": repr(e)}]
    original, why = structure(z)
    if original is None:
        return [{"name": name, "action": "ORIGINAL", "error": f"unreadable: {why}"}]
    v0 = np.asarray(ext.feature_vector(z), dtype=float)
    p0, l0 = score(v0)
    c0 = clauses(z, merged)
    table = merged.item_table(z)
    reg = regions(pe, z, table)
    base = {"name": name, "n": len(z), "p0": p0, "pop": c0["in_population_fill_image"], "loose": c0["category_loose"]}
    rows = [base | {"action": "ORIGINAL"}]
    src = W["dir"] / "data" / "malware" / name
    src.write_bytes(z)
    out = W["dir"] / "out"
    out.mkdir(exist_ok=True)
    rng = int(hashlib.md5(name.encode()).hexdigest()[:8], 16)
    noop = None
    for action in ["NOOP", "OA", "OA1", "SA", "SA1", "SP", "SP1", "CP1", "SR", "SR1", "RD", "RC", "BC"]:
        for k in range(DRAWS.get(action, 1)):
            random.seed(rng + k)
            np.random.seed((rng + k) % 2**32)
            row = base | {"action": action, "draw": k}
            try:
                if action == "NOOP":
                    new = bytes(pefile.PE(str(src)).write())
                    noop = new
                else:
                    a = {"OA": lambda: arm.ArmOA(0), "OA1": lambda: arm.ArmOA(0, content=b"\x01"),
                         "SA": lambda: arm.ArmSA(1), "SA1": lambda: arm.ArmSA(1, content=b"\x01"),
                         "SP": lambda: arm.ArmSP(2), "SP1": lambda: arm.ArmSP(2, content=b"\x01"),
                         "CP1": lambda: arm.ArmCP1(12), "SR": lambda: arm.ArmSR(3),
                         "SR1": lambda: arm.ArmSR(3, mutate_one_byte=True), "RD": lambda: arm.ArmRD(4),
                         "RC": lambda: arm.ArmRC(5), "BC": lambda: arm.ArmBC(6)}[action]()
                    if action == "SR1":
                        a.description = "SR+1"
                    p = Path(a.transfer(str(src), str(out) + "/", verbose=False))
                    new = p.read_bytes()
                    p.unlink()
            except Exception as e:
                rows.append(row | {"error": f"{type(e).__name__}: {e}"[:200]})
                continue
            row |= {"changed": new != z, "added": len(new) - len(z)}
            if new == z:
                rows.append(row)
                continue
            m = min(len(z), len(new))
            idx = np.where(np.frombuffer(z[:m], np.uint8) != np.frombuffer(new[:m], np.uint8))[0]
            rs = ranges(idx)
            op = OP[action]
            mask = np.zeros(m, bool)
            for lo, hi in (reg.get(op, ()) if op else ()):
                mask[lo:hi] = True
            outside = idx[~mask[idx]] if len(idx) else idx
            row["bytes_changed"] = int(len(idx))
            if action not in ("SA", "SA1"):
                row["outside"] = int(len(outside))
                w = {}
                for lo, hi in ranges(outside)[:400]:
                    key = where(pe, z, lo)
                    w[key] = w.get(key, 0) + hi - lo
                row["outside_where"] = json.dumps(w)
            if noop is not None and action not in ("OA", "OA1", "NOOP"):
                row["roundtrip_changes"] = noop != z
            try:
                q = pefile.PE(data=new)
                if action.startswith("SA"):
                    s = q.sections[-1]
                    row |= {"ptr_mod_512": s.PointerToRawData % 512, "img_old": pe.OPTIONAL_HEADER.SizeOfImage,
                            "img_new": q.OPTIONAL_HEADER.SizeOfImage,
                            "slot_past_headers": s.get_file_offset() + 40 > pe.OPTIONAL_HEADER.SizeOfHeaders,
                            "va_overlap": any(s.VirtualAddress < t.VirtualAddress + max(t.Misc_VirtualSize, t.SizeOfRawData)
                                              and t.VirtualAddress < s.VirtualAddress + s.Misc_VirtualSize for t in pe.sections)}
                row["invalid"] = output_invalid(original, new) or ""
                if len(new) > 4_000_000:
                    rows.append(row | {"over": True})
                    continue
                c1 = clauses(new, merged)
                row["pop_after"] = c1["in_population_fill_image"]
                row["new_clauses"] = ",".join(x for x in LAYOUT + PAST_END if c1.get(x) and not c0.get(x))
                v1 = np.asarray(ext.feature_vector(new), dtype=float)
                p1, l1 = score(v1)
                row |= {"p1": p1, "dlogit": l1 - l0}
                nb, na = np.isnan(v0), np.isnan(v1)
                bad, badop = [], []
                for i in np.where((v0 != v1) & ~(nb & na))[0]:
                    s = "?" if nb[i] or na[i] else "+" if v1[i] > v0[i] else "-"
                    for col, acc in ((W["full"], bad), (W["ops"].get(op), badop)):
                        if col is None or i >= len(col):
                            continue
                        al = allowed(col[i])
                        if (s == "?" and al != "+-") or (s != "?" and s not in al):
                            acc.append(f"{ext.feature_names[i]} {s}")
                row |= {"viol": len(bad), "viol_names": ";".join(bad[:12]), "viol_op": len(badop),
                        "viol_op_names": ";".join(badop[:12])}
            except Exception as e:
                row["error"] = f"{type(e).__name__}: {e}"[:200]
            rows.append(row)
    src.unlink()
    return rows


def main():
    p = ArgumentParser()
    p.add_argument("--out"); p.add_argument("--num", type=int); p.add_argument("--workers", type=int, default=16)
    a = p.parse_args()
    os.chdir(ROOT)
    from provexp.attacks.mab import donor_contents
    from provexp.data.files import read_files
    store = ROOT / "artifacts/scaleup/2-features/files/files.sqlite"
    f = pl.read_parquet("artifacts/scaleup/2-features/files/ts.parquet").filter(pl.col("label") == 1)["name"].to_list()
    f = f[: a.num] if a.num else f
    work = tempfile.mkdtemp(dir=str(Path(a.out).parent), prefix="work_")
    donors = Path(work) / "donors"
    dn = pl.read_parquet("artifacts/scaleup/2-features/files/tr-donors-1.parquet")["name"].to_list()
    print("donor sections", donor_contents(read_files(dn, store), donors), flush=True)
    t0 = time.time()
    rows = []
    with get_context("spawn").Pool(a.workers, init, (str(donors), str(ROOT / "artifacts/scaleup/3-directions/fill-exports-image/directions_sums.csv"),
                                   str(ROOT / "artifacts/scaleup/4-detectors/seeds/fill-exports-image-seed0"), work)) as pool:
        for i, r in enumerate(pool.imap_unordered(run, f, chunksize=2), 1):
            rows += r
            if i % 50 == 0:
                print(i, f"{time.time()-t0:.0f}s", flush=True)
                pl.DataFrame(rows, infer_schema_length=None).write_parquet(a.out)
    pl.DataFrame(rows, infer_schema_length=None).write_parquet(a.out)
    print("done", f"{time.time()-t0:.0f}s")
    import shutil; shutil.rmtree(work)


if __name__ == "__main__":
    main()

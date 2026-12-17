"""Compare PAD variants on raw features: clean detection at 1% FPR, edited files in hand, Mimicry x30."""
import sys, json, types, glob
from pathlib import Path
import numpy as np, polars as pl, torch, lightgbm as lgb
from torch import nn
sys.path.insert(0, "/home/lk3591/Documents/code/ProvExp/src")
from provexp.data.tabular import load_features
R = Path("/home/lk3591/Documents/code/ProvExp/artifacts/scaleup"); root = R / "2-features/sums"; D = 2568
C = Path("padrun/evalset.npz")
if not C.exists():
    rng = np.random.default_rng(99)
    Xtr, mt = load_features(root, "tr", only_ok=True, complete_only=True)
    idx = {n: i for i, n in enumerate(mt["name"].to_list())}
    Xv, mv = load_features(root, "vl", only_ok=True, complete_only=True); yv = mv["label"].to_numpy()
    perm = rng.permutation(len(yv)); ben = np.sort(perm[yv[perm] == 0][:20000]); mal = np.sort(perm[yv[perm] == 1][:10000])
    def edited(d, k):
        X = np.load(d / "X.npy", mmap_mode="r"); f = pl.read_parquet(d / "files.parquet"); names = f["name"].to_list()
        i = np.array([j for j in np.sort(rng.permutation(len(names))[:k]) if names[j] in idx])
        return np.asarray(X[i])[:, :D], np.asarray(Xtr[np.array([idx[names[j]] for j in i])])[:, :D]
    tk, tk0 = edited(R / "4-detectors/material/sums", 16000)
    ad = [edited(Path(g), 400) for g in sorted(glob.glob(str(R / "4-detectors/retraining/round-*/rows/*")))]
    A, A0 = np.concatenate([x[0] for x in ad]), np.concatenate([x[1] for x in ad])
    up = ((tk > tk0).any(0)) | ((A > A0).any(0)); down = ((tk < tk0).any(0)) | ((A < A0).any(0))
    tb = np.sort(rng.permutation(Xtr.shape[0])[:4000]); yb = mt["label"].to_numpy()[tb]
    np.savez(C, ben=np.asarray(Xv[ben])[:, :D], mal=np.asarray(Xv[mal])[:, :D], tk=tk, tk0=tk0, A=A, A0=A0, up=up, down=down,
             donors=np.asarray(Xtr[tb[yb == 0][:30]])[:, :D])
E = np.load(C); E = {k: E[k] for k in E.files}
print("edited rows", len(E["tk"]), "toolkit,", len(E["A"]), "adaptive; features raised", E["up"].sum(), "lowered", E["down"].sum(), "never moved", (~E["up"] & ~E["down"]).sum())
def mimicry(score, X, reject):  # share kept after the best of 30 benign donors
    s = np.full(len(X), np.inf)
    for b in E["donors"]:
        Z = X.copy(); Z = np.where(E["up"], np.maximum(Z, b), Z); Z = np.where(E["down"] & (X > b), b, Z)
        s = np.minimum(s, score(Z))
    return s
def report(name, score):
    sb = score(E["ben"]); t = np.quantile(sb, .99, method="higher")
    k = lambda X: (score(X) > t).mean()
    d = E["mal"][:3000]; det = d[score(d) > t]
    m = (mimicry(score, det, None) > t).mean() * len(det) / len(d) if len(det) else 0.
    print(f"{name:28s} FPR {(sb > t).mean():.3f} clean {k(E['mal']):.3f} | originals/edited: toolkit {k(E['tk0']):.3f}/{k(E['tk']):.3f}, adaptive {k(E['A0']):.3f}/{k(E['A']):.3f} | kept under Mimicry x30 {m:.3f}", flush=True)
def scaler(npz):
    z = np.load(npz)
    if "lo" in z.files:
        lo, r = z["lo"], z["r"]; return lambda X: np.clip((X.astype(np.float64) - lo) / r, 0, 1)
    S = z["S"]; T = []
    for j in range(D):
        u = np.unique(S[:, j]); c = np.searchsorted(S[:, j], u, "left") / len(S); T.append((u, c / c[-1] if c[-1] > 0 else c))
    def f(X):
        O = np.empty(X.shape)
        for j, (u, c) in enumerate(T): O[:, j] = np.interp(X[:, j], u, c)
        return O
    return f
def nets(sd):
    dev = "cuda"; W = {k: v.to(dev) for k, v in sd.items()}
    def f(x):
        for i in range(3):
            x = x @ W[f"md_nn_model.nn_model_layer_{i}.weight"].T + W[f"md_nn_model.nn_model_layer_{i}.bias"]
            if i < 2: x = torch.relu(x)
        return x[:, 1] - x[:, 0]
    def g(x):
        p = None
        for i in range(3):
            h = x @ W[f"layer_{i}.weight"].T + W[f"layer_{i}.bias"]
            if p is not None: h = h + p @ W[f"non_neg_layer_{i-1}.weight"].T
            p = torch.selu(h)
        return p[:, 0]
    return f, g
if __name__ == "__main__":
    for path in sys.argv[1:]:
        path = Path(path); sc = scaler(path.with_suffix(".scale.npz")); f, g = nets(torch.load(path)["model"])
        def both(X):
            Z = torch.from_numpy(sc(X)).cuda(); return f(Z).cpu().numpy(), g(Z).cpu().numpy()
        fb, gb = both(E["ben"])
        for share in (0., .25, .5, .75):  # the part of the 1% FPR given to the adversary detector
            cdf = lambda s, ref: np.searchsorted(np.sort(ref), s, "left") / len(ref)
            tf = np.quantile(fb, 1 - .01 * (1 - share), method="higher"); tg = np.quantile(gb, 1 - .01 * share, method="higher") if share else np.inf
            def score(X):  # positive when either network flags, each at its share of the budget; the 1% cut then re-calibrates
                a_, b_ = both(X); return np.maximum((a_ - tf) / fb.std(), (b_ - tg) / gb.std() if share else -np.inf)
            report(f"{path.stem} g-share {share}", score)

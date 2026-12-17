"""PAD (Li et al., TDSC 2023), their trainer unmodified, on a slice of our features.

Nothing in their code is edited but the paths in `conf`. Stand-ins: captum (explanations only) and the Android
feature parser (here: which features can be removed, `--removable`; every feature can be raised, as in theirs).
"""
import argparse, json, sys, time, types
from functools import partial
from pathlib import Path
import numpy as np, torch
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "padrun/code"), "/home/lk3591/Documents/code/ProvExp/src"]
np.float, np.bool = float, np.bool_  # names that NumPy 2 removed
p = argparse.ArgumentParser()
p.add_argument("--scale", choices=["minmax", "rank"], default="minmax")
p.add_argument("--removable", choices=["none", "all"], default="none")
p.add_argument("--rows", type=int, default=13918); p.add_argument("--epochs", type=int, default=80)
p.add_argument("--batch", type=int, default=128); p.add_argument("--lr", type=float, default=1e-3)
p.add_argument("--beta_1", type=float, default=0.01); p.add_argument("--seed", type=int, default=0)
p.add_argument("--val_rows", type=int, default=4639); p.add_argument("--max_batches", type=int, default=None)
p.add_argument("--single", action="store_true"); p.add_argument("--out", type=Path, required=True)
a = p.parse_args()
D = 2568
if a.single:  # their code calls .double() and DoubleTensor throughout
    torch.Tensor.double = torch.Tensor.float; torch.nn.Module.double = torch.nn.Module.float
    torch.DoubleTensor = torch.FloatTensor; torch.double = torch.float32
cap = types.ModuleType("captum"); ca = types.ModuleType("captum.attr"); ca.IntegratedGradients = None
sys.modules.update({"captum": cap, "captum.attr": ca})
import scipy.sparse, scipy.sparse as sp
if "scipy.sparse.csr" not in sys.modules:
    m = types.ModuleType("scipy.sparse.csr"); m.csr_matrix = sp.csr_matrix; sys.modules["scipy.sparse.csr"] = m
class InverseDroidFeature:
    vocab = list(range(D))
    def get_manipulation(self): return np.full(D, float(a.removable == "all"), dtype=np.float32)
    def get_interdependent_apis(self): return [0]  # used by the attacker's mode only; api_flag is all False
    def get_api_flag(self): return [False] * D
droid = types.ModuleType("core.droidfeature"); droid.InverseDroidFeature = InverseDroidFeature
fe = types.ModuleType("core.droidfeature.feature_extraction"); fe.Apk2features = object
import core
sys.modules.update({"core.droidfeature": droid, "core.droidfeature.feature_extraction": fe})
from provexp.data.tabular import load_features
from core.defense.md_dnn import MalwareDetectionDNN
from core.defense.amd_icnn import AdvMalwareDetectorICNN
from core.defense.amd_pad_ma import AMalwareDetectionPAD
from core.attack.stepwise_max import StepwiseMax
root = "/home/lk3591/Documents/code/ProvExp/artifacts/scaleup/2-features/sums"
rng = np.random.default_rng(a.seed)
def draw(split, n, skip=0):
    X, meta = load_features(root, split, only_ok=True, complete_only=True)
    i = np.sort(rng.permutation(X.shape[0])[:n])
    return np.asarray(X[i])[:, :D].astype(np.float64), meta["label"].to_numpy()[i].astype(np.int64)
Xt, yt = draw("tr", a.rows); Xv, yv = draw("vl", a.val_rows)
if a.scale == "minmax":
    lo, hi = Xt.min(0), Xt.max(0); r = np.where(hi > lo, hi - lo, 1.)
    f = lambda X: np.clip((X - lo) / r, 0, 1)
    np.savez(a.out.with_suffix(".scale.npz") if a.out.parent.mkdir(parents=True, exist_ok=True) is None else a.out, lo=lo, r=r)
else:
    S = np.sort(Xt, 0); lo0 = S[0]
    def f(X):
        Z = np.empty_like(X)
        for j in range(D):  # share of training rows strictly below, spread so the smallest value is 0, the largest 1
            u = np.unique(S[:, j]); c = np.searchsorted(S[:, j], u, "left") / len(S)
            Z[:, j] = np.interp(X[:, j], u, c / c[-1] if c[-1] > 0 else c)
        return Z
    a.out.parent.mkdir(parents=True, exist_ok=True); np.savez(a.out.with_suffix(".scale.npz"), S=S)
Zt, Zv = f(Xt), f(Xv)
print("share of scaled training values in (0.01, 0.99):", ((Zt > .01) & (Zt < .99)).mean().round(4),
      " above 0.5:", (Zt > .5).mean().round(4), flush=True)
torch.manual_seed(a.seed); np.random.seed(a.seed)
dl = lambda Z, y, sh: torch.utils.data.DataLoader(torch.utils.data.TensorDataset(torch.from_numpy(Z), torch.from_numpy(y)), batch_size=a.batch, shuffle=sh)
tr, vl = dl(Zt, yt, True), dl(Zv, yv, False)
if a.max_batches:
    class Cut:
        def __init__(s, d, n): s.d, s.n = d, n
        def __len__(s): return min(s.n, len(s.d))
        def __iter__(s):
            for i, b in enumerate(s.d):
                if i >= s.n: return
                yield b
    tr, vl = Cut(tr, a.max_batches), Cut(vl, max(a.max_batches // 3, 1))
kw = dict(dense_hidden_units=[200, 200], dropout=0.6, alpha_=0.2, smooth=False, proc_number=1)
name = a.out.stem
net = MalwareDetectionDNN(D, 2, device="cuda", name=name, **kw)
model = AdvMalwareDetectorICNN(net, input_size=D, n_classes=2, device="cuda", name=name, **kw).to("cuda").double()
attack = StepwiseMax(is_attacker=False, device="cuda")
pad = AMalwareDetectionPAD(model, attack, dict(steps=50, sl_l1=1., sl_l2=0.5, sl_linf=0.02, is_score_round=True, verbose=False))
t = time.time()
pad.fit(tr, vl, adv_epochs=a.epochs, beta_1=a.beta_1, beta_2=1.0, lmda_lower_bound=1., lmda_upper_bound=1.,
        use_continuous_pert=True, lr=a.lr, under_sampling_ratio=1., weight_decay=0.0, verbose=True)
print(f"trained in {(time.time() - t) / 60:.1f} min")
pad.load(); model.get_threshold(vl); model.predict(vl, indicator_masking=False)
pad.save_to_disk(str(a.out))

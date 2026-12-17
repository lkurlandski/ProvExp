"""References on the same slice: PAD's undefended network, per scaling, and LightGBM."""
import sys; sys.argv = sys.argv[:1]
import numpy as np, torch, lightgbm as lgb
import pad_eval as P
from provexp.data.tabular import load_features
from provexp.models.gbdt import EMBER2024_LIGHTGBM_PARAMS as L
rng = np.random.default_rng(0); X, m = load_features(P.root, "tr", only_ok=True, complete_only=True)
i = np.sort(rng.permutation(X.shape[0])[:13918]); Xt = np.asarray(X[i])[:, :P.D]; y = m["label"].to_numpy()[i]
b = lgb.train(L | {"verbosity": -1, "num_threads": 16, "metric": "None"}, lgb.Dataset(Xt, y)); P.report("LightGBM, same slice", lambda X: b.predict(X, raw_score=True))
b = lgb.Booster(model_file=str(P.R / "4-detectors/unconstrained/model.txt")); P.report("LightGBM, all training data", lambda X: b.predict(np.pad(X, ((0, 0), (0, 1087))), raw_score=True))
for s in ("asis", "rank"):
    sc = P.scaler(f"padrun/short/{s}.scale.npz"); Z = torch.from_numpy(sc(Xt)).float().cuda(); Y = torch.from_numpy(y).cuda(); torch.manual_seed(0)
    n = torch.nn.Sequential(torch.nn.Linear(P.D, 200), torch.nn.ReLU(), torch.nn.Linear(200, 200), torch.nn.ReLU(), torch.nn.Dropout(.6), torch.nn.Linear(200, 2)).cuda()
    o = torch.optim.Adam(n.parameters(), lr=1e-3)
    for e in range(80):
        for k in torch.randperm(len(Z)).split(128):
            o.zero_grad(); torch.nn.functional.cross_entropy(n(Z[k]), Y[k]).backward(); o.step()
    n.eval()
    with torch.no_grad(): P.report(f"undefended network, {s}", lambda X: (lambda q: (q[:, 1] - q[:, 0]).cpu().numpy())(n(torch.from_numpy(sc(X)).float().cuda())))

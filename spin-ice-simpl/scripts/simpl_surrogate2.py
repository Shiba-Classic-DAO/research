"""Stronger attacker: more data, a bigger network, and two kinds of training data.

  sim  : trained on the attacker's own 0 K simulation (Y)
  seen : trained on answers of the real object (W), e.g. collected from past public signatures
Both are scored against the real object at 300 K on 1000 held-out challenges.
Reference points: majority guess, the exact 0 K simulation, and (passed in) warm-vs-warm noise.
"""
import sys, time, json, glob
import numpy as np
from sklearn.neural_network import MLPClassifier

files = sys.argv[1:]
X = np.concatenate([np.load(p)["X"] for p in files])
Y = (np.concatenate([np.load(p)["Y"] for p in files]) > 0).astype(int)
W = (np.concatenate([np.load(p)["W"] for p in files]) > 0).astype(int)
n = len(X)
P = X.reshape(n, -1, 2)
amp, ang = np.hypot(P[..., 0], P[..., 1]), np.arctan2(P[..., 1], P[..., 0])
F = np.concatenate([X, amp, np.sin(ang), np.cos(ang), np.sin(2 * ang), np.cos(2 * ang)], axis=1)
F = (F - F.mean(0)) / (F.std(0) + 1e-9)
te = slice(n - 1000, n)
maj = (W[: n - 1000].mean(0) > 0.5).astype(int)
out = {"n": n, "bits": int(Y.shape[1]),
       "majority_vs_W": round(float(np.mean(maj != W[te])), 4),
       "sim_vs_W": round(float(np.mean(Y[te] != W[te])), 4), "curve": []}
for target, T in (("sim", Y), ("seen", W)):
    for k in (1000, 3000, n - 1000):
        mlp = MLPClassifier(hidden_layer_sizes=(512, 512), max_iter=300, early_stopping=True,
                            random_state=0)
        t = time.perf_counter(); mlp.fit(F[:k], T[:k]); fit = time.perf_counter() - t
        pred = mlp.predict(F[te])
        out["curve"].append({"train_on": target, "train": k,
                             "vs_W": round(float(np.mean(pred != W[te])), 4),
                             "vs_train_target": round(float(np.mean(pred != T[te])), 4),
                             "fit_s": round(fit, 1)})
        print(out["curve"][-1], flush=True)
print(json.dumps(out))

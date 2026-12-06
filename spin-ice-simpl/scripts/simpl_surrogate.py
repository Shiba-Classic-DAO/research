"""Attack test: can a learned model replace the simulation?

Data (from simpl_gpu.py gen): X challenge, Y attacker's 0 K simulation of sample A,
W the real sample A at 300 K. Train an MLP on (X, Y), test on held-out challenges.

Reported bit error rates (fraction of magnets wrong):
  majority   : guess each magnet's most common state       (no-skill baseline)
  sim_vs_W   : the exact simulation against the warm object (best a simulator can do)
  mlp_vs_Y   : learned model against the simulation
  mlp_vs_W   : learned model against the warm object        (what a verifier sees)
"""
import sys, time, json
import numpy as np
from sklearn.neural_network import MLPClassifier

f = np.load(sys.argv[1])
X, Y, W = f["X"], (f["Y"] > 0).astype(int), (f["W"] > 0).astype(int)
n = len(X)
P = X.reshape(n, -1, 2)
amp, ang = np.hypot(P[..., 0], P[..., 1]), np.arctan2(P[..., 1], P[..., 0])
F = np.concatenate([X, amp, np.sin(ang), np.cos(ang), np.sin(2 * ang), np.cos(2 * ang)], axis=1)
F = (F - F.mean(0)) / (F.std(0) + 1e-9)

test = slice(n - 400, n)
maj = (Y[: n - 400].mean(0) > 0.5).astype(int)
out = {"n": n, "bits": int(Y.shape[1]),
       "majority_vs_W": round(float(np.mean(maj != W[test])), 4),
       "sim_vs_W": round(float(np.mean(Y[test] != W[test])), 4),
       "flipped_share": round(float(1 - Y.mean()), 4), "curve": []}
for k in (200, 400, 800, n - 400):
    mlp = MLPClassifier(hidden_layer_sizes=(256, 256), max_iter=400, early_stopping=True,
                        random_state=0)
    t = time.perf_counter(); mlp.fit(F[:k], Y[:k]); fit = time.perf_counter() - t
    t = time.perf_counter(); pred = mlp.predict(F[test]); inf = (time.perf_counter() - t) / 400
    out["curve"].append({"train": k, "mlp_vs_Y": round(float(np.mean(pred != Y[test])), 4),
                         "mlp_vs_W": round(float(np.mean(pred != W[test])), 4),
                         "fit_s": round(fit, 1), "ms_per_answer": round(inf * 1000, 3)})
    print(out["curve"][-1], flush=True)
print(json.dumps(out))

"""Fit flatspin's generalised Stoner-Wohlfarth astroid to the MuMax3 single-island astroid.
flatspin switches when (|h_par|/(b*hc))^(2/gamma) + (|h_perp|/(c*hc))^(2/beta) >= 1 with h_par
against the magnetisation (flatspin.astroid.gsw_implicit). Along angle theta the switching
field B solves B^(2/g)*[(cos/P)^(2/g)] + B^(2/b)*[(sin/Q)^(2/b)] = 1 with P = b*hc, Q = c*hc.
python astroid_fit.py astroid.jsonl astroid-fit.json"""
import sys, json
import numpy as np
from scipy.optimize import brentq, least_squares
rows = [json.loads(l) for l in open(sys.argv[1])]
d = [(r["angle_deg"], r["switch_mT"]) for r in rows if r["switch_mT"] is not None]
th = np.radians([a for a, _ in d]); B = np.array([b for _, b in d]) / 1e3

def bsw(t, P, Q, beta, gamma):
    f = lambda x: (x * np.cos(t) / P) ** (2 / gamma) + (x * np.sin(t) / Q) ** (2 / beta) - 1
    return brentq(f, 1e-6, 10.0)

def resid(p):
    P, Q, beta, gamma = p
    return np.log([bsw(t, P, Q, beta, gamma) for t in th]) - np.log(B)

fits = []
for x0 in ([0.2, 0.15, 3, 3], [0.17, 0.2, 1.5, 3.9], [0.25, 0.12, 2, 5]):
    r = least_squares(resid, x0, bounds=([0.05, 0.05, 0.5, 0.5], [1, 1, 10, 10]))
    fits.append((float(np.sqrt(np.mean(r.fun ** 2))), r.x.tolist()))
rms, (P, Q, beta, gamma) = min(fits)
pred = {a: round(1e3 * bsw(np.radians(a), P, Q, beta, gamma), 1) for a, _ in d}
lit = {a: round(1e3 * bsw(np.radians(a), 0.41 * 0.186, 0.186, 1.5, 3.9), 1) for a, _ in d}
res = {"mumax_mT": dict(d), "fit": {"P_par_T": P, "Q_perp_T": Q, "beta": beta, "gamma": gamma,
       "rms_log": rms}, "fit_mT": pred, "literature_hk0.186_b0.41_mT": lit}
print(json.dumps(res, indent=1)); json.dump(res, open(sys.argv[2], "w"), indent=1)

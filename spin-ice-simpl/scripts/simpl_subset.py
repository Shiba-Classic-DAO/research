"""Readout subset: can a verifier still tell the real (warm) sample from a 1 % model
error if only k magnets are read?

Input: simpl_gpu.py raw output. For each challenge: ref (verifier's warm reference run),
warm (5 more runs of the real sample), err (3 runs with 1 % model error), other (3 other samples).
For L challenges per signature, the verifier averages the distance and uses one threshold.
Gaussian estimate of the equal error rate (false reject = false accept):
  z = (mean_err - mean_warm) / (sd_err + sd_warm) * sqrt(L),  EER = Phi(-z)
"""
import sys, json, math
import numpy as np

f = np.load(sys.argv[1])
ref, warm, err, oth = f["ref"], f["warm"], f["err"], f["other"]
C, N = ref.shape
rng = np.random.default_rng(0)


def phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


rows = []
for k in (16, 32, 64, 128, 256, N):
    mw, me, mo, sw, se = [], [], [], [], []
    for _ in range(20 if k < N else 1):
        idx = rng.choice(N, k, replace=False)
        dw = (warm[:, :, idx] != ref[:, None, idx]).mean(2).ravel()
        de = (err[:, :, idx] != ref[:, None, idx]).mean(2).ravel()
        do = (oth[:, :, idx] != ref[:, None, idx]).mean(2).ravel()
        mw.append(dw.mean()); me.append(de.mean()); mo.append(do.mean())
        sw.append(dw.std()); se.append(de.std())
    mw, me, mo, sw, se = map(float, map(np.mean, (mw, me, mo, sw, se)))
    z1 = (me - mw) / (sw + se) if sw + se else float("inf")
    L6 = math.ceil((4.75 / z1) ** 2) if z1 > 0 else None  # EER about 1e-6
    rows.append({"k": k, "warm": round(mw, 4), "err1pct": round(me, 4), "other": round(mo, 4),
                 "sd_warm": round(sw, 4), "sd_err": round(se, 4),
                 "eer_one_challenge": round(phi(-z1), 4), "challenges_for_1e-6": L6})
    print(rows[-1], flush=True)
print(json.dumps({"challenges": C, "magnets": N, "rows": rows}))

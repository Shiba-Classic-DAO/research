"""Authentication rates with 13 impostor samples on the 10 challenges of the imp run.
Enrolment and genuine as in auth_estimate.py (kept = ref == jit0, genuine = jit1); impostors =
samples 2-6 (stats runs) and 7-14 (imp run). Per impostor and per k, every subset of k of the
10 challenges is drawn at random (20 000 draws). Also the impostor distance per sample, to see
whether some samples are systematically closer.
python auth_imp.py stats.jsonl statsr.jsonl imp.jsonl auth-imp.json"""
import sys, json
import numpy as np
base = {}
for p in sys.argv[1:3]:
    for l in open(p):
        r = json.loads(l); base[r["seed"]] = r["answer"]
imp = {}
for l in open(sys.argv[3]):
    r = json.loads(l)
    if "error" in r:
        continue
    imp.setdefault(r["seed"], {})[r["sample"]] = r["answer"]
seeds = sorted(s for s in imp if len(imp[s]) == 8)
assert seeds, "no complete challenge in the imp run"
imps = [f"oth{s}" for s in range(2, 7)] + list(range(7, 15))
G, I, K = [], [], []
for sd in seeds:
    a = base[sd]
    m = [i for i in range(40) if a["ref"][i] == a["jit0"][i]]
    K.append(len(m)); G.append(sum(a["ref"][i] != a["jit1"][i] for i in m))
    row = []
    for s in imps:
        y = a[s] if isinstance(s, str) else imp[sd][s]
        row.append(sum(a["ref"][i] != y[i] for i in m))
    I.append(row)
G, I, K = np.array(G), np.array(I), np.array(K)
rng = np.random.default_rng(0)
res = {"challenges": seeds, "impostors": len(imps),
       "genuine_per_challenge_pct": [round(100 * g / k, 1) for g, k in zip(G, K)],
       "impostor_mean_per_sample_pct": {str(s): round(100 * float(I[:, j].sum() / K.sum()), 1) for j, s in enumerate(imps)},
       "impostor_min_per_challenge_pct": [round(100 * float(I[c].min() / K[c]), 1) for c in range(len(seeds))],
       "rates": []}
for k in range(1, len(seeds) + 1):
    g, im = [], []
    for _ in range(20000):
        c = rng.choice(len(seeds), k, replace=False)
        n = K[c].sum()
        g.append(G[c].sum() / n)
        im.append(I[c, rng.integers(0, len(imps))].sum() / n)
    g, im = np.array(g), np.array(im)
    best = min(((float(np.mean(g > t)) + float(np.mean(im <= t))) / 2, t) for t in np.arange(0, 0.3, 0.005))
    res["rates"].append({"k": k, "genuine_mean_pct": round(100 * g.mean(), 1), "impostor_mean_pct": round(100 * im.mean(), 1),
                         "threshold_pct": round(100 * best[1], 1), "FRR": round(float(np.mean(g > best[1])), 4),
                         "FAR": round(float(np.mean(im <= best[1])), 4)})
print(json.dumps(res, indent=1)); json.dump(res, open(sys.argv[4], "w"), indent=1)

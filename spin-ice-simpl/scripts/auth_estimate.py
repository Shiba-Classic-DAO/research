"""Authentication error rates from the statistics runs (pooled), with dark-bit masking.
Enrolment: two measurements of sample 1 (ref, jit0); kept islands = where they agree.
Genuine: held-out jit1 on the kept islands. Impostor: each other sample (2-6) on the kept islands.
k challenges are pooled (mismatches summed over kept islands). Threshold t on the pooled
fractional distance; FRR = genuine above t, FAR = impostor at or below t. Random draws of k
informative challenges; also the per-jitter intra-distance without masking.
python auth_estimate.py stats.jsonl statsr.jsonl auth.json"""
import sys, json
import numpy as np
rows = [json.loads(l) for p in sys.argv[1:-1] for l in open(p)]
inf = [r["answer"] for r in rows if 0.1 <= r["answer"]["ref"].count("-") / 40 <= 0.9]
S = ["oth%d" % s for s in range(2, 7)]
G, I, K = [], [], []
for a in inf:
    m = [i for i in range(40) if a["ref"][i] == a["jit0"][i]]
    K.append(len(m))
    G.append(sum(a["ref"][i] != a["jit1"][i] for i in m))
    I.append([sum(a["ref"][i] != a[s][i] for i in m) for s in S])
G, I, K = np.array(G), np.array(I), np.array(K)
rng = np.random.default_rng(0)
res = {"n_informative": len(inf),
       "intra_unmasked_pct": {j: round(100 * float(np.mean([sum(x != y for x, y in zip(a["ref"], a[j])) / 40 for a in inf])), 1) for j in ("jit0", "jit1")},
       "rates": []}
for k in (1, 2, 4, 8, 16):
    g, imp = [], []
    for _ in range(20000):
        c = rng.choice(len(inf), k, replace=False)
        n = K[c].sum()
        g.append(G[c].sum() / n)
        s = rng.integers(0, 5)
        imp.append(I[c, s].sum() / n)
    g, imp = np.array(g), np.array(imp)
    best = min(((float(np.mean(g > t)) + float(np.mean(imp <= t))) / 2, t) for t in np.arange(0, 0.3, 0.005))
    res["rates"].append({"k": k, "genuine_mean_pct": round(100 * g.mean(), 1), "impostor_mean_pct": round(100 * imp.mean(), 1),
                         "best_threshold_pct": round(100 * best[1], 1),
                         "FRR": round(float(np.mean(g > best[1])), 4), "FAR": round(float(np.mean(imp <= best[1])), 4)})
print(json.dumps(res, indent=1)); json.dump(res, open(sys.argv[-1], "w"), indent=1)

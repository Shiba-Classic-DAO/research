"""Dark-bit masking with a held-out repeat: enrolment measures the challenge twice
(two of ref/jit0/jit1), keeps only islands that agree, and is checked against the third
measurement. Inter-distance is taken on the same kept islands (reference vs other samples).
All three rotations of (enrol pair, held-out) are averaged.
python mask_analyse.py stats.jsonl mask-analysis.json"""
import sys, json, itertools
import numpy as np
rows = sorted((json.loads(l) for l in open(sys.argv[1])), key=lambda r: r["seed"])
S = ["oth%d" % s for s in range(2, 7)]
per, err, inter, kept = [], [], [], []
for r in rows:
    a = r["answer"]
    if not (0.1 <= a["ref"].count("-") / 40 <= 0.9):
        continue
    for e1, e2, held in (("ref", "jit0", "jit1"), ("ref", "jit1", "jit0"), ("jit0", "jit1", "ref")):
        m = [i for i in range(40) if a[e1][i] == a[e2][i]]
        if not m:
            continue
        en = "".join(a[e1][i] for i in m)
        e = sum(en[k] != a[held][i] for k, i in enumerate(m)) / len(m)
        it = np.mean([sum(en[k] != a[s][i] for k, i in enumerate(m)) / len(m) for s in S])
        err.append(e); inter.append(it); kept.append(len(m))
        per.append({"seed": r["seed"], "enrol": [e1, e2], "kept": len(m),
                    "err_pct": round(100 * e, 1), "inter_pct": round(100 * float(it), 1)})
res = {"n_cases": len(per), "kept_mean": round(float(np.mean(kept)), 1),
       "heldout_err_mean_pct": round(100 * float(np.mean(err)), 1),
       "heldout_err_median_pct": round(100 * float(np.median(err)), 1),
       "share_cases_err_zero": round(float(np.mean([e == 0 for e in err])), 2),
       "inter_on_kept_mean_pct": round(100 * float(np.mean(inter)), 1),
       "share_cases_err_below_inter": round(float(np.mean([e < i for e, i in zip(err, inter)])), 2),
       "per_case": per}
print(json.dumps({k: v for k, v in res.items() if k != "per_case"}, indent=1))
json.dump(res, open(sys.argv[2], "w"), indent=1)

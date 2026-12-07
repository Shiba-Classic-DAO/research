"""Analysis of the statistics run (30 diagonal challenges, 80-90 mT, 2.5 nm, quasi-static).

Per challenge: sample 1 reference, two jittered repeats of sample 1 (field amplitude N(0,1 mT),
angle N(0,0.5 deg) per pulse), samples 2-6. Reports intra-distance, inter-distance over all
15 sample pairs, bit bias, a crude per-bit entropy estimate and what a code-offset fuzzy
extractor could keep.

python stats_analyse.py stats.jsonl stats-analysis.json
"""
import sys, json, itertools, math
import numpy as np




def fhd(a, b):
    return sum(x != y for x, y in zip(a, b)) / len(a)


def h2(p):
    return 0.0 if p in (0, 1) else -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def boot(xs, n=4000, seed=1):
    xs = np.asarray(xs, float)
    if len(xs) == 0:
        return [None, None]
    r = np.random.default_rng(seed)
    m = [xs[r.integers(0, len(xs), len(xs))].mean() for _ in range(n)]
    return [round(100 * float(np.percentile(m, 2.5)), 1), round(100 * float(np.percentile(m, 97.5)), 1)]


def main(src, out):
    rows = sorted((json.loads(l) for l in open(src)), key=lambda r: r["seed"])
    assert len(rows) >= 1, "no rows"
    S = ["ref"] + [f"oth{s}" for s in range(2, 7)]
    per = []
    for r in rows:
        a = r["answer"]
        frac = a["ref"].count("-") / len(a["ref"])
        intra = [fhd(a["ref"], a["jit0"]), fhd(a["ref"], a["jit1"]), fhd(a["jit0"], a["jit1"])]
        inter = [fhd(a[x], a[y]) for x, y in itertools.combinations(S, 2)]
        per.append({"seed": r["seed"], "flip_frac": round(frac, 3),
                    "informative": 0.1 <= frac <= 0.9,
                    "intra_ref_jit": [round(100 * intra[0], 1), round(100 * intra[1], 1)],
                    "intra_jit_jit": round(100 * intra[2], 1),
                    "inter_mean": round(100 * float(np.mean(inter)), 1),
                    "inter_min": round(100 * min(inter), 1),
                    "intra_lt_inter_min": max(intra[:2]) < min(inter)})
    inf = [p for p in per if p["informative"]]

    def summary(ps):
        intra = [x / 100 for p in ps for x in p["intra_ref_jit"]]
        inter = [p["inter_mean"] / 100 for p in ps]
        return {"n": len(ps),
                "intra_mean_pct": round(100 * float(np.mean(intra)), 1) if intra else None,
                "intra_ci95": boot(intra),
                "intra_max_pct": round(100 * max(intra), 1) if intra else None,
                "inter_mean_pct": round(100 * float(np.mean(inter)), 1) if inter else None,
                "inter_ci95": boot(inter),
                "share_intra_below_every_inter": round(sum(p["intra_lt_inter_min"] for p in ps) / max(1, len(ps)), 2)}

    # bit statistics over the informative challenges: 6 samples x 40 islands per challenge
    bias, ent = [], []
    for r in rows:
        if not (0.1 <= r["answer"]["ref"].count("-") / 40 <= 0.9):
            continue
        M = np.array([[c == "-" for c in r["answer"][s]] for s in S], float)
        p = M.mean(axis=0)  # per island, share of samples with '-'
        bias.extend(p.tolist())
        ent.extend(h2(x) for x in p)
    # all-sample response bias (share of '-') over all bits
    allbits = [c == "-" for r in rows for s in S for c in r["answer"][s]]
    res = {"rows": len(rows), "all": summary(per), "informative": summary(inf),
           "bit_minus_share_all": round(float(np.mean(allbits)), 3),
           "per_bit_entropy_estimate_bits": round(float(np.mean(ent)), 3) if ent else None,
           "share_bits_same_in_all_6_samples": round(float(np.mean([x in (0.0, 1.0) for x in bias])), 3) if bias else None,
           "per_challenge": per}
    # code-offset capacity sketch per 40-bit response: H(bits) - n*h2(intra)
    i = res["informative"]
    if i["intra_mean_pct"] is not None and ent:
        n = 40
        keep = n * (res["per_bit_entropy_estimate_bits"] - h2(i["intra_mean_pct"] / 100))
        res["code_offset_sketch_bits_per_response"] = round(keep, 1)
    print(json.dumps({k: v for k, v in res.items() if k != "per_challenge"}, indent=1))
    for p in per:
        print(p)
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

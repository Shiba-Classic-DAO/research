"""Summarise the Modal runs: mean distance to the reference answer per variant.

python final_analyse.py qs-final.jsonl scan-regime.jsonl
A challenge counts as useful when the reference flips at least 10 % and at most 90 % of the
islands and is not exactly one sublattice (0.5 with all islands of one direction flipped is
saturation along a diagonal, which carries no sample information).
"""
import sys, json, collections
import numpy as np


from mm_asi import islands
AX = [ax for _, _, ax in islands(4)]


def saturated(ans):
    """True when every island of each direction points the same way (field saturation along
    some direction): such an answer is the same for every sample and carries no information."""
    return all(len({a for a, ax in zip(ans, AX) if ax == k}) == 1 for k in (0, 1))


rows = []
for p in sys.argv[1:]:
    for line in open(p):
        r = json.loads(line)
        if "error" in r:
            print("ERROR", r["error"][:200]); continue
        if "test" in r:
            rows.append(r)

out = {}
for test in ("qs", "regime"):
    rs = [r for r in rows if r["test"] == test]
    use = [r for r in rs if 0.1 <= r["flipped"] <= 0.9 and not saturated(r["answer"]["ref"])]
    print(f"\n== {test}: {len(rs)} challenges, {len(use)} useful")
    groups = {"all": use}
    if test == "qs":
        for r in use:
            groups.setdefault(f"{r['band_mT'][0]:.0f}-{r['band_mT'][1]:.0f} mT", []).append(r)
    res = {}
    for g, grp in groups.items():
        if not grp:
            continue
        keys = list(grp[0]["dist"])
        m = {k: round(float(np.mean([r["dist"][k] for r in grp])) * 100, 1) for k in keys}
        res[g] = {"n": len(grp), "mean_dist_pct": m}
        print(g, f"n={len(grp)}", m)
    # per challenge: is the honest repeat closer than everything an attacker could use?
    if test == "qs" and use:
        honest = [max(r["dist"]["jit0"], r["dist"]["jit1"]) for r in use]
        model = [min(r["dist"][k] for k in ("err0", "err1", "err2")) for r in use]
        other = [min(r["dist"]["oth2"], r["dist"]["oth3"]) for r in use]
        res["per_challenge"] = {
            "honest_jitter_max_pct": round(float(np.mean(honest)) * 100, 1),
            "model_error_min_pct": round(float(np.mean(model)) * 100, 1),
            "other_sample_min_pct": round(float(np.mean(other)) * 100, 1),
            "share_model_error_farther_than_jitter": round(float(np.mean(
                [mo > h for mo, h in zip(model, honest)])), 2),
            "share_other_farther_than_jitter": round(float(np.mean(
                [o > h for o, h in zip(other, honest)])), 2)}
        print(res["per_challenge"])
    secs = collections.defaultdict(list)
    for r in rs:
        for k, v in r["sec"].items():
            secs[k].append(v)
    res["sec_median"] = {k: float(np.median(v)) for k, v in secs.items()}
    print("median sec", res["sec_median"])
    out[test] = res

json.dump(out, open("final-analysis.json", "w"), indent=1)

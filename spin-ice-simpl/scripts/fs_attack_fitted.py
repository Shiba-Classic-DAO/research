"""Cheap attacker model: can flatspin (point dipoles, quasi-static, 0 K) predict MuMax3 responses?

Truth: the converged 2.5 nm MuMax3 responses of sample 1 for the 60 challenges of result 11
(qs-final.jsonl, answer "cell2.5"). The attacker knows the public description: the island layout
and each island's Msat (scaled thresholds). He fits global flatspin parameters (threshold h_k,
dipolar coupling alpha, astroid shape) on the even seeds and is tested on the odd seeds.
Compared with intra-distance (2.5 nm field jitter, result 12: 3.8 %) and inter-distance
(20.2 %).

python fs_attack_fitted.py qs-final.jsonl fs-attack-fitted.json  (needs astroid-fit.json)
"""
import sys, json, time, itertools, warnings
from multiprocessing import Pool
import numpy as np
from flatspin.model import SquareSpinIceClosed
from mm_asi import islands, challenge, MSAT, A

warnings.filterwarnings("ignore")
N = 4
ISL = islands(N)
DIS = 0.05


def ms(sample):
    return MSAT * (1 + DIS * np.random.default_rng(sample).normal(size=len(ISL)))


def order(m):
    """flatspin index for each MuMax island (by position)."""
    c = N * A / 2
    fp = m.pos * A - c
    idx = []
    for x, y, _ in ISL:
        k = int(np.argmin(np.hypot(fp[:, 0] - x, fp[:, 1] - y)))
        idx.append(k)
    assert len(set(idx)) == len(ISL)
    return np.array(idx)


def model(hk, alpha, sw, sample=1, specific=True):
    b, beta, gamma = sw
    m = SquareSpinIceClosed(size=(N, N), hc=hk, alpha=alpha, neighbor_distance=np.inf,
                            sw_b=b, sw_c=1, sw_beta=beta, sw_gamma=gamma)
    if specific:
        idx = order(m)
        th = np.empty(len(ISL))
        th[idx] = hk * ms(sample) / MSAT
        m.set_threshold(th)
    return m


def respond(m, ch, idx):
    m.polarize()
    for amp, ang in ch:
        m.set_h_ext((amp * np.cos(ang), amp * np.sin(ang))); m.relax()
        m.set_h_ext((0.0, 0.0)); m.relax()
    return "".join("+" if s > 0 else "-" for s in m.spin[idx])


def dist(a, b):
    return sum(x != y for x, y in zip(a, b)) / len(a)


PROCS = 12


def cal_err(arg):
    (hk, al, sw), cal = arg
    m = model(hk, al, sw); idx = order(m)
    return float(np.mean([dist(respond(m, ch, idx), y) for _, ch, y in cal]))


def main(src, out):
    rows = [json.loads(l) for l in open(src)]
    data = [(r["seed"], challenge(r["seed"], r["band_mT"][0] / 1e3, r["band_mT"][1] / 1e3),
             r["answer"]["cell2.5"]) for r in rows]
    cal = [d for d in data if d[0] % 2 == 0]
    test = [d for d in data if d[0] % 2 == 1]
    informative = lambda s: 0.1 <= s.count("-") / len(s) <= 0.9
    # astroid fitted to the MuMax3 single island (astroid-fit.json): P = 0.1669 T parallel,
    # Q = 0.1950 T perpendicular, beta 2.11, gamma 3.44 -> b = P/Q with hc = Q. The threshold
    # hk scales the whole astroid; coupling around the point-dipole estimate (~0.0011 T).
    fit = json.load(open("astroid-fit.json"))["fit"]
    shape = (round(fit["P_par_T"] / fit["Q_perp_T"], 4), round(fit["beta"], 3), round(fit["gamma"], 3))
    grid = list(itertools.product(np.round(np.arange(0.15, 0.241, 0.01), 3),
                                  [0.0, 0.0005, 0.001, 0.0015, 0.002, 0.003],
                                  [shape]))
    t0 = time.perf_counter()
    with Pool(PROCS) as pool:
        errs = pool.map(cal_err, [(g, cal) for g in grid])
    best = min((e, *g) for e, g in zip(errs, grid))
    fit_s = time.perf_counter() - t0
    e_cal, hk, al, sw = best
    res = {"grid": [[float(e), *g] for e, g in zip(errs, grid)], "fit": {"hk_T": hk, "alpha": al, "sw_b_beta_gamma": sw, "cal_dist_pct": round(100 * e_cal, 1),
                   "grid_points": len(grid), "fit_sec": round(fit_s, 1)}}
    for name, specific in (("specific", True), ("generic", False)):
        m = model(hk, al, sw, specific=specific); idx = order(m)
        t = time.perf_counter()
        pred = [(s, respond(m, ch, idx), y) for s, ch, y in test]
        dt = (time.perf_counter() - t) / len(test)
        res[name] = {"test_dist_pct": round(100 * float(np.mean([dist(p, y) for _, p, y in pred])), 1),
                     "test_dist_informative_pct": round(100 * float(np.mean(
                         [dist(p, y) for _, p, y in pred if informative(y)] or [np.nan])), 1),
                     "n_test": len(pred), "n_informative": sum(informative(y) for *_, y in pred),
                     "ms_per_response_cpu": round(1000 * dt, 2)}
    # does the specific model point at sample 1 rather than at another sample's thresholds?
    m2 = model(hk, al, sw, sample=2); idx = order(m2)
    res["other_thresholds"] = {"test_dist_pct": round(100 * float(np.mean(
        [dist(respond(m2, ch, idx), y) for _, ch, y in test])), 1)}
    print(json.dumps(res, indent=1))
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

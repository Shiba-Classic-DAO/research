"""Experiments on the MuMax3 spin ice (0 K unless stated).

  bench N WORKERS            time one challenge, WORKERS copies in parallel
  window N LO,HI;LO,HI.. C   per band: distance of sample A to sample B and to A with 1 % error
  nuisance N LO HI C OUT     per challenge, sample A at reference settings against
                             1 % Msat error (3 seeds), other sample (3), alpha 0.01,
                             cell 4 nm, pulse 1 ns; raw answers saved to OUT (.npz)
Results are printed as JSON lines.
"""
import sys, os, json, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mm_asi import mx3, run, challenge

RUNS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs")
os.makedirs(RUNS, exist_ok=True)
WORKERS = int(os.environ.get("MM_WORKERS", "3"))


def job(name, n, ch, **kw):
    text, isl = mx3(n, ch, **kw)
    spin, dt = run(os.path.join(RUNS, name + ".mx3"), text, isl)
    return spin, dt


def many(jobs):
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(job, *j[:3], **j[3]) for j in jobs]
        return [f.result() for f in futs]


def d(a, b):
    return float(np.mean(a != b))


def bench(n, w):
    ch = challenge(1, 0.08, 0.09)
    t = time.perf_counter()
    with ThreadPoolExecutor(w) as ex:
        res = list(ex.map(lambda k: job(f"bench_{n}_{w}_{k}", n, ch), range(w)))
    wall = time.perf_counter() - t
    print(json.dumps({"n": n, "workers": w, "wall_s": round(wall, 1),
                      "each_s": [round(r[1], 1) for r in res],
                      "same_answer": all((r[0] == res[0][0]).all() for r in res)}), flush=True)


def window(n, bands, C):
    for lo, hi in bands:
        jobs = []
        for c in range(C):
            ch = challenge(500 + c, lo, hi)
            tag = f"w_{n}_{int(lo*1e3)}_{c}"
            jobs += [(tag + "_A", n, ch, {}), (tag + "_B", n, ch, {"sample": 2}),
                     (tag + "_E", n, ch, {"err": 0.01})]
        t = time.perf_counter()
        r = many(jobs)
        A, B, E = r[0::3], r[1::3], r[2::3]
        print(json.dumps({"n": n, "band_mT": [lo * 1e3, hi * 1e3], "challenges": C,
                          "flipped": round(float(np.mean([np.mean(a[0] != 1) for a in A])), 3),
                          "other_sample": round(float(np.mean([d(a[0], b[0]) for a, b in zip(A, B)])), 3),
                          "err1pct": round(float(np.mean([d(a[0], e[0]) for a, e in zip(A, E)])), 3),
                          "wall_s": round(time.perf_counter() - t, 1)}), flush=True)


VARIANTS = [("err0", {"err": 0.01, "err_seed": 0}), ("err1", {"err": 0.01, "err_seed": 1}),
            ("err2", {"err": 0.01, "err_seed": 2}), ("oth2", {"sample": 2}), ("oth3", {"sample": 3}),
            ("oth4", {"sample": 4}), ("alpha01", {"alpha": 0.01}), ("cell4", {"cell": 4e-9}),
            ("pulse1ns", {"t_on": 1e-9, "t_off": 1e-9})]


def nuisance(n, lo, hi, C, out):
    raw = {"ref": []} | {k: [] for k, _ in VARIANTS}
    for c in range(C):
        ch = challenge(1300 + c, lo, hi)
        jobs = [(f"n_{n}_{c}_ref", n, ch, {})] + [(f"n_{n}_{c}_{k}", n, ch, kw) for k, kw in VARIANTS]
        t = time.perf_counter()
        r = many(jobs)
        ref = r[0][0]
        raw["ref"].append(ref)
        row = {"challenge": c, "flipped": round(float(np.mean(ref != 1)), 3)}
        for (k, _), (s, _) in zip(VARIANTS, r[1:]):
            raw[k].append(s)
            row[k] = round(d(ref, s), 3)
        row["wall_s"] = round(time.perf_counter() - t, 1)
        print(json.dumps(row), flush=True)
        np.savez_compressed(out, **{k: np.array(v, dtype=np.int8) for k, v in raw.items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "bench":
        bench(int(a[1]), int(a[2]))
    elif a[0] == "window":
        bands = [tuple(float(x) / 1e3 for x in b.split(",")) for b in a[2].split(";")]
        window(int(a[1]), bands, int(a[3]))
    elif a[0] == "nuisance":
        nuisance(int(a[1]), float(a[2]) / 1e3, float(a[3]) / 1e3, int(a[4]), a[5])

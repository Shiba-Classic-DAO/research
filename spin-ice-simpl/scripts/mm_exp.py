"""Experiments on the MuMax3 spin ice (0 K unless stated).

  bench N WORKERS            time one challenge, WORKERS copies in parallel
  window N LO,HI;LO,HI.. C   per band: distance of sample A to sample B and to A with 1 % error
  regime N LO HI K T_ON OUT    is the damping effect a short-pulse artefact? (see regime())
  calib N LO HI K OUT         damping calibration + free-damping attacker (see calib())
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


ALPHA_TRUE = 0.013          # the device's damping; the verifier does not know it
ALPHA_GRID = [0.010, 0.0125, 0.015, 0.020, 0.030]   # 0.020 = the verifier's nominal guess


def calib(n, lo, hi, K, out, min_flip=0.1, max_tries=60):
    """Damping calibration and a free-damping attacker.

    Per challenge: the device (sample 1, exact thresholds, ALPHA_TRUE), and for every alpha in
    ALPHA_GRID the verifier (sample 1, exact thresholds), an attacker with a 1 % Msat model
    error, and another sample of the same design. Challenges where the device switches fewer
    than min_flip of its islands carry no information and are skipped after the device run.
    Stops after K useful challenges. Analysis is offline (calib_analyse.py)."""
    raw = {"seed": [], "dev": []} | {f"{r}_{a}": [] for r in ("ver", "att", "oth") for a in ALPHA_GRID}
    useful = 0
    for c in range(max_tries):
        if useful >= K:
            break
        ch = challenge(2000 + c, lo, hi)
        t = time.perf_counter()
        dev, _ = job(f"c_{n}_{c}_dev", n, ch, alpha=ALPHA_TRUE)
        flip = float(np.mean(dev != 1))
        row = {"seed": 2000 + c, "flipped": round(flip, 3)}
        if flip < min_flip:
            row["skipped"] = True
            row["wall_s"] = round(time.perf_counter() - t, 1)
            print(json.dumps(row), flush=True)
            continue
        jobs = []
        for a in ALPHA_GRID:
            jobs += [(f"c_{n}_{c}_ver_{a}", n, ch, {"alpha": a}),
                     (f"c_{n}_{c}_att_{a}", n, ch, {"alpha": a, "err": 0.01, "err_seed": 0}),
                     (f"c_{n}_{c}_oth_{a}", n, ch, {"alpha": a, "sample": 2})]
        r = many(jobs)
        raw["seed"].append(2000 + c)
        raw["dev"].append(dev)
        for i, a in enumerate(ALPHA_GRID):
            ver, att, oth = r[3 * i][0], r[3 * i + 1][0], r[3 * i + 2][0]
            raw[f"ver_{a}"].append(ver); raw[f"att_{a}"].append(att); raw[f"oth_{a}"].append(oth)
            row[f"dev-ver@{a}"] = round(d(dev, ver), 3)
            row[f"att-ver@{a}"] = round(d(att, ver), 3)
            row[f"oth-ver@{a}"] = round(d(oth, ver), 3)
        useful += 1
        row["wall_s"] = round(time.perf_counter() - t, 1)
        print(json.dumps(row), flush=True)
        np.savez_compressed(out, **{k: np.array(v, dtype=np.int8) if k != "seed" else np.array(v)
                                    for k, v in raw.items()})


REGIME = [("ref", {"alpha": 0.008}), ("alpha016", {"alpha": 0.016}),
          ("err0", {"alpha": 0.008, "err": 0.01, "err_seed": 0}),
          ("err1", {"alpha": 0.008, "err": 0.01, "err_seed": 1}),
          ("oth2", {"alpha": 0.008, "sample": 2}), ("oth3", {"alpha": 0.008, "sample": 3})]


def regime(n, lo, hi, K, t_on, out, min_flip=0.1, max_tries=40):
    """Is the damping effect a short-pulse artefact? Measured damping of permalloy is about
    0.007-0.011. Per challenge, pulses of t_on with 1 ns off: sample A at alpha 0.008 against
    alpha 0.016, 1 % Msat error (2 seeds) and other samples (2); plus the quasi-static answer
    (Relax under field). Empty challenges (device switches < min_flip) are skipped."""
    raw = {"seed": []} | {k: [] for k, _ in REGIME} | {"qs": []}
    useful = 0
    for c in range(max_tries):
        if useful >= K:
            break
        ch = challenge(3000 + c, lo, hi)
        t = time.perf_counter()
        tag = f"r_{n}_{int(t_on*1e10)}_{c}"
        ref, _ = job(tag + "_ref", n, ch, t_on=t_on, t_off=1e-9, alpha=0.008)
        row = {"seed": 3000 + c, "flipped": round(float(np.mean(ref != 1)), 3)}
        if row["flipped"] < min_flip:
            row["skipped"] = True
            row["wall_s"] = round(time.perf_counter() - t, 1)
            print(json.dumps(row), flush=True)
            continue
        jobs = [(tag + "_" + k, n, ch, kw | {"t_on": t_on, "t_off": 1e-9}) for k, kw in REGIME[1:]]
        jobs.append((tag + "_qs", n, ch, {"qs": True}))
        r = many(jobs)
        raw["seed"].append(3000 + c); raw["ref"].append(ref)
        for (k, _), (s_, _) in zip(REGIME[1:], r[:-1]):
            raw[k].append(s_); row[k] = round(d(ref, s_), 3)
        raw["qs"].append(r[-1][0]); row["qs"] = round(d(ref, r[-1][0]), 3)
        useful += 1
        row["wall_s"] = round(time.perf_counter() - t, 1)
        print(json.dumps(row), flush=True)
        np.savez_compressed(out, **{k: np.array(v, dtype=np.int8) if k != "seed" else np.array(v)
                                    for k, v in raw.items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "regime":
        regime(int(a[1]), float(a[2]) / 1e3, float(a[3]) / 1e3, int(a[4]), float(a[5]), a[6])
        sys.exit(0)
    if a[0] == "calib":
        calib(int(a[1]), float(a[2]) / 1e3, float(a[3]) / 1e3, int(a[4]), a[5])
        sys.exit(0)
    if a[0] == "bench":
        bench(int(a[1]), int(a[2]))
    elif a[0] == "window":
        bands = [tuple(float(x) / 1e3 for x in b.split(",")) for b in a[2].split(";")]
        window(int(a[1]), bands, int(a[3]))
    elif a[0] == "nuisance":
        nuisance(int(a[1]), float(a[2]) / 1e3, float(a[3]) / 1e3, int(a[4]), a[5])

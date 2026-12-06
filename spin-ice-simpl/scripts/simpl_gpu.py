"""Spin ice as SIMPL, GPU runs (flatspin with use_opencl=True).

  bench                      one challenge per size, time and steps
  sweep SIZE LO HI           stability / uniqueness / 1 % sensitivity at 300 K
  gen SIZE LO HI N OUT       N challenge/response pairs of sample A (attacker data)
"""
import sys, time, json, warnings
import numpy as np
from flatspin.model import SquareSpinIceClosed

warnings.filterwarnings("ignore")
PULSES, DIS = 8, 0.05


def make(size, obj, temp=0.0, err=0.0, noise=1000, err_seed=0):
    m = SquareSpinIceClosed(size=(size, size), disorder=DIS, temperature=temp,
                            random_seed=obj, use_opencl=True)
    if err:
        r = np.random.default_rng(10_000 + err_seed)
        m.set_threshold(m.threshold * (1 + err * r.normal(size=m.threshold.shape)))
    m.rng = np.random.default_rng(noise)
    return m


def challenge(seed, lo, hi):
    r = np.random.default_rng(seed)
    ang = r.uniform(0, 2 * np.pi, PULSES)
    amp = r.uniform(lo, hi, PULSES)
    return np.column_stack([amp * np.cos(ang), amp * np.sin(ang)])


def respond(m, ch):
    m.polarize()
    steps = 0
    for h in ch:
        m.set_h_ext(h); steps += m.relax()
        m.set_h_ext((0.0, 0.0)); steps += m.relax()
    return m.spin.copy(), steps


def d(a, b):
    return float(np.mean(a != b))


def bench():
    for size in (10, 20, 30, 50, 80, 100):
        m = make(size, 1)
        respond(m, challenge(1, 0.075, 0.08))          # warm-up / kernel build
        t = time.perf_counter()
        s, steps = respond(make(size, 1), challenge(2, 0.075, 0.08))
        dt = time.perf_counter() - t
        print(json.dumps({"size": size, "spins": int(s.size), "sec": round(dt, 2), "steps": steps,
                          "ms_per_step": round(dt / max(steps, 1) * 1000, 3)}), flush=True)


def sweep(size, lo, hi, n_ch=10, reps=5):
    rows = []
    t0 = time.perf_counter()
    for c in range(n_ch):
        ch = challenge(500 + c, lo, hi)
        base = [respond(make(size, 1, 300.0, noise=2000 + k), ch)[0] for k in range(reps)]
        ref = base[0]
        rows.append(dict(
            flipped=float(np.mean(ref != 1)),
            intra=float(np.mean([d(ref, b) for b in base[1:]])),
            inter=float(np.mean([d(ref, respond(make(size, o, 300.0), ch)[0]) for o in (2, 3, 4)])),
            sens=float(np.mean([d(ref, respond(make(size, 1, 300.0, 0.01, err_seed=e), ch)[0]) for e in range(3)])),
            cross=d(ref, respond(make(size, 1, 300.0), challenge(900 + c, lo, hi))[0]),
        ))
    avg = {k: round(float(np.mean([r[k] for r in rows])), 4) for k in rows[0]}
    sd = {k + "_sd": round(float(np.std([r[k] for r in rows])), 4) for k in ("intra", "sens", "inter")}
    print(json.dumps({"size": size, "amp": [lo, hi], "n_ch": n_ch, "reps": reps, **avg, **sd,
                      "sec": round(time.perf_counter() - t0, 1)}), flush=True)


def gen(size, lo, hi, n, out):
    X, Y, W = [], [], []
    t0 = time.perf_counter()
    for i in range(n):
        ch = challenge(100_000 + i, lo, hi)
        X.append(ch.ravel())
        Y.append(respond(make(size, 1), ch)[0])                          # attacker's model, 0 K
        W.append(respond(make(size, 1, 300.0, noise=50_000 + i), ch)[0])  # the real object, 300 K
        if i % 200 == 0:
            print(i, round(time.perf_counter() - t0, 1), flush=True)
    np.savez_compressed(out, X=np.array(X), Y=np.array(Y, dtype=np.int8), W=np.array(W, dtype=np.int8))
    print("done", n, round(time.perf_counter() - t0, 1), flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "bench":
        bench()
    elif a[0] == "sweep":
        sweep(int(a[1]), float(a[2]), float(a[3]))
    elif a[0] == "gen":
        gen(int(a[1]), float(a[2]), float(a[3]), int(a[4]), a[5])


# ---- added: order test, raw answers, seeded generation -------------------

def respond_mode(m, ch, cap=200_000):
    """Like respond(), but with an own relax loop and a step cap (needed for flip_mode 'all')."""
    m.polarize()
    steps = 0
    for h in ch:
        for f in (h, (0.0, 0.0)):
            m.set_h_ext(f)
            m.update_thermal_noise()
            while m.step():
                steps += 1
                if steps > cap:
                    return None, steps
    return m.spin.copy(), steps


def order(size, lo, hi, n_ch=10):
    """0 K: does the flip order change the final state?"""
    for c in range(n_ch):
        ch = challenge(700 + c, lo, hi)
        ref, s_ref = respond_mode(make(size, 1), ch)
        rnd = []
        for k in range(5):
            m = make(size, 1, noise=3000 + k); m.flip_mode = "single"
            a, _ = respond_mode(m, ch); rnd.append(d(ref, a))
        m = make(size, 1); m.flip_mode = "all"
        a, s_all = respond_mode(m, ch, cap=20 * s_ref + 1000)
        print(json.dumps({"size": size, "challenge": c, "flipped": float(np.mean(ref != 1)),
                          "random_order_vs_max": [round(x, 4) for x in rnd],
                          "all_at_once_vs_max": None if a is None else round(d(ref, a), 4),
                          "steps_max": s_ref, "steps_all": s_all}), flush=True)


def raw(size, lo, hi, n_ch, out):
    """Full answers for the readout-subset analysis (300 K)."""
    R = {"warm": [], "err": [], "other": [], "ref": []}
    for c in range(n_ch):
        ch = challenge(1300 + c, lo, hi)
        R["ref"].append(respond(make(size, 1, 300.0, noise=9000 + c), ch)[0])
        R["warm"].append([respond(make(size, 1, 300.0, noise=4000 + 10 * c + k), ch)[0] for k in range(5)])
        R["err"].append([respond(make(size, 1, 300.0, 0.01, noise=5000 + 10 * c + e, err_seed=e), ch)[0] for e in range(3)])
        R["other"].append([respond(make(size, o, 300.0, noise=6000 + 10 * c + o), ch)[0] for o in (2, 3, 4)])
        print(c, flush=True)
    np.savez_compressed(out, **{k: np.array(v, dtype=np.int8) for k, v in R.items()})


def gen2(size, lo, hi, start, n, out):
    """Like gen(), seeds from `start`; W = real object at 300 K, Y = attacker's 0 K simulation."""
    X, Y, W = [], [], []
    for i in range(start, start + n):
        ch = challenge(100_000 + i, lo, hi)
        X.append(ch.ravel())
        Y.append(respond(make(size, 1), ch)[0])
        W.append(respond(make(size, 1, 300.0, noise=50_000 + i), ch)[0])
    np.savez_compressed(out, X=np.array(X), Y=np.array(Y, dtype=np.int8), W=np.array(W, dtype=np.int8))
    print("done", out, flush=True)


if __name__ == "__main__" and sys.argv[1] in ("order", "raw", "gen2"):
    a = sys.argv[1:]
    if a[0] == "order":
        order(int(a[1]), float(a[2]), float(a[3]))
    elif a[0] == "raw":
        raw(int(a[1]), float(a[2]), float(a[3]), int(a[4]), a[5])
    elif a[0] == "gen2":
        gen2(int(a[1]), float(a[2]), float(a[3]), int(a[4]), int(a[5]), a[6])

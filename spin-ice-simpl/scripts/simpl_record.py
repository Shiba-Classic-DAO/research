"""Record real flatspin runs step by step for the visualisation artifact.

Writes simpl_frames.json: geometry, thresholds, and every single spin flip for
  A      : sample 1
  B      : sample 2 (another physical copy, same design)
  A1pct  : sample 1 as an attacker models it, thresholds off by 1 %
  Awarm  : sample 1 at 300 K (thermal noise)
for a "weak" and a "strong" challenge. Also per-step timings.
"""
import json, time, sys
import numpy as np
from flatspin.model import SquareSpinIceClosed

SIZE, PULSES, DIS = 10, 8, 0.05


def make(obj, temp=0.0, err=0.0, noise=1000):
    m = SquareSpinIceClosed(size=(SIZE, SIZE), disorder=DIS, temperature=temp,
                            random_seed=obj, use_opencl=False)
    if err:
        r = np.random.default_rng(10_000)
        m.threshold = m.threshold * (1 + err * r.normal(size=m.threshold.shape))
    m.rng = np.random.default_rng(noise)
    return m


def challenge(seed, lo, hi):
    r = np.random.default_rng(seed)
    ang = r.uniform(0, 2 * np.pi, PULSES)
    amp = r.uniform(lo, hi, PULSES)
    return [[float(a * np.cos(t)), float(a * np.sin(t))] for a, t in zip(amp, ang)]


def run(m, ch):
    """Return list of flips: [pulse_index, phase(1=field on,0=off), spin_index]."""
    m.polarize()
    flips, step_ms = [], []
    for p, h in enumerate(ch):
        for phase, field in ((1, h), (0, (0.0, 0.0))):
            m.set_h_ext(field)
            m.update_thermal_noise()
            while True:
                before = m.spin.copy()
                t0 = time.perf_counter()
                ok = m.step()
                step_ms.append((time.perf_counter() - t0) * 1000)
                if not ok:
                    break
                for i in np.nonzero(before != m.spin)[0]:
                    flips.append([p, phase, int(i)])
    return flips, m.spin.copy(), step_ms


def main():
    a = make(1)
    out = {"geometry": {"pos": np.round(a.pos, 3).tolist(),
                        "angle": np.round(a.angle, 4).tolist()},
           "hc": a.hc, "disorder": DIS, "size": SIZE,
           "threshold": {"A": np.round(a.threshold, 5).tolist(),
                         "B": np.round(make(2).threshold, 5).tolist(),
                         "A1pct": np.round(make(1, err=0.01).threshold, 5).tolist()},
           "challenges": {}}
    best = None
    for seed in range(300, 340):
        ch = challenge(seed, 0.074, 0.086)
        _, sa, _ = run(make(1), ch)
        _, sb, _ = run(make(2), ch)
        d = float(np.mean(sa != sb))
        f = float(np.mean(sa != 1))
        if 0.2 < f < 0.8 and (best is None or d > best[0]):
            best = (d, seed)
    print("weak challenge seed", best, file=sys.stderr)
    plans = {"weak": challenge(best[1], 0.074, 0.086), "strong": challenge(101, 0.095, 0.11)}
    all_ms = []
    for name, ch in plans.items():
        runs = {}
        for key, m in (("A", make(1)), ("B", make(2)), ("A1pct", make(1, err=0.01)),
                       ("Awarm", make(1, temp=300.0, noise=7))):
            flips, final, ms = run(m, ch)
            all_ms += ms
            runs[key] = {"flips": flips, "final": final.astype(int).tolist()}
        ref = np.array(runs["A"]["final"])
        diff = {k: round(float(np.mean(ref != np.array(v["final"]))), 4) for k, v in runs.items()}
        print(name, diff, {k: len(v["flips"]) for k, v in runs.items()}, file=sys.stderr)
        out["challenges"][name] = {"pulses": ch, "runs": runs, "diff_to_A": diff}
    out["timing"] = {"steps": len(all_ms), "ms_per_step_median": round(float(np.median(all_ms)), 2),
                     "spins": int(a.spin_count)}
    json.dump(out, open("simpl_frames.json", "w"), separators=(",", ":"))
    print(out["timing"], file=sys.stderr)


if __name__ == "__main__":
    main()

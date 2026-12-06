"""Pilot: is a square spin ice array a usable SIMPL candidate?

Object  = one disordered sample (switching thresholds drawn from random_seed).
Challenge = a sequence of in-plane field pulses (angle, amplitude).
Response  = final spin vector (+1/-1 per magnet).

Measured:
  intra : same object, same challenge, other thermal noise   (want ~0)
  inter : other object, same challenge                        (want ~0.5 of switched part)
  sens  : same object with 1 % threshold model error          (SIMPL wants this LARGE)
  cross : same object, other challenge                        (want large)
  time  : CPU simulation time per challenge
"""
import sys, time, json
import numpy as np
from flatspin.model import SquareSpinIceClosed

SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 20
TEMP = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
PULSES = 8
REPEATS = 5
DISORDER = 0.05
AMP = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (0.07, 0.11)


def make(obj_seed, noise_seed, temp, model_error=0.0, err_seed=0):
    m = SquareSpinIceClosed(size=(SIZE, SIZE), disorder=DISORDER, temperature=temp,
                            random_seed=obj_seed, use_opencl=False)
    if model_error:
        r = np.random.default_rng(10_000 + err_seed)
        m.threshold = m.threshold * (1 + model_error * r.normal(size=m.threshold.shape))
    m.rng = np.random.default_rng(noise_seed)
    return m


def challenge(seed):
    r = np.random.default_rng(seed)
    ang = r.uniform(0, 2 * np.pi, PULSES)
    amp = r.uniform(AMP[0], AMP[1], PULSES)  # Tesla, around the array's switching field
    return [(a * np.cos(t), a * np.sin(t)) for a, t in zip(amp, ang)]


def respond(m, ch):
    m.polarize()
    for h in ch:
        m.set_h_ext(h)
        m.relax()
        m.set_h_ext((0.0, 0.0))
        m.relax()
    return m.spin.copy()


def dist(a, b):
    return float(np.mean(a != b))


def main():
    out = {"amp": AMP, "size": SIZE, "spins": None, "temp": TEMP, "rows": []}
    times = []
    for c in range(4):
        ch = challenge(100 + c)
        base = []
        for k in range(REPEATS):
            t0 = time.perf_counter()
            base.append(respond(make(1, 1000 + k, TEMP), ch))
            times.append(time.perf_counter() - t0)
        out["spins"] = int(base[0].size)
        ref = base[0]
        intra = [dist(ref, b) for b in base[1:]]
        flipped = float(np.mean(ref != 1))
        inter = [dist(ref, respond(make(o, 1000, TEMP), ch)) for o in (2, 3, 4)]
        sens = [dist(ref, respond(make(1, 1000, TEMP, 0.01, e), ch)) for e in range(3)]
        cross = dist(ref, respond(make(1, 1000, TEMP), challenge(200 + c)))
        row = dict(challenge=c, flipped=flipped, intra=np.mean(intra), inter=np.mean(inter),
                   sens_1pct=np.mean(sens), cross=cross)
        out["rows"].append({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()})
        print(out["rows"][-1], flush=True)
    out["sec_per_challenge"] = round(float(np.median(times)), 3)
    print(json.dumps(out))


if __name__ == "__main__":
    main()

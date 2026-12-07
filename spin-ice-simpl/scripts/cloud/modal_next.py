"""Second round on Modal (L4), quasi-static protocol only.

mesh   the 10 informative 80-90 mT challenges of result 11 (seeds 41xx): reference at 3 and
       2 nm cells, and at 2.5 nm the jittered repeat, a 1 % model error and another sample.
       Does the comparison of result 11 hold on a finer mesh, and is 2.5 nm converged?
stats  targeted challenges at 2.5 nm: fields within 15 deg of a diagonal (like the experiments,
       both sublattices addressed), 80-90 mT. Per challenge: reference, 2 jittered repeats,
       5 other samples. Intra- and inter-distance with enough samples for a uniqueness estimate.
statsr the same as stats with uniform random field angles (the challenge class of results 11
       and 12), seeds 7000+, to compare the two challenge classes.
imp    more impostors: samples 7-14 on 10 informative challenges of stats/statsr (one response
       each, no jitter), for authentication rates with 13 other samples instead of 5.

Run: python -m modal run modal_next.py --mode mesh --out mesh.jsonl
     python -m modal run modal_next.py --mode stats --out stats.jsonl
"""
import json, os, time
import modal

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://github.com/mumax/3/releases/download/v3.12/mumax3.12_linux_cuda12.9.tar.gz"

image = (modal.Image.debian_slim(python_version="3.11")
         .apt_install("curl")
         .pip_install("numpy==1.26.4")
         .run_commands(f"mkdir -p /opt/mm && curl -sL {URL} | tar xz -C /opt/mm",
                       "ln -s $(find /opt/mm -name mumax3 -type f | head -1) /opt/mm/mumax3")
         .env({"MUMAX3_EXE": "/opt/mm/mumax3"})
         .add_local_file(os.path.join(HERE, "mm_asi.py"), "/root/mm/mm_asi.py")
         .add_local_file(os.path.join(HERE, "mm_exp.py"), "/root/mm/mm_exp.py"))

app = modal.App("mumax-next", image=image)

MESH_SEEDS = [4100, 4104, 4107, 4108, 4109, 4110, 4111, 4112, 4113, 4114]
MESH = [("ref3", {"cell": 3e-9}), ("ref2", {"cell": 2e-9}),
        ("jit0_2.5", {"cell": 2.5e-9, "jit": 0}),
        ("err0_2.5", {"cell": 2.5e-9, "err": 0.01, "err_seed": 0}),
        ("oth2_2.5", {"cell": 2.5e-9, "sample": 2})]
IMP_SEEDS = [6001, 6004, 6008, 6012, 6017, 6021, 7000, 7002, 7007, 7008]
STATS = ([("ref", {"cell": 2.5e-9}), ("jit0", {"cell": 2.5e-9, "jit": 0}),
          ("jit1", {"cell": 2.5e-9, "jit": 1})]
         + [(f"oth{s}", {"cell": 2.5e-9, "sample": s}) for s in range(2, 7)])


def jitter(ch, seed):
    import numpy as np
    r = np.random.default_rng(20_000 + seed)
    return [(a + r.normal(0, 1e-3), p + r.normal(0, np.radians(0.5))) for a, p in ch]


def diag_challenge(seed, lo, hi, pulses=8):
    import numpy as np
    r = np.random.default_rng(seed)
    amp = r.uniform(lo, hi, pulses)
    ang = np.pi / 4 + r.integers(0, 4, pulses) * np.pi / 2 + np.radians(r.uniform(-15, 15, pulses))
    return list(zip(amp, ang))


@app.function(gpu="L4", timeout=7200, retries=2)
def task(spec):
    import sys
    d = os.path.dirname(os.path.realpath("/opt/mm/mumax3"))
    os.environ["LD_LIBRARY_PATH"] = d + ":" + os.environ.get("LD_LIBRARY_PATH", "")
    sys.path.insert(0, "/root/mm")
    from mm_exp import job
    from mm_asi import challenge
    test, seed, lo, hi = spec[:4]
    if test == "imp":
        sample = spec[4]
        ch = challenge(seed, lo, hi) if seed >= 7000 else diag_challenge(seed, lo, hi)
        spin, dt = job(f"imp_{seed}_s{sample}", 4, ch, cell=2.5e-9, sample=sample, qs=True)
        return {"test": "imp", "seed": seed, "sample": sample, "band_mT": [lo * 1e3, hi * 1e3],
                "sec": round(dt, 1), "answer": "".join("+" if v > 0 else "-" for v in spin)}
    ch = challenge(seed, lo, hi) if test in ("mesh", "statsr") else diag_challenge(seed, lo, hi)
    row = {"test": test, "seed": seed, "band_mT": [lo * 1e3, hi * 1e3], "sec": {}, "answer": {}}
    t0 = time.perf_counter()
    for name, kw in (MESH if test == "mesh" else STATS):
        kw = dict(kw, qs=True)
        c = jitter(ch, kw.pop("jit")) if "jit" in kw else ch
        spin, dt = job(f"{test}_{seed}_{name}", 4, c, **kw)
        row["sec"][name] = round(dt, 1)
        row["answer"][name] = "".join("+" if s > 0 else "-" for s in spin)
    row["wall_s"] = round(time.perf_counter() - t0, 1)
    return row


@app.local_entrypoint()
def main(mode: str = "mesh", out: str = "next.jsonl", n: int = 30):
    if mode == "mesh":
        specs = [("mesh", s, 0.080, 0.090) for s in MESH_SEEDS]
    elif mode == "imp":
        specs = [("imp", sd, 0.080, 0.090, sm) for sd in IMP_SEEDS for sm in range(7, 15)]
    elif mode == "statsr":
        specs = [("statsr", 7000 + c, 0.080, 0.090) for c in range(n)]
    else:
        specs = [("stats", 6000 + c, 0.080, 0.090) for c in range(n)]
    t = time.perf_counter()
    with open(out, "a") as f:
        for r in task.map(specs, order_outputs=False, return_exceptions=True):
            line = json.dumps(r if isinstance(r, dict) else {"error": repr(r)[:500]})
            f.write(line + "\n"); f.flush()
            print(line[:200], flush=True)
    print(json.dumps({"done": len(specs), "wall_s": round(time.perf_counter() - t, 1)}))

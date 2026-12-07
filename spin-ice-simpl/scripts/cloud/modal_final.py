"""Main MuMax3 test of the 4 x 4 spin ice on Modal, one challenge per container (L4).

qs     quasi-static protocol (Relax under each field and at zero field, like the experiments),
       bands 55-65 ... 70-80 mT. Per challenge: reference sample, 1 % Msat model error (3 seeds),
       field jitter of 0.5 deg / 1 mT (2 seeds, the honest repeat), other samples (2), and the
       mesh: cells of 4 and 2.5 nm instead of 5.
regime 5 ns pulses, 1 ns off, damping 0.008 against 0.016, 1 % error (2), other samples (2),
       plus the quasi-static answer; band 70-80 mT. Is the damping effect a short-pulse artefact?

Run: python -m modal run modal_final.py --out final.jsonl
Each line holds the distances to the reference and the raw answers ("+-" strings).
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

app = modal.App("mumax-final", image=image)

QS = [("ref", {}), ("err0", {"err": 0.01, "err_seed": 0}), ("err1", {"err": 0.01, "err_seed": 1}),
      ("err2", {"err": 0.01, "err_seed": 2}), ("jit0", {"jit": 0}), ("jit1", {"jit": 1}),
      ("oth2", {"sample": 2}), ("oth3", {"sample": 3}), ("cell4", {"cell": 4e-9}),
      ("cell2.5", {"cell": 2.5e-9})]
REG = [("ref", {"alpha": 0.008}), ("alpha016", {"alpha": 0.016}),
       ("err0", {"alpha": 0.008, "err": 0.01, "err_seed": 0}),
       ("err1", {"alpha": 0.008, "err": 0.01, "err_seed": 1}),
       ("oth2", {"alpha": 0.008, "sample": 2}), ("oth3", {"alpha": 0.008, "sample": 3})]


def jitter(ch, seed):
    import numpy as np
    r = np.random.default_rng(20_000 + seed)
    return [(a + r.normal(0, 1e-3), p + r.normal(0, np.radians(0.5))) for a, p in ch]


@app.function(gpu="L4", timeout=3600, retries=1)
def task(spec):
    import sys
    d = os.path.dirname(os.path.realpath("/opt/mm/mumax3"))
    os.environ["LD_LIBRARY_PATH"] = d + ":" + os.environ.get("LD_LIBRARY_PATH", "")
    sys.path.insert(0, "/root/mm")
    from mm_exp import job
    from mm_asi import challenge
    test, seed, lo, hi = spec
    ch = challenge(seed, lo, hi)
    variants = {"qs": QS, "scan": QS[:1]}.get(test) or REG + [("qs", {"qs": True})]
    row = {"test": test, "seed": seed, "band_mT": [lo * 1e3, hi * 1e3], "sec": {}, "answer": {}}
    t0 = time.perf_counter()
    for name, kw in variants:
        kw = dict(kw)
        c = ch
        if "jit" in kw:
            c = jitter(ch, kw.pop("jit"))
        if test in ("qs", "scan"):
            kw["qs"] = True
        elif name != "qs":
            kw |= {"t_on": 5e-9, "t_off": 1e-9}
        spin, dt = job(f"{test}_{seed}_{name}", 4, c, **kw)
        row["sec"][name] = round(dt, 1)
        row["answer"][name] = "".join("+" if s > 0 else "-" for s in spin)
    ref = row["answer"]["ref"]
    row["flipped"] = round(sum(ch_ == "-" for ch_ in ref) / len(ref), 3)
    row["dist"] = {k: round(sum(a != b for a, b in zip(ref, v)) / len(ref), 3)
                   for k, v in row["answer"].items() if k != "ref"}
    row["wall_s"] = round(time.perf_counter() - t0, 1)
    return row


@app.local_entrypoint()
def main(out: str = "final.jsonl", mode: str = "scan", bands: str = "", per_band: int = 15,
         regime_n: int = 20):
    """mode scan: where does the quasi-static array switch (ref only, 80-160 mT) + regime test.
    mode qs: the full quasi-static test on the bands given as "lo-hi,lo-hi" in mT."""
    specs = []
    if mode == "scan":
        for b, lo in enumerate(range(80, 160, 10)):
            specs += [("scan", 5000 + 100 * b + c, lo / 1e3, (lo + 10) / 1e3) for c in range(4)]
        specs += [("regime", 3000 + c, 0.070, 0.080) for c in range(regime_n)]
    else:
        for b, band in enumerate(bands.split(",")):
            lo, hi = (float(x) for x in band.split("-"))
            specs += [("qs", 4000 + 100 * b + c, lo / 1e3, hi / 1e3) for c in range(per_band)]
    t = time.perf_counter()
    with open(out, "a") as f:
        for r in task.map(specs, order_outputs=False, return_exceptions=True):
            line = json.dumps(r if isinstance(r, dict) else {"error": repr(r)[:500]})
            f.write(line + "\n"); f.flush()
            print(line[:300], flush=True)
    print(json.dumps({"done": len(specs), "wall_s": round(time.perf_counter() - t, 1)}))

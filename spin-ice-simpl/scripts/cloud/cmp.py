"""Answers and run times of three fixed jobs, to compare GPUs (same answer? how fast?)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mm_exp import job
from mm_asi import challenge

ch = challenge(1, 0.08, 0.09)
for name, kw in [("p0.5ns", {}),
                 ("p5ns", {"alpha": 0.008, "t_on": 5e-9, "t_off": 1e-9}),
                 ("qs", {"alpha": 0.008, "qs": True})]:
    spin, dt = job("cmp_" + name, 4, ch, **kw)
    print(json.dumps({"job": name, "sec": round(dt, 1),
                      "answer": "".join("+" if s > 0 else "-" for s in spin)}), flush=True)

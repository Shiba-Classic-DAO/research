"""Switching astroid of one island 220 x 80 x 25 nm in MuMax3, quasi-static (Relax per step),
2.5 nm cells, 0 K. For each field angle (to the long axis, against the magnetisation) the field
is raised in 1 mT steps until the island reverses. Output: JSON lines {angle_deg, switch_mT}.

python astroid.py astroid.jsonl
"""
import sys, os, json, subprocess, time
import numpy as np

EXE = os.environ.get("MUMAX3_EXE", "mumax3")
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "runs_astroid")
os.makedirs(D, exist_ok=True)


def mx3(theta):
    th = np.radians(theta)
    return f"""SetGridSize(96, 48, 1)
SetCellSize(2.5e-9, 2.5e-9, 25e-9)
SetGeom(Ellipse(220e-9, 80e-9))
Msat = 860e3
Aex = 13e-12
alpha = 0.5
m = Uniform(1, 0.02, 0)
TableAdd(B_ext)
for B := 0.0; B <= 0.200; B += 0.001 {{
    B_ext = Vector(-B*{np.cos(th):.6f}, B*{np.sin(th):.6f}, 0)
    Relax()
    TableSave()
}}
"""


def main(out):
    with open(out, "w") as f:
        for theta in [0, 2.5, 5, 10, 15, 20, 30, 40, 45, 50, 60, 70, 80, 85, 90]:
            p = os.path.join(D, f"a{theta}.mx3")
            open(p, "w").write(mx3(theta))
            t = time.perf_counter()
            r = subprocess.run([EXE, "-f", "-cache", D, p], capture_output=True, text=True)
            tab = np.loadtxt(os.path.join(p[:-4] + ".out", "table.txt"), ndmin=2)
            Bmag = np.hypot(tab[:, 4], tab[:, 5])
            # reversal: mx turns negative (theta < 90) ; at 90 deg the field is transverse
            sw = next((float(b) for b, mx in zip(Bmag, tab[:, 1]) if mx < 0), None)
            row = {"angle_deg": theta, "switch_mT": None if sw is None else round(sw * 1e3, 1),
                   "mx_at_200mT": round(float(tab[-1, 1]), 3), "sec": round(time.perf_counter() - t, 1)}
            f.write(json.dumps(row) + "\n"); f.flush()
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])

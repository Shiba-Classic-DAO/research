"""Square spin ice in MuMax3: generate an .mx3 file, run it on the GPU, read the island states.

Geometry: closed square ice of n x n cells, n(n+1) horizontal and (n+1)n vertical islands,
permalloy ellipses L x W x T, lattice spacing A. Every island is its own region
(MuMax3 allows 255 regions, so this layout stops at n = 10).
Manufacturing spread: Msat per island scaled by (1 + dis * N(0,1)) from the `sample` seed.
Model error: an extra factor (1 + err * N(0,1)) from `err_seed`.
Challenge: in-plane field pulses (amplitude, angle); each is held for t_on, then zero field
for t_off. After the last pulse the state is relaxed. Readout: sign of each island's
magnetisation along its long axis.

Set MUMAX3_EXE to the mumax3 executable.
"""
import os, subprocess, time
import numpy as np

EXE = os.environ.get("MUMAX3_EXE", "mumax3")
L, W, T, A = 220e-9, 80e-9, 25e-9, 300e-9
MSAT = 860e3


def islands(n):
    out = []  # (x, y, axis) axis 0 = horizontal, 1 = vertical
    for j in range(n + 1):
        for i in range(n):
            out.append(((i + 0.5) * A, j * A, 0))
    for j in range(n):
        for i in range(n + 1):
            out.append((i * A, (j + 0.5) * A, 1))
    c = n * A / 2
    return [(x - c, y - c, ax) for x, y, ax in out]


def mx3(n, challenge, sample=1, dis=0.05, err=0.0, err_seed=0, temp=0.0, therm_seed=0,
        alpha=0.02, t_on=0.5e-9, t_off=0.5e-9, cell=5e-9, dt=1e-13, qs=False):
    """qs=True: quasi-static protocol, Relax() under each field and at zero field (no precession,
    so damping has no effect by construction; the reference for slow fields)."""
    isl = islands(n)
    size = n * A + L + 2 * 40e-9
    N = int(np.ceil(size / cell / 16) * 16)
    ms = MSAT * (1 + dis * np.random.default_rng(sample).normal(size=len(isl)))
    if err:
        ms = ms * (1 + err * np.random.default_rng(10_000 + err_seed).normal(size=len(isl)))
    s = [f"SetGridSize({N}, {N}, 1)", f"SetCellSize({cell}, {cell}, {T})",
         "Aex = 13e-12", f"alpha = {alpha}", "shp := Ellipse(0,0)"]
    for k, (x, y, ax) in enumerate(isl, start=1):
        dx, dy = (L, W) if ax == 0 else (W, L)
        s.append(f"s{k} := Ellipse({dx}, {dy}).Transl({x}, {y}, 0)")
        s.append(f"DefRegion({k}, s{k})")
        s.append(f"shp = shp.Add(s{k})")
        s.append(f"Msat.SetRegion({k}, {ms[k-1]:.1f})")
        s.append(f"m.SetRegion({k}, Uniform({1 if ax == 0 else 0.02}, {0.02 if ax == 0 else 1}, 0))")
    s.append("SetGeom(shp)")
    for k in range(1, len(isl) + 1):
        s.append(f"TableAdd(m.Region({k}))")
    if temp:  # stochastic LLG needs a fixed step
        s += [f"Temp = {temp}", f"ThermSeed({therm_seed})", "SetSolver(2)", f"FixDt = {dt}"]
    for amp, ang in challenge:
        s.append(f"B_ext = Vector({amp*np.cos(ang):.6f}, {amp*np.sin(ang):.6f}, 0)")
        s.append("Relax()" if qs else f"Run({t_on})")
        s.append("B_ext = Vector(0, 0, 0)")
        s.append("Relax()" if qs else f"Run({t_off})")
        s.append("TableSave()")
    if not temp:
        s.append("Relax()")
        s.append("TableSave()")
    return "\n".join(s) + "\n", isl


def run(path, text, isl, gpu=0):
    with open(path, "w") as f:
        f.write(text)
    t = time.perf_counter()
    p = subprocess.run([EXE, "-gpu", str(gpu), "-f", "-cache", os.path.dirname(path), path],
                       capture_output=True, text=True)
    dt = time.perf_counter() - t
    tab = os.path.join(path[:-4] + ".out", "table.txt")
    if p.returncode or not os.path.exists(tab):
        raise RuntimeError(p.stdout[-1500:] + p.stderr[-1500:])
    row = np.loadtxt(tab, ndmin=2)[-1]
    reg = row[4:].reshape(-1, 3)  # columns: t, mx, my, mz, then per region mx, my, mz
    spin = np.array([np.sign(reg[k, ax]) for k, (_, _, ax) in enumerate(isl)], dtype=np.int8)
    return spin, dt


def challenge(seed, lo, hi, pulses=8):
    r = np.random.default_rng(seed)
    return list(zip(r.uniform(lo, hi, pulses), r.uniform(0, 2 * np.pi, pulses)))

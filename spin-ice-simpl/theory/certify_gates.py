"""Three-phase clock on islands at 0, 60 and 120 degrees (kagome orientations)."""
import itertools, numpy as np
from asi_clock import Clocked
ANG = {"A": 0.0, "B": 60.0, "C": 120.0}
NXT = {"A": "B", "B": "C", "C": "A"}
NOT = lambda a: 1 - a; ID = lambda a: a
NAND = lambda a, b: 1 - (a & b); NOR = lambda a, b: 1 - (a | b)
DIRS = {("A", "B"): {1: 30, 0: 300}, ("B", "C"): {1: 90, 0: 0}, ("C", "A"): {1: 60, 0: 330}}  # copy / NOT

def new(alpha=0.03, E=1.0, R=1.4):
    sched = [("B", -R), ("A", E), ("C", -R), ("B", E), ("A", -R), ("C", E)]
    return Clocked(alpha=alpha, E=E, R=R, angles=ANG, schedule=sched)

def d(phi, r=1.0):
    return r * np.array([np.cos(np.radians(phi)), np.sin(np.radians(phi))])

def chain(c, src, n, kind, tag, flip=False):
    """n hops after island src; kind 1 = copy, 0 = NOT. returns last name"""
    last = src
    for m in range(n):
        k0 = c.lat[c.idx[last]]; k1 = NXT[k0]
        p = c.pos[c.idx[last]] + d(DIRS[(k0, k1)][kind] + (180 if flip else 0))
        nm = f"{tag}{m}"
        c.add(nm, k1, p, fn=ID if kind else NOT, ins=[last])
        last = nm
    return last

def flatspin_final(c, assign):
    from flatspin.model import CustomSpinIce
    m = CustomSpinIce(magnet_coords=[list(p) for p in c.pos], magnet_angles=[ANG[l] for l in c.lat],
                      lattice_spacing=1, alpha=c.alpha, hc=list(c.hc), switching="budrikis",
                      flip_mode="max", neighbor_distance=np.inf, init=1)
    m.spin[:] = 2 * c.initial(c.ideal_trace(assign)) - 1
    for lat, h in c.steps:
        m.set_h_ext(tuple(h * c.AX[lat])); m.relax()
    return ((m.spin + 1) // 2).astype(int)

def report(name, c):
    r = c.run_certified()
    own = c.check()
    fs = sum(not np.array_equal(flatspin_final(c, dict(zip(c.inputs, b))), c.ideal_trace(dict(zip(c.inputs, b)))[-1])
             for b in itertools.product((0, 1), repeat=len(c.inputs)))
    print(f"{name:28s} " + ", ".join(f"{k} {float(v):+.3f}" for k, v in r.items()) + f" | wrong own {own[0]}/{own[1]}, flatspin {fs}/{own[1]}")

if __name__ == "__main__":
    rows = []
    for n in (6, 12, 24):
        c = new(); c.add("x", "A", (0, 0)); chain(c, "x", n, 0, "g"); c.finish(cycles=n // 3 + 2)
        report(f"NOT chain {n}", c)
    for fn, nm in ((NAND, "NAND"), (NOR, "NOR")):
        c = new()
        c.add("a", "A", d(120)); c.add("b", "A", d(300))      # both NOT-coupled into the B gate at the origin
        c.add("g", "B", (0, 0), fn=fn, ins=["a", "b"])
        c.add("o1", "C", d(0), fn=NOT, ins=["g"]); c.add("o2", "C", d(180), fn=NOT, ins=["g"])   # fan-out 2
        chain(c, "o1", 4, 0, "p"); chain(c, "o2", 3, 1, "q", flip=True)
        c.finish(cycles=4)
        report(f"{nm} + fan-out 2 + chains", c)

"""Search for a NATIVE crossing gadget in the three-phase clocked kagome-orientation spin ice.

Two wires (frozen source -> chain -> output) cross once in the plane; each output must carry a
fixed function (copy or NOT, by the parity of the hops) of its OWN input only, for all four
input combinations, certified for any flip order (Clocked.run_certified) and simulated (own
simulator and flatspin).

Structure of the argument (see the output file for the full text):
  * When class X evaluates, class X-1 holds (it is read), class X switches in the same step
    (noise), class X+1 was just reset to -1 (a constant bias, harmless). J is symmetric, so every
    pair of islands from different wires is either a read in one direction or same-phase noise.
  * Two wires that enter a disk from alternating boundary points must have a hop k->k+1 of wire 1
    intersect a hop m->m+1 of wire 2. The four end points lie within about one hop of each other;
    for a convex quadrilateral the sum of either pair of opposite sides is smaller than the sum
    of the diagonals, so some cross pair is at least as close as half the hops.
  * The only lever is the angular factor f = 0.5 cos(ti - tj) + 1.5 cos(ti + tj - 2 psi), which
    has two zero lines per class pair.

Stage 1 (screen): continuous optimisation (differential evolution) of the positions of a core of
five islands per wire (k-2..k+2, m-2..m+2) with the hops k->k+1 and m->m+1 forced to intersect.
Score per island = |J(own input)| - sum |J| over every other island of the core whose class is
its predecessor class or its own class (both spin signs, so transients are covered), in units
of alpha. One run per class offset (class(m) - class(k)) mod 3.
Stage 2 (embed): lead-in chains (built backwards from k-2 / m-2 to a frozen source) and
lead-out chains (from k+2 / m+2), standard DIRS hops chosen greedily away from the core, then
run_certified + own simulation + flatspin, with explicit assertions on the outputs.
Controls: a naive crossing (DIRS hops) and the best candidate with one core island moved
towards the other wire.
"""
import itertools
import sys
import time

import numpy as np
from scipy.optimize import differential_evolution

from certify_gates import new, d, flatspin_final, NOT, ID, NXT, DIRS, ANG

ALPHA = 0.03
PRV = {"A": "C", "B": "A", "C": "B"}
CLS = ["A", "B", "C"]
U = {k: np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]) for k, a in ANG.items()}


def Jpair(pi, ci, pj, cj):
    """coupling in units of alpha (same formula as asi_clock.Clocked.finish)"""
    r = pi - pj
    dd = np.linalg.norm(r)
    rh = r / dd
    return (3 * (U[ci] @ rh) * (U[cj] @ rh) - U[ci] @ U[cj]) / dd ** 3


def harmful(ci, cj):
    """does island j (class cj, not ci's own input) disturb island i (class ci) when ci evaluates?"""
    return cj == ci or cj == PRV[ci]


def seg_cross(p1, p2, q1, q2):
    def o(a, b, c):
        return np.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    return o(p1, p2, q1) * o(p1, p2, q2) < 0 and o(q1, q2, p1) * o(q1, q2, p2) < 0


# ---------------------------------------------------------------- stage 1: screen
NC = 5           # core islands per wire: k-2..k+2 ; crossing hop is index 2->3 (k -> k+1)
CROSS = 2


def core_classes(off, start="A"):
    s1 = CLS.index(start)
    w1 = [CLS[(s1 + i) % 3] for i in range(NC)]
    w2 = [CLS[(s1 + off + i) % 3] for i in range(NC)]
    return w1, w2


def jmatrix(P, cls):
    """vectorised coupling matrix in units of alpha"""
    u = np.array([U[c] for c in cls])
    r = P[:, None, :] - P[None, :, :]
    dd = np.linalg.norm(r, axis=2)
    np.fill_diagonal(dd, 1.0)
    dd = np.maximum(dd, 1e-3)
    rh = r / dd[..., None]
    a = np.einsum("ik,ijk->ij", u, rh)
    b = np.einsum("jk,ijk->ij", u, rh)
    J = (3 * a * b - u @ u.T) / dd ** 3
    np.fill_diagonal(J, 0.0)
    return J


_MASK = {}


def _masks(w1, w2):
    key = (tuple(w1), tuple(w2))
    if key not in _MASK:
        cls = list(w1) + list(w2)
        n = len(cls)
        H = np.zeros((n, n)); D = np.zeros((n, n))
        for a in range(n):
            for b in range(n):
                if a == b:
                    continue
                same_wire = (a < NC) == (b < NC)
                if same_wire and b == a - 1:
                    D[a, b] = 1
                elif harmful(cls[a], cls[b]):
                    H[a, b] = 1
        _MASK[key] = (cls, H, D)
    return _MASK[key]


def core_scores(P1, P2, w1, w2):
    """per-island margins (units of alpha). Island 0 of each wire reads a standard lead-in hop,
    counted as 1.25 (NOT strength)."""
    cls, H, D = _masks(w1, w2)
    A = np.abs(jmatrix(np.vstack([P1, P2]), cls))
    own = (A * D).sum(axis=1)
    own[0] = own[NC] = 1.25
    return own - (A * H).sum(axis=1)


def unpack(x):
    """crossing built in: hop k->k+1 of wire 1 and hop m->m+1 of wire 2 both pass through the
    origin. x = [phi1, a1, b1, phi2, a2, b2, then per wire three (angle, length) pairs for the
    hops k-1->k, k-2->k-1 (pointing backwards) and k+1->k+2]"""
    x = np.asarray(x)
    Ps = []
    for w in range(2):
        phi, ra, rb = x[3 * w: 3 * w + 3]
        t = x[6 + 6 * w: 12 + 6 * w]
        k = -ra * d(phi); k1 = rb * d(phi)
        km1 = k - t[1] * d(t[0]); km2 = km1 - t[3] * d(t[2]); k2 = k1 + t[5] * d(t[4])
        Ps.append(np.array([km2, km1, k, k1, k2]))
    return Ps[0], Ps[1]


BOUNDS = ([(0, 360), (0.25, 1.3), (0.25, 1.3)] * 2
          + [(0, 360), (0.8, 1.6)] * 6)


def objective(x, w1, w2, dmin=0.8):
    P1, P2 = unpack(x)
    allp = np.vstack([P1, P2])
    pen = 0.0
    for i in range(len(allp)):
        for j in range(i):
            dd = np.linalg.norm(allp[i] - allp[j])
            if dd < dmin:
                pen += 10 * (dmin - dd)
    for P in (P1, P2):
        L = np.linalg.norm(P[CROSS + 1] - P[CROSS])
        if L > 1.6:
            pen += 10 * (L - 1.6)
    # exactly one crossing inside the core
    n = sum(seg_cross(P1[i], P1[i + 1], P2[j], P2[j + 1]) for i in range(NC - 1) for j in range(NC - 1))
    if n != 1:
        pen += 5.0 * abs(n - 1)
    # wires must leave in opposite directions (ends far apart)
    for P in (P1, P2):
        if np.linalg.norm(P[-1] - P[0]) < 3.0:
            pen += 3.0 - np.linalg.norm(P[-1] - P[0])
    s = core_scores(P1, P2, w1, w2)
    return -softmin(s) + pen


def softmin(s, t=0.02):
    m = np.min(s)
    return m - t * np.log(np.sum(np.exp(-(s - m) / t)))


def screen(off, seed, maxiter=int(__import__("os").environ.get("XO_ITER", 300))):
    w1, w2 = core_classes(off)
    bounds = BOUNDS
    r = differential_evolution(objective, bounds, args=(w1, w2), seed=seed, maxiter=maxiter,
                               popsize=30, tol=1e-9, polish=True, init="sobol")
    P1, P2 = unpack(r.x)
    s = core_scores(P1, P2, w1, w2)
    pen = objective(r.x, w1, w2) + softmin(s)
    return {"off": off, "seed": seed, "P1": P1, "P2": P2, "w1": w1, "w2": w2,
            "min": float(np.min(s)), "scores": s, "pen": float(pen)}


# ---------------------------------------------------------------- stage 2: embed + certify
def far_enough(pos, others, clearance):
    return all(np.linalg.norm(pos - q) >= clearance for q in others)


def build(P1, P2, w1, w2, L_in=3, L_out=3, clearance=1.8, alpha=ALPHA, jmin=0.3):
    """returns a finished Clocked design or raises ValueError"""
    c = new(alpha=alpha)
    core = [(P1, w1, "u"), (P2, w2, "v")]
    placed = [p for P, _, _ in core for p in P]
    center = np.mean(np.vstack([P1, P2]), axis=0)
    lead = {}
    for P, w, tag in core:
        other = [p for Q, _, t in core if t != tag for p in Q]
        # backwards from P[0]
        path = [(P[0], w[0])]
        kinds = []
        for h in range(L_in):
            pos, cl = path[-1]
            pc = PRV[cl]
            best = None
            for kind in (0, 1):
                for fl in (0, 180):
                    q = pos - d(DIRS[(pc, cl)][kind] + fl)
                    if not far_enough(q, other, clearance):
                        continue
                    if not far_enough(q, [p for p, _ in path] + list(P[1:]) + lead.get("pts", []), 0.95):
                        continue
                    score = np.linalg.norm(q - center)
                    if best is None or score > best[0]:
                        best = (score, q, kind)
            if best is None:
                raise ValueError(f"lead-in {tag} blocked")
            path.append((best[1], pc)); kinds.append(best[2])
        src = f"S{tag}"
        c.add(src, path[-1][1], path[-1][0])
        last = src
        for i in range(L_in - 1, -1, -1):
            pos, cl = path[i]
            nm = f"{tag}in{L_in - 1 - i}" if i > 0 else f"{tag}0"
            c.add(nm, cl, pos, fn=ID if kinds[i] else NOT, ins=[last])
            last = nm
        lead.setdefault("pts", []).extend(p for p, _ in path)
        # core islands 1..NC-1, function by the sign of the coupling
        for i in range(1, NC):
            Jd = Jpair(P[i], w[i], P[i - 1], w[i - 1])
            if abs(Jd) < jmin:
                raise ValueError(f"weak core hop {tag}{i}: {Jd:+.3f}")
            nm = f"{tag}{i}"
            c.add(nm, w[i], P[i], fn=ID if Jd > 0 else NOT, ins=[last])
            last = nm
        # lead-out forwards
        mine = [p for p, _ in path] + list(P)
        for m in range(L_out):
            k = c.idx[last]; cl = c.lat[k]; nx = NXT[cl]
            best = None
            for kind in (0, 1):
                for fl in (0, 180):
                    q = c.pos[k] + d(DIRS[(cl, nx)][kind] + fl)
                    if not far_enough(q, other, clearance):
                        continue
                    if not far_enough(q, [p for p in c.pos if not np.allclose(p, c.pos[k])] + mine, 0.95):
                        continue
                    score = np.linalg.norm(q - center)
                    if best is None or score > best[0]:
                        best = (score, q, kind)
            if best is None:
                raise ValueError(f"lead-out {tag} blocked")
            nm = f"{tag}out{m}"
            c.add(nm, nx, best[1], fn=ID if best[2] else NOT, ins=[last])
            mine.append(best[1])
            last = nm
        c.outname = getattr(c, "outname", {}); c.outname[tag] = last
    return c


def polyline(c, tag):
    """island positions of wire `tag` in data order"""
    order = [c.idx[f"S{tag}"]]
    while True:
        nxt = [k for k in range(len(c.nm)) if c.nm[order[-1]] in c.ins[k]]
        if not nxt:
            return [c.pos[k] for k in order]
        order.append(nxt[0])


def full_report(name, c, out=print):
    longest = max(len(polyline(c, t)) for t in ("u", "v"))
    c.finish(cycles=longest // 3 + 2)
    assert len(c.inputs) == 2, c.inputs
    pu, pv = polyline(c, "u"), polyline(c, "v")
    ncross = sum(seg_cross(pu[i], pu[i + 1], pv[j], pv[j + 1])
                 for i in range(len(pu) - 1) for j in range(len(pv) - 1))
    r = c.run_certified()
    own = c.check()
    combos = list(itertools.product((0, 1), repeat=2))
    fs = sum(not np.array_equal(flatspin_final(c, dict(zip(c.inputs, b))),
                                c.ideal_trace(dict(zip(c.inputs, b)))[-1]) for b in combos)
    # ideal semantics: each output a function of its own input only, and not constant
    sem_ok = True
    for tag, src in (("u", "Su"), ("v", "Sv")):
        vals = {b: c.value_after_eval(dict(zip(c.inputs, b)), c.outname[tag]) for b in combos}
        i_own = c.inputs.index(src)
        for b in combos:
            b2 = list(b); b2[1 - i_own] ^= 1
            if vals[b] != vals[tuple(b2)]:
                sem_ok = False
        b0 = [0, 0]; b1 = [0, 0]; b1[i_own] = 1
        if vals[tuple(b0)] == vals[tuple(b1)]:
            sem_ok = False
    line = (f"{name:34s} n={len(c.nm):2d} crossings={ncross} dmin={c.dmin:.2f} "
            + ", ".join(f"{k} {float(v):+.4f}" for k, v in r.items())
            + f" | wrong own {own[0]}/{own[1]}, flatspin {fs}/{own[1]} | semantics {'ok' if sem_ok else 'BAD'}")
    out(line)
    return {"window": r["window"], "res": r, "own": own[0], "fs": fs, "ncross": ncross, "sem": sem_ok,
            "n": len(c.nm), "min_slack": min(float(v) for v in r.values())}


def naive_core(off):
    """control: two standard copy chains whose hops cross at their midpoints"""
    w1, w2 = core_classes(off)
    P1 = [np.zeros(2)]
    for i in range(1, NC):
        P1.append(P1[-1] + d(DIRS[(w1[i - 1], w1[i])][1]))
    P1 = np.array(P1)
    # wire 2: a NOT chain; translate it so that hop 2->3 crosses hop 2->3 of wire 1 at midpoints
    P2 = [np.zeros(2)]
    for i in range(1, NC):
        P2.append(P2[-1] + d(DIRS[(w2[i - 1], w2[i])][0]))
    P2 = np.array(P2)
    P2 = P2 - (P2[2] + P2[3]) / 2 + (P1[2] + P1[3]) / 2
    return P1, P2, w1, w2


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    lines = []

    def out(s):
        print(s, flush=True); lines.append(s)

    out(f"crossover search, alpha={ALPHA}, E=1, R=1.4, core {NC} islands per wire")
    out("score = min over core islands of |J own input| - sum |J harmful| (units of alpha);"
        " a plain NOT hop at distance 1 has |J| = 1.25, a copy hop 1.75")
    t0 = time.time()
    results = []
    seeds = range(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    for off in (0, 1, 2):
        for seed in seeds:
            r = screen(off, seed)
            results.append(r)
            out(f"screen off={off} seed={seed}: min score {r['min']:+.3f} penalty {r['pen']:.3f}"
                f"  per island " + " ".join(f"{v:+.2f}" for v in r["scores"]) + f"  ({time.time() - t0:.0f}s)")
    out("")
    out("best screen per class offset (feasible = penalty 0):")
    for off in (0, 1, 2):
        rs = [r for r in results if r["off"] == off and r["pen"] < 1e-9]
        if rs:
            b = max(rs, key=lambda r: r["min"])
            out(f"  off={off}: {b['min']:+.3f}  P1={np.round(b['P1'], 3).tolist()} P2={np.round(b['P2'], 3).tolist()}")
        else:
            out(f"  off={off}: no feasible core")
    out("")
    out("embedding + certificate (any flip order) + own simulation + flatspin:")
    cand = sorted([r for r in results if r["pen"] < 1e-9], key=lambda r: -r["min"])
    best = None
    for r in cand[:12]:
        try:
            c = build(r["P1"], r["P2"], r["w1"], r["w2"])
            rep = full_report(f"off={r['off']} seed={r['seed']} screen {r['min']:+.2f}", c, out)
            if best is None or rep["min_slack"] > best[1]["min_slack"]:
                best = (r, rep)
        except (ValueError, AssertionError) as e:
            out(f"off={r['off']} seed={r['seed']}: embedding failed: {e}")
    out("")
    out("controls:")
    for off in (0, 1, 2):
        P1, P2, w1, w2 = naive_core(off)
        s = core_scores(P1, P2, w1, w2)
        out(f"naive crossing off={off}: screen min {s.min():+.3f}")
        try:
            full_report(f"naive crossing off={off}", build(P1, P2, w1, w2, jmin=0.0), out)
        except (ValueError, AssertionError) as e:
            out(f"naive crossing off={off}: embedding failed: {e}")
    if best is not None:
        r = best[0]
        for wi, ii in ((2, 2), (2, 3), (1, 3)):
            P1, P2 = r["P1"].copy(), r["P2"].copy()
            Pw, Po = (P2, P1) if wi == 2 else (P1, P2)
            tgt = Po[CROSS:CROSS + 2].mean(axis=0)
            v = tgt - Pw[ii]; Pw[ii] = Pw[ii] + 0.2 * v / np.linalg.norm(v)
            try:
                full_report(f"best, wire{wi} island {ii} moved 0.2", build(P1, P2, r["w1"], r["w2"], jmin=0.0), out)
            except (ValueError, AssertionError) as e:
                out(f"moved control: {e}")
    with open("crossover-2026-12-07.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__" and (len(sys.argv) < 2 or sys.argv[1] != "robust"):
    main()


# ---------------------------------------------------------------- addendum: the recorded gadget
BEST = {  # off=0 seed=2 core, coordinates rounded to 3 decimals as printed in the output file
    "off": 0,
    "P1": [[0.615, 2.108], [-0.076, 1.391], [0.075, 0.544], [-0.079, -0.575], [-0.839, -1.536]],
    "P2": [[2.616, 0.042], [1.516, -0.252], [0.717, -0.288], [-0.678, 0.272], [-1.609, -0.036]],
}

NOTES = """
notes (written by crossover.py robust):
* Clock structure: when class X evaluates, X-1 holds and is read, X switches in the same step
  (noise), X+1 was just reset to -1 (constant bias). J is symmetric, so every cross-wire pair is a
  read in one direction or same-phase noise; there is no free time-multiplexing, and an island
  shared by both wires holds one bit per cycle. A native crossing therefore has to come from
  geometry: each island's own input must dominate the sum of |J| from cross-wire islands of its
  predecessor and own class. The angular factor 0.5 cos(ti-tj) + 1.5 cos(ti+tj-2 psi) has two
  zero lines per class pair; the optimiser puts the close cross pairs near them.
* The screen is conservative (independent worst-case signs); the certificate uses the real traces.
* Every core island reads a computed island (lead-in chains of 3 from frozen sources), as in a
  real layout; outputs feed lead-out chains of 3.
* All three class offsets (class of wire v minus class of wire u at the crossing hop) certify,
  so a layout does not need to align classes at a crossing.
* The binding margin of the crossing is the idle-class slack, not the window: at E=1, R=1.4 it is
  +0.066 at alpha=0.03 (chains +0.23, NAND +0.14) and negative from alpha=0.04 on, where outputs
  go wrong although the window is positive. Control: a NOT chain of 6 passes at alpha 0.03, 0.04,
  0.05 (idle slack +0.23, +0.21, +0.19). So the crossing narrows the usable alpha range to about
  <= 0.03 at this E, R; the dense core eats the idle-class margin.
* The screen with the best score (off=0 seed=3, +0.533) was never embedded: its penalty printed
  as 0.000 but failed the pen < 1e-9 filter. Its window is unknown.
* Not checked: rotated/mirrored copies of the gadget, the gadget inside a larger layout (far
  field, same-class pitch to other gadgets), other alpha than the table above, rational arithmetic.
"""


def robust():
    lines = []

    def out(s):
        print(s, flush=True); lines.append(s)

    out("")
    out("robustness of the recorded gadget (off=0 seed=2, rounded coordinates):")
    w1, w2 = core_classes(BEST["off"])
    P1, P2 = np.array(BEST["P1"]), np.array(BEST["P2"])
    out("  core classes wire u " + "".join(w1) + ", wire v " + "".join(w2)
        + "; core screen min %+.3f" % core_scores(P1, P2, w1, w2).min())
    for a in (0.02, 0.03, 0.04, 0.05):
        for Lin, Lout in ((3, 3), (5, 5)):
            try:
                c = build(P1, P2, w1, w2, L_in=Lin, L_out=Lout, alpha=a)
                full_report(f"alpha={a} leads {Lin}/{Lout}", c, out)
            except (ValueError, AssertionError) as e:
                out(f"alpha={a} leads {Lin}/{Lout}: failed: {e}")
    c = build(P1, P2, w1, w2)
    out("  island list of the alpha=0.03, 3/3 design (name class x y fn input):")
    for k in range(len(c.nm)):
        fn = "src" if c.fn[k] is None else ("ID" if c.fn[k] is ID else "NOT")
        out(f"    {c.nm[k]:7s} {c.lat[k]} {c.pos[k][0]:+.3f} {c.pos[k][1]:+.3f} {fn:3s} {','.join(c.ins[k])}")
    out(NOTES)
    with open("crossover-2026-12-07.txt", "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "robust":
    robust()

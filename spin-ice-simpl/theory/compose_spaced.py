"""Spaced-out XOR from four NAND gates, every gate input a computed island.

    n = NAND(a, b)   class B, at the origin
    p = NAND(a', n)  class C, left and up;  q = NAND(b', n)  class C, right and up
    x = NAND(p, q)   class A, above both     -> x = a XOR b

Gates stand several lattice units apart. Wires n->p, n->q, p->x, q->x are found by an A*
search over the allowed hops (state: position, class, parity of NOTs); a wire keeps a
clearance to every other island, except next to its own source gate and its target gate.
Gate positions are chosen so that the target input sites lie on the hop lattice. The inputs
a, b, a', b' are fed by greedy chains from frozen sources (compose_core.chain_in).
"""
import heapq
import numpy as np
from certify_gates import new, d, report, NAND, NOT, ID, NXT, DIRS
from compose_xor import slots, reach
from compose_core import chain_in

KEY = lambda p: tuple(np.round(p, 3))


def hops(pos, cl):
    nx = NXT[cl]
    for kind in (1, 0):
        for fl in (0, 180):
            yield pos + d(DIRS[(cl, nx)][kind] + fl), nx, kind


def astar(c, src, goal, goal_cls, parity, clearance, exempt_src, exempt_goal, max_exp=200000, self_cl=1.7):
    """self_cl: distance between non-consecutive islands of the same wire; straight wires
    reach 1.73 (three-hop macros), so it cannot exceed that."""
    s0 = c.pos[c.idx[src]]
    others = [(c.nm[k], q) for k, q in enumerate(c.pos) if c.nm[k] != src]
    start = (KEY(s0), c.lat[c.idx[src]], 0)
    pq = [(np.linalg.norm(goal - s0), 0, start, ())]
    best = {start: 0}
    n_exp = 0
    while pq and n_exp < max_exp:
        f, g, (pk, cl, par), path = heapq.heappop(pq)
        n_exp += 1
        pos = np.array(pk)
        for q, nx, kind in hops(pos, cl):
            npar = par ^ (1 - kind)
            at_goal = np.linalg.norm(q - goal) < 1e-3
            own = [np.array(p) for p, _, _ in path]
            if any(np.linalg.norm(q - p) < self_cl for p in own[:-1]):
                continue
            if g == 0 and np.linalg.norm(q - s0) < 0.95:
                continue
            ok = True
            for nm, p in others:
                r = np.linalg.norm(q - p)
                lim = clearance
                if (g < 2 and nm in exempt_src) or (at_goal and nm in exempt_goal):
                    lim = 0.95
                if r < lim:
                    ok = False; break
            if not ok:
                continue
            newpath = path + ((KEY(q), nx, kind),)
            if at_goal:
                if nx == goal_cls and npar == parity:
                    return [(np.array(p), c_, k_) for p, c_, k_ in newpath]
                continue
            st = (KEY(q), nx, npar)
            if best.get(st, 1e9) <= g + 1:
                continue
            best[st] = g + 1
            heapq.heappush(pq, (g + 1 + np.linalg.norm(goal - q), g + 1, st, newpath))
    return None


def lay(c, src, path, tag):
    last = src
    for m, (p, cls, kind) in enumerate(path):
        nm = f"{tag}_{m}"
        c.add(nm, cls, p, fn=ID if kind else NOT, ins=[last]); last = nm
    return last


def pick(states, cls, parity, near, rmin):
    """lattice states of the given class and parity closest to `near`, at least rmin from it"""
    s = [np.array(p) for p, cl, par in states if cl == cls and par == parity]
    return sorted(s, key=lambda p: np.linalg.norm(p - near))


def build(spread=4.0, height=3.5, top=7.0, clearance=1.6, alpha=0.03, R=1.4, L_in=3, try_n=6):
    c = new(alpha=alpha, R=R)
    n = np.zeros(2)
    c.add("n", "B", n, fn=NAND, ins=["a", "b"])
    R_n = reach(n, "B", 9)
    gates = {}
    for nm, side in (("p", -1), ("q", +1)):
        target = np.array([side * spread, height])
        for sp in pick(R_n, "B", 0, target, 0)[:try_n]:
            g = sp + d(0) if side < 0 else sp - d(0)     # sp is then the slot p - d(0) or q + ...
            sl = slots(c, g, "C")
            if not any(np.linalg.norm(s - sp) < 1e-3 for s in sl):
                continue
            other = [s for s in sl if np.linalg.norm(s - sp) > 1e-3][0]
            gates[nm] = (g, sp, other); break
        else:
            raise SystemExit(f"no site for {nm}")
    for nm in ("p", "q"):
        g, sp, other = gates[nm]
        c.add(nm, "C", g, fn=NAND, ins=[f"{nm}in", "n"])   # names fixed below
    # x: both slots reachable from p and q with even parity
    Rp = {KEY(np.array(p)) for p, cl, par in reach(gates["p"][0], "C", 9) if cl == "C" and par == 0}
    Rq = {KEY(np.array(p)) for p, cl, par in reach(gates["q"][0], "C", 9) if cl == "C" and par == 0}
    xs = []
    for p in Rp:
        for o1, o2 in ((-d(330), -d(150)), (-d(150), -d(330))):
            X = np.array(p) - o1
            if KEY(X + o2) in Rq and X[1] > top - 2:
                xs.append((abs(X[0]) + abs(X[1] - top), X, np.array(p), X + o2))
    xs.sort(key=lambda t: t[0])
    if not xs:
        raise SystemExit("no site for x")
    _, X, sxp, sxq = xs[0]
    c.add("x", "A", X, fn=NAND, ins=["xp", "xq"])
    # wires
    w = {}
    for src, (goal, gcls, gate) in (("n", (gates["p"][1], "B", "p")), ("n", (gates["q"][1], "B", "q")),
                                    ("p", (sxp, "C", "x")), ("q", (sxq, "C", "x"))):
        ex_src = {src} | set(c.ins[c.idx[src]]) | {"n", "p", "q"} | {f"w{src}{t}_{i}" for t in "pqx" for i in (0, 1)}
        r = astar(c, src, goal, gcls, 0, clearance, ex_src, {gate})
        if r is None:
            raise SystemExit(f"no wire {src}->{gate}")
        w[(src, gate)] = lay(c, src, r, f"w{src}{gate}")
    c.ins[c.idx["p"]] = ["pin", w[("n", "p")]]
    c.ins[c.idx["q"]] = ["qin", w[("n", "q")]]
    c.ins[c.idx["x"]] = [w[("p", "x")], w[("q", "x")]]
    # inputs from frozen sources
    sa, sb = slots(c, n, "B")
    chain_in(c, sa, "A", L_in, "a", "a", n + np.array([0, 2.0]), clearance, "n")
    chain_in(c, sb, "A", L_in, "b", "b", n + np.array([0, 2.0]), clearance, "n")
    chain_in(c, gates["p"][2], "B", L_in, "pin", "a", gates["p"][0], clearance, "p")
    chain_in(c, gates["q"][2], "B", L_in, "qin", "b", gates["q"][0], clearance, "q")
    return c


if __name__ == "__main__":
    import sys
    XOR = lambda a, b: a ^ b
    for spread, height, top, cl in ((4.0, 3.5, 7.0, 1.6), (5.0, 4.0, 8.0, 1.8), (5.0, 4.0, 8.0, 2.0), (6.0, 5.0, 10.0, 2.2)):
        try:
            c = build(spread, height, top, cl)
            c.finish(cycles=14)
        except (SystemExit, AssertionError) as e:
            print(spread, height, top, cl, "layout failed:", e); sys.stdout.flush(); continue
        ok = all(c.value_after_eval({"a": A, "b": B}, "x") == XOR(A, B) for A in (0, 1) for B in (0, 1))
        report(f"spaced XOR s{spread} h{height} t{top} cl {cl} ({len(c.nm)} isl), ideal=XOR {ok}", c)
        print("   tightest:", [(k, round(float(v), 3)) for k, v in sorted(c.per_island.items(), key=lambda t: t[1])[:3]])
        sys.stdout.flush()

"""Composition test: XOR from four NAND gates, three of them reading computed islands.

    n = NAND(a, b)        class B, reads the frozen inputs a, b (class A)
    p = NAND(a', n)       class C, a' a frozen copy of a (class B)
    q = NAND(b', n)       class C, b' a frozen copy of b (class B); n fans out to p and q
    x = NAND(p, q)        class A, reads p and q through routed wires of different length

Wires are found by a breadth-first router over the allowed hops (copy or NOT per class pair),
keeping a minimum distance to every other island. Then the whole design is certified and
simulated (own code and flatspin)."""
import itertools
from collections import deque
import numpy as np
from certify_gates import new, d, report, NAND, NOT, ID, NXT, DIRS

def slots(c, gate_pos, gate_cls):
    """the two NOT-coupled input sites of a gate of class gate_cls (inputs of the previous class)"""
    prev = {"A": "C", "B": "A", "C": "B"}[gate_cls]
    phi = DIRS[(prev, gate_cls)][0]
    return [gate_pos - d(phi), gate_pos - d(phi + 180)]

def route(c, src, goal_pos, goal_cls, want_parity, clearance=1.4, max_hops=15, avoid=(), near=()):
    """hops from island src to an island at goal_pos of class goal_cls whose value is
    src (want_parity 0) or NOT src (1). Returns the list of (pos, cls, kind)."""
    s0 = c.pos[c.idx[src]]
    near = set(near) | {c.nm[k] for k, p in enumerate(c.pos) if np.linalg.norm(p - s0) < 1.05}  # direct contacts of the source
    # wire islands (names with "_") keep the full clearance; gates, sources and the target only
    # must not overlap (their tight gadget geometry is judged by the certificate)
    P = [p for k, p in enumerate(c.pos) if "_" in c.nm[k] and c.nm[k] not in avoid and c.nm[k] != src]
    PN = [p for k, p in enumerate(c.pos) if "_" not in c.nm[k] or c.nm[k] == src]
    start = (tuple(np.round(c.pos[c.idx[src]], 4)), c.lat[c.idx[src]], 0)
    q = deque([(start, [])]); seen = {start}
    while q:
        (pos, cls, par), path = q.popleft()
        if len(path) >= max_hops:
            continue
        nxt = NXT[cls]
        for kind in (1, 0):
            for flip in (0, 180):
                np_ = np.array(pos) + d(DIRS[(cls, nxt)][kind] + flip)
                key = (tuple(np.round(np_, 4)), nxt, par ^ (1 - kind))
                if key in seen:
                    continue
                seen.add(key)
                newpath = path + [(np_, nxt, kind)]
                own = [p for p, _, _ in path]
                if np.linalg.norm(np_ - goal_pos) < 1e-3:
                    if (nxt == goal_cls and key[2] == want_parity
                            and not any(np.linalg.norm(np_ - p) < clearance for p in P)
                            and not any(np.linalg.norm(np_ - p) < clearance for p in own[:-1])):
                        return newpath
                    continue
                if any(np.linalg.norm(np_ - p) < clearance for p in P):
                    continue
                if any(np.linalg.norm(np_ - p) < 0.95 for p in PN):   # src and goal gate: only no overlap
                    continue
                if any(np.linalg.norm(np_ - p) < clearance for p in own[:-1]):
                    continue
                q.append((key, newpath))
    return None

def lay(c, src, path, tag):
    last = src
    for m, (p, cls, kind) in enumerate(path):
        nm = f"{tag}{m}"
        c.add(nm, cls, p, fn=ID if kind else NOT, ins=[last]); last = nm
    return last

def build(clearance=1.7, alpha=0.03, R=1.4, out_offset=(0.0, 4.0), src_r=4.0):
    """all gate inputs are computed islands; frozen sources sit src_r away and are routed in"""
    c = new(alpha=alpha, R=R)
    n = np.zeros(2)
    sa, sb = slots(c, n, "B")
    p_pos, q_pos = n + d(180), n + d(0)
    sa1 = [s for s in slots(c, p_pos, "C") if np.linalg.norm(s - n) > 0.5][0]
    sb1 = [s for s in slots(c, q_pos, "C") if np.linalg.norm(s - n) > 0.5][0]
    x_pos = n + np.array(out_offset)
    # gates first (their inputs are wired below)
    c.add("n", "B", n, fn=NAND, ins=[]); c.add("p", "C", p_pos, fn=NAND, ins=[]); c.add("q", "C", q_pos, fn=NAND, ins=[])
    c.add("x", "A", x_pos, fn=NAND, ins=[])
    # frozen sources far below, one per use (constants may be copied freely in the reduction)
    plan = [("a", "A", sa, "n"), ("b", "A", sb, "n"), ("a1", "B", sa1, "p"), ("b1", "B", sb1, "q")]
    wires = {}
    PRV = {"A": "C", "B": "A", "C": "B"}
    for k, (nm, cls, slot, gate) in enumerate(plan):
        src = f"S{nm}"
        # sources: positions from which `slot` is reachable (backward search over the hops),
        # about src_r below the gate cluster, spread sideways per source
        back = reach_back(slot, cls, 9)
        want = slot + np.array([(k - 1.5) * 2.5, -src_r])
        cands = sorted(back, key=lambda t: np.linalg.norm(np.array(t[0]) - want))
        placed = False
        for pos0, cls0, par in cands[:40]:
            pos0 = np.array(pos0)
            if par != 0 or any(np.linalg.norm(pos0 - q) < clearance for q in c.pos):
                continue
            c.add(src, cls0, pos0, copy_of=nm[0])
            r = route(c, src, slot, cls, 0, clearance, near=(gate,))
            if r:
                wires[nm] = lay(c, src, r, f"w{nm}_"); placed = True; break
            c.nm.pop(); c.lat.pop(); c.pos.pop(); c.fn.pop(); c.ins.pop(); del c.idx[src]; c.copy.pop(src, None)
        if not placed:
            raise SystemExit(f"no route for source {nm}")
    c.ins[c.idx["n"]] = [wires["a"], wires["b"]]
    c.ins[c.idx["p"]] = [wires["a1"], "n"]
    c.ins[c.idx["q"]] = [wires["b1"], "n"]
    s1, s2 = slots(c, x_pos, "A")
    for (ga, gb) in ((s1, s2), (s2, s1)):
        rp = route(c, "p", ga, "C", 0, clearance, near=("x",))
        if rp is None:
            continue
        lp = lay(c, "p", rp, "pw_")
        rq = route(c, "q", gb, "C", 0, clearance, near=("x",))
        if rq is None:
            raise SystemExit("no route for q")
        lq = lay(c, "q", rq, "qw_")
        c.ins[c.idx["x"]] = [lp, lq]
        return c
    raise SystemExit("no route for p")

def reach(pos, cls, hops):
    front = {(tuple(np.round(pos, 3)), cls, 0)}; allst = set(front)
    for _ in range(hops):
        nf = set()
        for p, c, par in front:
            n = NXT[c]
            for kind in (1, 0):
                for fl in (0, 180):
                    nf.add((tuple(np.round(np.array(p) + d(DIRS[(c, n)][kind] + fl), 3)), n, par ^ (1 - kind)))
        front = nf - allst; allst |= nf
    return allst

def reach_back(pos, cls, hops):
    """states (position, class, parity) from which an island at pos of class cls is reachable"""
    PRV = {"A": "C", "B": "A", "C": "B"}
    front = {(tuple(np.round(pos, 3)), cls, 0)}; allst = set(front)
    for _ in range(hops):
        nf = set()
        for p, c, par in front:
            pc = PRV[c]
            for kind in (1, 0):
                for fl in (0, 180):
                    nf.add((tuple(np.round(np.array(p) - d(DIRS[(pc, c)][kind] + fl), 3)), pc, par ^ (1 - kind)))
        front = nf - allst; allst |= nf
    return allst

def candidates(ymin, ymax, hops=9):
    """output-gate positions whose two input slots are reachable from p and q by copies"""
    Cp = {p for p, c, par in reach(d(180), "C", hops) if c == "C" and par == 0}
    Cq = {p for p, c, par in reach(d(0), "C", hops) if c == "C" and par == 0}
    o1, o2 = -d(330), -d(150)
    out = set()
    for p in Cp:
        for a, b in ((o1, o2), (o2, o1)):
            X = np.array(p) - a
            if tuple(np.round(X + b, 3)) in Cq and ymin <= X[1] <= ymax:
                out.add(tuple(np.round(X, 3)))
    return sorted(out, key=lambda t: (abs(t[0]), t[1]))

if __name__ == "__main__":
    XOR = lambda a, b: a ^ b
    done = 0
    for X in candidates(3.0, 5.5):
        for clearance in (1.7, 1.4):
            try:
                c = build(clearance=clearance, out_offset=X)
                c.finish(cycles=12)
            except (SystemExit, AssertionError) as e:
                continue
            assert sorted(c.inputs) == ["a", "b"], c.inputs
            assert all(c.value_after_eval({"a": A, "b": B}, "x") == XOR(A, B) for A in (0, 1) for B in (0, 1))
            report(f"XOR out {X} clear {clearance} ({len(c.nm)} isl)", c)
            done += 1
            break
        if done >= 4:
            break
    print("layouts certified/tried:", done)

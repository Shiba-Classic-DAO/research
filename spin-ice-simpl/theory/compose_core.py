"""Composition test: the core of an XOR with computed inputs and outputs.

    n = NAND(a, b)      class B
    p = NAND(a', n)     class C   (reads the computed n)
    q = NAND(b', n)     class C   (reads the computed n; n fans out to p and q)

Every gate input is a computed island at the end of a NOT/copy chain that runs outward from the
gate to a frozen source L hops away; p and q are read out by chains that run outward as well.
So every island near a gate is computed and gets reset by the clock, as in a real layout. The
chains are built greedily: each hop takes, among the four allowed directions, the one farthest
from the gate cluster that keeps the clearance to all islands placed so far.

The design is certified (any flip order) and simulated (own code and flatspin) for all inputs.
"""
import numpy as np
from certify_gates import new, d, report, NAND, NOT, ID, NXT, DIRS
from compose_xor import slots

PRV = {"A": "C", "B": "A", "C": "B"}


def far_enough(c, pos, clearance, skip=()):
    return all(np.linalg.norm(pos - q) >= clearance for k, q in enumerate(c.pos) if c.nm[k] not in skip)


def chain_in(c, slot, cls, L, tag, source_of, center, clearance, gate):
    """islands from a frozen source to `slot` (class cls), built backwards from the slot"""
    path = [(np.array(slot), cls)]
    kinds = []
    for _ in range(L):
        pos, cl = path[-1]
        pc = PRV[cl]
        best = None
        for kind in (0, 1):
            for fl in (0, 180):
                q = pos - d(DIRS[(pc, cl)][kind] + fl)
                skip = (gate,) if len(path) == 1 else ()
                if not far_enough(c, q, clearance, skip):
                    continue
                if any(np.linalg.norm(q - p0) < clearance for p0, _ in path[:-1]):
                    continue
                score = np.linalg.norm(q - center)
                if best is None or score > best[0]:
                    best = (score, q, kind)
        if best is None:
            raise SystemExit(f"chain {tag} blocked")
        path.append((best[1], pc)); kinds.append(best[2])
    # path[-1] is the source; kinds[i] is the hop from path[i+1] to path[i]
    src = f"S{tag}"
    c.add(src, path[-1][1], path[-1][0], copy_of=source_of)
    last = src
    for i in range(L - 1, -1, -1):
        pos, cl = path[i]
        nm = f"{tag}_{L - 1 - i}" if i > 0 else tag
        c.add(nm, cl, pos, fn=ID if kinds[i] else NOT, ins=[last])
        last = nm
    return last


def chain_out(c, src, L, tag, center, clearance):
    last = src
    for m in range(L):
        k = c.idx[last]; cl = c.lat[k]; nx = NXT[cl]
        best = None
        for kind in (0, 1):
            for fl in (0, 180):
                q = c.pos[k] + d(DIRS[(cl, nx)][kind] + fl)
                if not far_enough(c, q, clearance if m else 0.95, skip=(last,)):
                    continue
                score = np.linalg.norm(q - center)
                if best is None or score > best[0]:
                    best = (score, q, kind)
        if best is None:
            raise SystemExit(f"chain {tag} blocked")
        nm = f"{tag}_{m}"
        c.add(nm, nx, best[1], fn=ID if best[2] else NOT, ins=[last])
        last = nm
    return last


def build(L_in=4, L_out=4, clearance=1.7, alpha=0.03, R=1.4):
    c = new(alpha=alpha, R=R)
    n = np.zeros(2)
    p_pos, q_pos = d(180), d(0)
    c.add("n", "B", n, fn=NAND, ins=["a", "b"])
    c.add("p", "C", p_pos, fn=NAND, ins=["a1", "n"])
    c.add("q", "C", q_pos, fn=NAND, ins=["b1", "n"])
    sa, sb = slots(c, n, "B")
    sa1 = [s for s in slots(c, p_pos, "C") if np.linalg.norm(s - n) > 0.5][0]
    sb1 = [s for s in slots(c, q_pos, "C") if np.linalg.norm(s - n) > 0.5][0]
    center = np.zeros(2)
    # the input islands sit in their slots; everything before them runs outward
    for nm, cls, slot, gate, src in (("a", "A", sa, "n", "a"), ("b", "A", sb, "n", "b"),
                                     ("a1", "B", sa1, "p", "a"), ("b1", "B", sb1, "q", "b")):
        chain_in(c, slot, cls, L_in, nm, src, center, clearance, gate)
    chain_out(c, "p", L_out, "po", center, clearance)
    chain_out(c, "q", L_out, "qo", center, clearance)
    # the gates were added before their inputs: re-order is not needed, ideal_trace sorts by class
    return c


if __name__ == "__main__":
    for L_in, L_out, cl in ((4, 4, 1.4), (4, 4, 1.7)):
        try:
            c = build(L_in, L_out, cl)
            c.finish(cycles=8)
        except (SystemExit, AssertionError) as e:
            print(L_in, L_out, cl, "layout failed:", e)
            continue
        report(f"XOR core, in {L_in} out {L_out} cl {cl} ({len(c.nm)} isl)", c)
        bad = sorted(c.per_island.items(), key=lambda t: t[1])[:3]
        print("   tightest:", [(k, round(float(v), 3)) for k, v in bad])

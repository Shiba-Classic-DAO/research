"""Spaced-out XOR from four NAND gates, wires built from straight three-hop macros.

    n = NAND(a, b)   class B, at the origin
    p = NAND(a', n)  class C, left;   q = NAND(b', n)  class C, right
    x = NAND(p, q)   class A, above   -> x = a XOR b

A three-hop macro returns to its class and is straight: length 1 + sqrt(3), twelve of them per
class (one every 30 degrees; even multiples of 30 are copies, odd multiples NOT), minimum
distance between non-consecutive islands 1.73. A wire is

    gate -> one reader hop -> k macros -> 0..2 single hops into the target slot

Wires are not routed to fixed targets. They are enumerated forward (depth-first, pruned by
clearance) and the target gate is placed where a wire lands with the right class and parity.
Candidates for p and q are taken from the n wires; x is placed by a meet in the middle: an
endpoint of a p wire and one of a q wire must be the two input slots of one A gate.

Clearance (audit()): two islands closer than `cl` are allowed only if they share a gate as
"core" islands: the gate, its input islands, its readers, the last island of a wire into it.
The island after a reader and the island before an input island keep `cl` (and GATE_CL) from
the gate too: they are in the gate's predecessor resp. successor class and feed back on it at
distance 1. Non-consecutive islands of the same wire keep 1.7.

Inputs: a and b come from frozen sources L_n hops away (L_n = 3 gave the larger window,
L_n = 1 works too); a' and b' come through parity-correct chains (chain_in_par; compose_core.chain_in
ignores the NOT parity of the chain), placed last.

Readers (measured, see reader_conflicts()): a gate's reader always sits at distance 1 from one
of the gate's input islands and acts on it like a second input carrying the gate's previous
value. For the C gates p and q the reader is put next to the a'/b' chain island, never next to
the n-wire island (the n wire starts with a NOT reader, so its end always shows a transient
1 before the signal arrives, and the stale reader then cancels its true input). Chain kinds are
chosen so that the ideal traces show no off-side conflict. x has no reader (out_chain=0).
"""
import itertools
import sys
import numpy as np
from certify_gates import new, d, report, NAND, NOT, ID, NXT, DIRS
from compose_xor import slots
from compose_core import chain_out

KEY = lambda p: tuple(np.round(p, 3))
SELF_CL = 1.7
GATE_CL = 1.7    # wire islands (other than the reader and the slot island) to their own gates
PHI = {"C": DIRS[("B", "C")][0], "A": DIRS[("C", "A")][0], "B": DIRS[("A", "B")][0]}  # slot axis per gate class


def macros(cls):
    """the twelve straight 3-hop macros from class cls: list of (hops, parity); hops = [(vec, kind)]"""
    out = []
    for ch in itertools.product([(k, f) for k in (1, 0) for f in (0, 180)], repeat=3):
        cl, v, par, hops = cls, np.zeros(2), 0, []
        for k, f in ch:
            nx = NXT[cl]
            step = d(DIRS[(cl, nx)][k] + f)
            hops.append((step, k)); v = v + step; par ^= 1 - k; cl = nx
        if np.linalg.norm(v) > 2.7:
            out.append((hops, par))
    assert len(out) == 12
    return out


MAC = {c: macros(c) for c in "ABC"}


def single(cls):
    nx = NXT[cls]
    return [(d(DIRS[(cls, nx)][k] + f), k) for k in (1, 0) for f in (0, 180)]


def wires_from(ctx, s0, cls0, readers, kmax, goal_cls, cl, src_cluster):
    """enumerate wires from a gate at s0 (class cls0). ctx: list of (name, pos) already placed or
    reserved. Islands keep `cl` to ctx, except the reader to the names in src_cluster
    (>= 0.95), and GATE_CL to the source gate. Returns [(islands [(pos, cls, kind)], parity relative to the gate)]."""
    names = [nm for nm, _ in ctx]
    P = np.array([p for _, p in ctx])
    exempt = np.array([nm in src_cluster for nm in names])

    def ok(q, own, idx):
        if len(own) > 1 and np.linalg.norm(q - own[0]) < GATE_CL:
            return False
        for p in own[:-1]:
            if np.linalg.norm(q - p) < SELF_CL:
                return False
        r = np.linalg.norm(P - q, axis=1)
        bad = r < cl
        if idx <= 1:
            bad &= ~(exempt & (r >= 0.95))
        return not bad.any()

    res = []

    def tails(isl, own, par):
        cls = isl[-1][1]
        if cls == goal_cls:
            res.append((isl, par))
        for v1, k1 in single(cls):
            q1 = own[-1] + v1; c1 = NXT[cls]
            if not ok(q1, own, len(own)):
                continue
            if c1 == goal_cls:
                res.append((isl + [(q1, c1, k1)], par ^ (1 - k1)))
            for v2, k2 in single(c1):
                q2 = q1 + v2; c2 = NXT[c1]
                if c2 == goal_cls and ok(q2, own + [q1], len(own) + 1):
                    res.append((isl + [(q1, c1, k1), (q2, c2, k2)], par ^ (1 - k1) ^ (1 - k2)))

    def dfs(isl, own, par, kleft):
        tails(isl, own, par)
        if kleft == 0:
            return
        cls = isl[-1][1]
        for hops, mpar in MAC[cls]:
            new_isl, new_own, c, pos, good = list(isl), list(own), cls, own[-1], True
            for vec, k in hops:
                pos = pos + vec; c = NXT[c]
                if not ok(pos, new_own, len(new_own)):
                    good = False; break
                new_isl.append((pos, c, k)); new_own.append(pos)
            if good:
                dfs(new_isl, new_own, par ^ mpar, kleft - 1)

    for rv, rk in readers:
        r0 = s0 + rv
        if ok(r0, [s0], 1):
            dfs([(r0, NXT[cls0], rk)], [s0, r0], 1 - rk, kmax)
    return res


def readers(cls, kinds=(0, 1)):
    nx = NXT[cls]
    return [(d(DIRS[(cls, nx)][k] + f), k) for k in kinds for f in (0, 180)]


def wire_monotone(isl, cycles=14):
    """ideal values along a wire whose source holds a constant value from the first cycle on
    (all islands start at 0): is the last island non-decreasing for both source values?"""
    for v in (0, 1):
        val = [0] * len(isl)
        seq = []
        for _ in range(cycles):
            for cls in "ABC":
                for m, (p, cl_, kind) in enumerate(isl):
                    if cl_ == cls:
                        prev = v if m == 0 else val[m - 1]
                        val[m] = prev if kind else 1 - prev
                if isl[-1][1] == cls:
                    seq.append(val[-1])
        if any(x > y for x, y in zip(seq, seq[1:])):
            return False
    return True


def gate_candidates(ctx, s0, side, kmax, cl, src_cluster, target, slot_sign, monotone_wire=False):
    """n -> p (side -1, reader n+d(180)) or n -> q (side +1, reader n+d(0)): the wire ends in
    the slot g + slot_sign*d(0) of a C gate g"""
    rv = d(PHI["C"] + (180 if side < 0 else 0))          # NOT reader n+d(180) / n+d(0)
    return gate_candidates_from(ctx, s0, "B", [(rv, 0)], kmax, cl, src_cluster, target, slot_sign, 0,
                                monotone_wire)


def gate_candidates_from(ctx, s0, cls0, rds, kmax, cl, src_cluster, target, slot_sign, par0,
                         monotone_wire=False):
    """wires from the island s0 (class cls0; its value has parity par0 relative to n) into the
    slot g + slot_sign*d(0) of a C gate g, carrying the value of n"""
    out = []
    P = np.array([p for _, p in ctx])
    for isl, par in wires_from(ctx, s0, cls0, rds, kmax, "B", cl, src_cluster):
        if par ^ par0 != 0:
            continue
        e = isl[-1][0]
        g = e - slot_sign * d(PHI["C"])
        other = 2 * g - e
        pts = [p for p, _, _ in isl]
        if np.min(np.linalg.norm(P - g, axis=1)) < cl or np.min(np.linalg.norm(P - other, axis=1)) < cl:
            continue
        if any(np.linalg.norm(p - g) < max(cl, GATE_CL) for p in pts[:-1]) or any(np.linalg.norm(p - other) < cl for p in pts[:-1]):
            continue
        if any(np.linalg.norm(p - g) < 0.95 for p in pts):
            continue
        if monotone_wire and not wire_monotone(isl):
            continue
        out.append((np.linalg.norm(g - target) + 0.05 * len(isl), g, isl, other))
    out.sort(key=lambda t: t[0])
    # keep distinct gate sites
    seen, keep = set(), []
    for t in out:
        if KEY(t[1]) not in seen:
            seen.add(KEY(t[1])); keep.append(t)
    return keep


PRV = {"A": "C", "B": "A", "C": "B"}


def chain_in_par(c, slot, cls, L, tag, source_of, center, clearance, gate, avoid=(), pattern=None):
    """compose_core.chain_in with parity: the slot island carries the value of the source
    (an even number of NOT hops). Depth-first over the backward hops, farthest from `center`
    first; same clearance rules as chain_in."""
    def far(q, skip):
        return (all(np.linalg.norm(q - p) >= clearance for k, p in enumerate(c.pos) if c.nm[k] not in skip)
                and all(np.linalg.norm(q - p) >= clearance for p in avoid))

    def search(path, kinds, allowed):
        if len(kinds) == L:
            return (path, kinds) if sum(1 - k for k in kinds) % 2 == 0 else None
        pos, cl = path[-1]
        pc = PRV[cl]
        opts = []
        for kind in (allowed if pattern is None else (pattern[len(kinds)],)):
            for fl in (0, 180):
                q = pos - d(DIRS[(pc, cl)][kind] + fl)
                if not far(q, ()):
                    continue
                if any(np.linalg.norm(q - p0) < clearance for p0, _ in path[:-1]):
                    continue
                opts.append((-np.linalg.norm(q - center), q, kind))
        for _, q, kind in sorted(opts, key=lambda t: t[0]):
            r = search(path + [(q, pc)], kinds + [kind], allowed)
            if r:
                return r
        return None

    # copies only first: a copy chain from a frozen source rises monotonically (0, then the
    # value) in the ideal trace; NOT hops give transient 1s
    r = search([(np.array(slot), cls)], [], (1,)) or search([(np.array(slot), cls)], [], (0, 1))
    if r is None:
        raise SystemExit(f"chain {tag} blocked")
    path, kinds = r
    src = f"S{tag}"
    c.add(src, path[-1][1], path[-1][0], copy_of=source_of)
    last = src
    for i in range(L - 1, -1, -1):
        pos, cl = path[i]
        nm = f"{tag}_{L - 1 - i}" if i > 0 else tag
        c.add(nm, cl, pos, fn=ID if kinds[i] else NOT, ins=[last])
        last = nm
    return last


def input_chains(c, near, L_in, cl):
    """gate n at the origin and the chains into its inputs a, b; placed first, so that the
    wires of n route around them"""
    n = np.zeros(2)
    c.add("n", "B", n, fn=NAND, ins=["a", "b"])
    near["n"] = ({"n"}, set())
    sa, sb = slots(c, n, "B")
    for slot, tag in ((sa, "a"), (sb, "b")):
        n0 = len(c.nm)
        # keep the chain clear of the two readers of n (n +- d(0)), placed later
        chain_in_par(c, slot, "A", L_in, tag, tag, n, cl, "n", avoid=(n + d(0), n - d(0)))
        for nm in c.nm[n0:]:
            near[nm] = ({"n"} if nm == tag else set(), set())


def lay(c, src, isl, tag):
    last = src
    for m, (p, cls, kind) in enumerate(isl):
        nm = f"{tag}_{m}"
        c.add(nm, cls, p, fn=ID if kind else NOT, ins=[last]); last = nm
    return last


def assemble(pc, qc, isl_p, isl_q, X, alpha, R, L_in, cl, out_chain, L_n, pats=(None, None), trunk=None):
    c = new(alpha=alpha, R=R)
    n = np.zeros(2)
    near = {}
    input_chains(c, near, L_n, cl)
    src = "n"
    if trunk:   # one reader of n, fan-out at the end F of the trunk
        src = lay(c, "n", trunk, "wn")
        wire_near(near, "wn", len(trunk), "n", src)
    for nm, (score, g, isl, other) in (("p", pc), ("q", qc)):
        last = lay(c, src, isl, f"wn{nm}")
        c.add(nm, "C", g, fn=NAND, ins=[f"{nm}in", last])
        near[nm] = ({nm}, set())
        wire_near(near, f"wn{nm}", len(isl), src, nm)
    lp = lay(c, "p", isl_p, "wpx"); lq = lay(c, "q", isl_q, "wqx")
    c.add("x", "A", X, fn=NAND, ins=[lp, lq]); near["x"] = ({"x"}, set())
    for tag, isl, src in (("wpx", isl_p, "p"), ("wqx", isl_q, "q")):
        wire_near(near, tag, len(isl), src, "x")
    center = np.mean(np.array(c.pos), axis=0)
    for slot, cls, tag, srcnm, ctr, gate, pat in ((pc[3], "B", "pin", "a", pc[1] + d(0), "p", pats[0]),
                                                  (qc[3], "B", "qin", "b", qc[1] - d(0), "q", pats[1])):
        n0 = len(c.nm)
        chain_in_par(c, slot, cls, L_in, tag, srcnm, ctr, cl, gate, pattern=pat)
        for nm in c.nm[n0:]:
            near[nm] = ({gate} if nm == tag else set(), set())
    if out_chain:
        n0 = len(c.nm)
        chain_out(c, "x", out_chain, "xo", center, cl)
        for m, nm in enumerate(c.nm[n0:]):
            near[nm] = ({"x"} if m == 0 else set(), set())
    c.near = near
    return c


def wire_near(near, tag, L, src, tgt):
    """core (may sit close to other core islands of the gate): the reader and the last island;
    gate-only (may sit close to the gate itself): the second and the second-to-last island"""
    for m in range(L):
        core, g = set(), set()
        if m == 0: core.add(src)
        if m == L - 1: core.add(tgt)
        near[f"{tag}_{m}"] = (core, g)


def reader_conflicts(c, cycles):
    """A reader of a gate sits next to one input island of that gate (the lattice leaves no other
    place) and acts on it like a second input carrying the gate's value of one step before. When
    that input island must stay 0 while the reader pushes it up, its true input is cancelled:
    the off side of the window closes (measured: window -0.0035). The on side suffers the
    same way and is inherent (as in compose_nand). Count the off-side conflicts in the ideal
    traces: input island 0 after its evaluation while J * (reader spin) > 0."""
    c.finish(cycles=cycles)
    P = np.array(c.pos)
    pairs = []
    for g, ins in enumerate(c.ins):
        if c.fn[g] is None:
            continue
        for r in range(len(c.nm)):
            if c.ins[r] == [c.nm[g]]:
                for s in ins:
                    if np.linalg.norm(P[r] - P[c.idx[s]]) < 1.05:
                        pairs.append((c.idx[s], r))
    bad = 0
    for A in (0, 1):
        for B in (0, 1):
            tr = c.ideal_trace({"a": A, "b": B})
            init = c.initial(tr)
            for s, r in pairs:
                for t, (l, h) in enumerate(c.steps):
                    if l == c.lat[s] and h > 0 and tr[t][s] == 0:
                        rv = (tr[t - 1] if t else init)[r]
                        if c.J[s, r] * (2 * rv - 1) > 0:
                            bad += 1
    return bad


def wire_of(nm):
    return nm.rsplit("_", 1)[0] if nm.startswith("w") else None


def audit(c, cl):
    """smallest distance between two islands that share no gate (and are not of the same wire),
    and the smallest distance between non-consecutive islands of one wire"""
    n = len(c.nm); P = np.array(c.pos)
    worst, worst_self, pair = np.inf, np.inf, None
    for i in range(n):
        for j in range(i):
            r = np.linalg.norm(P[i] - P[j])
            a, b = c.nm[i], c.nm[j]
            (ca, ga), (cb, gb) = c.near[a], c.near[b]
            if ca & cb or a in cb | gb or b in ca | ga:
                continue
            if b in c.ins[i] or a in c.ins[j]:
                continue
            wa, wb = wire_of(a), wire_of(b)
            if wa and wa == wb:
                worst_self = min(worst_self, r); continue
            if r < worst:
                worst, pair = r, (a, b)
    return worst, worst_self, pair


def build(target_p=(-5.0, 3.0), x_target=(0.0, 8.0), cl=1.7, kmax=3, kmax_x=3, alpha=0.03, R=1.4,
          L_in=3, L_n=1, out_chain=0, n_side=8, verbose=False, skip=0, reader_any=False, cycles=14,
          slot_p=-1, slot_q=-1, mono=True, max_conflicts=0, gate_cl=1.7, fan=False, kmax_t=1, n_trunk=8):
    """fan=False: n has two readers (n +- d(0)), one wire to p, one to q.
    fan=True: n has one reader; a trunk of kmax_t macros ends in an island F with two readers,
    one branch to p, one to q (n then has only one second-neighbour feedback island)."""
    global GATE_CL
    GATE_CL = gate_cl
    n = np.zeros(2)
    c0 = new(alpha=alpha, R=R)
    input_chains(c0, {}, L_n, cl)
    base = list(zip(c0.nm, c0.pos))
    src_n = {"n", "a", "b"}
    kw = dict(x_target=x_target, cl=cl, kmax_x=kmax_x, alpha=alpha, R=R, L_in=L_in, L_n=L_n,
              out_chain=out_chain, verbose=verbose, skip=skip, reader_any=reader_any, cycles=cycles,
              mono=mono, max_conflicts=max_conflicts)
    tgt = {"p": np.array([-abs(target_p[0]), target_p[1]]), "q": np.array([abs(target_p[0]), target_p[1]])}
    if not fan:
        cand = {}
        for nm, side, sl in (("p", -1, slot_p), ("q", +1, slot_q)):
            cand[nm] = gate_candidates(base, n, side, kmax, cl, src_n, tgt[nm], sl)[:n_side]
            if verbose:
                print(f"  {nm}: {len(cand[nm])} sites, best {np.round(cand[nm][0][1], 3) if cand[nm] else None}")
        return place_rest(base, cand, None, **kw)
    trunks = []
    for rv in (d(0), d(180)):
        for isl, par in wires_from(base, n, "B", [(rv, 0)], kmax_t, "C", cl, src_n):
            if 3 * 1 <= len(isl) - 1:      # at least one macro after the reader
                F = isl[-1][0]
                trunks.append((abs(F[0]) + abs(F[1] - target_p[1]), isl, par))
    trunks.sort(key=lambda t: t[0])
    if verbose:
        print(f"  {len(trunks)} trunks")
    pairs = [((d(60), 1), (d(240), 1)), ((d(240), 1), (d(60), 1)),
             ((d(150), 0), (d(330), 0)), ((d(330), 0), (d(150), 0))]
    for _, trunk, par_t in trunks[:n_trunk]:
        F = trunk[-1][0]
        base2 = base + [(f"t{k}", p) for k, (p, _, _) in enumerate(trunk)]
        for rp, rq in pairs:
            cand = {}
            for nm, rd, sl in (("p", rp, slot_p), ("q", rq, slot_q)):
                # like n's readers next to a and b, one reader of F sits next to the trunk island
                # before F (the lattice leaves no other place)
                cand[nm] = gate_candidates_from(base2[:-1], F, "C", [rd], kmax, cl, {f"t{len(trunk) - 2}"},
                                                tgt[nm], sl, par_t)[:n_side]
            if not cand["p"] or not cand["q"]:
                continue
            if verbose:
                print(f"  trunk to {np.round(F, 3)} ({len(trunk)} isl), readers {np.round(rp[0], 2)} / "
                      f"{np.round(rq[0], 2)}: {len(cand['p'])} p sites, {len(cand['q'])} q sites")
            try:
                return place_rest(base2, cand, trunk, **kw)
            except SystemExit as e:
                if verbose:
                    print("   ", e)
    raise SystemExit("no fan-out layout")


def place_rest(base, cand, trunk, x_target, cl, kmax_x, alpha, R, L_in, L_n, out_chain, verbose, skip,
               reader_any, cycles, mono, max_conflicts):
    n = np.zeros(2)
    # x wire ends per gate candidate (context: n, its inputs, the own n wire, the gate, its other slot)
    ends = {}
    for nm in ("p", "q"):
        ends[nm] = []
        for score, g, isl, other in cand[nm]:
            ctx = base + [(f"w{k}", p) for k, (p, _, _) in enumerate(isl)] + [(nm, g), ("oth", other)]
            src = {nm, "oth", f"w{len(isl) - 1}", f"w{len(isl) - 2}"}
            rd = [(v, k) for v, k in readers("C")
                  if reader_any or abs(np.linalg.norm(g + v - other) - 1) < 1e-6]
            es = [i for i, par in wires_from(ctx, g, "C", rd, kmax_x, "C", cl, src) if par == 0]
            ends[nm].append(es)
    combos = []
    for ip, pc in enumerate(cand["p"]):
        for iq, qc in enumerate(cand["q"]):
            # the two n wires against each other (they share n only at their readers)
            ok = all(np.linalg.norm(a[0] - b[0]) >= cl for a in pc[2][2:] for b in qc[2])
            ok = ok and all(np.linalg.norm(a[0] - b[0]) >= cl for a in pc[2][:2] for b in qc[2][2:])
            ok = ok and np.linalg.norm(pc[1] - qc[1]) >= 2 * cl
            if not ok:
                continue
            idx_q = {}
            for isl in ends["q"][iq]:
                idx_q.setdefault(KEY(isl[-1][0]), []).append(isl)
            for isl_p in ends["p"][ip]:
                ep = isl_p[-1][0]
                for sgn in (+1, -1):
                    X = ep - sgn * d(PHI["A"])
                    for isl_q in idx_q.get(KEY(X - sgn * d(PHI["A"])), []):
                        L = len(pc[2]) + len(qc[2]) + len(isl_p) + len(isl_q)
                        combos.append((np.linalg.norm(X - np.array(x_target)) + pc[0] + qc[0] + 0.03 * L,
                                       ip, iq, isl_p, isl_q, X))
    combos.sort(key=lambda t: t[0])
    if verbose:
        print(f"  {len(combos)} (p, q, x) combinations")
    found = 0
    pats = [None] + [p for p in itertools.product((0, 1), repeat=L_in) if sum(1 - k for k in p) % 2 == 0]
    for sc, ip, iq, isl_p, isl_q, X in combos:
        best_c, best_bad = None, None
        for pp in pats:
            for pq in pats:
                try:
                    c = assemble(cand["p"][ip], cand["q"][iq], isl_p, isl_q, X, alpha, R, L_in, cl,
                                 out_chain, L_n, (pp, pq), trunk)
                except (SystemExit, AssertionError):
                    continue
                worst, worst_self, pair = audit(c, cl)
                if worst < cl or worst_self < SELF_CL:
                    continue
                bad = reader_conflicts(c, cycles) if mono else 0
                if best_bad is None or bad < best_bad:
                    best_c, best_bad, best_audit = c, bad, (worst, worst_self, pair)
                if bad == 0:
                    break
            if best_bad == 0:
                break
        if best_c is None or (mono and best_bad > max_conflicts):
            continue
        c = best_c; worst, worst_self, pair = best_audit
        if any(np.linalg.norm(p - X) < GATE_CL for p, _, _ in isl_p[:-1] + isl_q[:-1]):
            continue
        if found < skip:
            found += 1; continue
        if verbose:
            print(f"  p {np.round(cand['p'][ip][1], 3)} q {np.round(cand['q'][iq][1], 3)} x {np.round(X, 3)}; "
                  f"wires n->p {len(cand['p'][ip][2])}, n->q {len(cand['q'][iq][2])}, p->x {len(isl_p)}, q->x {len(isl_q)}; "
                  f"audit: min foreign distance {worst:.3f} {pair}, min self {worst_self:.3f}; "
                  f"reader conflicts {best_bad}")
        return c
    raise SystemExit("no layout passes the audit")


def tight(c, k=4):
    return [(nm, round(float(v), 4)) for nm, v in sorted(c.per_island.items(), key=lambda t: t[1])[:k]]


if __name__ == "__main__":
    XOR = lambda a, b: a ^ b
    configs = [dict(cl=1.7, kmax_x=4, L_n=3),
               dict(cl=1.7, kmax_x=4, L_n=1),
               dict(cl=1.7, kmax_x=4, L_n=1, skip=1),
               dict(cl=1.7, kmax_x=4, out_chain=3),                         # x read out: none found
               dict(cl=1.7, kmax_x=4, out_chain=3, max_conflicts=10 ** 6)]  # filter off: fails
    for cfg in configs:
        print("config", cfg); sys.stdout.flush()
        try:
            c = build(verbose=True, **cfg)
            c.finish(cycles=14)
        except (SystemExit, AssertionError) as e:
            print("  layout failed:", e); sys.stdout.flush(); continue
        assert sorted(c.inputs) == ["a", "b"], c.inputs
        ok = all(c.value_after_eval({"a": A, "b": B}, "x") == XOR(A, B) for A in (0, 1) for B in (0, 1))
        report(f"macro XOR ({len(c.nm)} isl, dmin {c.dmin:.3f}), ideal x = XOR: {ok}", c)
        print("   tightest:", tight(c, 6)); sys.stdout.flush()

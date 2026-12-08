"""A composed circuit with an internal fan-out AND the native crossing of crossover.py.

Design 1 (readout):
    n = NAND(a, b)      class B, inputs by copy chains from frozen sources a, b
    p = NAND(a', n)     class C, reads n through one reader of n    }  fan-out: n has two
    q = NAND(b', n)     class C, reads n through the other reader   }  readers, two gates
    the wire of p enters the u port of the crossing, the wire of q its v port; both crossing
    outputs (uout2, vout2) are read out by lattice wires.
Design 2 (xor): the same, closed by x = NAND(p, q) behind the crossing -> x = a XOR b.

a' and b' are frozen copies of a and b. The 4-NAND XOR is planar; the crossing is not forced by
the topology. It is placed on purpose so that two COMPUTED signals (p and q differ for a != b)
pass through it inside a layout.

THE CROSSING IS OFF-LATTICE. Its core (crossover.BEST) came from a continuous search, so its
ports (Su, Sv, uout2, vout2) lie on different cosets of the hop lattice. Each port is joined to
a lattice wire by an ADAPTER: lattice end E, one free island Y (class after E), then the port.
Y is chosen on a grid (hops 0.85 .. 1.3, distance >= 1.7 to all other islands) to maximise the
smaller adapter coupling; the function of each adapter hop (copy / NOT) follows the sign of
its coupling, as in crossover.build. Every adapter is reported with its two couplings.

The gadget is re-added island by island (Su and Sv dropped, the 20 islands uin0 .. uout2,
vin0 .. vout2 with their recorded functions), translated by t (grid search).

Checks per layout: compose_macro.audit (the gadget counted as one core), rule (G) (gates only in
B or C, readers from compose_buffer.reader_rule), rule (E) (compose_buffer.race_events: no fall
of an input against its reader), the crossing count of the two signal polylines, the float
certificate, own simulation and flatspin for all inputs, the exact re-check
(certify_exact.ExactCert, dyadic coordinates), and a per-island table of the crossing.

The literal inputs pin, qin of p and q sit next to the (G) reader of their gate (0.0375).
Three variants of how the literal reaches that slot:
  strict   the hop into the slot must be the strong copy hop (0.0525) and
           compose_buffer.rule_ok(..., "strong") must hold. strong_slot_geometry() shows why no
           layout exists: the source of that hop lies 1.414 from the reader (clearance 1.7).
  relaxed  compose_buffer.chain_in chooses the chain; the hop into the slot is a NOT hop of
           0.0375, equal to the reader (filter: rule (E) only).
  frozen   pin, qin are frozen copies of a, b placed at the slot itself (no chain).
Design 2 runs strict and relaxed (capped); the first XOR layout that rule (E) rejected is
evaluated as a control.

Run from theory/:  python compose_fanout.py   (writes compose-fanout-2026-12-08.txt, fanout-xor.png)
"""
import itertools
import sys
import time

import numpy as np
from scipy.spatial import cKDTree

from certify_gates import d, NAND, NOT, ID, NXT, ANG, DIRS, flatspin_final
from compose_xor import slots
from compose_macro import single, KEY, audit, tight, PRV, PHI, gate_candidates
from compose_buffer import (new, chain_in, wires_dir, reader_rule, all_readers, traces, race_events,
                            rule_check, reader_sides, exact_check, eval_seqs, true_input_J, rule_ok)
import crossover
from crossover import BEST, core_classes, Jpair, seg_cross

ALPHA, E, R = 0.03, 1.0, 1.4
OUT = "compose-fanout-2026-12-08.txt"


# ---------------------------------------------------------------- the gadget

def gadget(P1=None, P2=None):
    """the 22-island crossing of crossover.build(BEST) without its two frozen sources:
    list of dicts (name, lat, pos, fn, ins) in the gadget frame, plus the source positions"""
    w1, w2 = core_classes(BEST["off"])
    P1 = np.array(BEST["P1"]) if P1 is None else P1
    P2 = np.array(BEST["P2"]) if P2 is None else P2
    g = crossover.build(P1, P2, w1, w2)
    isl = []
    for k, nm in enumerate(g.nm):
        if nm in ("Su", "Sv"):
            continue
        isl.append(dict(name="X" + nm, lat=g.lat[k], pos=np.array(g.pos[k]), fn=g.fn[k],
                        ins=["X" + x if x not in ("Su", "Sv") else x for x in g.ins[k]]))
    return isl, np.array(g.pos[g.idx["Su"]]), np.array(g.pos[g.idx["Sv"]])


def gadget_parity(isl, first, last):
    """number of NOT hops (mod 2) from the port island to `last` along one wire of the gadget"""
    by = {x["name"]: x for x in isl}
    par, nm = 0, last
    while True:
        x = by[nm]
        par ^= 1 if x["fn"] is NOT else 0
        if nm == first:
            return par
        nm = x["ins"][0]


# ---------------------------------------------------------------- helpers

def mind(A, B):
    A = np.atleast_2d(np.asarray(A, float)); B = np.atleast_2d(np.asarray(B, float))
    if len(A) == 0 or len(B) == 0:
        return np.inf
    return float(np.min(np.linalg.norm(A[:, None, :] - B[None, :, :], axis=2)))


REJECTED = []                  # first layout rejected by rule (E), used as a control
MAX_COMBOS = 400               # x placements tried per pair of port wires
X_CLASSES = ("B", "C")        # classes tried for x (rule (G))
AD_MIN, AD_MAX = 1.7, 2.4      # distance lattice end -> port (non-consecutive islands keep 1.7)
AD_HOP = (0.85, 1.3)           # length range of the two free hops


def Jvec(Pi, ci, pj, cj):
    """Jpair for an array of positions Pi (units of alpha)"""
    r = np.atleast_2d(Pi) - pj
    dd = np.linalg.norm(r, axis=1)
    rh = r / dd[:, None]
    ui, uj = crossover.U[ci], crossover.U[cj]
    return (3 * (rh @ ui) * (rh @ uj) - ui @ uj) / dd ** 3


def adapter(Epos, Ecls, P, avoid, jmin, step=0.02, cl_y=1.7):
    """ADAPTER: one free island Y (class NXT[Ecls]) between the lattice island E and the port or
    slot island P (class NXT[NXT[Ecls]]): both hops in AD_HOP, Y at >= cl_y from every island in
    `avoid` (which must not contain E or P); among those, Y maximises min(|J_EY|, |J_YP|).
    Y is rounded to 3 decimals (as the crossing core). Returns (Y, J_EY, J_YP) in units of alpha
    or None when min |J| < jmin."""
    Ycls = NXT[Ecls]
    Pcls = NXT[Ycls]
    mid = (Epos + P) / 2
    g = np.arange(-0.9, 0.9 + 1e-9, step)
    YY = mid + np.stack(np.meshgrid(g, g), -1).reshape(-1, 2)
    dE = np.linalg.norm(YY - Epos, axis=1); dP = np.linalg.norm(YY - P, axis=1)
    YY = YY[(dE >= AD_HOP[0]) & (dE <= AD_HOP[1]) & (dP >= AD_HOP[0]) & (dP <= AD_HOP[1])]
    if len(YY) and len(avoid):
        tr = cKDTree(np.asarray(avoid))
        dd, _ = tr.query(YY)
        YY = YY[dd >= cl_y]
    if not len(YY):
        return None
    J1 = Jvec(YY, Ycls, Epos, Ecls)
    J2 = Jvec(YY, Ycls, P, Pcls)       # symmetric: J(P, Y) = J(Y, P)
    sc = np.minimum(np.abs(J1), np.abs(J2))
    i = int(np.argmax(sc))
    if sc[i] < jmin:
        return None
    Y = np.round(YY[i], 3)
    return Y, float(Jpair(Y, Ycls, Epos, Ecls)), float(Jpair(P, Pcls, Y, Ycls))


def wire_parity(isl):
    return sum(1 - k for _, _, k in isl) % 2


class Spec:
    """island list; .make() builds the ClockedInit (compose_buffer.new)"""

    def __init__(self):
        self.isl = []
        self.names = set()

    def add(self, name, lat, pos, fn=None, ins=(), copy_of=None):
        assert name not in self.names, name
        self.names.add(name)
        self.isl.append(dict(name=name, lat=lat, pos=np.array(pos, float), fn=fn, ins=list(ins), copy_of=copy_of))
        return name

    def lay(self, src, isl, tag):
        last = src
        for m, (p, cls, kind) in enumerate(isl):
            last = self.add(f"{tag}_{m}", cls, p, fn=ID if kind else NOT, ins=[last])
        return last

    def ctx(self):
        return [(x["name"], x["pos"]) for x in self.isl]

    def copy(self):
        s = Spec()
        s.isl = [dict(x, pos=x["pos"].copy(), ins=list(x["ins"])) for x in self.isl]
        s.names = set(self.names)
        return s

    def make(self, alpha=ALPHA, moved=None):
        c = new(alpha=alpha, E=E, R=R)
        for x in self.isl:
            pos = moved[x["name"]] if moved and x["name"] in moved else x["pos"]
            c.add(x["name"], x["lat"], pos, fn=x["fn"], ins=x["ins"], copy_of=x["copy_of"])
        return c


def chains_into(s, slot, cls, L, tag, src, center, cl, avoid=(), strong_slot=False):
    """compose_buffer.chain_in (parity-correct) into a Spec, copy-only first (never falls).
    strong_slot: the hop into the slot must be a copy hop (into class B: +1.75 alpha = 0.0525,
    stronger than the 0.0375 reader of a class C gate); no free fallback pattern."""
    c = s.make()
    n0 = len(c.nm)
    pats = [(1,) * L, (1, 0, 0) + (1,) * (L - 3)] if strong_slot else [(1,) * L, None]
    for pat in pats:
        try:
            chain_in(c, slot, cls, L, tag, src, center, cl, avoid=avoid, pattern=pat, neg=0)
            break
        except SystemExit:
            if pat is pats[-1]:
                raise
    for k in range(n0, len(c.nm)):
        s.add(c.nm[k], c.lat[k], c.pos[k], fn=c.fn[k], ins=c.ins[k], copy_of=c.copy.get(c.nm[k]))


def longest_path(c):
    dep = {}

    def f(k):
        if k not in dep:
            dep[k] = 0 if c.is_input(k) else 1 + max(f(c.idx[x]) for x in c.ins[k])
        return dep[k]
    return max(f(k) for k in range(len(c.nm)))


def steady(c):
    """the state after the last cycle equals the state one cycle earlier, for every input"""
    for tr in traces(c):
        if not np.array_equal(tr[-1], tr[-7]):
            return False
    return True


def polyline(c, start, stop):
    """island positions from `start` forward (first reader, single-input islands) to `stop`"""
    out = [c.pos[c.idx[start]]]
    nm = start
    seen = {nm}
    while nm != stop:
        nxt = [c.nm[k] for k in range(len(c.nm)) if nm in c.ins[k] and c.nm[k] not in seen
               and (len(c.ins[k]) == 1 or c.nm[k] == stop)]
        nxt = [x for x in nxt if x.startswith(("w", "X")) or x == stop]
        if not nxt:
            raise ValueError(f"polyline broken after {nm}")
        nm = nxt[0]; seen.add(nm)
        out.append(c.pos[c.idx[nm]])
    return out


def n_cross(A, B):
    return sum(seg_cross(A[i], A[i + 1], B[j], B[j + 1]) for i in range(len(A) - 1) for j in range(len(B) - 1))


def near_sets(c, gadget_names):
    """near dict for compose_macro.audit: gate cores, wire ends, the gadget as one core"""
    near = {nm: (set(), set()) for nm in c.nm}
    gates = [c.nm[k] for k in range(len(c.nm)) if c.fn[k] is NAND]
    for g in gates:
        near[g] = ({g}, set())
        for s in c.ins[c.idx[g]]:
            near[s] = (near[s][0] | {g}, near[s][1])
        for k in range(len(c.nm)):
            if c.ins[k] == [g]:
                near[c.nm[k]] = (near[c.nm[k]][0] | {g}, near[c.nm[k]][1])
    for nm in gadget_names:
        near[nm] = (near[nm][0] | {"X"}, near[nm][1])
    return near


# ---------------------------------------------------------------- search

def search(cl=1.7, clx=1.8, jmin=1.0, kmax_n=3, kmax_w=4, kmax_x=4, n_side=10, side_p=-1,
           p_target=(-5.0, 0.0), q_target=(5.0, 0.0), sl_p=(-1, 1), sl_q=(-1, 1), max_pairs=60, max_t=400,
           max_wires=3, max_cert=6, out_len=4, want=0.012, L_n=3, max_seconds=900, mode="xor", verbose=True,
           log=print, strong_lit=True, frozen_lit=False):
    """n with its input chains; the two n branches to p and q; then the crossing is placed by a
    grid search over its translation t (clear of everything by clx, both input ports within
    adapter range of a wire end of p resp. q); both input ports and one input of x get an
    adapter (see adapter())."""
    GAD, SU, SV = gadget()
    gnames = [x["name"] for x in GAD]
    gpos = np.array([x["pos"] for x in GAD])
    par_u = gadget_parity(GAD, "Xuin0", "Xuout2")
    par_v = gadget_parity(GAD, "Xvin0", "Xvout2")
    pos_g = {x["name"]: x["pos"] for x in GAD}
    stats = dict(pq=0, chains=0, t_ok=0, pmeet=0, p_ok=0, qmeet=0, q_ok=0, xmeet=0, x_ok=0,
                 audit=0, race=0, cert=0, why_wire_gadget=0, why_end_gadget=0, why_adapter=0)
    best = None
    s0 = Spec()
    n = np.zeros(2)
    s0.add("n", "B", n, fn=NAND, ins=["ni0", "ni1"])
    rds_n = tuple(n + v for v, _ in all_readers("B"))
    for slot, tag, src in zip(slots(None, n, "B"), ("ni0", "ni1"), ("a", "b")):
        chains_into(s0, slot, "A", L_n, tag, src, n, cl, avoid=rds_n)
    base = s0.ctx()
    srcn = {"n", "ni0", "ni1"}
    cand = {}
    # p reads n through the reader on side side_p (-1: n - d(0), +1: n + d(0)), q through the other;
    # the XOR is symmetric in p and q, so the two values of side_p cover both port assignments
    for nm, side, tgt, sls in (("p", side_p, p_target, sl_p), ("q", -side_p, q_target, sl_q)):
        cand[nm] = []
        for sl in sls:
            cand[nm] += [(sl,) + t for t in gate_candidates(base, n, side, kmax_n, cl, srcn, np.array(tgt), sl)[:n_side]]
        cand[nm].sort(key=lambda t: t[1])
    pairs = []
    for pc in cand["p"]:
        for qc in cand["q"]:
            ok = mind([a[0] for a in pc[3][2:]], [b[0] for b in qc[3]]) >= cl
            ok = ok and mind([a[0] for a in pc[3][:2]], [b[0] for b in qc[3][2:]]) >= cl
            ok = ok and np.linalg.norm(pc[2] - qc[2]) >= 2 * cl
            if ok:
                pairs.append((pc[1] + qc[1], pc, qc))
    pairs.sort(key=lambda t: t[0])
    t_start = time.time()
    done = lambda: ((best is not None and (best[0] > want or stats["cert"] >= max_cert))
                    or time.time() - t_start > max_seconds)
    for _, pc, qc in pairs[:max_pairs]:
        stats["pq"] += 1
        s1 = s0.copy()
        gp, gq = pc[2], qc[2]
        try:
            for nm, cc, g in (("p", pc, gp), ("q", qc, gq)):
                lastn = s1.lay("n", cc[3], f"wn{nm}")
                s1.add(nm, "C", g, fn=NAND, ins=[f"{nm}in", lastn])
            for nm, cc, g, src in (("p", pc, gp, "a"), ("q", qc, gq, "b")):
                rds = tuple(g + v for v, _ in all_readers("C"))
                if frozen_lit:     # the literal is a frozen copy of the primary input, placed at the slot
                    s1.add(f"{nm}in", "B", cc[4], copy_of=src)
                else:
                    chains_into(s1, cc[4], "B", 3, f"{nm}in", src, g, cl, avoid=rds, strong_slot=strong_lit)
        except SystemExit:
            continue
        stats["chains"] += 1
        ctx1 = s1.ctx()
        P1 = np.array([p for _, p in ctx1])
        W, ends, trees = {}, {}, {}
        for nm, cc, g in (("p", pc, gp), ("q", qc, gq)):
            # (G): the copy reader of a C gate, next to the literal slot (cc[4]), never next to the n wire
            rd = [(v, k) for v, k in reader_rule("C") if abs(np.linalg.norm(g + v - cc[4]) - 1) < 1e-6]
            srcs = {nm, f"{nm}in", f"wn{nm}_{len(cc[3]) - 1}", f"wn{nm}_{len(cc[3]) - 2}"}
            # each wire ends two hops before its port (class B), the adapter adds class C and the port (A)
            W[nm] = wires_dir(ctx1, g, "C", rd, kmax_w, "B", cl, srcs)
            if not W[nm]:
                break
            ends[nm] = np.array([w[-1][0] for w, _ in W[nm]])
            trees[nm] = cKDTree(ends[nm])
        if len(trees) < 2:
            continue
        # translations: a grid around the two wire clouds, the gadget clear of everything placed
        tr1 = cKDTree(P1)
        lo = np.minimum(ends["p"].min(0) - SU, ends["q"].min(0) - SV) - 2
        hi = np.maximum(ends["p"].max(0) - SU, ends["q"].max(0) - SV) + 2
        ts = []
        for tx in np.arange(lo[0], hi[0], 0.5):
            for ty in np.arange(lo[1], hi[1], 0.5):
                t = np.array([tx, ty])
                if tr1.query(gpos + t)[0].min() < clx + 1.0:      # room for the wires around the gadget
                    continue
                cnt = []
                for nm, S in (("p", SU), ("q", SV)):
                    m = [i for i in trees[nm].query_ball_point(S + t, AD_MAX)
                         if np.linalg.norm(ends[nm][i] - S - t) >= AD_MIN]
                    cnt.append(m)
                if cnt[0] and cnt[1]:
                    ts.append((min(len(W["p"][i][0]) for i in cnt[0]) + min(len(W["q"][i][0]) for i in cnt[1]),
                               t, cnt[0], cnt[1]))
        ts.sort(key=lambda z: z[0])
        for _, t, mp, mq in ts[:max_t]:
            stats["t_ok"] += 1
            G = gpos + t
            ports = {}
            for nm, S, idx, extra in (("p", SU, mp, []), ("q", SV, mq, None)):
                port = S + t
                got = []
                for i in sorted(idx, key=lambda i: len(W[nm][i][0])):
                    w, par = W[nm][i]
                    pts = [a[0] for a in w]
                    stats[f"{nm}meet"] += 1
                    if mind(G, pts[:-1]) < clx:
                        stats["why_wire_gadget"] += 1; continue
                    if mind(G, pts[-1]) < cl or mind(pts[:-1], port) < cl:
                        stats["why_end_gadget"] += 1; continue
                    avoid = np.vstack([P1, G, np.array(pts[:-1]).reshape(-1, 2)])
                    ad = adapter(pts[-1], "B", port, avoid, jmin)
                    if ad is None:
                        stats["why_adapter"] += 1; continue
                    Y, J1, J2 = ad
                    w2 = list(w) + [(Y, "C", 1 if J1 > 0 else 0), (port, "A", 1 if J2 > 0 else 0)]
                    got.append((w2, (f"{nm} wire -> {'u' if nm == 'p' else 'v'} port", pts[-1], Y, port, J1, J2)))
                    stats[f"{nm}_ok"] += 1
                    if len(got) >= max_wires:
                        break
                ports[nm] = got
            if verbose:
                if ports["p"] and ports["q"]: log(f"   t {np.round(t, 2).tolist()}: wires with adapter p {len(ports['p'])}, q {len(ports['q'])}; {stats}")
            for wp, adp in ports["p"]:
                for wq, adq in ports["q"]:
                    if done():
                        break
                    A = [a[0] for a in wp]; B = [b[0] for b in wq]
                    if mind(A, B) < cl:
                        continue
                    s2 = s1.copy()
                    lp = s2.lay("p", wp, "wpu")
                    lq = s2.lay("q", wq, "wqv")
                    for x in GAD:
                        ins = [lp if i == "Su" else lq if i == "Sv" else i for i in x["ins"]]
                        s2.add(x["name"], x["lat"], x["pos"] + t, fn=x["fn"], ins=ins)
                    # parity: x must read p and q
                    need_u = wire_parity(wp) ^ par_u
                    need_v = wire_parity(wq) ^ par_v
                    r = []
                    if mode == "readout":
                        r = place_readouts(s2, t, pos_g, cl, out_len, stats, [adp, adq], gnames, strict=strong_lit and not frozen_lit)
                    for Gx in (X_CLASSES if mode == "xor" else ()):
                        r = place_x(s2, t, pos_g, need_u, need_v, cl, jmin, kmax_x, out_len, stats, [adp, adq],
                                    gnames, Gx=Gx, strict=strong_lit and not frozen_lit)
                        if r:
                            break
                    for cand_c, info in r:
                        stats["cert"] += 1
                        res = cand_c.run_certified()
                        w = res["window"]
                        info.update(res=res, pc=pc, qc=qc)
                        if verbose:
                            log(f"  candidate {stats['cert']}: {len(cand_c.nm)} islands, float window {w:+.4f}, "
                                f"idle {res['other_sublattice']:+.4f}; tightest {tight(cand_c, 3)}")
                        if best is None or w > best[0]:
                            best = (w, cand_c, info)
                        if done():
                            break
                if done():
                    break
            if done():
                break
        if done():
            break
    log(f"  search statistics: {stats}")
    return best


def place_readouts(s2, t, pos_g, cl, out_len, stats, adapters, gnames, strict=True):
    """no x: both outputs of the crossing are read out by a wire of >= out_len islands each"""
    s3 = s2.copy()
    outs = {}
    for tag, nm in (("wuo", "Xuout2"), ("wvo", "Xvout2")):
        ctx = s3.ctx()
        e = pos_g[nm] + t
        ws = wires_dir(ctx, e, "B", single("B"), 1, None, cl, {nm}, min_len=out_len)
        if not ws:
            return []
        ctr = np.mean([p for _, p in ctx], axis=0)
        w = max(ws, key=lambda z: np.linalg.norm(z[0][-1][0] - ctr))[0]
        outs[tag] = s3.lay(nm, w, tag)
    c = s3.make()
    c.out_name = None
    c.outs = [outs["wuo"], outs["wvo"]]
    c.near = near_sets(c, gnames)
    worst, worst_self, pair = audit(c, cl)
    if worst < cl - 1e-9 or worst_self < 1.7 - 1e-9:
        stats["audit"] += 1
        return []
    c.finish(cycles=longest_path(c) // 3 + 3)
    ev_ = race_events(c)
    info = dict(spec=s3, t=t, adapters=adapters, audit=(worst, worst_self, pair), races=ev_,
                wires=dict(u=sum(n.startswith("wuo_") for n in c.nm), v=sum(n.startswith("wvo_") for n in c.nm), o=0))
    # rule (E) (no measured fall against a reader) and, if strict, compose_buffer.rule_ok "strong"
    # (a hostile reader pair only next to an input whose true coupling exceeds the reader's by 0.01)
    if any(f for f, _ in ev_.values()) or (strict and not rule_ok(c, "strong")):
        stats["race"] += 1
        return []
    return [(c, info)]


def place_x(s2, t, pos_g, need_u, need_v, cl, jmin, kmax_x, out_len, stats, adapters, gnames, Gx="B", strict=True):
    """x = NAND(u output, v output) in class Gx; the u wire ends exactly on one slot of x, the v
    wire within eps of the other slot (adapter). Yields finished, race-free candidates."""
    ctx = s2.ctx()
    P = np.array([p for _, p in ctx])
    phi = d(PHI[Gx])
    eu, ev = pos_g["Xuout2"] + t, pos_g["Xvout2"] + t
    Wu = [(w, par) for w, par in wires_dir(ctx, eu, "B", single("B"), kmax_x, PRV[Gx], cl, {"Xuout2"})
          if par == need_u]
    # the v wire ends two hops before the slot (class Gx), the adapter island has class PRV[slot]
    Wv = [(w, par) for w, par in wires_dir(ctx, ev, "B", single("B"), kmax_x, Gx, cl, {"Xvout2"})]
    if not Wu or not Wv:
        return []
    tree = cKDTree(np.array([w[-1][0] for w, _ in Wv]))
    # hops from n to the crossing outputs along each side (n branch + port wire + 11 gadget islands)
    base_u = sum(nm.startswith(("wnp_", "wpu_")) for nm in s2.names) + 11
    base_v = sum(nm.startswith(("wnq_", "wqv_")) for nm in s2.names) + 11
    combos = []
    for wu, _ in sorted(Wu, key=lambda z: len(z[0])):
        if len(combos) >= 20 * MAX_COMBOS:
            break
        e = wu[-1][0]
        A = [a[0] for a in wu]
        for sgn in (+1, -1):
            X = e - sgn * phi
            s_other = X - sgn * phi
            if np.min(np.linalg.norm(P - X, axis=1)) < cl or mind(P, s_other) < cl or mind(A, s_other) < cl:
                continue
            for vi in tree.query_ball_point(s_other, AD_MAX):
                wv, _ = Wv[vi]
                Ev = wv[-1][0]
                if np.linalg.norm(Ev - s_other) < AD_MIN:
                    continue
                stats["xmeet"] += 1
                B0 = [b[0] for b in wv]
                if mind(A, B0) < cl or mind(B0, X) < 1.7:
                    continue
                avoid = np.vstack([P, np.array(A), np.array(B0[:-1]).reshape(-1, 2), X[None, :]])
                ad = adapter(Ev, Gx, s_other, avoid, jmin)
                if ad is None:
                    continue
                Y, J1, J2 = ad
                wv2 = list(wv) + [(Y, PRV[PRV[Gx]], 1 if J1 > 0 else 0), (s_other, PRV[Gx], 1 if J2 > 0 else 0)]
                if wire_parity(wv2) != need_v:
                    continue
                if mind(A[:-1], X) < 1.7:
                    continue
                # rule (E) needs the input next to x's reader to settle before the other one rises:
                # the two paths from n to x must differ in length, so try large differences first
                delta = (base_u + len(wu)) - (base_v + len(wv2))
                combos.append(((-abs(delta), len(wu) + len(wv2)), wu, wv2, X, (Ev, Y, s_other, J1, J2)))
    combos.sort(key=lambda c: c[0])
    stats["x_ok"] += len(combos)
    out = []
    for L, wu, wv2, X, adx in combos[:MAX_COMBOS]:
        s3 = s2.copy()
        lu = s3.lay("Xuout2", wu, "wux")
        lv = s3.lay("Xvout2", wv2, "wvx")
        s3.add("x", Gx, X, fn=NAND, ins=[lu, lv])
        ctx3 = s3.ctx()
        src = {"x", lu, lv, f"wux_{len(wu) - 2}" if len(wu) > 1 else "Xuout2",
               f"wvx_{len(wv2) - 2}" if len(wv2) > 1 else "Xvout2"}
        for rd in reader_rule(Gx):
            outs = wires_dir(ctx3, X, Gx, [rd], 1, None, cl, src, min_len=out_len)
            if not outs:
                continue
            ctr = np.mean([p for _, p in ctx3], axis=0)
            wo = max(outs, key=lambda w: np.linalg.norm(w[0][-1][0] - ctr))[0]
            s4 = s3.copy()
            lo = s4.lay("x", wo, "wxo")
            c = s4.make()
            c.out_name = lo
            c.near = near_sets(c, gnames)
            worst, worst_self, pair = audit(c, cl)
            if worst < cl - 1e-9 or worst_self < 1.7 - 1e-9:
                stats["audit"] += 1
                continue
            c.finish(cycles=longest_path(c) // 3 + 3)
            ev_ = race_events(c)
            info = dict(spec=s4, t=t, adapters=adapters + [("v wire -> slot of x", *adx)],
                        audit=(worst, worst_self, pair), wires=dict(u=len(wu), v=len(wv2), o=len(wo)),
                        races=ev_)
            if any(f for f, _ in ev_.values()) or (strict and not rule_ok(c, "strong")):
                stats["race"] += 1
                if not REJECTED:
                    REJECTED.append((c, info))      # kept as a control (one race event or more)
                continue
            out.append((c, info))
            break
        if len(out) >= 2:
            break
    return out


# ---------------------------------------------------------------- evaluation

XOR = lambda a, b: a ^ b


def wrong_counts(c):
    own = c.check()
    fs = sum(not np.array_equal(flatspin_final(c, dict(zip(c.inputs, b))), c.ideal_trace(dict(zip(c.inputs, b)))[-1])
             for b in itertools.product((0, 1), repeat=len(c.inputs)))
    return own[0], fs, own[1]


def idle_per_island(c):
    """smallest idle-class slack per island (hc after run_certified)"""
    n = len(c.nm)
    out = {k: np.inf for k in range(n)}
    for tr in traces(c):
        for t, (lat, h) in enumerate(c.steps):
            before = tr[t - 1] if t else c.initial(tr)
            after = tr[t]
            for k in range(n):
                if c.is_input(k) or c.lat[k] == lat:
                    continue
                hpar = h * (c.AX[c.lat[k]] @ c.AX[lat])
                lo, hi = c._bounds(k, hpar, before, after, lat, {})
                s = 2 * before[k] - 1
                out[k] = min(out[k], c.hc[k] - max(-s * lo, -s * hi))
    return out


def crossing_table(c, log, standalone=None):
    """per crossing island: own-input J, harmful |J| inside the gadget and from outside (top 3),
    the island's window and idle slack"""
    idle = idle_per_island(c)
    log("  per crossing core / lead island: own J | harmful |J| inside gadget | outside (top 3: name class dist J) | "
        "window | idle slack" + (" | standalone window, idle" if standalone else ""))
    for k, nm in enumerate(c.nm):
        if not nm.startswith("X"):
            continue
        cls = c.lat[k]
        own = c.J[k, c.idx[c.ins[k][0]]]
        ins_, ext = 0.0, []
        for j in range(len(c.nm)):
            if j == k or c.nm[j] == c.ins[k][0] or not (c.lat[j] == cls or c.lat[j] == PRV[cls]):
                continue
            if c.nm[j].startswith("X"):
                ins_ += abs(c.J[k, j])
            else:
                ext.append((abs(c.J[k, j]), c.nm[j], c.lat[j], np.linalg.norm(c.pos[k] - c.pos[j]), c.J[k, j]))
        ext.sort(reverse=True)
        top = ", ".join(f"{e[1]} {e[2]} {e[3]:.2f} {e[4]:+.4f}" for e in ext[:3])
        sa = ""
        if standalone and nm in standalone:
            sa = f" | {standalone[nm][0]:+.4f}, {standalone[nm][1]:+.4f}"
        log(f"    {nm:8s} {cls} own {own:+.4f} | in {ins_:.4f} | out {sum(e[0] for e in ext):.4f} ({top}) | "
            f"{c.per_island.get(nm, float('nan')):+.4f} | {idle[k]:+.4f}{sa}")


def standalone_gadget():
    """window and idle slack per island of the recorded 22-island gadget, named as in the layout"""
    w1, w2 = core_classes(BEST["off"])
    g = crossover.build(np.array(BEST["P1"]), np.array(BEST["P2"]), w1, w2)
    g.finish(cycles=6)
    g.run_certified()
    idle = idle_per_island(g)
    return {"X" + nm: (g.per_island.get(nm, float("nan")), idle[k]) for k, nm in enumerate(g.nm) if g.fn[k] is not None}


def tij(c, s):
    """true input coupling of s, or 'frozen' for a frozen literal (no input)"""
    return "frozen" if not c.ins[c.idx[s]] else f"{true_input_J(c, s):+.4f}"


def strong_ok(c):
    """compose_buffer.rule_ok strong, skipping hostile pairs whose input is frozen (it never evaluates)"""
    for s_, r in rule_check(c)["hostile"]:
        if c.ins[c.idx[s_]] and abs(true_input_J(c, s_)) < abs(c.J[c.idx[s_], c.idx[r]]) + 0.01:
            return False
    return True


def evaluate(name, c, info, log, exact=True, sa=None):
    trs = traces(c)
    combos = list(itertools.product((0, 1), repeat=len(c.inputs)))
    has_x = "x" in c.idx
    if has_x:
        outs = [(c.out_name, XOR, "a XOR b")]
    else:     # the u output carries p = NAND(a, NAND(a, b)), the v output q = NAND(b, NAND(a, b))
        outs = [(c.outs[0], lambda a, b: 1 - (a & (1 - (a & b))), "p = NAND(a, n)"),
                (c.outs[1], lambda a, b: 1 - (b & (1 - (a & b))), "q = NAND(b, n)")]
    rels = []
    for o, f, lab in outs:
        vals = {b: c.value_after_eval(dict(zip(c.inputs, b)), o) for b in combos}
        rel = (f"{o} = {lab}" if all(vals[b] == f(*b) for b in vals) else
               f"{o} = NOT({lab})" if all(vals[b] != f(*b) for b in vals) else f"{o} WRONG")
        rels.append((o, [vals[b] for b in combos], rel))
    fan = [c.nm[k] for k in range(len(c.nm)) if c.ins[k] == ["n"]]
    gates = ("n", "p", "q", "x") if has_x else ("n", "p", "q")
    readers_into = {g: [c.nm[k] for k in range(len(c.nm)) if c.ins[k] == [g]] for g in gates}
    end_u, end_v = ("x", "x") if has_x else (c.outs[0], c.outs[1])
    pu = polyline(c, "p", end_u); pv = polyline(c, "q", end_v)
    log(f"  islands {len(c.nm)}, inputs {c.inputs}, cycles {c.cycles}, longest path {longest_path(c)} hops, "
        f"steady in the last cycle: {steady(c)}; dmin {c.dmin:.3f}")
    log(f"  translation of the crossing t = {np.round(info['t'], 3).tolist()}; wires after the crossing: u {info['wires']['u']}, "
        f"v {info['wires']['v']}, x->o {info['wires']['o']}; audit: min foreign distance "
        f"{info['audit'][0]:.3f} {info['audit'][2]}, min self {info['audit'][1]:.3f}")
    log(f"  fan-out: islands reading n: {fan}; readers per gate: {readers_into}")
    log(f"  crossings between the polylines p->{end_u} (through u) and q->{end_v} (through v): {n_cross(pu, pv)}")
    for nm, Ep, Y, Pp, J1, J2 in info["adapters"]:
        log(f"  adapter {nm}: lattice end {np.round(Ep, 3).tolist()} -> free island {Y.tolist()} -> "
            f"{np.round(Pp, 3).tolist()}; hops {np.linalg.norm(Y - Ep):.3f} and {np.linalg.norm(Pp - Y):.3f}, "
            f"couplings {J1:+.3f} and {J2:+.3f} alpha (standard hops: copy +1.25 / +1.75, NOT -1.25 / -1.75)")
    rc = rule_check(c, trs)
    log(f"  rule (G): gate classes " + ", ".join(f"{g} {c.lat[c.idx[g]]}" for g in gates) +
        f"; hostile reader pairs (allowed only next to a strong true input, compose_buffer.rule_ok strong): "
        f"{rc['hostile'] or 'none'} (of {rc['reader_pairs']}); rule_ok strong: {strong_ok(c)}")
    for x in reader_sides(c, trs):
        log(f"    gate {x['g']} ({x['cls']}): reader {x['r']} next to {x['s']} (true input J "
            f"{tij(c, x['s'])}), J {x['J']:+.4f}, push while s=0 {x['push0']}, while s=1 {x['push1']}")
    log(f"  race events (E) (falls against the reader, other evaluations against it): {race_events(c, trs)}")
    for nm in list(gates[:3]) + ["Xuout2", "Xvout2"] + (["x"] if has_x else []) + [o for o, _, _ in outs]:
        seqs = eval_seqs(c, c.idx[nm], trs)
        log(f"    {nm:7s} ({c.lat[c.idx[nm]]}) initial + evaluations 1..12 per input (a,b)=00|01|10|11: " +
            " | ".join("".join(map(str, s[:13])) for s in seqs))
    rel = "; ".join(r for _, _, r in rels)
    for o, v, r in rels:
        log(f"  ideal output {o} over (a,b) = 00, 01, 10, 11: {v} -> {r}")
    res = c.run_certified()
    own, fs, tot = wrong_counts(c)
    log(f"  {name}: float window {res['window']:+.4f}, idle {res['other_sublattice']:+.4f}, reset {res['reset']:+.4f}, "
        f"frozen {res['frozen']:+.3f}, hold {res['hold']:+.4f} | wrong own {own}/{tot}, flatspin {fs}/{tot}")
    log(f"  tightest islands: {tight(c, 6)}")
    crossing_table(c, log, sa)
    row = dict(name=name, n=len(c.nm), window=res["window"], idle=res["other_sublattice"], own=own, fs=fs, tot=tot,
               races=sum(f for f, _ in race_events(c, trs).values()), rel=rel)
    if exact:
        row.update(exact_row(c, log))
    return row


def exact_row(c, log):
    from certify_exact import ExactCert
    from fractions import Fraction as Fr
    X = ExactCert(c, ANG, "dyadic")
    dev, wid = X.J_check()
    X.collect()
    X.synth_hc()
    sl = X.slacks(X.hc)
    ok0 = all(s > 0 for _, _, s, _, _ in sl)
    win = min(X.window.values())
    tk = min(X.window, key=X.window.get)
    eta = X.max_eta(X.hc) if ok0 else None
    ok_eta = X.holds(X.hc, eta) if eta is not None else False
    fail_above = (not X.holds(X.hc, eta + Fr(2, eta.denominator))) if eta is not None else None
    kinds = {}
    for kind, k, s, M, _ in sl:
        if kind not in kinds or s < kinds[kind][0]:
            kinds[kind] = (s, c.nm[k] if k >= 0 else "-")
    log(f"  ExactCert [dyadic]: J max |exact - float| {dev:.1e}, enclosure width {wid:.1e}; evaluate steps starting at "
        f"+1: {X.memoryless_violations}; constant islands: {X.constant or 'none'}")
    log(f"  exact window (lower bound) {float(win):+.6f} at {c.nm[tk]}; all conditions > 0 at eta = 0: {ok0}; "
        f"max eta {float(eta) if eta is not None else None}, re-verified exactly: {ok_eta}, fails at eta + 2 units: {fail_above}")
    log("  exact slacks per kind: " + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(kinds.items())))
    return dict(ewin=float(win), eta=float(eta) if eta is not None else None, eok=ok0 and ok_eta,
                mem=X.memoryless_violations, const=X.constant)


# ---------------------------------------------------------------- picture

def draw(c, info, out, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse, FancyArrowPatch
    COL = {"A": "#1f77b4", "B": "#d62728", "C": "#2ca02c"}
    adapt = {tuple(np.round(a[2], 3)) for a in info["adapters"]}
    P = np.array(c.pos)
    span = P.max(0) - P.min(0)
    fig, ax = plt.subplots(figsize=(min(16, 2 + 0.55 * span[0]), min(16, 2 + 0.55 * span[1])))
    for k, nm in enumerate(c.nm):
        x, y = c.pos[k]
        frozen = c.fn[k] is None
        gad = nm.startswith("X")
        ad = tuple(np.round(c.pos[k], 3)) in adapt
        ax.add_patch(Ellipse((x, y), 0.75, 0.27, angle=ANG[c.lat[k]], facecolor="white" if frozen else COL[c.lat[k]],
                             edgecolor="black" if (gad or ad) else COL[c.lat[k]], lw=2.2 if (gad or ad) else 1.5))
        outs = [c.out_name] if getattr(c, "out_name", None) else list(getattr(c, "outs", []))
        if nm in ("n", "p", "q", "x") or frozen or nm in outs or ad:
            lab = {"n": "n = NAND(a,b)", "p": "p = NAND(a',n)", "q": "q = NAND(b',n)", "x": "x = NAND(p,q)"}.get(nm, "")
            if frozen:
                lab = "source " + c.copy.get(nm, nm)
            if nm in outs:
                lab = "readout (a XOR b)" if nm == getattr(c, "out_name", None) else f"readout {'p' if nm == outs[0] else 'q'}"
            if ad:
                lab = "adapter"
            ax.annotate(lab, (x, y), xytext=(0, 11), textcoords="offset points", ha="center", fontsize=8,
                        fontweight="bold" if nm in ("n", "p", "q", "x") else None)
        for src in c.ins[k]:
            j = c.idx[src]
            neg = c.fn[k] is NOT
            ax.add_patch(FancyArrowPatch(c.pos[j], c.pos[k], arrowstyle="-|>", mutation_scale=8, shrinkA=7, shrinkB=7,
                                         color="#888888" if neg else "black", linestyle="--" if neg else "-", lw=0.8))
    G = np.array([c.pos[k] for k, nm in enumerate(c.nm) if nm.startswith("X")])
    ax.add_patch(plt.Rectangle(G.min(0) - 0.6, *(G.max(0) - G.min(0) + 1.2), fill=False, ls=":", lw=1, color="black"))
    ax.annotate("native crossing (crossover.py)", G.max(0) + 0.6, fontsize=9, ha="right", va="bottom")
    ax.set_xlim(P[:, 0].min() - 1, P[:, 0].max() + 1); ax.set_ylim(P[:, 1].min() - 1, P[:, 1].max() + 1)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for cl_, a in ANG.items():
        ax.plot([], [], color=COL[cl_], lw=6, label=f"class {cl_} ({a:.0f} deg)")
    ax.legend(loc="lower right", fontsize=8)
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(out, dpi=110)


# ---------------------------------------------------------------- main

SEARCH = dict(side_p=-1, p_target=(-5.0, 0.0), q_target=(5.0, 0.0), L_n=3, kmax_w=5, max_pairs=12, max_cert=4,
              max_seconds=1500)


def summary_line(r):
    return (f"{r['name']:34s} {r['n']:7d} {r['window']:+13.4f} {r['idle']:+8.4f} {r['own']:>6d}/{r['tot']:<3d} "
            f"{r['fs']:>5d}/{r['tot']:<3d} {(format(r['ewin'], '+.6f') if r.get('ewin') is not None else '-'):>13s} "
            f"{(str(r['eta']) if r.get('eta') is not None else '-'):>8s} {r['races']:>10d}")


def moved_control(c, info, log, name):
    log(f"== control: {name} with crossing core island Xv2 moved by 0.2 towards the crossing hop of wire u")
    mid = (c.pos[c.idx["Xu2"]] + c.pos[c.idx["Xu3"]]) / 2
    pv2 = c.pos[c.idx["Xv2"]]
    cc = info["spec"].make(moved={"Xv2": pv2 + 0.2 * (mid - pv2) / np.linalg.norm(mid - pv2)})
    cc.out_name = getattr(c, "out_name", None)
    cc.outs = getattr(c, "outs", None)
    cc.finish(cycles=c.cycles)
    return evaluate(f"control: {name}, Xv2 moved 0.2", cc, info, log, exact=False)


def strong_slot_geometry(log, cl=1.7):
    """gate-local fact: where the strong hop into a literal slot starts, relative to the (G) readers"""
    from crossover import Jpair as Jp
    log("== geometry of a strong literal hop (gate at the origin; slot = input site, reader = (G) reader)")
    for G in ("C", "B"):
        P_ = PRV[G]
        src_cls = PRV[P_]
        sl = [d(PHI[G]), -d(PHI[G])]
        for kind in (1, 0):
            q0 = d(DIRS[(src_cls, P_)][kind])
            J = Jp(-q0, src_cls, np.zeros(2), P_)
            if abs(J) < 1.5:
                continue                      # only the strong hop (|J| = 1.75 alpha)
            for v, rk in reader_rule(G):
                s_ = min(sl, key=lambda z: np.linalg.norm(z - v))      # the slot next to this reader
                ds = [np.linalg.norm(s_ - d(DIRS[(src_cls, P_)][kind] + f) - v) for f in (0, 180)]
                dg = [np.linalg.norm(s_ - d(DIRS[(src_cls, P_)][kind] + f)) for f in (0, 180)]
                log(f"   gate {G}: slot next to the {'copy' if rk else 'NOT'} reader at {np.round(v, 3).tolist()}; "
                    f"strong hop into it = {'copy' if kind else 'NOT'} {J:+.2f} alpha; its source lies "
                    f"{ds[0]:.3f} / {ds[1]:.3f} from the reader and {dg[0]:.3f} / {dg[1]:.3f} from the gate "
                    f"(two flips; clearance {cl})")


def main(picture=True):
    lines = []

    def log(s=""):
        print(s, flush=True); lines.append(s)

    t0 = time.time()
    log("compose_fanout.py: fan-out and the native crossing (crossover.py BEST, 20 islands without its")
    log(f"sources) in one composed circuit; alpha {ALPHA}, E {E}, R {R}")
    log(f"search parameters: {SEARCH}")
    sa = standalone_gadget()
    rows = []
    log("")
    log("######## design 1: n = NAND(a,b) fans out to p = NAND(a',n) and q = NAND(b',n) (p, q in class C); the")
    log("######## wires of p and q cross in the native crossing; both crossing outputs are read out")
    log("== design 1, strict: literal hop into the slot next to the reader must be strong (rule_ok strong)")
    best = search(log=log, mode="readout", strong_lit=True, **SEARCH)
    if best is None:
        log("== design 1, strict: no layout (no p/q pair admits a strong literal chain: 'chains' = 0 above)")
        strong_slot_geometry(log)
    else:
        w, c, info = best
        rows.append(evaluate("design 1 strict", c, info, log, sa=sa))
    log("")
    log("== design 1, relaxed: literal chains as compose_buffer.chain_in finds them, filter rule (E) only")
    best_r = search(log=log, mode="readout", strong_lit=False, **SEARCH)
    if best_r is not None:
        w, c, info = best_r
        log(f"== design 1, relaxed (time so far {time.time() - t0:.0f} s)")
        rows.append(evaluate("design 1 relaxed (weak literals)", c, info, log, sa=sa))
        if picture:
            neg = sorted((v, k) for k, v in c.per_island.items() if v < 0)
            xs = min((v, k) for k, v in c.per_island.items() if k.startswith("X"))
            draw(c, info, "fanout-xor.png", "n = NAND(a,b) fans out to p = NAND(a',n) and q = NAND(b',n); their signals "
                 f"swap sides in the native crossing (dotted box) and are read out" + "\n" +
                 f"{len(c.nm)} islands; certified window {rows[-1]['window']:+.4f}; negative at "
                 f"{', '.join(f'{k} {v:+.4f}' for v, k in neg) or 'none'}; smallest crossing island {xs[1]} {xs[0]:+.4f}")
    log("")
    log("== design 1, literals frozen at the gate: pin, qin are frozen copies of a, b placed at the slot (no chain)")
    best_f = search(log=log, mode="readout", strong_lit=False, frozen_lit=True, **SEARCH)
    if best_f is not None:
        w, c, info = best_f
        rows.append(evaluate("design 1 frozen literals", c, info, log, sa=sa))
    else:
        log("== design 1, literals frozen at the gate: no layout")
    log("")
    log("######## design 2: the same, closed by x = NAND(p, q) behind the crossing (4-NAND XOR, read out)")
    best2 = search(log=log, mode="xor", strong_lit=True, **SEARCH)
    if best2 is None:
        log("== design 2, strict: no layout (same literal chains as design 1 strict)")
    else:
        w, c2, info2 = best2
        rows.append(evaluate("design 2 strict", c2, info2, log, sa=sa))
    log("== design 2, relaxed: literal chains as found, filter rule (E) only (search capped at 600 s)")
    best2r = search(log=log, mode="xor", strong_lit=False, **dict(SEARCH, max_seconds=600, max_cert=1))
    if best2r is not None:
        w, c2, info2 = best2r
        rows.append(evaluate("design 2 relaxed (weak literals)", c2, info2, log, exact=False, sa=sa))
    else:
        log("== design 2, relaxed: no layout passed the audit, rule (G) and rule (E) (search statistics above)")
    if REJECTED:
        c3, info3 = REJECTED[0]
        log("== control: the first XOR layout that rule (E) rejected (race event at a reader)")
        rows.append(evaluate("control: XOR rejected by (E)", c3, info3, log, exact=False, sa=sa))
    log("")
    wmin = min(sa.items(), key=lambda kv: kv[1][0])
    imin = min(sa.items(), key=lambda kv: kv[1][1])
    log(f"standalone crossing (crossover.BEST with its sources): smallest island window {wmin[1][0]:+.4f} "
        f"({wmin[0]}), smallest idle slack {imin[1][1]:+.4f} ({imin[0]})")
    log("summary")
    log(f"{'design':34s} {'islands':>7s} {'float window':>13s} {'idle':>8s} {'wrong own':>10s} {'flatspin':>9s} "
        f"{'exact window':>13s} {'max eta':>8s} {'race falls':>10s}")
    for r in rows:
        log(summary_line(r))
    log(f"total time {time.time() - t0:.0f} s")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return best_r, best2r


if __name__ == "__main__":
    main()

"""The inverter NAND(g, 1) with a late constant-1 chain, a full NAND and the 4-NAND XOR under rule (R).

Rule (R) of compose_sched.py: start from the spacer state; at every NAND the input that arrives
last carries spacer 0 (on a tie, at least one input). A gate output has spacer 1, so a
gate-driven late input must arrive over an ODD wire, and a gate computes NOT s OR y only.

THE INVERTER. inv = NAND(g', k): g' is an EVEN wire from a gate g (spacer 1, arrives early) and
k is a chain from a frozen constant-1 source, with slot spacer 0, long enough that it arrives no
earlier than g' (P(k) >= P(g')). Then (R) holds at inv (the late input k has spacer 0), inv
shows its spacer 1 until k arrives and NOT g from then on. An ODD wire from inv carries g with
spacer 0, so it may be the late input of the next gate: x = NAND(s, odd wire from inv(g)) =
NAND(s, g). That restores the full NAND under (R).

Designs (alpha 0.03, E 1, R 1.4, classes A/B/C 0/60/120 degrees, six-step clock):
  inv    g = NAND(a, b) (class B) -> even wire -> inv = NAND(g', k) -> read out (o = AND(a, b))
  nand   x = NAND(u, w), u = NAND(a, b) by an even wire (early), w = odd wire from inv(v),
         v = NAND(c, d): x = NAND(NAND(a, b), NAND(c, d)) for all 16 inputs
  xor    n = NAND(a, b) fans out through both readers to p = NAND(a', n) and q = NAND(b', n)
         (even wires, early; the literals a', b' are late spacer-0 chains); q -> even wire ->
         inv(q); x = NAND(p by an even wire, odd wire from inv(q)) = a XOR b
Controls (same geometry): "trunc" replaces the constant chain at a chosen island by a frozen
constant-1 source, so k arrives EARLY (the late input of inv is g' with spacer 1); "spacer"
keeps the chain but gives it slot spacer 1.

The constant source is an island frozen at +1 (huge threshold); it is not an input of the
problem, so ClockedConst removes it from c.inputs and puts it into every ideal trace.

Run from theory/:  python compose_inv.py [inv] [nand] [xor] [exact]      (about 25 min with exact)
                   python compose_inv.py picture                       (inv-xor.png, the XOR layout only)
The searches stop on a count (max_cert) or a window (want), not on the clock, so a re-run
rebuilds the same layouts.
"""
import copy
import itertools
import math
import sys
import time

import numpy as np

from certify_gates import d, report, NAND, NOT, ID, ANG
from compose_xor import slots
from compose_macro import lay, audit, wire_near, tight, PRV, PHI
from compose_buffer import (ClockedInit, chain_in, wires_dir, gate_with_inputs, offsets, reader_rule, all_readers,
                            traces, eval_seqs, race_events, exact_check, SELF_CL, GATE_CL)
from compose_sched import (O, spacers, set_spacer_state, phase_pos, rule_R, lemma_check, race_total, cycles_for,
                           prepare, show)

CL = 1.7


class ClockedConst(ClockedInit):
    """ClockedInit with frozen constant sources (copy_of a name in CONST) that are not inputs."""
    CONST = {"one": 1, "zero": 0}

    def finish(self, cycles):
        super().finish(cycles)
        self.inputs = [x for x in self.inputs if x not in self.CONST]

    def ideal_trace(self, assign):
        a = dict(assign)
        a.update(self.CONST)
        return super().ideal_trace(a)


def newc(alpha=0.03, E=1.0, R=1.4):
    sched = [("B", -R), ("A", E), ("C", -R), ("B", E), ("A", -R), ("C", E)]
    return ClockedConst(alpha=alpha, E=E, R=R, angles=ANG, schedule=sched)


# ---------------------------------------------------------------- building blocks

def src_class(slot_cls, L):
    cl = slot_cls
    for _ in range(L):
        cl = PRV[cl]
    return cl


def late_len(slot_cls, P_target, Lmin=3):
    """smallest chain length L >= Lmin whose slot arrives no earlier than P_target"""
    L = Lmin
    while O[src_class(slot_cls, L)] + L < P_target:
        L += 1
    return L


def gate_wires(c, g, kmax, goal_cls, par, extra_src=(), readers=None, min_len=0):
    ctx = list(zip(c.nm, c.pos))
    k = c.idx[g]
    src = {g} | set(c.ins[k]) | set(extra_src)
    rds = readers if readers is not None else reader_rule(c.lat[k])
    return [w for w, pr in wires_dir(ctx, c.pos[k], c.lat[k], rds, kmax, goal_cls, CL, src, min_len=min_len)
            if par is None or pr == par]


def readers_near(c, g, inp):
    """admissible (G) readers of gate g that sit next to its input island inp"""
    k = c.idx[g]
    q = c.pos[c.idx[inp]]
    return [(v, kd) for v, kd in reader_rule(c.lat[k]) if np.linalg.norm(c.pos[k] + v - q) < 1.05]


def gate_spots(c, w, Gt):
    """(X, other slot) for a gate of class Gt whose one slot is the end of wire w"""
    phi = d(PHI[Gt])
    P0 = np.array(c.pos)
    e = w[-1][0]
    out = []
    for sgn in (+1, -1):
        X = e - sgn * phi
        other = X - sgn * phi
        if any(np.linalg.norm(a[0] - X) < GATE_CL for a in w[:-1]):
            continue
        if np.min(np.linalg.norm(P0 - X, axis=1)) < CL or np.min(np.linalg.norm(P0 - other, axis=1)) < CL:
            continue
        if any(np.linalg.norm(a[0] - other) < CL for a in w[:-1]):
            continue
        out.append((X, other))
    return out


def add_wire(c, near, g, w, tag, tgt):
    last = lay(c, g, w, tag)
    wire_near(near, tag, len(w), g, tgt)
    return last


def add_gate_with_late_chain(c, near, name, Gt, X, other, lw, src, neg, tag, center, margin=0):
    """gate name = NAND(lw, chain from src at the other slot), the chain arriving no earlier than lw"""
    P = phase_pos(c)
    L = late_len(PRV[Gt], P[lw] + margin)
    rds = tuple(X + v for v, _ in all_readers(Gt))
    n0 = len(c.nm)
    chain_in(c, other, PRV[Gt], L, tag, src, center, CL, avoid=rds, neg=neg)
    for nm in c.nm[n0:]:
        near[nm] = ({name} if nm == tag else set(), set())
    c.add(name, Gt, X, fn=NAND, ins=[lw, tag])
    near[name] = ({name}, set())
    return L


def readouts(c, g, out_len=4, n=2, near_input=None):
    ctx = list(zip(c.nm, c.pos))
    k = c.idx[g]
    rds = reader_rule(c.lat[k]) if near_input is None else readers_near(c, g, near_input)
    outs = [w for w, _ in wires_dir(ctx, c.pos[k], c.lat[k], rds, 1, None, CL,
                                    {g} | set(c.ins[k]), min_len=out_len)]
    ctr = np.mean(np.array(c.pos), axis=0)
    outs.sort(key=lambda w: -np.linalg.norm(w[-1][0] - ctr))
    return outs[:n]


def finalize(c, near, slot_sp, label, stats):
    """audit, spacer state, (R), race counter; returns (c, sp, P) or None"""
    c.near = near
    worst, worst_self, pair = audit(c, CL)
    if worst < CL or worst_self < SELF_CL:
        stats["audit"] += 1
        return None
    sp, P = prepare(c, slot_sp)
    bad = rule_R(c, sp, P)
    if bad:
        stats["rule"] += 1
        return None
    trs = traces(c)
    falls, other, _ = race_total(c, trs)
    if falls or other:
        stats["race"] += 1
        print(f"  !! {label}: layout obeys (R) but race counter = ({falls}, {other})")
        return None
    return c, sp, P


def meet(c, g1, par1, g2, par2, Gh, kmax, timing, extra1=(), extra2=(), max_combos=40, rd1=None, rd2=None):
    """wires from g1 (parity par1) and g2 (parity par2) ending in the two slots of one gate of
    class Gh; timing(len1, len2) -> bool. Returns sorted [(score, w1, w2, X)]"""
    W1 = gate_wires(c, g1, kmax, PRV[Gh], par1, extra1, readers=rd1)
    W2 = gate_wires(c, g2, kmax, PRV[Gh], par2, extra2, readers=rd2)
    from compose_macro import KEY
    idx2 = {}
    for w in W2:
        idx2.setdefault(KEY(w[-1][0]), []).append(w)
    phi = d(PHI[Gh])
    P0 = np.array(c.pos)
    combos = []
    for w1 in W1:
        e1 = w1[-1][0]
        for sgn in (+1, -1):
            X = e1 - sgn * phi
            for w2 in idx2.get(KEY(X - sgn * phi), []):
                if not timing(len(w1), len(w2)):
                    continue
                if any(np.linalg.norm(a[0] - b[0]) < CL for a in w1[:-1] for b in w2[:-1]) or \
                   any(np.linalg.norm(a[0] - b[0]) < CL for a in w1[-1:] for b in w2[:-2]) or \
                   any(np.linalg.norm(a[0] - b[0]) < CL for a in w2[-1:] for b in w1[:-2]):
                    continue
                if any(np.linalg.norm(a[0] - X) < GATE_CL for a in w1[:-1] + w2[:-1]) or \
                   np.min(np.linalg.norm(P0 - X, axis=1)) < CL:
                    continue
                combos.append((len(w1) + len(w2), w1, w2, X))
    combos.sort(key=lambda t: t[0])
    return combos[:max_combos]


# ---------------------------------------------------------------- designs

def build_inv(Gi="C", kmax=2, max_cert=6, budget=10 ** 6, want=0.03):
    """g = NAND(a, b) in B -> even wire -> inv in Gi -> read out"""
    t0 = time.time()
    stats = dict(wires=0, audit=0, rule=0, race=0, cert=0, blocked=0)
    found = []
    c0 = newc(); near0 = {}
    gate_with_inputs(c0, near0, "g", "B", np.zeros(2), [("a", 0), ("b", 0)], 3, CL)
    for w in gate_wires(c0, "g", kmax, PRV[Gi], 0):
        for X, other in gate_spots(c0, w, Gi):
            stats["wires"] += 1
            c = copy.deepcopy(c0); near = dict(near0)
            lw = add_wire(c, near, "g", w, "wgi", "inv")
            try:
                L = add_gate_with_late_chain(c, near, "inv", Gi, X, other, lw, "one", 0, "kin",
                                             center=np.mean(np.array(c.pos), axis=0))
            except SystemExit:
                stats["blocked"] += 1; continue
            for wo in readouts(c, "inv", near_input=lw):
                cc = copy.deepcopy(c); nr = dict(near)
                lo = add_wire(cc, nr, "inv", wo, "wout", "-")
                cc.out_name = lo
                r = finalize(cc, nr, {"gi0": 0, "gi1": 0, "kin": 0}, "inv", stats)
                if r is None:
                    continue
                stats["cert"] += 1
                win = cc.run_certified()["window"]
                found.append((win, cc, r[1], r[2], dict(L_k=L, wire=len(w), out=len(wo))))
                break
            if stats["cert"] >= max_cert or time.time() - t0 > budget or (found and max(f[0] for f in found) > want):
                break
        if stats["cert"] >= max_cert or time.time() - t0 > budget or (found and max(f[0] for f in found) > want):
            break
    print(f"  inv search ({Gi}): {stats}, {time.time() - t0:.0f} s")
    if not found:
        raise SystemExit("no inv layout")
    return max(found, key=lambda t: t[0])[1:]


def build_nand(Gi="C", Gh="B", kmax_v=1, kmax_x=4, max_offsets=40, max_cert=4, budget=10 ** 6, want=0.02):
    """x = NAND(u, odd wire from inv(v)); u = NAND(a, b), v = NAND(c, d) in B"""
    t0 = time.time()
    stats = dict(offsets=0, vwires=0, blocked=0, meets=0, audit=0, rule=0, race=0, cert=0)
    found = []
    stop = lambda: stats["cert"] >= max_cert or time.time() - t0 > budget or (found and max(f[0] for f in found) > want)
    for D in offsets("B", rmin=5.0, rmax=10.0)[:max_offsets]:
        if stop():
            break
        c0 = newc(); near0 = {}
        avoid_u = tuple(D + v for v, _ in all_readers("B")) + (D,)
        try:
            gate_with_inputs(c0, near0, "u", "B", np.zeros(2), [("a", 0), ("b", 0)], 3, CL, avoid=avoid_u)
            gate_with_inputs(c0, near0, "v", "B", D, [("c", 0), ("d", 0)], 3, CL)
        except SystemExit:
            continue
        stats["offsets"] += 1
        # the inv sits on the far side of v (away from u)
        Wv = gate_wires(c0, "v", kmax_v, PRV[Gi], 0)
        Wv.sort(key=lambda w: -np.dot(w[-1][0] - D, D))
        for w in Wv[:6]:
            if stop():
                break
            for X, other in gate_spots(c0, w, Gi):
                stats["vwires"] += 1
                c = copy.deepcopy(c0); near = dict(near0)
                lw = add_wire(c, near, "v", w, "wvi", "inv")
                try:
                    L = add_gate_with_late_chain(c, near, "inv", Gi, X, other, lw, "one", 0, "kin",
                                                 center=X - (D / 2))
                except SystemExit:
                    stats["blocked"] += 1; continue
                P = phase_pos(c)
                Pu, Pi = P["u"], P["inv"]
                timing = lambda l1, l2: Pi + l2 >= Pu + l1
                combos = meet(c, "u", 0, "inv", 1, Gh, kmax_x, timing, extra1=(), extra2=("kin",),
                              rd2=readers_near(c, "inv", lw))
                stats["meets"] += len(combos)
                for _, wu, wi, Xx in combos[:20]:
                    cc = copy.deepcopy(c); nr = dict(near)
                    lu = add_wire(cc, nr, "u", wu, "wux", "x")
                    li = add_wire(cc, nr, "inv", wi, "wix", "x")
                    cc.add("x", Gh, Xx, fn=NAND, ins=[lu, li]); nr["x"] = ({"x"}, set())
                    ok = False
                    for wo in readouts(cc, "x", near_input=lu):
                        c2 = copy.deepcopy(cc); n2 = dict(nr)
                        lo = add_wire(c2, n2, "x", wo, "wxo", "-")
                        c2.out_name = lo
                        r = finalize(c2, n2, {"ui0": 0, "ui1": 0, "vi0": 0, "vi1": 0, "kin": 0}, "nand", stats)
                        if r is None:
                            continue
                        stats["cert"] += 1
                        win = c2.run_certified()["window"]
                        found.append((win, c2, r[1], r[2], dict(D=D, L_k=L, wv=len(w), wu=len(wu), wi=len(wi),
                                                               wo=len(wo))))
                        ok = True
                        break
                    if ok or stop():
                        break
                if stop():
                    break
    print(f"  nand search ({Gi}, x in {Gh}): {stats}, {time.time() - t0:.0f} s")
    if not found:
        raise SystemExit("no nand layout")
    return max(found, key=lambda t: t[0])[1:]


def build_xor(Gp="C", Gi="B", Gh="C", kmax_n=1, kmax_q=2, kmax_x=4, max_cert=4, budget=10 ** 6, want=0.02, n_qi=8,
              rd_inv=True):
    """n = NAND(a, b) (B) -> both readers -> p, q (Gp) with late literal chains; q -> inv (Gi);
    x = NAND(even wire from p, odd wire from inv) in Gh"""
    t0 = time.time()
    stats = dict(pq=0, blocked=0, qwires=0, meets=0, audit=0, rule=0, race=0, cert=0)
    found = []
    stop = lambda: stats["cert"] >= max_cert or time.time() - t0 > budget or (found and max(f[0] for f in found) > want)
    c0 = newc(); near0 = {}
    gate_with_inputs(c0, near0, "n", "B", np.zeros(2), [("a", 0), ("b", 0)], 3, CL)
    rds = reader_rule("B")
    Wp = gate_wires(c0, "n", kmax_n, PRV[Gp], 0, readers=[rds[0]])
    Wq = gate_wires(c0, "n", kmax_n, PRV[Gp], 0, readers=[rds[1]])
    # p on the reader-0 side, q on the other; prefer wires that leave the centre
    Wp.sort(key=lambda w: (len(w), -abs(w[-1][0][0])))
    Wq.sort(key=lambda w: (len(w), -abs(w[-1][0][0])))
    for wp in Wp[:8]:
        if stop():
            break
        for wq in Wq[:8]:
            if stop():
                break
            if any(np.linalg.norm(a[0] - b[0]) < CL for a in wp for b in wq):
                continue
            for Xp, op in gate_spots(c0, wp, Gp):
                c1 = copy.deepcopy(c0); n1 = dict(near0)
                lp = add_wire(c1, n1, "n", wp, "wnp", "p")
                spots_q = gate_spots(c1, wq, Gp)
                if not spots_q or stop():
                    continue
                for Xq, oq in spots_q:
                    if np.linalg.norm(Xq - Xp) < 2 * CL or np.linalg.norm(oq - op) < CL:
                        continue
                    stats["pq"] += 1
                    c2 = copy.deepcopy(c1); n2 = dict(n1)
                    lq = add_wire(c2, n2, "n", wq, "wnq", "q")
                    try:
                        add_gate_with_late_chain(c2, n2, "p", Gp, Xp, op, lp, "a", 0, "pin", center=Xq)
                        add_gate_with_late_chain(c2, n2, "q", Gp, Xq, oq, lq, "b", 0, "qin", center=Xp)
                    except SystemExit:
                        stats["blocked"] += 1; continue
                    # q -> inv, away from p
                    Wqi = gate_wires(c2, "q", kmax_q, PRV[Gi], 0, extra_src=("qin",))
                    Wqi.sort(key=lambda w: (len(w), np.linalg.norm(w[-1][0] - Xp)))
                    for wqi in Wqi[:n_qi]:
                        if stop():
                            break
                        for Xi, oi in gate_spots(c2, wqi, Gi):
                            stats["qwires"] += 1
                            c3 = copy.deepcopy(c2); n3 = dict(n2)
                            li = add_wire(c3, n3, "q", wqi, "wqi", "inv")
                            try:
                                L = add_gate_with_late_chain(c3, n3, "inv", Gi, Xi, oi, li, "one", 0, "kin",
                                                             center=Xp)
                            except SystemExit:
                                stats["blocked"] += 1; continue
                            P = phase_pos(c3)
                            Pp, Pi = P["p"], P["inv"]
                            timing = lambda l1, l2: Pi + l2 >= Pp + l1
                            combos = meet(c3, "p", 0, "inv", 1, Gh, kmax_x, timing, extra1=("pin",), extra2=("kin",),
                                          rd2=readers_near(c3, "inv", li) if rd_inv else None)
                            stats["meets"] += len(combos)
                            for _, wpx, wix, Xx in combos[:20]:
                                c4 = copy.deepcopy(c3); n4 = dict(n3)
                                l1 = add_wire(c4, n4, "p", wpx, "wpx", "x")
                                l2 = add_wire(c4, n4, "inv", wix, "wix", "x")
                                c4.add("x", Gh, Xx, fn=NAND, ins=[l1, l2]); n4["x"] = ({"x"}, set())
                                ok = False
                                for wo in readouts(c4, "x", near_input=l1):
                                    c5 = copy.deepcopy(c4); n5 = dict(n4)
                                    lo = add_wire(c5, n5, "x", wo, "wxo", "-")
                                    c5.out_name = lo
                                    r = finalize(c5, n5, {"ni0": 0, "ni1": 0, "pin": 0, "qin": 0, "kin": 0}, "xor",
                                                 stats)
                                    if r is None:
                                        continue
                                    stats["cert"] += 1
                                    win = c5.run_certified()["window"]
                                    print(f"    candidate {stats['cert']}: window {win:+.4f} ({time.time() - t0:.0f} s)")
                                    sys.stdout.flush()
                                    found.append((win, c5, r[1], r[2], dict(L_k=L, wnp=len(wp), wnq=len(wq),
                                                                           wqi=len(wqi), wpx=len(wpx), wix=len(wix),
                                                                           wo=len(wo))))
                                    ok = True
                                    break
                                if ok or stop():
                                    break
                            if stop():
                                break
    print(f"  xor search (p, q in {Gp}, inv in {Gi}, x in {Gh}): {stats}, {time.time() - t0:.0f} s")
    if not found:
        raise SystemExit("no xor layout")
    return max(found, key=lambda t: t[0])[1:]


# ---------------------------------------------------------------- controls

def chain_names(c, slot):
    """slot island and its chain back to the frozen source: [slot, ..., last chain island, source]"""
    out = [slot]
    cur = c.idx[slot]
    while not c.is_input(cur):
        cur = c.idx[c.ins[cur][0]]
        out.append(c.nm[cur])
    return out


def truncated(c, slot, keep, slot_sp):
    """the same layout with the chain of `slot` cut after `keep` islands: island number keep (counted
    from the slot) becomes a frozen constant source, the islands beyond it are removed"""
    names = chain_names(c, slot)
    cut = names[keep]
    final = int(c.ideal_trace(dict.fromkeys(c.inputs, 0))[-1][c.idx[cut]])
    drop = set(names[keep + 1:])
    c2 = newc(alpha=c.alpha, E=c.E, R=c.R)
    for k, nm in enumerate(c.nm):
        if nm in drop:
            continue
        if nm == cut:
            c2.add(nm, c.lat[k], c.pos[k], copy_of="one" if final else "zero")
        else:
            c2.add(nm, c.lat[k], c.pos[k], fn=c.fn[k], ins=c.ins[k], copy_of=c.copy.get(nm))
    c2.out_name = c.out_name
    c2.near = {k: v for k, v in c.near.items() if k not in drop}
    sp = spacers(c2, slot_sp)
    set_spacer_state(c2, sp)
    c2.finish(cycles=c.cycles)
    return c2, sp, phase_pos(c2)


def spacer_control(c, slot_sp):
    c2 = copy.deepcopy(c)
    c2.finish(cycles=c.cycles)
    sp = spacers(c2, slot_sp)
    set_spacer_state(c2, sp)
    return c2, sp, phase_pos(c2)


# ---------------------------------------------------------------- evaluation

def strict_row(c, do_exact=True):
    from certify_strict import strict_float, strict_exact
    Sf = strict_float(c)
    rf = Sf.result()
    print(f"  strict float: ok {rf['ok']}, window {rf['window']:+.6f}, min slack {float(rf['min_slack']):+.4f}; "
          f"constant islands {rf['constant'] or 'none'}; evaluate steps starting at +1 "
          f"{rf['stats']['eval_start_plus']} (falling {rf['stats']['eval_fall']}); non-monotone "
          f"{sorted(rf['stats']['nonmono']) or 'none'}")
    print("    per kind: " + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(rf["kinds"].items())))
    sys.stdout.flush()
    if not do_exact:
        return
    t0 = time.time()
    Se = strict_exact(c, ANG, "dyadic")
    re_ = Se.result()
    eta, why = Se.max_eta_strict()
    print(f"  strict exact [dyadic]: ok {re_['ok']}, window {float(re_['window']):+.6f}, max eta "
          f"{float(eta) if eta is not None else None} ({why}); {time.time() - t0:.0f} s")
    print("    per kind: " + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(re_["kinds"].items())))
    sys.stdout.flush()


def describe(c, info, sp, P):
    print(f"  layout: {info}; islands {len(c.nm)}, inputs {c.inputs}, cycles {c.cycles}, dmin {c.dmin:.3f}")
    for nm in ("kin", "pin", "qin"):
        if nm in c.idx:
            ch = chain_names(c, nm)
            print(f"  chain {nm}: {len(ch) - 1} islands from frozen {ch[-1]} ({c.lat[c.idx[ch[-1]]]}, "
                  f"source of {c.copy.get(ch[-1])}); slot P {P[nm]}, spacer {sp[nm]}")
    sys.stdout.flush()


def diag(c, sp, P, fn_out):
    """the diagnostics of compose_sched.show without its simulations; returns (race falls, other, ok)"""
    trs = traces(c)
    bad = rule_R(c, sp, P)
    falls, other, per = race_total(c, trs)
    multi, wsp, late = lemma_check(c, sp, P, trs)
    starts = {tuple(c.initial(tr)[[k for k in range(len(c.nm)) if not c.is_input(k)]]) for tr in trs}
    print(f"  start state: {len(c.init_one)} C islands at 1, identical for all {len(trs)} inputs: {len(starts) == 1}")
    for k in range(len(c.nm)):
        if not c.is_input(k) and len(c.ins[k]) == 2:
            a, b = c.ins[k]
            rd = [c.nm[r] for r in range(len(c.nm)) if c.ins[r] == [c.nm[k]]]
            nxt = [x for x in (a, b) for r in rd if np.linalg.norm(c.pos[c.idx[x]] - c.pos[c.idx[r]]) < 1.05]
            print(f"    gate {c.nm[k]} ({c.lat[k]}, spacer {sp[c.nm[k]]}, P {P[c.nm[k]]}): inputs "
                  f"{a} (P {P[a]}, spacer {sp[a]}), {b} (P {P[b]}, spacer {sp[b]}); readers {rd} next to {nxt}")
    print(f"  rule (R) violations: {bad or 'none'}")
    print(f"  L1 measured (islands x inputs): >1 change {multi}, pre-arrival value != spacer {wsp}, "
          f"change after predicted arrival {late}")
    print(f"  race events (falls, other) total ({falls}, {other}); per (gate, input, reader): {per}")
    o = c.out_name
    vals = {b: c.value_after_eval(dict(zip(c.inputs, b)), o) for b in itertools.product((0, 1), repeat=len(c.inputs))}
    want = {b: fn_out(dict(zip(c.inputs, b))) for b in vals}
    rel = "o = f" if all(vals[b] == want[b] for b in vals) else (
        "o = NOT f" if all(vals[b] != want[b] for b in vals) else "o WRONG")
    print(f"  ideal output {o} over inputs {c.inputs}: {''.join(map(str, (vals[b] for b in sorted(vals))))} -> {rel}")
    sys.stdout.flush()
    return falls, other, rel != "o WRONG"


def sims(name, c):
    """old window (Clocked.certify, two-sided islands only), then the strict float thresholds
    (certify_strict, constant islands included) used for the own simulation (every field step
    against the ideal trace) and for flatspin (final state, certify_gates convention)"""
    from certify_strict import strict_float, hc_array
    from certify_gates import flatspin_final
    r = c.run_certified()
    old_own = c.check()
    S = strict_float(c)
    rf = S.result()
    c.hc = np.array(hc_array(S))
    own = c.check()
    fs = sum(not np.array_equal(flatspin_final(c, dict(zip(c.inputs, b))), c.ideal_trace(dict(zip(c.inputs, b)))[-1])
             for b in itertools.product((0, 1), repeat=len(c.inputs)))
    print(f"{name} ({len(c.nm)} isl, dmin {c.dmin:.3f}, {c.cycles} cycles): float window (two-sided islands) "
          f"{r['window']:+.4f}; old certify() idle {r['other_sublattice']:+.3f} reset {r['reset']:+.3f} hold "
          f"{r['hold']:+.3f}; wrong own with old hc (0.9 E at constant islands) {old_own[0]}/{old_own[1]}")
    print(f"  strict float: ok {rf['ok']}, min slack {float(rf['min_slack']):+.4f}; constant islands "
          f"{len(rf['constant'])} {rf['constant']}; evaluate steps starting at +1 {rf['stats']['eval_start_plus']} "
          f"(falling {rf['stats']['eval_fall']}); non-monotone {sorted(rf['stats']['nonmono']) or 'none'}")
    print("    per kind: " + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(rf["kinds"].items())))
    print(f"  with the strict hc: wrong own {own[0]}/{own[1]}, flatspin {fs}/{own[1]}")
    print("   tightest two-sided islands:", tight(c, 6))
    sys.stdout.flush()
    return dict(window=r["window"], strict_ok=rf["ok"], min_slack=float(rf["min_slack"]), own=own, fs=fs)


def strict_exact_row(c):
    from certify_strict import strict_exact
    t0 = time.time()
    Se = strict_exact(c, ANG, "dyadic")
    re_ = Se.result()
    eta, why = Se.max_eta_strict()
    print(f"  StrictExact [dyadic]: ok {re_['ok']}, window {float(re_['window']):+.6f}, min slack "
          f"{float(re_['min_slack']):+.6f}, max eta {float(eta) if eta is not None else None} ({why}); "
          f"{time.time() - t0:.0f} s")
    print("    per kind: " + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(re_["kinds"].items())))
    sys.stdout.flush()
    return dict(exact_ok=re_["ok"], exact_window=float(re_["window"]), eta=float(eta) if eta is not None else None)


ROWS = []


def run(name, c, sp, P, fn, info, ex, controls=()):
    print(f"== {name}")
    describe(c, info, sp, P)
    falls, other, ok = diag(c, sp, P, fn)
    row = dict(name=name, n=len(c.nm), races=(falls, other))
    row.update(sims(name, c))
    if ex:
        print("  ExactCert (certify_exact, old conditions: constant islands checked against 0.9 E only):")
        exact_check(c)
        row.update(strict_exact_row(c))
    ROWS.append(row)
    for cname, (c2, sp2, P2) in controls:
        print(f"-- control: {cname}")
        falls, other, ok = diag(c2, sp2, P2, fn)
        r2 = dict(name=f"  control: {cname}", n=len(c2.nm), races=(falls, other))
        r2.update(sims(f"{name} / control", c2))
        ROWS.append(r2)
    sys.stdout.flush()


def table():
    print("")
    print("| design | islands | float window | strict ok (min slack) | wrong own / flatspin | exact window | max eta | race (falls, other) |")
    print("| --- | ---: | ---: | --- | --- | ---: | ---: | --- |")
    for r in ROWS:
        ew = f"{r['exact_window']:+.6f}" if "exact_window" in r else ""
        et = f"{r['eta']:.5f}" if r.get("eta") is not None else ""
        print(f"| {r['name']} | {r['n']} | {r['window']:+.4f} | {r['strict_ok']} ({r['min_slack']:+.4f}) | "
              f"{r['own'][0]}/{r['own'][1]}, {r['fs']}/{r['own'][1]} | {ew} | {et} | {r['races']} |")
    sys.stdout.flush()


def draw(c, out, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse, FancyArrowPatch
    COL = {"A": "#1f77b4", "B": "#d62728", "C": "#2ca02c"}
    LAB = {"n": "n = NAND(a,b)", "p": "p = NAND(a',n)", "q": "q = NAND(b',n)", "inv": "inv = NAND(q, 1)",
           "x": "x = NAND(p, q)"}
    P = np.array(c.pos)
    span = P.max(0) - P.min(0)
    fig, ax = plt.subplots(figsize=(min(16, 2 + 0.5 * span[0]), min(16, 2 + 0.5 * span[1])))
    const = set(chain_names(c, "kin")) if "kin" in c.idx else set()
    for k, nm in enumerate(c.nm):
        x, y = c.pos[k]
        frozen = c.fn[k] is None
        ax.add_patch(Ellipse((x, y), 0.75, 0.27, angle=ANG[c.lat[k]], facecolor="white" if frozen else COL[c.lat[k]],
                             edgecolor="black" if nm in const else COL[c.lat[k]], lw=2.0 if nm in const else 1.2))
        lab = LAB.get(nm, "")
        if frozen:
            lab = "source " + c.copy.get(nm, nm)
        if nm == c.out_name:
            lab = "readout"
        if lab:
            ax.annotate(lab, (x, y), xytext=(0, 11), textcoords="offset points", ha="center", fontsize=8,
                        fontweight="bold" if nm in LAB else None)
        for src in c.ins[k]:
            j = c.idx[src]
            neg = c.fn[k] is NOT
            ax.add_patch(FancyArrowPatch(c.pos[j], c.pos[k], arrowstyle="-|>", mutation_scale=8, shrinkA=7, shrinkB=7,
                                         color="#888888" if neg else "black", linestyle="--" if neg else "-", lw=0.8))
    ax.set_xlim(P[:, 0].min() - 1, P[:, 0].max() + 1); ax.set_ylim(P[:, 1].min() - 1, P[:, 1].max() + 1)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for cl_, a in ANG.items():
        ax.plot([], [], color=COL[cl_], lw=6, label=f"class {cl_} ({a:.0f} deg)")
    ax.plot([], [], color="white", marker="o", markeredgecolor="black", lw=0, label="constant-1 chain (black rim)")
    ax.legend(loc="best", fontsize=8)
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(out, dpi=110)


AND = lambda a: a["a"] & a["b"]
NANDNAND = lambda a: 1 - ((1 - (a["a"] & a["b"])) & (1 - (a["c"] & a["d"])))
XOR = lambda a: a["a"] ^ a["b"]


def controls_for(c, slots_ok, keep=1):
    bad = dict(slots_ok); bad["kin"] = 1
    return [(f"constant chain cut after {keep} island(s): k arrives early (late input of inv has spacer 1)",
             truncated(c, "kin", keep, slots_ok)),
            ("constant chain with slot spacer 1 (same geometry)", spacer_control(c, bad))]


if __name__ == "__main__":
    parts = sys.argv[1:] or ["inv", "nand", "xor"]
    ex = "exact" in parts
    T0 = time.time()
    if "picture" in parts:
        c, sp, P, info = build_xor()
        draw(c, "inv-xor.png", "4-NAND XOR with shared n under rule (R): x = NAND(p, odd wire from inv(q)); "
                               "dashed = NOT hop")
        print("wrote inv-xor.png")
        sys.exit(0)
    if "inv" in parts:
        print("== inverter: g = NAND(a, b) in B, even wire g -> inv, inv = NAND(g', k), k from frozen 1, read out")
        sys.stdout.flush()
        c, sp, P, info = build_inv()
        sl = {"gi0": 0, "gi1": 0, "kin": 0}
        run("inv (R)", c, sp, P, AND, info, ex, controls_for(c, sl))
        print(f"  [elapsed {time.time() - T0:.0f} s]")
    if "nand" in parts:
        print("== full NAND: x = NAND(u, odd wire from inv(v)), u = NAND(a, b), v = NAND(c, d)")
        sys.stdout.flush()
        try:
            c, sp, P, info = build_nand()
            sl = {"ui0": 0, "ui1": 0, "vi0": 0, "vi1": 0, "kin": 0}
            run("full NAND (R)", c, sp, P, NANDNAND, info, ex, controls_for(c, sl))
        except SystemExit as e:
            print("  layout failed:", e)
        print(f"  [elapsed {time.time() - T0:.0f} s]")
    if "xor" in parts:
        print("== 4-NAND XOR with shared n: n = NAND(a, b); p = NAND(a', n), q = NAND(b', n) with late literal "
              "chains; x = NAND(p, odd wire from inv(q))")
        sys.stdout.flush()
        try:
            c, sp, P, info = build_xor()
            sl = {"ni0": 0, "ni1": 0, "pin": 0, "qin": 0, "kin": 0}
            run("XOR (R)", c, sp, P, XOR, info, ex, controls_for(c, sl))
        except SystemExit as e:
            print("  layout failed:", e)
        print(f"  [elapsed {time.time() - T0:.0f} s]")
    table()
    print(f"[total {time.time() - T0:.0f} s]")

"""Composition of clocked gates: why a gate output could not be read, and a layout rule that fixes it.

THE TRANSIENT (measured in diagnose()). The clock evaluates A, B, C in this order within one
cycle, so a signal runs three hops per cycle, and every A island of cycle 1 reads the INITIAL
value of its C predecessor (C is reset only at step 3). With every computed island at 0, these
initial values act as a "spacer" that runs through the circuit ahead of the real signal. A NOT
hop turns a spacer 0 into 1 and a NAND that still sees a spacer 0 outputs 1, so a wire whose
C islands are separated by odd (NOT) macros carries an alternating front (0101... in the traces)
until the signal arrives: an island shows values it later leaves. A gate g of class X has a
reader r (class X+1) at distance 1 from one input island s of g (class X-1). While s evaluates,
r holds f(g of the previous cycle) and acts on s like a second input as strong as its true one
(|J| = 0.0375). If, over the traces, s must be 0 while r pushes it up AND s must be 1 while r
pushes it down, the window of s is 2|J_true| - 2|J_r| <= 0 and the loop s -> g -> r -> s latches.

THE RULE (checked per design on the ideal traces; race_events() counts violations).
  (G)  Gates sit in class B or C only. Their admissible reader (reader_rule) pushes the input s
       next to it DOWN whenever the gate g was 1 (B: NOT reader, J = +0.0375; C: copy reader,
       J = -0.0375). A gate in class A has none: its copy reader couples with J = +0.0525 and
       pushes s UP when g was 1, its NOT reader would sit 0.52 from an input. compose_macro.py
       puts the XOR output x in class A.
  (E)  No race event: the input s next to the reader of a NAND g never evaluates to 0 while
       the reader holds the value of g = 0, i.e. s never falls 1 -> 0 at an evaluation t while
       g was 0 at its last evaluation before t (both inputs were 1), and the reader's value
       before g first evaluates is its "g = 1" value.
With (G) and (E), whenever s must be 0 the reader pushes it down, so the reader only shifts the
threshold of s and its window stays about 2|J_true| - noise; otherwise it is 2|J_true| - 2|J_r|
(zero for the 0.0375 hop kinds). (E) is a timing property of a whole layout (wire delays decide
which input moves first), verified on traces from one start state, not a fixed local
interface. Its lever is the wire length: the good B/B XOR (u->x 8 hops next to the reader,
v->x 14) and the hostile control (8 and 8 hops, same u, v, x positions) differ by one event.
reader_sides() measures the same thing as the pushes seen while s = 0 and s = 1 ("hostile":
both sides see a push against s); rule_ok(..., "strong") would also accept a hostile pair whose
true input is stronger than the reader (|J_true| >= |J_r| + 0.01) - that clause was never
exercised (every final design has no hostile pair) and is untested.

A timing-free sufficient condition ("mono" mode of build_tree, not used by any final design):
  (M1) an island read before its first evaluation (the C islands under this schedule) starts at
       its spacer value, 0 if rising, 1 if falling (ClockedInit.init_one, set by assign_dirs);
  (M2) every computed island is monotone in time, copy hops keep and NOT hops flip the
       direction, a gate's inputs share one direction and its output has the opposite one;
  (M3) the reader / input coupling is order-preserving (NOT reader J > 0, copy reader J < 0);
       and the input next to a NAND's reader never falls (next to a NOR's never rises).
Then "s = 0 now" implies "s = 0 one cycle ago", so g was 1: (E) holds for every delay. But this
makes every gate an AND in "advanced / not advanced" terms (an OR-type input must move into the
controlling value and is hostile; measured: all B/C trees with falling inputs into x failed),
so it cannot give P-hardness alone, and the macro router found no layout under it (0 to 2 wire
meets). init_one is empty in every final design.

Inputs: x = NAND(NAND(a, NOT b), NAND(NOT a, b)), literals by chains of odd parity from the
frozen sources a and b (chain_in; compose_macro.chain_in_par always demanded even parity).

Run from theory/:  python compose_buffer.py [diag] [xor3] [control] [tree] [exact]
"""
import itertools
import sys
import numpy as np
from asi_clock import Clocked
from certify_gates import d, report, NAND, NOT, ID, NXT, DIRS, ANG
from compose_xor import slots
from compose_macro import MAC, single, KEY, lay, audit, wire_near, tight, PRV, PHI

SELF_CL = 1.7
GATE_CL = 1.7


# ---------------------------------------------------------------- clock with spacer initial values

class ClockedInit(Clocked):
    """Clocked whose C islands listed in init_one start at +1 (M1). The initial state is part of
    the problem input (designed arrays), so this is a design choice, not a change of the model."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.init_one = set()

    def _start(self, src_vals):
        v = np.zeros(len(self.nm), int)
        for k in range(len(self.nm)):
            if self.is_input(k):
                v[k] = src_vals[k]
            elif self.nm[k] in self.init_one:
                assert self.lat[k] == "C", "only C islands are read before their first evaluation"
                v[k] = 1
        return v

    def initial(self, tr):
        return self._start(tr[0])

    def ideal_trace(self, assign):
        n = len(self.nm)
        v = self._start([assign[self.copy.get(self.nm[k], self.nm[k])] if self.is_input(k) else 0
                         for k in range(n)])
        trace = []
        for lat, h in self.steps:
            v = v.copy()
            mine = [k for k in range(n) if self.lat[k] == lat and not self.is_input(k)]
            if h < 0:
                v[mine] = 0
            else:
                for k in sorted(mine, key=lambda k: self.depth[k]):
                    v[k] = int(self.fn[k](*[v[self.idx[x]] for x in self.ins[k]]))
            trace.append(v)
        return trace


def new(alpha=0.03, E=1.0, R=1.4):
    sched = [("B", -R), ("A", E), ("C", -R), ("B", E), ("A", -R), ("C", E)]
    return ClockedInit(alpha=alpha, E=E, R=R, angles=ANG, schedule=sched)


def assign_dirs(c, gdir):
    """directions of all computed islands from the directions of the gates (M2): forward along
    wires, backward along input chains (a frozen source has none). Sets c.init_one (M1) and
    returns the direction map; raises on a contradiction."""
    dr = dict(gdir)

    def put(nm, v):
        if nm in dr and dr[nm] != v:
            raise SystemExit(f"direction conflict at {nm}")
        if nm not in dr:
            dr[nm] = v
            return True
        return False

    changed = True
    while changed:
        changed = False
        for k, nm in enumerate(c.nm):
            if c.is_input(k):
                continue
            ins = [x for x in c.ins[k] if not c.is_input(c.idx[x])]
            if len(c.ins[k]) == 2:                       # gate: inputs opposite to the output
                if nm in dr:
                    for x in ins:
                        changed |= put(x, 1 - dr[nm])
                continue
            flip = 1 if c.fn[k] is NOT else 0
            if ins and ins[0] in dr:
                changed |= put(nm, dr[ins[0]] ^ flip)
            if nm in dr and ins:
                changed |= put(ins[0], dr[nm] ^ flip)
    c.dirs = dr
    c.init_one = {nm for nm, v in dr.items() if v == 1 and c.lat[c.idx[nm]] == "C"}
    return dr


# ---------------------------------------------------------------- the rule, as checks

def reader_rule(G, alpha=0.03):
    """reader offsets (vec, kind) of a gate of class G that satisfy (M3)"""
    from asi_clock import dip
    ax = {k: np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]) for k, a in ANG.items()}
    N, P = NXT[G], PRV[G]
    sl = [d(PHI[G]), -d(PHI[G])]
    out = []
    for k in (0, 1):
        for f in (0, 180):
            v = d(DIRS[(G, N)][k] + f)
            dist = [np.linalg.norm(v - s) for s in sl]
            if min(dist) < 0.95:
                continue
            s = sl[int(np.argmin(dist))]
            J = alpha * ax[P] @ dip(s - v, ax[N])
            if (k == 0 and J > 0) or (k == 1 and J < 0):
                out.append((v, k))
    return out


def all_readers(G):
    """every reader offset of a gate of class G at distance >= 0.95 from both slots (for controls)"""
    sl = [d(PHI[G]), -d(PHI[G])]
    out = []
    for k in (0, 1):
        for f in (0, 180):
            v = d(DIRS[(G, NXT[G])][k] + f)
            if min(np.linalg.norm(v - s) for s in sl) >= 0.95:
                out.append((v, k))
    return out


def traces(c):
    return [c.ideal_trace(dict(zip(c.inputs, b))) for b in itertools.product((0, 1), repeat=len(c.inputs))]


def eval_seqs(c, k, trs):
    """per trace: initial value, then the value after each evaluation of k's class"""
    out = []
    for tr in trs:
        seq = [int(c.initial(tr)[k])]
        seq += [int(tr[t][k]) for t, (l, h) in enumerate(c.steps) if l == c.lat[k] and h > 0]
        out.append(seq)
    return out


def monotone_report(c, trs=None):
    """direction of every computed island in the ideal traces: 'r' rising, 'f' falling,
    'c' constant, 'x' non-monotone or rising in one trace and falling in another. The initial
    value counts only for C islands (the only ones read before they evaluate)."""
    trs = trs or traces(c)
    dirs = {}
    for k in range(len(c.nm)):
        if c.is_input(k):
            continue
        kinds = set()
        for seq in eval_seqs(c, k, trs):
            body = seq if c.lat[k] == "C" else seq[1:]
            up = all(a <= b for a, b in zip(body, body[1:]))
            dn = all(a >= b for a, b in zip(body, body[1:]))
            kinds.add("c" if up and dn else "r" if up else "f" if dn else "x")
        kinds.discard("c")
        dirs[c.nm[k]] = "x" if "x" in kinds or len(kinds) > 1 else (kinds.pop() if kinds else "c")
    return dirs


def reader_sides(c, trs=None):
    """for every (input s, reader r of the gate g that reads s) at distance < 1.05: the push of r
    on s (sign of J_sr * spin_r) while s evaluates to 0 and to 1. Hostile: s = 0 pushed up in
    some evaluation AND s = 1 pushed down in some evaluation."""
    trs = trs or traces(c)
    P = np.array(c.pos)
    out = []
    for g in range(len(c.nm)):
        if c.is_input(g):
            continue
        for r in range(len(c.nm)):
            if c.ins[r] != [c.nm[g]]:
                continue
            for sn in c.ins[g]:
                s = c.idx[sn]
                if np.linalg.norm(P[r] - P[s]) > 1.05:
                    continue
                push = {0: set(), 1: set()}
                for tr in trs:
                    init = c.initial(tr)
                    for t, (l, h) in enumerate(c.steps):
                        if l == c.lat[s] and h > 0:
                            rv = (tr[t - 1] if t else init)[r]
                            push[int(tr[t][s])].add(int(np.sign(c.J[s, r] * (2 * rv - 1))))
                out.append(dict(s=c.nm[s], r=c.nm[r], g=c.nm[g], cls=c.lat[g], J=float(c.J[s, r]),
                                push0=sorted(push[0]), push1=sorted(push[1]),
                                hostile=(1 in push[0]) and (-1 in push[1])))
    return out


def race_events(c, trs=None):
    """(E) checked directly: for every gate g and input s next to a reader r of g, count the
    evaluations of s that give 0 while r holds a value other than f_r(g = 1), separately for
    falls (s was 1 at its previous evaluation) and for other cases (first evaluation, reader
    still at its initial value, or s already 0)."""
    trs = trs or traces(c)
    P = np.array(c.pos)
    out = {}
    for g in range(len(c.nm)):
        if c.is_input(g) or len(c.ins[g]) != 2:
            continue
        for r in range(len(c.nm)):
            if c.ins[r] != [c.nm[g]]:
                continue
            r_g1 = int(c.fn[r](1))
            for sn in c.ins[g]:
                s = c.idx[sn]
                if np.linalg.norm(P[r] - P[s]) > 1.05:
                    continue
                falls = other = 0
                for tr in trs:
                    init = c.initial(tr)
                    sval = None
                    for t, (l, h) in enumerate(c.steps):
                        if l != c.lat[s] or h <= 0:
                            continue
                        rv = (tr[t - 1] if t else init)[r]
                        if tr[t][s] == 0 and rv != r_g1:
                            if sval == 1:
                                falls += 1
                            else:
                                other += 1
                        sval = tr[t][s]
                out[(c.nm[g], c.nm[s], c.nm[r])] = (falls, other)
    return out


def rule_check(c, trs=None):
    """measured, not assumed: non-monotone islands (M1/M2 violated somewhere), C islands whose
    start is not their spacer value, hostile reader pairs (M3 or the gate logic violated)"""
    trs = trs or traces(c)
    dirs = monotone_report(c, trs)
    nonmono = [k for k, v in dirs.items() if v == "x"]
    sides = reader_sides(c, trs)
    hostile = [(x["s"], x["r"]) for x in sides if x["hostile"]]
    return dict(non_monotone=nonmono, reader_pairs=len(sides), hostile=hostile)


def true_input_J(c, s):
    """coupling of island s to its own (single) input"""
    return float(c.J[c.idx[s], c.idx[c.ins[c.idx[s]][0]]])


def rule_ok(c, rule):
    """mono: no hostile reader pair and no non-monotone island (the monotone interface);
    strong: a hostile pair is allowed only if the input next to the reader has a strong true
    input, |J_true| >= |J_reader| + 0.01 (window of that input 2(|J_true| - |J_r|) - noise)"""
    rc = rule_check(c)
    if rule == "hostile":     # control: keep only layouts with a hostile pair on a weak input
        return any(abs(true_input_J(c, s)) < abs(c.J[c.idx[s], c.idx[r]]) + 0.01 for s, r in rc["hostile"])
    if rule == "mono":
        return not rc["hostile"] and not rc["non_monotone"]
    for s, r in rc["hostile"]:
        if abs(true_input_J(c, s)) < abs(c.J[c.idx[s], c.idx[r]]) + 0.01:
            return False
    return True


# ---------------------------------------------------------------- diagnosis of compose_macro

def diagnose():
    import compose_macro
    print("== diagnosis: compose_macro XOR with a 3-hop output chain on x (class A), all islands start at 0")
    for G in "ABC":
        ok = reader_rule(G)
        print(f"   gate class {G}: reader offsets satisfying (M3): "
              f"{[(np.round(v, 3).tolist(), 'copy' if k else 'NOT') for v, k in ok] or 'none'}")
    c = compose_macro.build(cl=1.7, kmax_x=4, out_chain=3, max_conflicts=10 ** 6)
    c.finish(cycles=14)
    trs = traces(c)
    mono = monotone_report(c, trs)
    print(f"   {len(c.nm)} islands; non-monotone: {sum(v == 'x' for v in mono.values())}, of them C islands: "
          f"{sum(v == 'x' and c.lat[c.idx[k]] == 'C' for k, v in mono.items())}")
    for x in reader_sides(c, trs):
        print(f"   gate {x['g']} ({x['cls']}): reader {x['r']} next to input {x['s']}, J = {x['J']:+.4f}; "
              f"push while s=0: {x['push0']}, while s=1: {x['push1']}{'  HOSTILE' if x['hostile'] else ''}")
    for nm in ("wqx_11", "wqx_14", "x", "xo_0"):
        if nm in c.idx:
            seqs = eval_seqs(c, c.idx[nm], trs)
            print(f"   {nm:7s} ({c.lat[c.idx[nm]]}) initial + first 8 evaluations, inputs (a,b)=00|01|10|11: " +
                  " | ".join("".join(map(str, s[:9])) for s in seqs))
    r = c.run_certified()
    print(f"   certificate: window {r['window']:+.4f}; tightest {tight(c, 3)}  (the hostile inputs are the tightest islands)")
    sys.stdout.flush()


# ---------------------------------------------------------------- chains and wires

def chain_in(c, slot, cls, L, tag, source_of, center, clearance, avoid=(), pattern=None, neg=0):
    """compose_macro.chain_in_par with a parity argument: the slot island carries the source value
    (neg = 0) or its negation (neg = 1). compose_macro's version checks even parity even when a
    pattern is given, so it can never build a negating chain."""
    def far(q):
        return (all(np.linalg.norm(q - p) >= clearance for p in c.pos)
                and all(np.linalg.norm(q - p) >= clearance for p in avoid))

    def search(path, kinds):
        if len(kinds) == L:
            return (path, kinds) if sum(1 - k for k in kinds) % 2 == neg else None
        pos, cl = path[-1]
        pc = PRV[cl]
        opts = []
        for kind in ((1, 0) if pattern is None else (pattern[len(kinds)],)):
            for fl in (0, 180):
                q = pos - d(DIRS[(pc, cl)][kind] + fl)
                if not far(q) or any(np.linalg.norm(q - p0) < clearance for p0, _ in path[:-1]):
                    continue
                opts.append((-np.linalg.norm(q - center), q, kind))
        for _, q, kind in sorted(opts, key=lambda t: t[0]):
            r = search(path + [(q, pc)], kinds + [kind])
            if r:
                return r
        return None

    r = search([(np.array(slot), cls)], [])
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


def wires_dir(ctx, s0, cls0, readers, kmax, goal_cls, cl, src_cluster, min_len=0):
    """compose_macro.wires_from (straight 3-hop macros, clearances unchanged); goal_cls None: any
    end class. Returns [(islands [(pos, cls, kind)], parity relative to the source island)]."""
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

    def emit(isl, par):
        if (goal_cls is None or isl[-1][1] == goal_cls) and len(isl) >= min_len:
            res.append((isl, par))

    def tails(isl, own, par):
        emit(isl, par)
        cls = isl[-1][1]
        for v1, k1 in single(cls):
            q1 = own[-1] + v1; c1 = NXT[cls]
            if not ok(q1, own, len(own)):
                continue
            emit(isl + [(q1, c1, k1)], par ^ (1 - k1))
            for v2, k2 in single(c1):
                q2 = q1 + v2; c2 = NXT[c1]
                if ok(q2, own + [q1], len(own) + 1):
                    emit(isl + [(q1, c1, k1), (q2, c2, k2)], par ^ (1 - k1) ^ (1 - k2))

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


# ---------------------------------------------------------------- two-level NAND trees

def gate_with_inputs(c, near, name, cls, pos, lits, L_in, cl, avoid=()):
    """NAND gate `name` at pos with two input chains from frozen sources; lits = [(source, neg)]"""
    ins = [f"{name}i{k}" for k in range(2)]
    c.add(name, cls, pos, fn=NAND, ins=ins)
    near[name] = ({name}, set())
    rds = tuple(pos + v for v, _ in all_readers(cls))
    for slot, tag, (srcnm, neg) in zip(slots(c, pos, cls), ins, lits):
        n0 = len(c.nm)
        chain_in(c, slot, PRV[cls], L_in, tag, srcnm, pos, cl, avoid=rds + tuple(avoid), neg=neg)
        for nm in c.nm[n0:]:
            near[nm] = ({name} if nm == tag else set(), set())


def offsets(cls, rmin=4.0, rmax=9.0):
    """class-preserving offsets for the second first-level gate: sums of one or two macros"""
    vs = {}
    for h1, _ in MAC[cls]:
        v1 = sum(v for v, _ in h1)
        vs[KEY(v1)] = v1
        for h2, _ in MAC[cls]:
            v2 = v1 + sum(v for v, _ in h2)
            vs[KEY(v2)] = v2
    out = [v for v in vs.values() if rmin <= np.linalg.norm(v) <= rmax]
    return sorted(out, key=lambda v: (round(np.linalg.norm(v), 3), round(np.arctan2(v[1], v[0]), 3)))


def build_tree(Gg, Gh, lits_u, lits_v, du=1, cl=1.7, kmax=3, alpha=0.03, R=1.4, L_in=3, cycles=16,
               verbose=True, max_offsets=60, skip=0, out_len=4, x_readers=None, want_window=0.0,
               max_cert=30, rule="mono"):
    """x = NAND(u, v), u = NAND(lits_u), v = NAND(lits_v); u, v in class Gg with direction du,
    x in class Gh (direction 1 - du), read by its (M3) reader plus a wire to o (out_len islands).
    Wires u -> x and v -> x carry u and v (even parity). Returns the first layout that passes the
    audit and the measured rule check and whose float window exceeds want_window."""
    rds_x = x_readers if x_readers is not None else reader_rule(Gh)
    stats = dict(offsets=0, chains=0, meets=0, collide=0, near_x=0, no_out=0, audit=0, rule=0, cert=0)
    found = 0
    best = None
    for D in offsets(Gg)[:max_offsets]:
        stats["offsets"] += 1
        c0 = new(alpha=alpha, R=R); near0 = {}
        avoid_u = tuple(D + v for v, _ in all_readers(Gg)) + (D,)
        try:
            gate_with_inputs(c0, near0, "u", Gg, np.zeros(2), lits_u, L_in, cl, avoid=avoid_u)
            gate_with_inputs(c0, near0, "v", Gg, D, lits_v, L_in, cl)
        except SystemExit:
            continue
        stats["chains"] += 1
        base = list(zip(c0.nm, c0.pos))
        P = np.array([p for _, p in base])
        W = {}
        for g, gp in (("u", np.zeros(2)), ("v", D)):
            src = {g, f"{g}i0", f"{g}i1"}
            W[g] = [w for w, par in wires_dir(base, gp, Gg, reader_rule(Gg), kmax, PRV[Gh], cl, src) if par == 0]
        idx_v = {}
        for w in W["v"]:
            idx_v.setdefault(KEY(w[-1][0]), []).append(w)
        phi = d(PHI[Gh])
        combos = []
        for wu in W["u"]:
            eu = wu[-1][0]
            for sgn in (+1, -1):
                X = eu - sgn * phi
                for wv in idx_v.get(KEY(X - sgn * phi), []):
                    stats["meets"] += 1
                    if any(np.linalg.norm(a[0] - b[0]) < cl for a in wu[:-1] for b in wv[:-1]) or \
                       any(np.linalg.norm(a[0] - b[0]) < cl for a in wu[-1:] for b in wv[:-2]) or \
                       any(np.linalg.norm(a[0] - b[0]) < cl for a in wv[-1:] for b in wu[:-2]):
                        stats["collide"] += 1; continue
                    if any(np.linalg.norm(a[0] - X) < GATE_CL for a in wu[:-1] + wv[:-1]) or \
                       np.min(np.linalg.norm(P - X, axis=1)) < cl:
                        stats["near_x"] += 1; continue
                    combos.append((len(wu) + len(wv), wu, wv, X))
        combos.sort(key=lambda t: t[0])
        for L, wu, wv, X in combos[:40]:
            ctx = base + [(f"wu{k}", p) for k, (p, _, _) in enumerate(wu)] + \
                  [(f"wv{k}", p) for k, (p, _, _) in enumerate(wv)] + [("x", X)]
            src = {"x", f"wu{len(wu) - 1}", f"wv{len(wv) - 1}", f"wu{len(wu) - 2}", f"wv{len(wv) - 2}"}
            outs = [w for w, par in wires_dir(ctx, X, Gh, rds_x, 1, None, cl, src, min_len=out_len)]
            if not outs:
                stats["no_out"] += 1; continue
            ctr = np.mean([p for _, p in ctx], axis=0)
            outs.sort(key=lambda w: -np.linalg.norm(w[-1][0] - ctr))
            for wo in outs[:4]:
                c = new(alpha=alpha, R=R); near = {}
                gate_with_inputs(c, near, "u", Gg, np.zeros(2), lits_u, L_in, cl, avoid=avoid_u)
                gate_with_inputs(c, near, "v", Gg, D, lits_v, L_in, cl)
                lu = lay(c, "u", wu, "wux"); lv = lay(c, "v", wv, "wvx")
                wire_near(near, "wux", len(wu), "u", "x"); wire_near(near, "wvx", len(wv), "v", "x")
                c.add("x", Gh, X, fn=NAND, ins=[lu, lv]); near["x"] = ({"x"}, set())
                lo = lay(c, "x", wo, "wxo"); wire_near(near, "wxo", len(wo), "x", "-")
                c.near = near; c.out_name = lo
                worst, worst_self, pair = audit(c, cl)
                if worst < cl or worst_self < SELF_CL:
                    stats["audit"] += 1; continue
                if rule == "mono":
                    try:
                        assign_dirs(c, {"u": du, "v": du, "x": 1 - du})
                    except SystemExit:
                        stats["rule"] += 1; continue
                c.finish(cycles=cycles)
                if x_readers is None and not rule_ok(c, rule):
                    stats["rule"] += 1; continue
                if stats["cert"] >= max_cert:
                    break
                stats["cert"] += 1
                w = c.run_certified()["window"]
                if best is None or w > best[0]:
                    best = (w, c, dict(D=D, X=X, wu=len(wu), wv=len(wv), wo=len(wo), audit=(worst, worst_self, pair)))
                if w > want_window:
                    if found < skip:
                        found += 1; continue
                    break
            if best and best[0] > want_window and found >= skip:
                break
        if best and best[0] > want_window and found >= skip:
            break
        if stats["cert"] >= max_cert:
            break
    if verbose:
        print(f"  search: {stats}")
    if best is None:
        raise SystemExit("no tree layout")
    w, c, info = best
    if verbose:
        print(f"  u (0,0), v {np.round(info['D'], 3)}, x {np.round(info['X'], 3)}, o {np.round(c.pos[c.idx[c.out_name]], 3)}; "
              f"wires u->x {info['wu']}, v->x {info['wv']}, x->o {info['wo']}; audit: min foreign "
              f"{info['audit'][0]:.3f} {info['audit'][2]}, min self {info['audit'][1]:.3f}; float window {w:+.4f}")
    return c


# ---------------------------------------------------------------- evaluation

def evaluate(name, c, fn_out, exact=False):
    trs = traces(c)
    rc = rule_check(c, trs)
    o = c.out_name
    vals = {b: c.value_after_eval(dict(zip(c.inputs, b)), o) for b in itertools.product((0, 1), repeat=len(c.inputs))}
    want = {b: fn_out(*b) for b in vals}
    rel = "o = f" if all(vals[b] == want[b] for b in vals) else ("o = NOT f" if all(vals[b] != want[b] for b in vals) else "o WRONG")
    nC1 = len(c.init_one)
    print(f"  C islands starting at 1 (falling, M1): {nC1}; non-monotone islands: {rc['non_monotone'] or 'none'}; "
          f"reader pairs {rc['reader_pairs']}, hostile {rc['hostile'] or 'none'}")
    for x in reader_sides(c, trs):
        print(f"    gate {x['g']} ({x['cls']}): reader {x['r']} next to {x['s']} (true input J {true_input_J(c, x['s']):+.4f}), "
              f"J {x['J']:+.4f}, push while s=0 {x['push0']}, while s=1 {x['push1']}"
              f"{'  HOSTILE' if x['hostile'] else ''}")
        for nm in (x['s'], x['g'], x['r']):
            seqs = eval_seqs(c, c.idx[nm], trs)
            print(f"      {nm:7s} ({c.lat[c.idx[nm]]}) initial + evaluations 1..10 per input: " +
                  " | ".join("".join(map(str, s[:11])) for s in seqs[:4]))
    print(f"  race events (E) per (gate, input next to its reader): (falls against the reader, other evaluations against it): "
          f"{race_events(c, trs)}")
    print(f"  ideal output {o} over inputs {c.inputs} (binary order): {[vals[b] for b in sorted(vals)]} -> {rel}")
    report(f"{name} ({len(c.nm)} isl, dmin {c.dmin:.3f})", c)
    print("   tightest:", tight(c, 6))
    sys.stdout.flush()
    if exact:
        exact_check(c)


def exact_check(c):
    from certify_exact import ExactCert
    X = ExactCert(c, ANG, "dyadic")
    dev, wid = X.J_check()
    X.collect()
    X.synth_hc()
    sl = X.slacks(X.hc)
    ok0 = all(s > 0 for _, _, s, _, _ in sl)
    win = min(X.window.values())
    tightk = min(X.window, key=X.window.get)
    eta = X.max_eta(X.hc) if ok0 else None
    ok_eta = X.holds(X.hc, eta) if eta is not None else False
    kinds = {}
    for kind, k, s, M, _ in sl:
        if kind not in kinds or s < kinds[kind]:
            kinds[kind] = s
    print(f"  ExactCert [dyadic]: J max |exact - float| {dev:.1e}, enclosure width {wid:.1e}; evaluate steps "
          f"starting at +1: {X.memoryless_violations}; constant islands: {X.constant or 'none'}")
    print(f"  exact window (lower bound) {float(win):+.6f} at {c.nm[tightk]}; all conditions > 0 at eta = 0: {ok0}; "
          f"max eta {float(eta) if eta is not None else None}, re-verified exactly: {ok_eta}")
    print("  exact slacks per kind: " + ", ".join(f"{k} {float(v):+.4f}" for k, v in sorted(kinds.items())))
    sys.stdout.flush()


XOR = lambda a, b: a ^ b
TREE = lambda a, b, cc, dd: 1 - ((1 - (a & b)) & (1 - (cc & dd)))
XLITS = ([("a", 0), ("b", 1)], [("a", 1), ("b", 0)])          # NAND(a, NOT b), NAND(NOT a, b)

if __name__ == "__main__":
    parts = sys.argv[1:] or ["diag", "xor3", "control", "tree"]
    ex = "exact" in parts
    if "diag" in parts:
        diagnose()
    if "xor3" in parts:
        for Gg, Gh, du in (("B", "C", 1), ("B", "B", 1)):
            print(f"== XOR from three NANDs, x = NAND(NAND(a, NOT b), NAND(NOT a, b)); u, v in {Gg}, x in {Gh}; "
                  f"x read out by its reader and >= 3 further hops; filter: no hostile reader pair on a weak input")
            sys.stdout.flush()
            try:
                c = build_tree(Gg, Gh, *XLITS, du=du, kmax=4, rule="strong", max_cert=10)
            except SystemExit as e:
                print("  layout failed:", e); continue
            evaluate("XOR3 + readout", c, XOR, exact=ex)
    if "control" in parts:
        print("== control: the same search, keeping only layouts WITH a hostile reader pair on a weak input")
        sys.stdout.flush()
        try:
            c = build_tree("B", "B", *XLITS, du=1, kmax=4, rule="hostile", max_cert=3, want_window=9.0)
            evaluate("XOR3 control (hostile)", c, XOR)
        except SystemExit as e:
            print("  layout failed:", e)
        print("== control: x in class A with its copy reader (no reader position satisfies M3)")
        sys.stdout.flush()
        try:
            c = build_tree("C", "A", *XLITS, du=0, kmax=4, rule="none", x_readers=all_readers("A"),
                           max_cert=3, want_window=9.0)
            evaluate("XOR3 control (x in A)", c, XOR)
        except SystemExit as e:
            print("  layout failed:", e)
    if "tree" in parts:
        for Gg, Gh, du in (("B", "B", 1), ("B", "C", 1)):
            print(f"== two-level NAND tree x = NAND(NAND(a, b), NAND(c, d)); u, v in {Gg}, x in {Gh}; read out")
            sys.stdout.flush()
            try:
                c = build_tree(Gg, Gh, [("a", 0), ("b", 0)], [("c", 0), ("d", 0)], du=du, kmax=4, rule="strong",
                               max_cert=10)
            except SystemExit as e:
                print("  layout failed:", e); continue
            evaluate("tree + readout", c, TREE, exact=ex)

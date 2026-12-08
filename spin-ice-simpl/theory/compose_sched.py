"""A delay schedule that guarantees the race rule (E) of compose_buffer.py at any depth.

THE SPACER. Under the six-step clock only the start values of the C islands are ever read
(A is evaluated before anything reads it, B is reset first), so the start state is a free
design choice and determines everything an island shows before real data reach it. Give every
computed island a SPACER value and start from the SPACER STATE:

  * a NAND gate has spacer NAND(spacer of its inputs) (= 1 under rule (R) below);
  * an island of a wire has the spacer of its predecessor, inverted by a NOT hop;
  * a chain from a frozen source has a chosen spacer at its slot island (the gate input),
    propagated backwards along the chain (a "virtual" source value);
  * init_one = the C islands whose spacer is 1 (fixed by the layout alone, not by the inputs).

THE ARRIVAL. Phase position P: a frozen source of class C, A, B has P = 0, 1, 2; a wire island
has P(pred) + 1; a gate has max P(inputs) + 1. Island i carries its final value from its
evaluation number ceil(P(i) / 3) on (the clock moves three hops per cycle). Two inputs of one
gate have the same class, so comparing their P compares their arrival cycles.

RULE (R), per NAND gate: the input that arrives LAST has spacer 0; on a tie, at least one
input has spacer 0. Consequences (proof sketch in compose_sched.md, measured below):
  L1  every island changes at most once, from its spacer to its final value, and not after
      its predicted arrival cycle (induction over P);
  L2  (E) holds at every gate, whichever input sits next to the reader: the reader-side input
      s can fall only at its own arrival; then the other input t still shows spacer 0
      (t arrives no earlier, or s has spacer 0 and cannot fall), so the gate was 1.
A late input driven by a gate (spacer 1) must therefore come through a wire of odd parity.

Designs: a two-level tree x = NAND(u, NOT v) in which the timing binds (the even wire u->x
next to x's reader may fall; the odd wire v->x must be the longer one), with a timing control
(odd wire shorter), a spacer control (same geometry, v's chains with spacer 1 so v has spacer
0) and the all-zero start; and ripples of depth 3 and 4, g_{k+1} = NAND(chain_k, NOT g_k).

Run from theory/:  python compose_sched.py [tree] [ripple3] [ripple4] [exact]
"""
import copy
import itertools
import math
import sys
import time
import numpy as np
from certify_gates import d, report, NAND, NOT, ID, NXT
from compose_xor import slots
from compose_macro import KEY, lay, audit, wire_near, tight, PRV, PHI
from compose_buffer import (new, chain_in, wires_dir, gate_with_inputs, offsets, reader_rule, all_readers,
                            traces, eval_seqs, race_events, exact_check, SELF_CL, GATE_CL)

O = {"C": 0, "A": 1, "B": 2}


# ---------------------------------------------------------------- spacer state and arrival, from structure

def spacers(c, slot_sp):
    """spacer of every computed island; slot_sp: chain slot island -> chosen spacer"""
    sp = {}
    for slot, val in slot_sp.items():
        cur = c.idx[slot]
        sp[slot] = val
        while True:
            pred = c.idx[c.ins[cur][0]]
            if c.is_input(pred):
                break
            sp[c.nm[pred]] = sp[c.nm[cur]] ^ (1 if c.fn[cur] is NOT else 0)
            cur = pred

    def get(k):
        nm = c.nm[k]
        if nm not in sp:
            if len(c.ins[k]) == 2:
                sp[nm] = int(NAND(*[get(c.idx[x]) for x in c.ins[k]]))
            else:
                pred = c.idx[c.ins[k][0]]
                assert not c.is_input(pred), f"{nm}: chain island without a chosen slot spacer"
                sp[nm] = get(pred) ^ (1 if c.fn[k] is NOT else 0)
        return sp[nm]

    for k in range(len(c.nm)):
        if not c.is_input(k):
            get(k)
    return sp


def set_spacer_state(c, sp):
    c.init_one = {nm for nm, v in sp.items() if v == 1 and c.lat[c.idx[nm]] == "C"}


def phase_pos(c):
    P = {}

    def get(k):
        if k not in P:
            P[k] = O[c.lat[k]] if c.is_input(k) else 1 + max(get(c.idx[x]) for x in c.ins[k])
        return P[k]

    for k in range(len(c.nm)):
        get(k)
    return {c.nm[k]: v for k, v in P.items()}


def rule_R(c, sp, P):
    """gates violating (R): [(gate, (input, P, spacer), (input, P, spacer))]"""
    bad = []
    for k in range(len(c.nm)):
        if c.is_input(k) or len(c.ins[k]) != 2:
            continue
        a, b = c.ins[k]
        if P[a] != P[b]:
            late = a if P[a] > P[b] else b
            ok = sp[late] == 0
        else:
            ok = min(sp[a], sp[b]) == 0
        if not ok:
            bad.append((c.nm[k], (a, P[a], sp[a]), (b, P[b], sp[b])))
    return bad


def lemma_check(c, sp, P, trs):
    """L1 measured on the ideal traces of every input: (islands x inputs with more than one change,
    with a pre-arrival value other than the spacer, with a change after the predicted arrival)"""
    multi = wrong_spacer = late = 0
    for k in range(len(c.nm)):
        if c.is_input(k):
            continue
        nm = c.nm[k]
        arr = math.ceil(P[nm] / 3)
        for seq in eval_seqs(c, k, trs):
            first = 0 if c.lat[k] == "C" else 1          # the start value counts only for C
            body = seq[first:]
            if sum(x != y for x, y in zip(body, body[1:])) > 1:
                multi += 1
            if any(seq[i] != sp[nm] for i in range(first, min(arr, len(seq)))):
                wrong_spacer += 1
            if any(seq[i] != seq[-1] for i in range(max(arr, first), len(seq))):
                late += 1
    return multi, wrong_spacer, late


def race_total(c, trs):
    r = race_events(c, trs)
    return sum(f for f, _ in r.values()), sum(o for _, o in r.values()), r


def cycles_for(c):
    """predicted arrival of the last island + 2 cycles"""
    P = phase_pos(c)
    return max(math.ceil(v / 3) for v in P.values()) + 2


def prepare(c, slot_sp):
    """finish c with the spacer state; returns (sp, P)"""
    sp = spacers(c, slot_sp)
    set_spacer_state(c, sp)
    c.finish(cycles=cycles_for(c))
    return sp, phase_pos(c)


# ---------------------------------------------------------------- two-level tree with a binding schedule

def tree_layouts(Gg, Gh, lits_u, lits_v, par_u, par_v, reader_at, kmax=4, cl=1.7, L_in=3, out_len=4,
                 max_offsets=60, alpha=0.03, R=1.4, fix=None, max_combos=60):
    """yield (c, info) for x = NAND(wire from u, wire from v), u = NAND(lits_u), v = NAND(lits_v) in
    class Gg, x in Gh, the wires of parity par_u / par_v relative to u / v (adapted from
    compose_buffer.build_tree, which demands parity 0 on both); reader_at: the input of x ('u' or
    'v') next to x's reader. fix = (D, X): only layouts with these gate positions."""
    rds_x = reader_rule(Gh)
    D_list = offsets(Gg)[:max_offsets] if fix is None else [fix[0]]
    for D in D_list:
        c0 = new(alpha=alpha, R=R); near0 = {}
        avoid_u = tuple(D + v for v, _ in all_readers(Gg)) + (D,)
        try:
            gate_with_inputs(c0, near0, "u", Gg, np.zeros(2), lits_u, L_in, cl, avoid=avoid_u)
            gate_with_inputs(c0, near0, "v", Gg, D, lits_v, L_in, cl)
        except SystemExit:
            continue
        base = list(zip(c0.nm, c0.pos))
        P = np.array([p for _, p in base])
        W = {}
        for g, gp, par in (("u", np.zeros(2), par_u), ("v", D, par_v)):
            src = {g, f"{g}i0", f"{g}i1"}
            W[g] = [w for w, pr in wires_dir(base, gp, Gg, reader_rule(Gg), kmax, PRV[Gh], cl, src) if pr == par]
        idx_v = {}
        for w in W["v"]:
            idx_v.setdefault(KEY(w[-1][0]), []).append(w)
        phi = d(PHI[Gh])
        combos = []
        for wu in W["u"]:
            eu = wu[-1][0]
            for sgn in (+1, -1):
                X = eu - sgn * phi
                if fix is not None and np.linalg.norm(X - fix[1]) > 1e-6:
                    continue
                for wv in idx_v.get(KEY(X - sgn * phi), []):
                    if any(np.linalg.norm(a[0] - b[0]) < cl for a in wu[:-1] for b in wv[:-1]) or \
                       any(np.linalg.norm(a[0] - b[0]) < cl for a in wu[-1:] for b in wv[:-2]) or \
                       any(np.linalg.norm(a[0] - b[0]) < cl for a in wv[-1:] for b in wu[:-2]):
                        continue
                    if any(np.linalg.norm(a[0] - X) < GATE_CL for a in wu[:-1] + wv[:-1]) or \
                       np.min(np.linalg.norm(P - X, axis=1)) < cl:
                        continue
                    combos.append((len(wu) + len(wv), wu, wv, X))
        combos.sort(key=lambda t: t[0])
        for L, wu, wv, X in combos[:max_combos]:
            ctx = base + [(f"wu{k}", p) for k, (p, _, _) in enumerate(wu)] + \
                  [(f"wv{k}", p) for k, (p, _, _) in enumerate(wv)] + [("x", X)]
            src = {"x", f"wu{len(wu) - 1}", f"wv{len(wv) - 1}", f"wu{len(wu) - 2}", f"wv{len(wv) - 2}"}
            side_end = (wu if reader_at == "u" else wv)[-1][0]
            outs = [w for w, _ in wires_dir(ctx, X, Gh, rds_x, 1, None, cl, src, min_len=out_len)
                    if np.linalg.norm(w[0][0] - side_end) < 1.05]
            if not outs:
                continue
            ctr = np.mean([p for _, p in ctx], axis=0)
            outs.sort(key=lambda w: -np.linalg.norm(w[-1][0] - ctr))
            for wo in outs[:2]:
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
                    continue
                yield c, dict(D=D, X=X, wu=len(wu), wv=len(wv), wo=len(wo), audit=(worst, worst_self, pair))


TREE_SLOTS_OK = {"ui0": 0, "ui1": 0, "vi0": 0, "vi1": 0}
TREE_SLOTS_BAD = {"ui0": 0, "ui1": 0, "vi0": 1, "vi1": 1}       # v: tie with both spacers 1 -> v spacer 0


def select(gen, slot_sp, want_rule, max_cert=6, want_window=0.0, label=""):
    """first layout whose rule (R) status is want_rule (True: no violation), whose race counter
    agrees (0 for a rule-abiding layout) and, for want_rule, whose float window > want_window"""
    best, ncert, seen = None, 0, 0
    t0 = time.time()
    for c, info in gen:
        seen += 1
        sp, P = prepare(c, slot_sp)
        bad = rule_R(c, sp, P)
        if bool(bad) == want_rule:
            continue
        trs = traces(c)
        falls, other, _ = race_total(c, trs)
        if want_rule and (falls or other):
            print(f"  !! layout obeys (R) but race counter = ({falls}, {other}): counter-example to L2")
            return c, info, sp, P
        if not want_rule:
            return c, info, sp, P
        ncert += 1
        w = c.run_certified()["window"]
        if best is None or w > best[0]:
            best = (w, c, info, sp, P)
        if w > want_window or ncert >= max_cert:
            break
    print(f"  {label} search: {seen} audited layouts, {ncert} certified, {time.time() - t0:.0f} s")
    if best is None:
        raise SystemExit("no layout")
    return best[1:]


# ---------------------------------------------------------------- ripple: g_{k+1} = NAND(chain_k, NOT g_k)

def ripple(classes, lits, slot_sp_chain, kmax=3, cl=1.7, L_in=3, out_len=4, alpha=0.03, R=1.4, branch=5,
           max_cert=4, want_window=0.0, budget=900):
    """g1 = NAND(lits[0], lits[1]) by chains; g_k = NAND(chain from lits[k], odd wire from g_{k-1}).
    slot_sp_chain: spacer of the chain slot islands (g1i0, g1i1, then one per later gate).
    Depth-first search with `branch` wires per stage; returns the best certified layout."""
    t0 = time.time()
    found = []
    stats = dict(nodes=0, chain_blocked=0, audit=0, rule=0, race=0, cert=0)

    def slot_spacer(c):
        out = {"g1i0": slot_sp_chain[0], "g1i1": slot_sp_chain[1]}
        for k in range(2, len(classes) + 1):
            if f"g{k}c" in c.idx:
                out[f"g{k}c"] = slot_sp_chain[k]
        return out

    def finish_and_test(c, near):
        g = f"g{len(classes)}"
        ctx = list(zip(c.nm, c.pos))
        gp = c.pos[c.idx[g]]
        src = {g, f"{g}c"} | {nm for nm in c.nm if nm.startswith(f"w{len(classes) - 1}{len(classes)}_")}
        outs = [w for w, _ in wires_dir(ctx, gp, classes[-1], reader_rule(classes[-1]), 1, None, cl, src,
                                        min_len=out_len)]
        ctr = np.mean(np.array(c.pos), axis=0)
        outs.sort(key=lambda w: -np.linalg.norm(w[-1][0] - ctr))
        for wo in outs[:2]:
            cc = copy.deepcopy(c); nr = dict(near)
            lo = lay(cc, g, wo, "wout"); wire_near(nr, "wout", len(wo), g, "-")
            cc.near = nr; cc.out_name = lo
            worst, worst_self, _ = audit(cc, cl)
            if worst < cl or worst_self < SELF_CL:
                stats["audit"] += 1; continue
            sp, P = prepare(cc, slot_spacer(cc))
            if rule_R(cc, sp, P):
                stats["rule"] += 1; continue
            trs = traces(cc)
            falls, other, _ = race_total(cc, trs)
            if falls or other:
                stats["race"] += 1
                print(f"  !! ripple obeys (R) but race counter = ({falls}, {other})")
                continue
            stats["cert"] += 1
            w = cc.run_certified()["window"]
            found.append((w, cc, sp, P))
            return w > want_window

    def stage(c, near, k):
        """c holds g1..g_{k-1}; place g_k"""
        stats["nodes"] += 1
        if time.time() - t0 > budget or stats["cert"] >= max_cert:
            return True
        if k > len(classes):
            return finish_and_test(c, near)
        gprev, cprev, cls = f"g{k - 1}", classes[k - 2], classes[k - 1]
        gp = c.pos[c.idx[gprev]]
        ctx = list(zip(c.nm, c.pos))
        src = {gprev, f"{gprev}i0", f"{gprev}i1", f"{gprev}c"} | \
              {nm for nm in c.nm if nm.startswith(f"w{k - 2}{k - 1}_")}
        W = [w for w, par in wires_dir(ctx, gp, cprev, reader_rule(cprev), kmax, PRV[cls], cl, src) if par == 1]
        ctr = np.mean(np.array(c.pos), axis=0)
        W.sort(key=lambda w: (len(w), -np.linalg.norm(w[-1][0] - ctr)))
        phi = d(PHI[cls])
        tried = 0
        for w in W:
            if tried >= branch:
                break
            P0 = np.array(c.pos)
            for sgn in (+1, -1):
                X = w[-1][0] - sgn * phi
                if any(np.linalg.norm(a[0] - X) < GATE_CL for a in w[:-1]) or np.min(np.linalg.norm(P0 - X, axis=1)) < cl:
                    continue
                cc = copy.deepcopy(c); nr = dict(near)
                g = f"g{k}"
                lw = lay(cc, gprev, w, f"w{k - 1}{k}"); wire_near(nr, f"w{k - 1}{k}", len(w), gprev, g)
                slot = X - sgn * phi
                rds = tuple(X + v for v, _ in all_readers(cls))
                n0 = len(cc.nm)
                try:
                    tag = f"{g}c"
                    chain_in(cc, slot, PRV[cls], L_in, tag, lits[k][0], X, cl, avoid=rds, neg=lits[k][1])
                except SystemExit:
                    stats["chain_blocked"] += 1; continue
                cc.add(g, cls, X, fn=NAND, ins=[tag, lw]); nr[g] = ({g}, set())
                for nm in cc.nm[n0:]:
                    if nm != g:
                        nr[nm] = ({g} if nm == tag else set(), set())
                cc.near = nr
                worst, worst_self, _ = audit(cc, cl)
                if worst < cl or worst_self < SELF_CL:
                    stats["audit"] += 1; continue
                tried += 1
                if stage(cc, nr, k + 1):
                    return True
        return False

    c = new(alpha=alpha, R=R); near = {}
    gate_with_inputs(c, near, "g1", classes[0], np.zeros(2), [lits[0], lits[1]], L_in, cl)
    stage(c, near, 2)
    print(f"  ripple search: {stats}, {time.time() - t0:.0f} s")
    if not found:
        raise SystemExit("no ripple layout")
    w, c, sp, P = max(found, key=lambda t: t[0])
    return c, sp, P


# ---------------------------------------------------------------- evaluation

def show(name, c, sp, P, fn_out, exact=False, sims=True):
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
            nxt = [x for x in (a, b) if rd and np.linalg.norm(c.pos[c.idx[x]] - c.pos[c.idx[rd[0]]]) < 1.05]
            print(f"    gate {c.nm[k]} ({c.lat[k]}, spacer {sp[c.nm[k]]}, P {P[c.nm[k]]}): inputs "
                  f"{a} (P {P[a]}, spacer {sp[a]}), {b} (P {P[b]}, spacer {sp[b]}); reader {rd} next to {nxt}")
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
    if sims:
        report(f"{name} ({len(c.nm)} isl, dmin {c.dmin:.3f}, {c.cycles} cycles)", c)
    else:
        r = c.run_certified()
        own = c.check()
        print(f"{name} ({len(c.nm)} isl) window {r['window']:+.4f} | wrong own {own[0]}/{own[1]} (flatspin not run)")
    print("   tightest:", tight(c, 6))
    sys.stdout.flush()
    if exact:
        exact_check(c)


def tree_fn(neg_v=True):
    def f(a):
        u = 1 - (a["a"] & a["b"]); v = 1 - (a["c"] & a["d"])
        return 1 - (u & (1 - v))
    return f


def ripple_fn(lits):
    def f(a):
        val = lambda s, n: a[s] ^ n
        g = 1 - (val(*lits[0]) & val(*lits[1]))
        for k in range(2, len(lits)):
            g = 1 - (val(*lits[k]) & (1 - g))
        return g
    return f


if __name__ == "__main__":
    parts = sys.argv[1:] or ["tree", "ripple3", "ripple4"]
    ex = "exact" in parts
    T0 = time.time()
    if "tree" in parts:
        lu, lv = [("a", 0), ("b", 0)], [("c", 0), ("d", 0)]
        for Gg, Gh in (("B", "B"), ("B", "C")):
            print(f"== tree x = NAND(u, NOT v), u = NAND(a, b), v = NAND(c, d); u, v in {Gg}, x in {Gh}; "
                  f"wire u->x even (spacer 1) next to x's reader, wire v->x odd (spacer 0)")
            sys.stdout.flush()
            try:
                c, info, sp, P = select(tree_layouts(Gg, Gh, lu, lv, 0, 1, "u"), TREE_SLOTS_OK, True,
                                        label="rule (R)")
            except SystemExit as e:
                print("  layout failed:", e); continue
            print(f"  u (0,0), v {np.round(info['D'], 3)}, x {np.round(info['X'], 3)}; wires u->x {info['wu']}, "
                  f"v->x {info['wv']}, x->o {info['wo']}; audit min foreign {info['audit'][0]:.3f}, "
                  f"min self {info['audit'][1]:.3f}")
            show(f"tree {Gg}{Gh} (R)", c, sp, P, tree_fn(), exact=ex)
            print(f"-- control (spacer): same layout, v's chains with spacer 1 (v spacer 0, x sees two spacer-1 inputs)")
            c2 = copy.deepcopy(c); c2.finish(cycles=c.cycles)
            sp2 = spacers(c2, TREE_SLOTS_BAD); set_spacer_state(c2, sp2)
            show(f"tree {Gg}{Gh} spacer control", c2, sp2, P, tree_fn())
            print(f"-- the rule-abiding layout from the all-zero start (spacer state not used)")
            c3 = copy.deepcopy(c); c3.init_one = set()
            show(f"tree {Gg}{Gh} all-zero start", c3, sp, P, tree_fn())
            print(f"-- control (timing): odd wire v->x SHORTER than even wire u->x (late input spacer 1); same u, v, x "
                  f"if such wires exist there, else the first such layout of the same search")
            sys.stdout.flush()
            try:
                def timing_gen():
                    for fx in ((info["D"], info["X"]), None):
                        for cc in tree_layouts(Gg, Gh, lu, lv, 0, 1, "u", fix=fx, max_combos=400):
                            if cc[1]["wv"] < cc[1]["wu"]:
                                yield cc
                c4, info4, sp4, P4 = select(timing_gen(), TREE_SLOTS_OK, False, label="timing control")
                same = np.allclose(info4["D"], info["D"]) and np.allclose(info4["X"], info["X"])
                print(f"  u (0,0), v {np.round(info4['D'], 3)}, x {np.round(info4['X'], 3)} (same gate positions: {same}); "
                      f"wires u->x {info4['wu']}, v->x {info4['wv']}, x->o {info4['wo']}")
                show(f"tree {Gg}{Gh} timing control", c4, sp4, P4, tree_fn())
            except SystemExit as e:
                print("  control layout failed:", e)
            print(f"  [elapsed {time.time() - T0:.0f} s]")
    for part, classes, lits, sps in (
            ("ripple3", ["B", "C", "B"], [("a", 0), ("b", 0), ("c", 0), ("d", 1)], (1, 0, 1, 1)),
            ("ripple4", ["B", "C", "B", "C"], [("a", 0), ("b", 0), ("c", 0), ("d", 1), ("e", 0)], (0, 1, 1, 1, 1))):
        if part not in parts:
            continue
        print(f"== ripple of depth {len(classes)}: g1 = NAND(a, b), g(k+1) = NAND(chain, NOT g(k)), classes {classes}, "
              f"literals {lits}; chain slot spacers {sps} (spacer-1 chains may fall)")
        sys.stdout.flush()
        try:
            c, sp, P = ripple(classes, lits, sps)
        except SystemExit as e:
            print("  layout failed:", e); continue
        show(f"ripple depth {len(classes)} (R)", c, sp, P, ripple_fn(lits), exact=ex)
        print(f"-- control (spacer): same layout, g1's chains both with spacer 1 (g1 spacer 0, tie with two spacer-1 inputs)")
        c2 = copy.deepcopy(c); c2.finish(cycles=c.cycles)
        sl = {"g1i0": 1, "g1i1": 1}
        sl.update({f"g{k}c": sps[k] for k in range(2, len(classes) + 1)})
        sp2 = spacers(c2, sl); set_spacer_state(c2, sp2)
        show(f"ripple depth {len(classes)} spacer control", c2, sp2, P, ripple_fn(lits))
        print(f"-- the rule-abiding layout from the all-zero start")
        c3 = copy.deepcopy(c); c3.init_one = set()
        show(f"ripple depth {len(classes)} all-zero start", c3, sp, P, ripple_fn(lits))
        print(f"  [elapsed {time.time() - T0:.0f} s]")

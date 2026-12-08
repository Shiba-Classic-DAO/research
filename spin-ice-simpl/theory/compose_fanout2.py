"""Follow-up to compose_fanout.py: three fixes for the literal/reader tie, and rule (R) for the XOR.

compose_fanout.py found that the fan-out + crossing circuit (n = NAND(a,b) fans out to
p = NAND(a',n) and q = NAND(b',n), their wires cross in crossover.BEST, both outputs read out)
fails only at the literal input of p and q next to the (G) reader: the hop into the literal and
the reader both couple with 0.0375 (a tie). This file tries, in order, stopping at the first
variant that certifies:

  fix 1  the (G) reader of p and q sits next to the n input instead of the literal
         (n is computed: rule (E) and compose_buffer.rule_ok "strong" are checked for it)
  fix 2  strong literal hop (0.0525) whose source lies 1.414 from the reader; the clearance
         1.7 is waived for exactly that pair, the certificate judges it
  fix 3  the crossing gadget rotated by 60 k degrees (180: every internal coupling unchanged;
         +-60, +-120: classes permute cyclically, hop functions re-derived from coupling signs
         as in crossover.build); the translation grid is searched again for each rotation.
         Reflections reverse the class cycle A -> B -> C and are not admissible.

The search, place_readouts and place_x of compose_fanout are reused by source transformation:
their text is read with inspect, exact substrings are replaced (each asserted to occur), and the
result is executed in a copy of compose_fanout's namespace. compose_fanout.py is not modified.

Rule (R) (compose_sched.md) for the XOR closure x = NAND(p, q): enumerate() checks every choice
of literal signs, wire parities n -> p, n -> q and path parities p -> x, q -> x. Under (R) the
late input of x must arrive over an odd path (p and q have spacer 1). The script measures
whether any (R)-admissible choice computes XOR or XNOR.

Run from theory/:  python compose_fanout2.py   (writes compose-fanout2-2026-12-08.txt)
"""
import collections
import inspect
import itertools
import sys
import time

import numpy as np

import compose_fanout as cf
from certify_gates import d, NOT, ID, NXT
from compose_macro import PRV, wire_of
from crossover import Jpair
from compose_buffer import rule_check, true_input_J

OUT = "compose-fanout2-2026-12-08.txt"
SEARCH = dict(cf.SEARCH, max_seconds=300)      # capped: the first round used 1500 s


# ---------------------------------------------------------------- gadget rotation

ROT_CLS = {0: {"A": "A", "B": "B", "C": "C"}, 60: {"A": "B", "B": "C", "C": "A"},
           120: {"A": "C", "B": "A", "C": "B"}}


def rotated_gadget(deg):
    """crossover.BEST rotated by deg (multiple of 60). Positions rotate; an island of class X gets
    the class whose axis is ANG[X] + deg (mod 180); hop functions follow the sign of the
    recomputed coupling (copy if J > 0), as in crossover.build. Returns (isl, Su, Sv)."""
    isl, su, sv = cf.gadget()
    th = np.radians(deg)
    Rm = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    cmap = ROT_CLS[deg % 180]
    out = [dict(x, pos=Rm @ x["pos"], lat=cmap[x["lat"]]) for x in isl]
    su, sv = Rm @ su, Rm @ sv
    # port classes: the class of Su / Sv equals that of the island it drives before rotation
    port_cls = {"Su": cmap["A"], "Sv": cmap["A"]}
    by = {x["name"]: x for x in out}
    pos = dict({x["name"]: x["pos"] for x in out}, Su=su, Sv=sv)
    cls = dict({x["name"]: x["lat"] for x in out}, **port_cls)
    for x in out:
        src = x["ins"][0]
        J = Jpair(pos[src], cls[src], x["pos"], x["lat"])
        x["fn"] = ID if J > 0 else NOT
    return out, su, sv


def gadget_port_class(deg):
    return ROT_CLS[deg % 180]["A"]


# ---------------------------------------------------------------- source transformation

def rep(src, a, b, n=1):
    assert src.count(a) == n, (a[:60], src.count(a))
    return src.replace(a, b)


def variant(fix, deg=0, strict=True):
    """search function for one fix; fix in (None, 1, 2); deg: gadget rotation"""
    ns = dict(vars(cf))
    pc = gadget_port_class(deg)               # class of the port island (A unrotated)
    ad = PRV[pc]                               # class of the free adapter island
    end = PRV[ad]                              # class of the lattice wire end
    src = {k: inspect.getsource(getattr(cf, k)) for k in ("search", "place_readouts", "place_x")}
    s = src["search"]
    s = rep(s, "strict=strong_lit and not frozen_lit)", "strict=STRICT)", 2)
    s = rep(s, 'W[nm] = wires_dir(ctx1, g, "C", rd, kmax_w, "B", cl, srcs)',
            'W[nm] = wires_dir(ctx1, g, "C", rd, kmax_w, END, cl, srcs)')
    s = rep(s, 'ad = adapter(pts[-1], "B", port, avoid, jmin)', 'ad = adapter(pts[-1], END, port, avoid, jmin)')
    s = rep(s, 'w2 = list(w) + [(Y, "C", 1 if J1 > 0 else 0), (port, "A", 1 if J2 > 0 else 0)]',
            'w2 = list(w) + [(Y, ADC, 1 if J1 > 0 else 0), (port, PORTC, 1 if J2 > 0 else 0)]')
    if fix == 1:
        s = rep(s, 'if abs(np.linalg.norm(g + v - cc[4]) - 1) < 1e-6]',
                'if abs(np.linalg.norm(g + v - cc[3][-1][0]) - 1) < 1e-6]')
    if fix == 2:
        s = rep(s, 'chains_into(s1, cc[4], "B", 3, f"{nm}in", src, g, cl, avoid=rds, strong_slot=strong_lit)',
                'chains_into(s1, cc[4], "B", 3, f"{nm}in", src, g, cl, avoid=lit_avoid(rds, g, cc[4]), '
                'strong_slot=True)')
        s = rep(s, 'srcs = {nm, f"{nm}in", ', 'srcs = {nm, f"{nm}in", f"{nm}in_1", ')
    exec(compile(s, f"<search fix {fix} rot {deg}>", "exec"), ns)
    r = src["place_readouts"]
    r = rep(r, 'ws = wires_dir(ctx, e, "B", single("B"), 1, None, cl, {nm}, min_len=out_len)',
            'ws = wires_dir(ctx, e, OUTC, single(OUTC), 1, None, cl, {nm}, min_len=out_len)')
    exec(compile(r, f"<place_readouts fix {fix}>", "exec"), ns)
    exec(compile(src["place_x"], "<place_x>", "exec"), ns)
    ns.update(STRICT=strict, END=end, ADC=ad, PORTC=pc, OUTC=ROT_CLS[deg % 180]["B"],
              lit_avoid=lit_avoid, audit=audit_allow if fix == 2 else cf.audit)
    ns["gadget"] = (lambda P1=None, P2=None: rotated_gadget(deg))
    race0 = ns["race_events"]

    def race_counted(c, trs=None):
        """compose_buffer.race_events, counting falls and hostile pairs (with their two couplings)"""
        ev = race0(c, trs) if trs is not None else race0(c)
        if trs is None:
            for k, (f, _) in ev.items():
                if f:
                    REJECT_WHY[("fall at reader",) + k] += 1
            for a, r in rule_check(c)["hostile"]:
                REJECT_WHY[("hostile pair", a, r, "J_true " + tij(c, a), f"J_reader {c.J[c.idx[a], c.idx[r]]:+.4f}")] += 1
        return ev
    ns["race_events"] = race_counted
    return ns["search"]


REJECT_WHY = collections.Counter()


def tij(c, s):
    return "frozen" if not c.ins[c.idx[s]] else f"{true_input_J(c, s):+.4f}"


def lit_avoid(rds, g, slot):
    """fix 2: the reader next to the literal slot is not an obstacle for the literal chain"""
    return tuple(p for p in rds if abs(np.linalg.norm(p - slot) - 1) > 1e-6)


ALLOWED = []          # (island, island, distance) pairs that audit_allow waived


def audit_allow(c, cl):
    """compose_macro.audit, except that the pair (strong-hop source of a literal, reader of its
    gate) may lie at >= 1.4: that pair is fix 2 itself and is judged by the certificate"""
    from compose_macro import audit as audit0
    keep = {}
    for g, r in (("p", "wpu_0"), ("q", "wqv_0")):
        a = f"{g}in_1"
        if a in c.idx and r in c.idx:
            dist = float(np.linalg.norm(c.pos[c.idx[a]] - c.pos[c.idx[r]]))
            if dist >= 1.4:
                keep[a] = c.near[a]
                ca, ga = c.near[a]
                c.near[a] = (ca, ga | {r})
                ALLOWED.append((a, r, round(dist, 3)))
    try:
        return audit0(c, cl)
    finally:
        c.near.update(keep)


# ---------------------------------------------------------------- rule (R) for the XOR

def enumerate_R(log):
    N = lambda x, y: 1 - (x & y)
    lits = {"a": lambda a, b: a, "~a": lambda a, b: 1 - a, "b": lambda a, b: b, "~b": lambda a, b: 1 - b}
    ok_R, ok_free, tried = [], [], 0
    for (l1, f1_), (l2, f2_) in itertools.product(lits.items(), repeat=2):
        for e1, e2, f1, f2 in itertools.product((0, 1), repeat=4):
            tried += 1
            tt = [N(N(f1_(a, b), N(a, b) ^ e1) ^ f1, N(f2_(a, b), N(a, b) ^ e2) ^ f2)
                  for a, b in itertools.product((0, 1), repeat=2)]
            if tt in ([0, 1, 1, 0], [1, 0, 0, 1]):
                ok_free.append((l1, l2, e1, e2, f1, f2))
                if f1 or f2:          # (R) at x: the late input (or one input on a tie) is odd
                    ok_R.append((l1, l2, e1, e2, f1, f2))
    log("== rule (R) for the XOR closure x = NAND(p ^ f1, q ^ f2), p = NAND(l1, n ^ e1), q = NAND(l2, n ^ e2)")
    log(f"   {tried} choices of literals l1, l2 and parities e1, e2 (n -> p, n -> q), f1, f2 (p -> x, q -> x)")
    log(f"   computing XOR or XNOR without (R): {ok_free}")
    log(f"   computing XOR or XNOR with (R) at x (at least one of f1, f2 odd): {ok_R or 'none'}")
    log("   (R) at p and q is no constraint (the literal chain can be the late input with spacer 0);")
    log("   at x both inputs come from gates (spacer 1), so (R) needs an odd late path, and no such")
    log("   choice computes XOR. The XOR with a shared n needs the inverter of compose_sched.md")
    log("   (NAND(g, 1) with a delayed constant chain) on one path; that is not built here.")
    return ok_R


# ---------------------------------------------------------------- main

def run_fix(name, search_fn, log, sa, rows, control=True, picture=None):
    del cf.REJECTED[:]
    REJECT_WHY.clear()
    t0 = time.time()
    best = search_fn(log=log, mode="readout", strong_lit=False, **SEARCH)
    log(f"   search time {time.time() - t0:.0f} s")
    if REJECT_WHY:
        log("   why layouts were rejected at the (E)/strong filter (count, reason, gate, input, reader, couplings):")
        for k, v in REJECT_WHY.most_common(8):
            log(f"     {v:6d}  {k}")
    if best is None:
        log(f"== {name}: no layout")
        return None
    w, c, info = best
    r = cf.evaluate(name, c, info, log, sa=sa)
    rows.append(r)
    if ALLOWED:
        log(f"   pairs waived by audit_allow (distance): {sorted(set(ALLOWED))}")
    if r["window"] > 0 and r["own"] == 0 and r["fs"] == 0:
        if picture:
            neg = sorted((v, k) for k, v in c.per_island.items() if v < 0)
            xs = min((v, k) for k, v in c.per_island.items() if k.startswith("X"))
            cf.draw(c, info, picture, f"{name}: n = NAND(a,b) fans out to p and q; their wires cross in the native "
                    f"crossing (dotted box) and are read out\n{len(c.nm)} islands; certified window "
                    f"{r['window']:+.4f}; negative: {neg or 'none'}; smallest crossing island {xs[1]} {xs[0]:+.4f}")
        if control:
            rows.append(cf.moved_control(c, info, log, name))
    return r


def main(fixes=("1", "1-relaxed", "2", "3"), picture=True):
    lines = []

    def log(s=""):
        print(s, flush=True); lines.append(s)

    t0 = time.time()
    log("compose_fanout2.py: fixes for the literal/reader tie of compose_fanout.py, and rule (R) for the XOR;")
    log(f"alpha {cf.ALPHA}, E {cf.E}, R {cf.R}; search parameters {SEARCH}")
    sa = cf.standalone_gadget()
    rows = []
    enumerate_R(log)
    pic = "fanout2-xor.png" if picture else None
    done = False
    for f in fixes:
        if done:
            break
        log("")
        if f == "1":
            log("######## fix 1: (G) reader of p and q next to the n input; filter rule (E) + rule_ok strong")
            r = run_fix("fix 1 (reader at n input)", variant(1), log, sa, rows, picture=pic)
        elif f == "1-relaxed":
            log("######## fix 1 relaxed: the same, filter rule (E) only (measures the reader/n-input pair)")
            r = run_fix("fix 1 relaxed (rule (E) only)", variant(1, strict=False), log, sa, rows, picture=pic)
        elif f == "2":
            log("######## fix 2: strong literal hop (0.0525), its source 1.414 from the reader (clearance waived)")
            r = run_fix("fix 2 (strong hop at 1.414)", variant(2), log, sa, rows, picture=pic)
        elif f == "3":
            r = None
            for deg in (180, 60, 120, 240, 300):
                log(f"######## fix 3: gadget rotated by {deg} degrees (reader at the literal, rule (E) + strong)")
                for fx in (None, 1):
                    log(f"   reader {'at the n input' if fx == 1 else 'at the literal'}")
                    r = run_fix(f"fix 3 rot {deg}" + (" + fix 1" if fx == 1 else ""), variant(fx, deg),
                                log, sa, rows, picture=pic)
                    if r is not None and r["window"] > 0 and r["own"] == 0 and r["fs"] == 0:
                        break
                if r is not None and r["window"] > 0 and r["own"] == 0 and r["fs"] == 0:
                    break
        done = r is not None and r["window"] > 0 and r["own"] == 0 and r["fs"] == 0
        if done:
            log(f"== {f} certifies: stop")
    log("")
    log("summary")
    log(f"{'design':34s} {'islands':>7s} {'float window':>13s} {'idle':>8s} {'wrong own':>10s} {'flatspin':>9s} "
        f"{'exact window':>13s} {'max eta':>8s} {'race falls':>10s}")
    for r in rows:
        log(cf.summary_line(r))
    log(f"total time {time.time() - t0:.0f} s")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or ("1", "1-relaxed", "2", "3"))

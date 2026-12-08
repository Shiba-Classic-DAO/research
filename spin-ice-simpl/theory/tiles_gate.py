"""Gate tiles for the snap-together catalogue of tiles.py: a NAND tile, an inverter (NAND tile plus a
chain-able constant-source tile) and a full NAND assembled only by snapping, all under rule (R).

Model and grid as in tiles.py (alpha 0.03, E 1, R 1.4, classes A/B/C at 0/60/120 degrees, six-step
clock; cell S = 5L, L = 1 + sqrt 3, tracks at 2L, every port island class A).

NAND TILE (one cell; inputs W and S, output E)
* Gate g in class C (rule (G)): slots g -/+ (1, 0) in class B, copy reader r in class A at g + d(60),
  next to the E slot.
* The E slot is fed from the S port and is the LATE input. Its last hop is the strong copy hop
  A -> B (0.0525) from g + (1.866, 0.5), which sits 1.414 from the reader (the waived pair of
  compose_fanout2 fix 2); the reader couples to the slot with 0.0375.
* The W slot is fed from the W port and is the EARLY input.
* Interface rule of tiles.py: every input port is left with the standard track macro, and the
  output port is entered with the standard 0 degree macro.
* Convention (rule (R) at tile level): the S slot carries spacer 0 and arrives no earlier than the
  W slot; the W slot carries spacer 1 (the even wire of a gate) or anything when it comes from a
  source. The search keeps pi_out + pi_W even, so an all-horizontal path gate -> W slot of the next
  NAND tile is even (early, spacer 1). The S path parity is reported; a vertical (odd) wire tile
  fixes it in a layout.

INVERTER = NAND tile + constant column. The constant-source tile is the S->N wire tile whose S port
holds a frozen island (label "one" or "zero", chosen so that the slot sees 1). Stacking n_k - 1
further S->N wire tiles under it delays the constant by 15 hops (5 cycles) per tile; n_k is the
smallest count with P(k) >= P(g'), computed from the layout (chain-able constant).

Run from theory/:  python tiles_gate.py [search] [tiles] [comp] [exact] [flat]
"""
import itertools
import math
import sys
import time

import numpy as np

from certify_gates import d, NAND, NOT, ID, NXT, ANG, flatspin_final
from tiles import (Tile, PORT, NEIGH, OPP, S, L, ALPHA, E_FIELD, R_FIELD, hop_angle, t_wire, self_clear, longest,
                   path_pts, parity)
from compose_inv import ClockedConst
from compose_sched import spacers, set_spacer_state, phase_pos, rule_R, lemma_check, race_total
from compose_buffer import traces

CL = 1.7
SQ3 = math.sqrt(3)
OUT = []


def out(s=""):
    print(s, flush=True)
    OUT.append(s)


SAVE_PATH = ["tiles-gate-2026-12-08.txt"]


def save(path=None):
    path = path or SAVE_PATH[0]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")


def newc():
    sched = [("B", -R_FIELD), ("A", E_FIELD), ("C", -R_FIELD), ("B", E_FIELD), ("A", -R_FIELD), ("C", E_FIELD)]
    return ClockedConst(alpha=ALPHA, E=E_FIELD, R=R_FIELD, angles=ANG, schedule=sched)


# ---------------------------------------------------------------- route search inside a cell

def route(start, scls, goal, gcls, nmax, obst, cap=40, margin=0.4, check_final=False):
    """single-hop paths start -> goal (exact landing, class gcls), shortest lengths first. Every new
    island keeps CL from obst and from the path's own islands (except its predecessor) and stays in
    the cell (margin). Returns lists of (kind, flip)."""
    goal = np.array(goal, float)
    O = np.array(obst) if len(obst) else np.zeros((0, 2))
    best = []
    for n in range(1, nmax + 1):
        sols = []

        def rec(pos, cls, path, pts):
            if len(sols) >= cap:
                return
            k = len(path)
            dist = np.linalg.norm(goal - pos)
            if k == n:
                if dist < 1e-6 and cls == gcls:
                    sols.append(list(path))
                return
            if dist > n - k + 1e-9:
                return
            nx = NXT[cls]
            for kind in (1, 0):
                for flip in (0, 180):
                    q = pos + d(hop_angle(cls, nx, kind, flip))
                    final = np.linalg.norm(q - goal) < 1e-6
                    if final:
                        if any(np.linalg.norm(q - p) < CL - 1e-9 for p in pts[:-1]):
                            continue
                        if check_final is not False and len(check_final) and                                 np.min(np.linalg.norm(np.array(check_final) - q, axis=1)) < CL - 1e-9:
                            continue
                        if k + 1 == n and nx == gcls:
                            rec(q, nx, path + [(kind, flip)], pts + [q])
                        continue
                    if not (margin <= q[0] <= S - margin and margin <= q[1] <= S - margin):
                        continue
                    if len(O) and np.min(np.linalg.norm(O - q, axis=1)) < CL - 1e-9:
                        continue
                    if any(np.linalg.norm(q - p) < CL - 1e-9 for p in pts[:-1]):
                        continue
                    rec(q, nx, path + [(kind, flip)], pts + [q])
        rec(np.array(start, float), scls, [], [np.array(start, float)])
        best += sols
        if best and n >= len(best[0]) + 2:
            break
    return best


def KEY(p, c):
    return (round(float(p[0]), 4), round(float(p[1]), 4), c)


PRV = {v: k for k, v in NXT.items()}


def reach(start, cls, nmax, backward=False, margin=0.4):
    """positions reachable from start by clean single-hop paths (non-consecutive islands >= CL apart)
    of at most nmax hops; backward: positions from which start is reachable. Dedupe on (position,
    class, depth): a site discovery, every final path is re-searched by route()."""
    seen = set()
    sites = {}

    def rec(pos, c, pts, k):
        if k == nmax:
            return
        nc = PRV[c] if backward else NXT[c]
        a, b = (nc, c) if backward else (c, nc)
        for kind in (1, 0):
            for flip in (0, 180):
                v = d(hop_angle(a, b, kind, flip))
                q = pos - v if backward else pos + v
                if not (margin <= q[0] <= S - margin and margin <= q[1] <= S - margin):
                    continue
                if any(np.linalg.norm(q - p) < CL - 1e-9 for p in pts[:-1]):
                    continue
                key = KEY(q, nc) + (k + 1,)
                if key in seen:
                    continue
                seen.add(key)
                sites.setdefault(KEY(q, nc), q)
                rec(q, nc, pts + [q], k + 1)
    rec(np.array(start, float), cls, [np.array(start, float)], 0)
    return sites


IN_ANG = {"W": 0, "S": 90, "N": 270, "E": 180}      # standard track macro leaving an input port
OUT_ANG = {"E": 0, "N": 90, "W": 180, "S": 270}     # standard track macro entering an output port


def macro_pts(port, ang):
    t = Tile("x")
    t.wire("@x", port, "A", [ang], "m")
    return [t.isl[k][1] for k in t.order]


IN_M = {e: macro_pts(PORT[e], IN_ANG[e]) for e in "WSNE"}            # last island = start of the inner path
OUT0 = {e: PORT[e] - L * d(OUT_ANG[e]) for e in "WSNE"}               # start of the output macro
OUT_M = {e: macro_pts(OUT0[e], OUT_ANG[e]) for e in "WSNE"}           # ends at the port
NB_IN = {e: macro_pts(PORT[e], OUT_ANG[e])[:2] for e in "WSNE"}    # the output neighbour's first two islands


def geometry(gcls, side, g):
    """gate g of class gcls; side +1: reader next to the 'near' slot of the first kind below, -1 mirrored.
    C gate: slots g -/+ (1, 0) (class B), copy reader (class A) at g + side d(60); the near slot
    g + side (1, 0) is entered by the strong copy hop A -> B from g + side (1.866, 0.5), which is
    reached from the C island g + side (2.732, 0).
    B gate: slots g -/+ d(300) (class A), NOT reader (class C) at g + side (1, 0); the near slot
    g + side d(300) is entered by the strong NOT hop C -> A (0.0525) from g + side (1.366, -1.366)."""
    g = np.array(g, float)
    if gcls == "C":
        near, far = g + side * np.array([1.0, 0]), g - side * np.array([1.0, 0])
        rd = g + side * d(60)
        aS = g + side * np.array([SQ3 / 2 + 1, 0.5])
        app, app_cls = g + side * np.array([SQ3 + 1, 0.0]), "C"
        tail = [(0, 180), (1, 180)] if side > 0 else [(0, 0), (1, 0)]
        return dict(g=g, gcls="C", near=near, far=far, slot_cls="B", rd=rd, rd_cls="A", rfn=ID, aS=aS,
                    app=app, app_cls=app_cls, tail=tail)
    near, far = g + side * d(300), g - side * d(300)
    rd = g + side * np.array([1.0, 0])
    aS = g + side * np.array([0.5 + SQ3 / 2, -0.5 - SQ3 / 2])
    app, app_cls = aS, "C"
    tail = [(0, 180)] if side > 0 else [(0, 0)]
    return dict(g=g, gcls="B", near=near, far=far, slot_cls="A", rd=rd, rd_cls="C", rfn=NOT, aS=aS,
                app=app, app_cls=app_cls, tail=tail)


def core_pts(G):
    return [G["g"], G["near"], G["far"], G["rd"], G["aS"], G["app"]]


def search_gate(gcls, side, late, early, outp, nE=13, nL=16, nO=16, per_g=3, verbose=True, max_sites=200):
    """NAND tile: late input port -> near slot (strong hop, next to the reader), early port -> far
    slot, reader -> output port. Gate sites from the intersection of reach sets, then exact routes
    with all obstacles. Returns candidates sorted by total hops."""
    t0 = time.time()
    st = {e: IN_M[e][-1] for e in (late, early)}
    RE = reach(st[early], "A", nE)
    RL = reach(st[late], "A", nL)
    RO = reach(OUT0[outp], "A", nO, backward=True)
    off_far = geometry(gcls, side, np.zeros(2))["far"]
    sites = []
    for (x, y, c), p in RE.items():
        if c != geometry(gcls, side, np.zeros(2))["slot_cls"]:
            continue
        G = geometry(gcls, side, p - off_far)
        if KEY(G["app"], G["app_cls"]) in RL and KEY(G["rd"], G["rd_cls"]) in RO:
            sites.append(G["g"])
    unused = [PORT[e] for e in "WSNE" if e not in (late, early, outp)]
    base = IN_M[late][:-1] + IN_M[early][:-1] + OUT_M[outp] + unused + NB_IN[outp]
    cands = []
    nsite = 0
    for g in sites[:max_sites]:
        G = geometry(gcls, side, g)
        core = core_pts(G)
        if min(np.linalg.norm(np.array(base) - c, axis=1).min() for c in core) < CL:
            continue
        nsite += 1
        if G["app_cls"] == "C" and gcls == "C":
            near_obst = [G["g"], G["far"], G["near"], G["rd"], G["aS"]]
        else:
            near_obst = [G["g"], G["far"], G["near"], G["rd"]]
        PE = route(st[early], "A", G["far"], G["slot_cls"], nE,
                   base + [G["g"], G["near"], G["rd"], G["aS"], G["app"], st[late]], cap=12)
        if not PE:
            continue
        PL = route(st[late], "A", G["app"], G["app_cls"], nL, base + near_obst + [st[early]], cap=12)
        if not PL:
            continue
        PO = route(G["rd"], G["rd_cls"], OUT0[outp], "A", nO,
                   base + [G["g"], G["far"], G["near"], G["aS"], G["app"], st[late], st[early]], cap=12,
                   check_final=[p for p in base if np.linalg.norm(p - OUT_M[outp][0]) > 1e-6] +
                   [G["g"], G["far"], G["near"], G["aS"], G["app"], st[late], st[early]])
        if not PO:
            continue
        n0 = len(cands)
        for pe in PE:
            pte = path_pts(st[early], "A", pe)
            for ph in PL:
                pl = ph + G["tail"]
                ptl = path_pts(st[late], "A", pl)
                if min((np.linalg.norm(a - b) for a in pte[:-1] for b in ptl[:-1]), default=np.inf) < CL:
                    continue
                for po in PO:
                    pto = path_pts(G["rd"], G["rd_cls"], po)
                    if min((np.linalg.norm(a - b) for a in pto for b in pte[:-1] + ptl[:-1]), default=np.inf) < CL:
                        continue
                    piE = parity(IN_HOPS[early]) ^ parity(pe)
                    piL = parity(IN_HOPS[late]) ^ parity(pl)
                    piO = (1 if G["rfn"] is NOT else 0) ^ parity(po) ^ parity(OUT_HOPS[outp])
                    cands.append(dict(gcls=gcls, side=side, late=late, early=early, outp=outp, g=G["g"],
                                      pe=pe, pl=pl, po=po, hE=3 + len(pe), hL=3 + len(pl), hO=1 + len(po) + 3,
                                      piE=piE, piL=piL, piO=piO, tot=len(pe) + len(pl) + len(po)))
                    if len(cands) - n0 >= per_g:
                        break
                if len(cands) - n0 >= per_g:
                    break
            if len(cands) - n0 >= per_g:
                break
    if verbose:
        print(f"   gate {gcls} side {side:+d}, late {late}, early {early}, out {outp}: sites {len(sites)} "
              f"(clear {nsite}), candidates {len(cands)}  ({time.time() - t0:.0f} s)", flush=True)
    cands.sort(key=lambda c: c["tot"])
    return cands


def macro_hops(cls, ang):
    from tiles import macro
    return [(kind, 0) for _, kind in macro(cls, ang)[0]]


IN_HOPS = {e: macro_hops("A", IN_ANG[e]) for e in "WSNE"}       # only the kinds matter (parity)
OUT_HOPS = {e: macro_hops("A", OUT_ANG[e]) for e in "WSNE"}


def t_gate(cand, name=None):
    G = geometry(cand["gcls"], cand["side"], cand["g"])
    late, early, outp = cand["late"], cand["early"], cand["outp"]
    t = Tile(name or f"NAND {cand['gcls']} ({early}, {late} late -> {outp})")
    t.ins = [early, late]
    le, _, _, _ = t.wire("@" + early, PORT[early], "A", [IN_ANG[early]], "me")
    le, _, _ = t.hops(le, cand["pe"], "ie", IN_M[early][-1], "A")
    ll, _, _, _ = t.wire("@" + late, PORT[late], "A", [IN_ANG[late]], "ml")
    ll, _, _ = t.hops(ll, cand["pl"], "il", IN_M[late][-1], "A")
    assert np.allclose(t.isl[le][1], G["far"]) and np.allclose(t.isl[ll][1], G["near"])
    t.add("g", G["gcls"], G["g"], NAND, [le, ll])
    t.add("r", G["rd_cls"], G["rd"], G["rfn"], ["g"])
    lo, _, _ = t.hops("r", cand["po"], "o", G["rd"], G["rd_cls"])
    lo, _, _, _ = t.wire(lo, OUT0[outp], "A", [OUT_ANG[outp]], "mo")
    t.outs[outp] = lo
    aS = [k for k in t.order if np.allclose(t.isl[k][1], G["aS"])][0]
    t.core = {"g", "r", le, ll, aS}
    t.slots = {"early": le, "late": ll}
    t.frozen = {}
    t.cand = cand
    t.check_ports()
    return t


def t_const(label):
    """constant-source tile: a frozen island (label 'one' or 'zero') at the S port and an S->N wire"""
    t = t_wire("S", "N", name=f"const {label}")
    t.isl["k"] = ["A", PORT["S"].copy(), None, []]
    t.order.insert(0, "k")
    t.isl["w0"][3] = ["k"]
    t.ins = []
    t.frozen = {"k": label}
    return t


def snap(grid, label_of=None):
    """tiles.snap with constant sources (ClockedConst) and frozen islands inside tiles"""
    c = newc()
    label_of = dict(label_of or {})
    owner = {}
    for (i, j), t in grid.items():
        for e, nm in t.outs.items():
            owner[(i, j, e)] = f"t{i}{j}_{nm}"
    for (i, j), t in grid.items():
        for e in t.ins:
            di, dj = NEIGH[e]
            key = (i + di, j + dj, OPP[e])
            if key not in owner:
                nm = f"src{i}{j}{e}"
                lab = label_of.get((i, j, e), nm)
                c.add(nm, "A", np.array([i * S, j * S]) + PORT[e], copy_of=lab if lab != nm else None)
                owner[key] = nm
    for (i, j), t in grid.items():
        off = np.array([i * S, j * S])
        fz = getattr(t, "frozen", {})
        for nm in t.order:
            cls, pos, fn, ins = t.isl[nm]
            if nm in fz:
                c.add(f"t{i}{j}_{nm}", cls, off + pos, copy_of=fz[nm])
                continue
            rins = []
            for x in ins:
                if x.startswith("@"):
                    e = x[1:]
                    di, dj = NEIGH[e]
                    rins.append(owner[(i + di, j + dj, OPP[e])])
                else:
                    rins.append(f"t{i}{j}_{x}")
            c.add(f"t{i}{j}_{nm}", cls, off + pos, fn=fn, ins=rins)
    return c


def global_clear(c):
    P = np.array(c.pos)
    tile = [nm[3:5] if nm.startswith("src") else nm[1:3] for nm in c.nm]
    best = (np.inf, None)
    for a in range(len(P)):
        for b in range(a):
            if tile[a] == tile[b] or c.nm[a] in c.ins[b] or c.nm[b] in c.ins[a]:
                continue
            r = np.linalg.norm(P[a] - P[b])
            if r < best[0]:
                best = (r, (c.nm[a], c.nm[b]))
    return best


def chain_ends(c):
    """islands that end a source chain without a gate (spectators, read-outs fed only by sources)"""
    readers = {x for k in range(len(c.nm)) for x in c.ins[k]}
    ends = []
    for k in range(len(c.nm)):
        if c.is_input(k) or c.nm[k] in readers:
            continue
        cur, gate = k, False
        while not c.is_input(cur):
            if len(c.ins[cur]) == 2:
                gate = True
                break
            cur = c.idx[c.ins[cur][0]]
        if not gate:
            ends.append(c.nm[k])
    return ends


def prepare(c, slot_sp):
    """spacer state (rule (R) of compose_sched) and cycles; slot_sp for gate slots, spectator ends at 0"""
    for e in chain_ends(c):
        slot_sp.setdefault(e, 0)
    sp = spacers(c, slot_sp)
    set_spacer_state(c, sp)
    P = phase_pos(c)
    c.finish(cycles=max(math.ceil(v / 3) for v in P.values()) + 3)
    return sp, P


# ---------------------------------------------------------------- harness and certificates

def harness(t, late_src=None, late_label="b", early_label="a", late_sp=0, early_sp=1, extra_late=0):
    """the tile at (1, 1); a straight wire tile on every input side (frozen sources at the far edge),
    on the output side, spectator wires (one label) in the other edge cells. late_src: a list of
    tiles stacked under / beside the late port instead of one wire (constant column); extra_late:
    further straight wires in front of the late port (a later arrival)."""
    grid = {(1, 1): t}
    lab = {}
    c_ = t.cand
    for e in t.ins:
        di, dj = NEIGH[e]
        if e == c_["late"] and late_src is not None:
            for m, tt in enumerate(late_src):
                grid[(1 + di * (m + 1), 1 + dj * (m + 1))] = tt
            if not late_src:
                lab[(1, 1, e)] = late_label
            continue
        n = 1 + (extra_late if e == c_["late"] else 0)
        for m in range(n):
            grid[(1 + di * (m + 1), 1 + dj * (m + 1))] = t_wire(e, OPP[e])
        cell = (1 + di * n, 1 + dj * n)
        lab[(cell[0], cell[1], e)] = late_label if e == c_["late"] else early_label
    for e in t.outs:
        di, dj = NEIGH[e]
        grid[(1 + di, 1 + dj)] = t_wire(OPP[e], e)
    for e in "WESN":
        di, dj = NEIGH[e]
        cell = (1 + di, 1 + dj)
        if cell in grid:
            continue
        grid[cell] = t_wire("W", "E") if e in "SN" else t_wire("S", "N")
        lab[(cell[0], cell[1], "W" if e in "SN" else "S")] = "spec"
    c = snap(grid, label_of=lab)
    slot_sp = {"t11_" + t.slots["early"]: early_sp, "t11_" + t.slots["late"]: late_sp}
    sp, P = prepare(c, slot_sp)
    c.grid = grid
    return c, sp, P


def certify(c, sp, P, exact=False, flat=False, label=""):
    """float window (Clocked.certify, two-sided islands), strict float (certify_strict, constant
    islands checked), own simulation with the strict hc at every field step, optional flatspin
    (final state) and StrictExact (dyadic) with max eta; plus (R), L1 and race counters"""
    from certify_strict import strict_float, strict_exact, hc_array
    t0 = time.time()
    trs = traces(c)
    bad = rule_R(c, sp, P)
    falls, other, per = race_total(c, trs)
    multi, wsp, late = lemma_check(c, sp, P, trs)
    comp = [k for k in range(len(c.nm)) if not c.is_input(k)]
    starts = {tuple(c.initial(tr)[comp]) for tr in trs}
    r = c.run_certified()
    Sf = strict_float(c)
    rf = Sf.result()
    c.hc = np.array(hc_array(Sf))
    own = c.check()
    tight = sorted(c.per_island.items(), key=lambda x: x[1])[:3]
    res = dict(n=len(c.nm), inputs=list(c.inputs), cycles=c.cycles, window=float(r["window"]),
               strict_ok=rf["ok"], strict_min=float(rf["min_slack"]), own=own, rule=bad, races=(falls, other),
               L1=(multi, wsp, late), one_start=len(starts) == 1, tight=tight, gclear=global_clear(c))
    line = (f"  {label}: n {res['n']}, inputs {res['inputs']}, cycles {c.cycles}; float window {res['window']:+.4f}; "
            f"strict ok {rf['ok']} (min slack {res['strict_min']:+.4f}, constant islands {len(rf['constant'])}); "
            f"wrong own {own[0]}/{own[1]}; (R) violations {len(bad)}; race (falls, other) ({falls}, {other}); "
            f"L1 (>1 change, pre-arrival != spacer, late change) {res['L1']}; one start state {res['one_start']}; "
            f"cross-tile clearance {res['gclear'][0]:.3f}; tightest " +
            ", ".join(f"{k} {v:+.4f}" for k, v in tight) + f"  ({time.time() - t0:.0f} s)")
    out(line)
    if bad:
        out(f"    (R) violations: {bad}")
    if flat:
        t1 = time.time()
        fs = sum(not np.array_equal(flatspin_final(c, dict(zip(c.inputs, b))),
                                    c.ideal_trace(dict(zip(c.inputs, b)))[-1])
                 for b in itertools.product((0, 1), repeat=len(c.inputs)))
        res["flatspin"] = fs
        out(f"    flatspin (final state, strict hc): wrong {fs}/{own[1]}  ({time.time() - t1:.0f} s)")
    if exact:
        t1 = time.time()
        Se = strict_exact(c, ANG, "dyadic")
        re_ = Se.result()
        eta, why = Se.max_eta_strict()
        res.update(exact_ok=re_["ok"], exact_window=float(re_["window"]), eta=float(eta) if eta is not None else None)
        out(f"    StrictExact [dyadic]: ok {re_['ok']}, window {float(re_['window']):+.6f}, min slack "
            f"{float(re_['min_slack']):+.6f}, max eta {res['eta']} ({why})  ({time.time() - t1:.0f} s)")
    save()
    return res


# ---------------------------------------------------------------- catalogue, inverter, composition

WEAK = [False]


def weakened(t):
    """the tile with the strong hop into the late slot weakened to |J| = 0.0375 (source moved away)"""
    sl = t.slots["late"]
    pre = t.isl[sl][3][0]
    v = t.isl[pre][1] - t.isl[sl][1]
    return moved(t, pre, t.isl[sl][1] + v * (0.0525 / 0.0375) ** (1 / 3), t.name + ", strong hop weakened")


def nand_tile():
    """the first candidate of the search (deterministic): C gate, reader next to the S (late) slot, output N"""
    if WEAK[0]:
        WEAK[0] = False
        t = weakened(nand_tile())
        WEAK[0] = True
        return t
    cs = search_gate("C", 1, "S", "W", "N", nE=11, nL=14, nO=14, max_sites=80, per_g=4, verbose=False)
    assert cs, "no NAND tile found"
    return t_gate(cs[0], name="NAND (W early, S late -> N)")


def const_column(t, n_k):
    """n_k tiles under the late (S) port: n_k - 1 plain S->N wires, then the constant-source tile.
    The frozen value is chosen so that the late slot sees 1."""
    par = (n_k + t.cand["piL"]) % 2               # every S->N tile is a NOT path
    label = "one" if (1 ^ par) == 1 else "zero"
    return [t_wire("S", "N") for _ in range(n_k - 1)] + [t_const(label)], label


def describe_tile(t):
    cd = t.cand
    out(f"{t.name}: one cell, {len(t.order)} islands, gate class {cd['gcls']} at "
        f"({cd['g'][0]:.4f}, {cd['g'][1]:.4f}), copy reader at g + d(60) next to the late slot")
    out(f"  early port {cd['early']}: {cd['hE']} hops to its slot, parity {cd['piE']}; "
        f"late port {cd['late']}: {cd['hL']} hops, parity {cd['piL']}, last hop strong copy A->B "
        f"(J = {t_J(t, t.slots['late'], 'pre'):+.4f}) from an island {t_dist(t):.3f} from the reader; "
        f"reader on the late slot J = {t_J(t, t.slots['late'], 'r'):+.4f}")
    out(f"  output port {cd['outp']}: gate -> port {cd['hO']} hops, parity {cd['piO']} "
        f"(port value = g XOR {cd['piO']}); self clearance {self_clear(t)[0]:.3f} (core pairs exempt)")
    out(f"  paths: early {cd['pe']}, late {cd['pl']}, out {cd['po']}")


def t_J(t, nm, other):
    from asi_clock import dip
    ax = {k: d(a) for k, a in ANG.items()}
    if other == "pre":
        other = t.isl[nm][3][0]
    p, q = t.isl[nm][1], t.isl[other][1]
    return ALPHA * ax[t.isl[nm][0]] @ dip(p - q, ax[t.isl[other][0]])


def t_dist(t):
    pre = t.isl[t.slots["late"]][3][0]
    return float(np.linalg.norm(t.isl[pre][1] - t.isl["r"][1]))


def run_tiles(exact=True, flat=False):
    t = nand_tile()
    describe_tile(t)
    out("")
    out("NAND tile in the harness (W source 'a' with slot spacer 1, S source 'b' with slot spacer 0):")
    c, sp, P = harness(t)
    ga = "t11_" + t.slots["early"]; gb = "t11_" + t.slots["late"]
    out(f"  arrival P: early slot {P[ga]}, late slot {P[gb]}; gate t11_g P {P['t11_g']}, spacer {sp['t11_g']}")
    certify(c, sp, P, exact=exact, flat=flat, label="NAND tile, harness")
    out("NAND tile, late input 15 hops (5 cycles) later (one more S->N wire in front of S):")
    c, sp, P = harness(t, extra_late=1)
    out(f"  arrival P: early slot {P[ga]}, late slot {P[gb]}")
    certify(c, sp, P, exact=exact, flat=False, label="NAND tile, late +15 hops")
    out("control: the same harness with the spacers swapped (late slot spacer 1, early slot spacer 0; breaks (R)):")
    c, sp, P = harness(t, late_sp=1, early_sp=0)
    certify(c, sp, P, label="control spacer swap")
    out("")
    out("INVERTER = NAND tile + constant column under its S port (constant-source tile: S->N wire from a frozen island)")
    for n_k in (1,):
        col, lab = const_column(t, n_k)
        c, sp, P = harness(t, late_src=col, late_label=lab)
        out(f"  n_k = {n_k} (frozen '{lab}'); arrival P: g' slot {P[ga]}, k slot {P[gb]}; inverter output = NOT a")
        check_inv(c, t)
        certify(c, sp, P, exact=exact, flat=flat, label=f"inverter, n_k {n_k}")
    out("control: constant early (frozen 'one' directly at the S port, no column):")
    c, sp, P = harness(t, late_src=[], late_label="one")
    out(f"  arrival P: g' slot {P[ga]}, k slot {P[gb]}")
    certify(c, sp, P, label="control const early")
    out("control: constant column with slot spacer 1:")
    col, lab = const_column(t, 1)
    c, sp, P = harness(t, late_src=col, late_label=lab, late_sp=1)
    certify(c, sp, P, label="control const spacer 1")
    save()


def check_inv(c, t):
    o = "t12_w14"
    vals = {b: c.value_after_eval(dict(zip(c.inputs, b)), o) for b in itertools.product((0, 1), repeat=len(c.inputs))}
    out(f"  read-out {o} over {c.inputs}: {vals}")


def composition(n_k=None, const_mode="ok"):
    """x = NAND(NAND(a, b), NAND(c, d)) from snapped tiles only:
        u (1,1) -> N: S->N wire (1,2) -> turn S->E (1,3) -> wire W->E (2,3) -> x (3,3), early port W
        v (2,0) -> N: S->N wire (2,1) -> turn S->E (2,2) -> inv (3,2), early port W
        constant column under inv: (3,1), (3,0), ... -> inv late port S
        inv (3,2) -> N -> x late port S (odd: the inverter output arrives as v with spacer 0)
        x (3,3) -> N: read-out wire S->N (3,4)
    const_mode: 'ok', 'early' (frozen constant directly at inv's S port), 'spacer1' (column, slot spacer 1)"""
    from tiles import catalogue
    cat = dict(catalogue())
    t = nand_tile()
    grid = {(1, 1): t, (1, 2): t_wire("S", "N"), (1, 3): cat["turn S->E"], (2, 3): t_wire("W", "E"), (3, 3): t,
            (2, 0): t, (2, 1): t_wire("S", "N"), (2, 2): cat["turn S->E"], (3, 2): t, (3, 4): t_wire("S", "N")}
    lab = {(1, 1, "W"): "a", (1, 1, "S"): "b", (2, 0, "W"): "c", (2, 0, "S"): "d"}

    def build(nk):
        g2 = dict(grid)
        l2 = dict(lab)
        if const_mode == "early":
            l2[(3, 2, "S")] = "one" if (1 ^ t.cand["piL"]) == 1 else "zero"
        else:
            col, lb = const_column(t, nk)
            for m, tt in enumerate(col):
                g2[(3, 1 - m)] = tt
        c = snap(g2, label_of=l2)
        sl = lambda ij, k: f"t{ij[0]}{ij[1]}_" + t.slots[k]
        slot_sp = {sl((1, 1), "early"): 1, sl((1, 1), "late"): 0, sl((2, 0), "early"): 1, sl((2, 0), "late"): 0}
        if const_mode != "early" or True:
            slot_sp[sl((3, 2), "late")] = 1 if const_mode == "spacer1" else 0
        sp, P = prepare(c, slot_sp)
        return c, sp, P, sl

    if n_k is None:
        n_k = 1
        while True:
            c, sp, P, sl = build(n_k)
            if P[sl((3, 2), "late")] >= P[sl((3, 2), "early")]:
                break
            n_k += 1
    c, sp, P, sl = build(n_k)
    c.out_name = "t34_w14"
    info = dict(n_k=n_k, P={f"{nm} {s_}": P[sl(ij, s_)] for nm, ij in (("u", (1, 1)), ("v", (2, 0)), ("inv", (3, 2)),
                                                                      ("x", (3, 3))) for s_ in ("early", "late")})
    return c, sp, P, info


def run_comp(const_mode="ok", exact=False, flat=False):
    c, sp, P, info = composition(const_mode=const_mode) if const_mode == "ok" else composition(n_k=1, const_mode=const_mode)
    out(f"composition, constant {const_mode}: n_k {info['n_k']}; slot arrivals P {info['P']}")
    o = c.out_name
    f = lambda a: 1 - ((1 - (a['a'] & a['b'])) & (1 - (a['c'] & a['d'])))
    vals = {b: c.value_after_eval(dict(zip(c.inputs, b)), o) for b in itertools.product((0, 1), repeat=len(c.inputs))}
    want = {b: f(dict(zip(c.inputs, b))) for b in vals}
    rel = "o = x" if all(vals[b] == want[b] for b in vals) else ("o = NOT x" if all(vals[b] != want[b] for b in vals) else "o WRONG")
    out(f"  ideal read-out {o} over {c.inputs}: {''.join(str(vals[b]) for b in sorted(vals))} -> {rel}, "
        f"x = NAND(NAND(a,b), NAND(c,d))")
    certify(c, sp, P, exact=exact, flat=flat, label=f"full NAND by snapping ({const_mode})")
    save()


def hop_J(c1, c2, vec):
    """coupling of an island of class c2 at offset vec from an island of class c1"""
    from asi_clock import dip
    ax = {k: d(a) for k, a in ANG.items()}
    return ALPHA * ax[c2] @ dip(np.array(vec, float), ax[c1])


def moved(t, nm, new_pos, name):
    import copy
    t2 = copy.deepcopy(t)
    t2.name = name
    t2.isl[nm][1] = np.array(new_pos, float)
    return t2


def run_mut(flat=False):
    """controls that must be able to fail: (1) the strong hop weakened to the reader's strength
    (its source moved away from the late slot until |J| = 0.0375, the tie of tiles.md), under (R)
    and with the spacers swapped; (2) the reader moved by 0.2"""
    from compose_buffer import reader_sides
    t = nand_tile()
    out("hop couplings (alpha 0.03, distance 1): C gate strong copy A->B at 30 deg "
        f"{hop_J('A', 'B', d(30)):+.4f}, weak NOT A->B at 300 deg {hop_J('A', 'B', d(300)):+.4f}; "
        f"B gate strong NOT C->A at 330 deg {hop_J('C', 'A', d(330)):+.4f}, weak copy C->A at 60 deg "
        f"{hop_J('C', 'A', d(60)):+.4f}")
    c, sp, P = harness(t, late_sp=1, early_sp=0)
    rs = [x for x in reader_sides(c) if x["g"] == "t11_g"]
    out("reader sides at the gate in the spacer-swap control: " +
        "; ".join(f"{x['s']}/{x['r']} J {x['J']:+.4f} push(s=0) {x['push0']} push(s=1) {x['push1']} hostile {x['hostile']}"
                  for x in rs))
    sl = t.slots["late"]
    pre = t.isl[sl][3][0]
    v = t.isl[pre][1] - t.isl[sl][1]
    rr = (0.0525 / 0.0375) ** (1 / 3)
    t2 = moved(t, pre, t.isl[sl][1] + v * rr, "NAND, strong hop weakened")
    out(f"mutation 1: the late slot's source moved from distance 1 to {rr:.4f} along the hop: J into the slot "
        f"{t_J(t2, sl, 'pre'):+.4f}, reader on the slot {t_J(t2, sl, 'r'):+.4f}, source to reader "
        f"{np.linalg.norm(t2.isl[pre][1] - t2.isl['r'][1]):.3f}")
    c, sp, P = harness(t2)
    certify(c, sp, P, label="mutation 1 under (R)")
    c, sp, P = harness(t2, late_sp=1, early_sp=0)
    certify(c, sp, P, label="mutation 1, spacers swapped")
    t3 = moved(t, "r", t.isl["r"][1] + np.array([0.2, 0.0]), "NAND, reader moved")
    out("mutation 2: the reader moved by (0.2, 0):")
    c, sp, P = harness(t3)
    certify(c, sp, P, label="mutation 2 under (R)")
    if flat:
        out("NAND tile harness with flatspin:")
        c, sp, P = harness(t)
        certify(c, sp, P, flat=True, label="NAND tile, harness (flatspin)")
        col, lab = const_column(t, 1)
        c, sp, P = harness(t, late_src=col, late_label=lab)
        certify(c, sp, P, flat=True, label="inverter n_k 1 (flatspin)")
    save()


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) > 1 and args[-1].endswith(".txt"):
        SAVE_PATH[0] = args.pop()
    ex = "exact" in args
    fl = "flat" in args
    if "tiles" in args:
        run_tiles(exact=ex, flat=fl)
    if "comp" in args:
        run_comp("ok", exact=ex, flat=fl)
    if "compx" in args:
        from certify_strict import strict_exact
        c, sp, P, info = composition()
        t1 = time.time()
        Se = strict_exact(c, ANG, "dyadic")
        re_ = Se.result()
        eta, why = Se.max_eta_strict()
        out(f"composition StrictExact [dyadic]: n {len(c.nm)}, ok {re_['ok']}, window {float(re_['window']):+.6f}, "
            f"min slack {float(re_['min_slack']):+.6f}, max eta {float(eta) if eta is not None else None} ({why})  "
            f"({time.time() - t1:.0f} s)")
        save()
    if "mut" in args:
        run_mut(flat=fl)
    if "ctlw" in args:
        WEAK[0] = True
        out("composition controls with the weakened tile (strong hop at |J| 0.0375 in every NAND tile):")
        run_comp("early")
    if "ctl" in args:
        run_comp("early")
        run_comp("spacer1")

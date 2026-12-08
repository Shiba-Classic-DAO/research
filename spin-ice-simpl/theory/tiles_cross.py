"""Parity tiles, a crossing tile and a snapped composition for the tile catalogue of tiles.py.

Model as in tiles.py: point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03,
E 1, R 1.4, budrikis rule, all pairs coupled. Grid, ports, harness and certificates are imported
from tiles.py (cell 5L, tracks at 2L, every port island class A).

PARITY TILES
* Lattice fact used to search: a macro at an even multiple of 30 degrees is a copy, at an odd
  multiple a NOT. Even macros sum to points of the triangular lattice Z[w] (times L), odd macros to
  i Z[w]; the two lattices meet only in 0. So a W->E path (net (5L, 0), in Z[w]) must have its odd
  macros summing to ZERO, and an odd number of them needs at least one westward odd macro (150 or
  210): a W->E NOT wire must make a loop (a spiral, since it may not cross itself). An S->N copy
  needs its EVEN macros to sum to zero and an even number of odd macros: e.g. 90,30,90,90,90,150.
* The search (par_routes) enumerates macro sequences with turns of at most 60 degrees, the first
  macro the standard track macro (interface rule), own islands >= 1.7 apart (non-consecutive),
  inside the cell; the candidates are then judged in the harness.

CROSSING TILE
* crossover.BEST rotated by 180 degrees (exact for every coupling: J(r) = J(-r)); wire v then runs
  W->E, wire u S->N (both core classes A B C A B).
* The core is translated (0.05 grid) and its four end islands (v0, u0 class A; v4, u4 class B) are
  moved onto lattice sites (within 0.5) that a STANDARD-hop path reaches from the port's track
  macro, the path keeping 1.7 between its own non-consecutive islands and from the interface
  macros, and 1.0 from both cores (nice_sites, choose_core). The interior islands 1..3 stay as in
  BEST. Every hop outside the two 5-island cores is then a standard lattice hop: no free adapter
  island. RESULT: the end moves (up to 0.5) cost most of the core screen (0.435 -> +0.09 at best)
  and the adapters disturb the core; no candidate certifies (window -0.062 / -0.017). See
  tiles_cross.md, section 2.
* Plain reachability without clearance finds sites within 0.036 of every end, but only through
  winding 12-hop paths that pass through the core; that first attempt is recorded in tiles_cross.md.

Run from theory/:  python tiles_cross.py [noexact] [reopt]     (writes tiles-cross-2026-12-08.txt)
"""
import itertools
import sys
import time

import numpy as np

import tiles as T
from tiles import Tile, PORT, S, L, CL, harness, snap, certify_float, certify_exact, fmt, self_clear, global_clear
from certify_gates import d, NOT, ID, NXT, DIRS, ANG
from compose_buffer import race_events
import crossover as X
import certify_strict as CS

OUTF = "tiles-cross-2026-12-08.txt"
LINES = []
PRV = {"A": "C", "B": "A", "C": "B"}


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def save():
    with open(OUTF, "w", encoding="utf-8") as fh:
        fh.write("\n".join(LINES) + "\n")


# ---------------------------------------------------------------- parity tiles

REL = {}
for _a in range(0, 360, 30):
    _h, _p = T.macro("A", _a)
    REL[_a] = (np.cumsum([h for h, _ in _h], axis=0), _p)


def par_routes(src, dst, want_par, max_m=16, maxturn=60, cap=20):
    """macro sequences src -> dst with the given parity (see module doc); shortest length first"""
    first = T.DIR_ANG[{"W": "E", "E": "W", "S": "N", "N": "S"}[src]]
    goal = PORT[dst]

    def search(mm):
        res = []
        P0 = np.vstack([PORT[src][None], PORT[src] + REL[first][0]])

        def rec(angs, P, par):
            if len(res) >= cap:
                return
            pos = P[-1]
            if np.linalg.norm(goal - pos) > (mm - len(angs)) * L + 1e-9:
                return
            for dt in range(-maxturn, maxturn + 1, 30):
                a = (angs[-1] + dt) % 360
                new = pos + REL[a][0]
                if new.min() < -1e-9 or new.max() > S + 1e-9:
                    continue
                Q = np.vstack([P, new])
                n = len(P)
                if any(np.min(np.linalg.norm(Q[:n + k - 1] - Q[n + k], axis=1)) < CL - 1e-9 for k in range(3)):
                    continue
                p2 = par ^ REL[a][1]
                if np.linalg.norm(new[-1] - goal) < 1e-6:
                    if p2 == want_par:
                        res.append(angs + [a])
                    continue
                rec(angs + [a], Q, p2)
        rec([first], P0, REL[first][1])
        return res
    for mm in range(5, max_m + 1):
        r = search(mm)
        if r:
            return r
    return []


def parity_tiles(n_try=1):
    """the four parity tiles: W->E NOT, E->W NOT, S->N copy, N->S copy; the best of the first n_try
    routes (window in the harness) is kept"""
    found = []
    for src, dst, want in (("W", "E", 1), ("E", "W", 1), ("S", "N", 0), ("N", "S", 0)):
        t0 = time.time()
        rs = par_routes(src, dst, want)
        # prefer routes that enter the output port with the standard track macro
        std = T.DIR_ANG[dst]
        rs.sort(key=lambda a: (len(a), a[-1] != std))
        out(f"parity {src}->{dst} ({'NOT' if want else 'copy'}): {len(rs)} routes of {len(rs[0]) if rs else '-'} macros "
            f"({time.time() - t0:.0f} s)")
        best = None
        for angs in rs[:n_try]:
            t = T.t_route(src, dst, angs, f"parity {src}->{dst}")
            assert t.paths[(src, dst)][1] == want
            c, _ = harness(t)
            res = certify_float(c)
            out(f"   {angs}: {fmt(res)}")
            if best is None or res["min_slack"] > best[2]["min_slack"]:
                best = (angs, t, res, c)
        found.append(best)
    return found


# ---------------------------------------------------------------- crossing tile

# interface points: one standard track macro from each input port, one into each output port
W0, S0 = PORT["W"] + np.array([L, 0]), PORT["S"] + np.array([0, L])
E0, N0 = PORT["E"] - np.array([L, 0]), PORT["N"] - np.array([0, L])


def nice_sites(start, cls, D, back, want):
    """lattice sites reachable from (start, cls) by <= D standard hops along a path that keeps 1.7
    between its non-consecutive islands and from the interface macros (breadth-first, deduplicated
    on position, class and previous position). A first attempt with plain reachability (no
    clearance) found sites within 0.036 of every core end, but only through winding 12-hop paths
    that no clearance-respecting adapter could follow."""
    ifc = np.array(interface_pts())
    hard = np.array([p for p in ifc if np.linalg.norm(p - start) > 0.5])
    fr = [(np.array(start, float), cls, [np.array(start, float)])]
    seen, sites = set(), {}
    for _ in range(D):
        nf = []
        for p, c, path in fr:
            nx = PRV[c] if back else NXT[c]
            for k in (0, 1):
                for f in (0, 180):
                    q = p - d(DIRS[(nx, c)][k] + f) if back else p + d(DIRS[(c, nx)][k] + f)
                    if not (0.3 < q[0] < S - 0.3 and 0.3 < q[1] < S - 0.3):
                        continue
                    if np.min(np.linalg.norm(hard - q, axis=1)) < CL - 1e-9:
                        continue
                    if len(path) > 1 and np.min(np.linalg.norm(np.array(path[:-1]) - q, axis=1)) < CL - 1e-9:
                        continue
                    key = (round(q[0], 5), round(q[1], 5), nx, round(p[0], 5), round(p[1], 5))
                    if key in seen:
                        continue
                    seen.add(key)
                    nf.append((q, nx, path + [q]))
                    if nx == want:
                        sites.setdefault((round(q[0], 5), round(q[1], 5)), (q, []))[1].append(path + [q])
        fr = nf
    keys = list(sites)
    return np.array([sites[k][0] for k in keys]), [sites[k][1] for k in keys]


_SITES = {}


def site_sets(D=18):
    if D not in _SITES:
        refs = {"v0": (W0, False, "A"), "u0": (S0, False, "A"), "v4": (E0, True, "B"), "u4": (N0, True, "B")}
        _SITES[D] = {k: nice_sites(st, "A", D, back, want) for k, (st, back, want) in refs.items()}
    return _SITES[D]


def path_ok(path, end, own, other, oc=1.4, own_cl=1.2):
    """an adapter path (positions, port side first, `end` last) keeps oc from the other wire's core
    and own_cl from its own core islands (other than the end island)"""
    Q = np.array(path[:-1])
    if len(Q) == 0:
        return True
    if np.min(np.linalg.norm(Q[:, None, :] - np.array(other)[None], axis=2)) < oc - 1e-9:
        return False
    return np.min(np.linalg.norm(Q[:, None, :] - np.array(own)[None], axis=2)) >= own_cl - 1e-9


def choose_core(span=3.0, step=0.05, radius=0.3, n_t=600, oc=1.4, own_cl=1.2, path_cl=1.7):
    """scan translations of the rotated core; for each, snap every end onto a site within `radius`
    whose stored adapter path is clear of both cores (path_ok), the four paths >= path_cl apart from
    each other; keep the snapped cores with the best core screen. Returns a list of (screen, (dx, dy), P1, P2, paths, moved)."""
    from scipy.spatial import cKDTree
    st = site_sets()
    tr = {k: cKDTree(v[0]) for k, v in st.items()}
    P1b, P2b, c0 = core_base()
    w1, w2 = X.core_classes(0)
    grid = []
    for dx in np.arange(-span, span + 1e-9, step):
        for dy in np.arange(-span, span + 1e-9, step):
            t = c0 + [dx, dy]
            e = max(tr[k].query(p + t)[0] for k, p in (("u0", P1b[0]), ("u4", P1b[4]), ("v0", P2b[0]), ("v4", P2b[4])))
            grid.append((e, round(dx, 2), round(dy, 2)))
    grid.sort()
    found, used = [], set()
    ends = (("u0", 0, 0), ("u4", 0, 4), ("v0", 1, 0), ("v4", 1, 4))
    for e, dx, dy in grid[:n_t]:
        t = c0 + [dx, dy]
        base = (P1b + t, P2b + t)
        opts = []
        for k, w, i in ends:
            P, Po = base[w], base[1 - w]
            own = [P[j] for j in range(5) if j != i]
            o = []
            for j in tr[k].query_ball_point(P[i], radius):
                site = st[k][0][j]
                for pth in st[k][1][j]:
                    if path_ok(pth, site, own, Po, oc, own_cl):
                        o.append((float(np.linalg.norm(site - P[i])), j, pth))
            o.sort(key=lambda r: r[0])
            opts.append(o[:8])
            if not o:
                break
        if len(opts) < 4 or not all(opts):
            continue
        pick = None
        for combo in itertools.product(*opts):
            pts = [np.array(r[2]) for r in combo]
            if all(np.min(np.linalg.norm(pts[a][:, None] - pts[b][None], axis=2)) >= path_cl - 1e-9
                   for a in range(4) for b in range(a)):
                m = max(r[0] for r in combo)
                if pick is None or m < pick[0]:
                    pick = (m, combo)
        if pick is None:
            continue
        P1, P2 = base[0].copy(), base[1].copy()
        paths, moved, keys = {}, {}, []
        for (k, w, i), (dd, j, pth) in zip(ends, pick[1]):
            (P1, P2)[w][i] = st[k][0][j]
            moved[k] = dd; keys.append(j); paths[k] = pth
        if tuple(keys) in used:
            continue
        used.add(tuple(keys))
        sc = X.core_scores(P1, P2, w1, w2)
        n = sum(X.seg_cross(P1[a], P1[a + 1], P2[b], P2[b + 1]) for a in range(4) for b in range(4))
        if n != 1:
            continue
        found.append((float(sc.min()), (dx, dy), P1, P2, paths, moved))
    found.sort(key=lambda r: -r[0])
    return found


def seq_of(path, cls0):
    """(kind, flip) list of a standard-hop path of positions starting at class cls0"""
    seq, c = [], cls0
    for a, b in zip(path[:-1], path[1:]):
        nx = NXT[c]
        v = np.array(b) - np.array(a)
        hit = [(k, f) for k in (0, 1) for f in (0, 180) if np.allclose(d(DIRS[(c, nx)][k] + f), v, atol=1e-6)]
        assert len(hit) == 1, (c, v)
        seq.append(hit[0])
        c = nx
    return seq


def core_base():
    P1 = -np.array(X.BEST["P1"], float)       # wire u (S->N after the rotation)
    P2 = -np.array(X.BEST["P2"], float)       # wire v (W->E)
    c0 = np.array([S / 2, S / 2]) - (P1.mean(0) + P2.mean(0)) / 2
    return P1, P2, c0


def interface_pts():
    pts = []
    for e, ang in (("W", 0), ("S", 90)):
        pts += list(PORT[e] + REL[ang][0][:2])
    for e, ang in (("E", 0), ("N", 90)):
        st = PORT[e] - REL[ang][0][-1]
        pts += [st] + list(st + REL[ang][0][:2])
    return pts


def t_cross(sol, move=None):
    """crossing tile from a choose_core() solution; move = (wire, island, dist): control, island moved
    towards the other wire's crossing hop. Every hop outside the two 5-island cores is a standard
    lattice hop: port macro, adapter path (stored by nice_sites), core, adapter path, port macro."""
    _, tr_, P1, P2, paths, moved = sol
    P1, P2 = P1.copy(), P2.copy()
    w1, w2 = X.core_classes(0)
    if move is not None:
        wi, ii, dist = move
        Pw, Po = (P1, P2) if wi == "u" else (P2, P1)
        tgt = Po[2:4].mean(axis=0)
        v = tgt - Pw[ii]
        Pw[ii] = Pw[ii] + dist * v / np.linalg.norm(v)
    score = X.core_scores(P1, P2, w1, w2).min()
    t = Tile("crossing")
    t.ins = ["W", "S"]
    lw, _, _, _ = t.wire("@W", PORT["W"], "A", [0], "mw")
    ls, _, _, _ = t.wire("@S", PORT["S"], "A", [90], "ms")
    hops, core = {}, {}
    for tag, P, w, st, sname, eref, ename in (("v", P2, w2, W0, lw, E0, "E"), ("u", P1, w1, S0, ls, N0, "N")):
        pin = paths[tag + "0"]
        assert np.allclose(pin[0], st) and np.allclose(pin[-1], P[0])
        last, _, _ = t.hops(sname, seq_of(pin, "A"), f"a{tag}", st, "A")
        prev = last
        core[tag] = [last]
        for i in range(1, 5):
            Jd = X.Jpair(P[i], w[i], P[i - 1], w[i - 1])
            if abs(Jd) < 0.3:
                raise ValueError(f"weak core hop {tag}{i}: {Jd:+.3f}")
            t.add(f"{tag}{i}", w[i], P[i], ID if Jd > 0 else NOT, [prev])
            prev = f"{tag}{i}"
            core[tag].append(prev)
        pout = list(reversed(paths[tag + "4"]))
        assert np.allclose(pout[0], P[4]) and np.allclose(pout[-1], eref)
        lo, _, _ = t.hops(prev, seq_of(pout, "B"), f"b{tag}", P[4], "B")
        lo, _, _, _ = t.wire(lo, eref, "A", [T.DIR_ANG[ename]], f"m{ename.lower()}")
        t.outs[ename] = lo
        hops[tag] = (len(pin) - 1, len(pout) - 1)
    t.core = set(core["u"] + core["v"])
    t.check_ports()
    t.info = dict(moved=moved, score=score, hops=hops, core=core, t=tr_)
    return t


def tile_scores(t, names=None):
    """screen of crossover.core_scores generalised to every island of a tile: |J own input| minus the
    sum of |J| over the tile's islands of the predecessor or the same class (units of alpha);
    port references count as their port position (class A)"""
    pos = {k: t.isl[k][1] for k in t.order}
    cls = {k: t.isl[k][0] for k in t.order}
    out_ = {}
    for k in (names or t.order):
        src = t.isl[k][3][0]
        if src.startswith("@"):
            sp, sc = PORT[src[1:]], "A"
        else:
            sp, sc = pos[src], cls[src]
        own = abs(X.Jpair(pos[k], cls[k], sp, sc))
        bad = sum(abs(X.Jpair(pos[k], cls[k], pos[j], cls[j])) for j in t.order
                  if j != k and j != src and (cls[j] == cls[k] or cls[j] == PRV[cls[k]]))
        out_[k] = own - bad
    return out_


def reopt(sol, seed=3, maxiter=120, bound=0.6):
    """differential evolution on the six interior core islands (u1..u3, v1..v3) of a snapped
    solution, scoring every tile island within 3.5 of the core (tile_scores, soft minimum) with the
    adapters and ends fixed; penalties keep 0.8 between islands and exactly one crossing"""
    from scipy.optimize import differential_evolution
    t0 = t_cross(sol)
    core_pts = np.array([t0.isl[k][1] for k in t0.core])
    near = [k for k in t0.order if np.min(np.linalg.norm(core_pts - t0.isl[k][1], axis=1)) < 3.5]
    _, off, P1, P2, paths, moved = sol
    allfix = np.array([t0.isl[k][1] for k in t0.order if k not in ("u1", "u2", "u3", "v1", "v2", "v3")])

    def apply(x):
        Q1, Q2 = P1.copy(), P2.copy()
        Q1[1:4] += x[:6].reshape(3, 2)
        Q2[1:4] += x[6:].reshape(3, 2)
        return Q1, Q2

    def obj(x):
        Q1, Q2 = apply(x)
        for w, Q in (("u", Q1), ("v", Q2)):
            for i in (1, 2, 3):
                t0.isl[f"{w}{i}"][1] = Q[i]
        pen = 0.0
        mov = np.vstack([Q1[1:4], Q2[1:4]])
        dd = np.linalg.norm(mov[:, None] - allfix[None], axis=2)
        pen += 10 * np.sum(np.maximum(0, 0.8 - dd))
        dm = np.linalg.norm(mov[:, None] - mov[None], axis=2) + 9 * np.eye(6)
        pen += 5 * np.sum(np.maximum(0, 0.8 - dm))
        n = sum(X.seg_cross(Q1[a], Q1[a + 1], Q2[b], Q2[b + 1]) for a in range(4) for b in range(4))
        pen += 5 * abs(n - 1)
        sc = np.array(list(tile_scores(t0, near).values()))
        return -X.softmin(sc) + pen
    r = differential_evolution(obj, [(-bound, bound)] * 12, seed=seed, maxiter=maxiter, popsize=15, tol=1e-10,
                               polish=False, init="sobol")
    Q1, Q2 = apply(r.x)
    return (sol[0], off, Q1, Q2, paths, moved), float(-r.fun)


def wire_parity(c, src_label, out_name, other_label):
    """ideal semantics: out = src XOR p for every input; returns p or None (also None if the output
    depends on the other input)"""
    vals = {}
    for bits in itertools.product((0, 1), repeat=len(c.inputs)):
        asg = dict(zip(c.inputs, bits))
        vals[bits] = (asg[src_label], c.value_after_eval(asg, out_name))
    ps = {v ^ s for s, v in vals.values()}
    return ps.pop() if len(ps) == 1 else None


def full_cert(c, name, exact=True, strict=True):
    t0 = time.time()
    res = certify_float(c)
    out(f"  {name}: float: {fmt(res)}  ({time.time() - t0:.0f} s)")
    r = dict(float=res)
    if strict:
        sf = CS.strict_float(c).result()
        out(f"    strict float: ok {sf['ok']}, window {sf['window']:+.4f}, min slack {sf['min_slack']:+.4f}; per kind "
            + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(sf["kinds"].items())))
        r["strict_float"] = sf
    if exact:
        t0 = time.time()
        ex = certify_exact(c)
        out(f"    exact (dyadic): window {ex['exact_window']:+.6f}, all > 0 at eta 0: {ex['ok0']}, max eta {ex['eta']}, "
            f"re-verified {ex['eta_ok']}, evaluate-from-+1 {ex['mem_viol']}, constant {ex['const'] or 'none'}  "
            f"({time.time() - t0:.0f} s)")
        r["exact"] = ex
        if strict:
            t0 = time.time()
            Se = CS.strict_exact(c, ANG, "dyadic")
            se = Se.result()
            eta, why = Se.max_eta_strict() if se["ok"] else (None, "not ok")
            out(f"    strict exact (dyadic): ok {se['ok']}, window {float(se['window']):+.6f}, min slack "
                f"{float(se['min_slack']):+.6f}, max eta {eta} ({why})  ({time.time() - t0:.0f} s)")
            r["strict_exact"] = (se, eta)
    return r


def cross_harness(t, extra_w=0, extra_s=0):
    """crossing at (2,2) (room for extra input cells); straight wires on W, S (1 + extra cells) and
    on E, N; the two inputs are labelled a (W) and b (S)"""
    grid = {(2, 2): t, (3, 2): T.t_wire("W", "E"), (2, 3): T.t_wire("S", "N")}
    for k in range(1 + extra_w):
        grid[(1 - k, 2)] = T.t_wire("W", "E")
    for k in range(1 + extra_s):
        grid[(2, 1 - k)] = T.t_wire("S", "N")
    lab = {(1 - extra_w, 2, "W"): "a", (2, 1 - extra_s, "S"): "b"}
    c, _ = snap(grid, label_of=lab)
    c.finish(cycles=T.longest(c) // 3 + 3)
    return c, grid


def cross_semantics(c, grid):
    oe = "t32_" + grid[(3, 2)].outs["E"]
    on = "t23_" + grid[(2, 3)].outs["N"]
    return wire_parity(c, "a", oe, "b"), wire_parity(c, "b", on, "a")


# ---------------------------------------------------------------- composition

def composition(ptab, swap=None):
    """3 x 3 cells, snapped only (no crossing: the crossing tile did not certify, see section 2):
       (1,1) delay W->E from a  ->  (2,1) parity NOT W->E  -> out_a (expected NOT a)
       (0,0) parity copy S->N from b -> (0,1) wire S->N -> (0,2) turn S->E -> (1,2), (2,2) wires W->E -> out_b
             (expected NOT b: the vertical wire is a NOT, the parity tile a copy)
       (1,0), (2,0) spectator wires W->E (label s)
    swap: 'we' replaces the parity NOT by a plain W->E wire, 'sn' the copy S->N by a plain S->N wire"""
    delay = T.t_route("W", "E", [0, 60, 0, 300, 0, 0], "delay +1")
    turn = T.t_route("S", "E", [90, 90, 0, 0, 0], "turn S->E")
    p_we = T.t_wire("W", "E") if swap == "we" else ptab[("W", "E")][1]
    p_sn = T.t_wire("S", "N") if swap == "sn" else ptab[("S", "N")][1]
    grid = {(1, 1): delay, (2, 1): p_we, (0, 0): p_sn, (0, 1): T.t_wire("S", "N"), (0, 2): turn,
            (1, 2): T.t_wire("W", "E"), (2, 2): T.t_wire("W", "E"), (1, 0): T.t_wire("W", "E"),
            (2, 0): T.t_wire("W", "E")}
    lab = {(1, 1, "W"): "a", (0, 0, "S"): "b", (1, 0, "W"): "s", (2, 0, "W"): "s"}
    c, _ = snap(grid, label_of=lab)
    pa = delay.paths[("W", "E")][1] ^ p_we.paths[("W", "E")][1]
    pb = p_sn.paths[("S", "N")][1] ^ 1 ^ turn.paths[("S", "E")][1]
    return c, grid, (pa, pb)


def main(exact=True):
    T0 = time.time()
    out(f"tiles_cross.py, alpha {T.ALPHA}, E {T.E_FIELD}, R {T.R_FIELD}; cell S = 5L = {S:.3f}, tracks at 2L; "
        "harness and certificates from tiles.py")
    out("")
    out("== 1. parity tiles (all 12 macro directions, turns <= 60 deg, first macro the track macro)")
    par = parity_tiles()
    out("  chosen:")
    ptab = {}
    for angs, t, res, c in par:
        (src, dst), (n, p) = list(t.paths.items())[0]
        sc = self_clear(t)
        out(f"  {t.name}: macros {angs}, hops {n}, parity {'NOT' if p else 'copy'}, self-clear {sc[0]:.3f}, "
            f"cross-tile {global_clear(c)[0]:.3f}")
        ptab[(src, dst)] = (angs, t)
        full_cert(c, t.name, exact=exact, strict=False)
    save()

    out("")
    out("== 2. crossing tile (crossover.BEST rotated 180 deg, four end islands snapped onto lattice sites,")
    out("      standard hops everywhere else)")
    P1, P2, c0 = core_base()
    out(f"  rotated BEST: wire v (W->E) direction {np.degrees(np.arctan2(*(P2[4] - P2[0])[::-1])):.1f} deg, "
        f"wire u (S->N) {np.degrees(np.arctan2(*(P1[4] - P1[0])[::-1])):.1f} deg; core screen "
        f"{X.core_scores(P1, P2, *X.core_classes(0)).min():+.3f} (units of alpha)")
    t0 = time.time()
    sols = choose_core(n_t=20000, radius=0.5, oc=1.0, own_cl=1.0, path_cl=1.4)
    out(f"  choose_core: translations on a 0.05 grid over +-3, ends snapped to sites within 0.5 whose stored adapter")
    out(f"  path keeps 1.0 from both cores, the four paths 1.4 apart: {len(sols)} snapped cores with one crossing "
        f"({time.time() - t0:.0f} s); with paths 1.7 apart: none")
    for si, sol in enumerate(sols[:2]):
        t = t_cross(sol)
        sc = tile_scores(t)
        c, grid = cross_harness(t)
        pv, pu = cross_semantics(c, grid)
        res = certify_float(c)
        out(f"  solution {si}, offset {sol[1]}: ends moved {', '.join(f'{k} {v:.3f}' for k, v in t.info['moved'].items())}; "
            f"core screen {t.info['score']:+.3f}; tile screen (every island) {min(sc.values()):+.3f} at "
            f"{min(sc, key=sc.get)}; adapter hops (in, out) {t.info['hops']}; islands {len(t.order)}; "
            f"self-clear {self_clear(t)[0]:.3f} {self_clear(t)[1]}")
        out(f"     harness (live wires on all four sides): {fmt(res)}; out_E = a ^ {pv}, out_N = b ^ {pu}")
    if REOPT:
        for si, sol in enumerate(sols[:1]):
            t0 = time.time()
            s2, v = reopt(sol)
            t = t_cross(s2)
            sc = tile_scores(t)
            out(f"  re-optimised interior (solution {si}): tile screen {min(sc.values()):+.3f} at {min(sc, key=sc.get)} "
                f"({time.time() - t0:.0f} s)")
            try:
                c, grid = cross_harness(t)
                out(f"     harness: {fmt(certify_float(c))}; semantics {cross_semantics(c, grid)}")
            except AssertionError as e:
                out(f"     harness: {e}")
    out("  => no crossing tile with standard lattice adapters certifies (section 2 of tiles_cross.md)")
    save()
    out("")
    out("== 3. composition, snapped only: " + composition.__doc__.split(chr(10))[0].strip())
    for line in composition.__doc__.split(chr(10))[1:6]:
        out("     " + line.strip())
    target = None
    for nm, sw in (("composition", None), ("control: parity NOT W->E replaced by a plain wire", "we"),
                   ("control: parity copy S->N replaced by a plain S->N wire", "sn")):
        c, grid, (pa, pb) = composition(ptab, sw)
        c.finish(cycles=T.longest(c) // 3 + 3)
        oa, ob = "t21_" + grid[(2, 1)].outs["E"], "t22_" + grid[(2, 2)].outs["E"]
        ga, gb = wire_parity(c, "a", oa, "b"), wire_parity(c, "b", ob, "a")
        target = target or (pa, pb)
        out(f"  {nm}: islands {len(c.nm)}, inputs {c.inputs}, cross-tile clearance {global_clear(c)[0]:.3f}")
        out(f"    from tile attributes: out_a = a ^ {pa}, out_b = b ^ {pb}; ideal semantics: out_a = a ^ {ga}, "
            f"out_b = b ^ {gb}; equals the intended function (out_a = a ^ 1, out_b = b ^ 1): {(ga, gb) == (1, 1)}")
        full_cert(c, nm, exact=exact and sw is None, strict=sw is None)
        save()
    out("")
    out(f"total {time.time() - T0:.0f} s")
    save()


REOPT = "reopt" in sys.argv[1:]

if __name__ == "__main__":
    main(exact="noexact" not in sys.argv[1:])

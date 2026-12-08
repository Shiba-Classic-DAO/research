"""A finite tile catalogue for clocked kagome-orientation spin ice, snapped together on a square grid.

Model: point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03, E 1, R 1.4,
parallel-threshold (budrikis) rule, all pairs coupled (as in certify_gates.py).

GRID AND PORTS
* Macro: three hops X -> X+1 -> X+2 -> X, straight, length L = 1 + sqrt(3) (compose_macro.MAC).
  The 0 degree macro is a copy (even parity), the 90 degree macro a NOT (odd parity).
* Cell: a square of side S = 5 L = 13.66 lattice units. Every coordinate stays in Q(sqrt 3), and
  every cell offset (i S, j S) is a sum of macros, so tiles snap together exactly.
* Tracks: the horizontal track of a cell is y = 2 L, the vertical track x = 2 L (local coordinates,
  cell = [0, S]^2). Ports sit where the tracks cross the cell edges:
      W (0, 2L)   E (5L, 2L)   S (2L, 0)   N (2L, 5L)
  Every port island is class A. Hops between ports are multiples of three, so the class phase is
  the same at every port and the arrival offset mod 3 is 0 at every port; a tile's latency is a
  whole number of clock cycles (hops / 3).
* Ownership: a port island belongs to the tile that DRIVES it (its output). A tile refers to its
  input ports as "@W", "@S", ...; snapping resolves them to the neighbour's output island.
* Why S = 5 L: from the W port to the N port (a turn) the displacement is (2L, 3L), a sum of
  whole macros; a port at an edge midpoint (S/2 = 2.5 L) cannot be reached by a turn made of
  macros of 0 and 90 degrees, so the tracks sit at 2 L, not at the midpoint. 5 L = 13.66 lies
  above the b = 1 wire pitch of farfield_wires.md (7.4 to 11.6) but inside its b = 4 range
  (14 to 23). The next sizes are 4 L = 10.9 and 6 L = 16.4.

Run from theory/:  python tiles.py [float] [exact]   (writes tiles-2026-12-08.txt)
"""
import itertools
import sys
import time

import numpy as np

from certify_gates import d, NAND, NOT, ID, NXT, DIRS, ANG, flatspin_final
from compose_macro import MAC, PRV
from compose_buffer import new, traces, race_events, reader_rule

ALPHA, E_FIELD, R_FIELD = 0.03, 1.0, 1.4
L = 1 + np.sqrt(3)
S = 5 * L
PORT = {"W": np.array([0.0, 2 * L]), "E": np.array([S, 2 * L]),
        "S": np.array([2 * L, 0.0]), "N": np.array([2 * L, S])}
NEIGH = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}
OPP = {"W": "E", "E": "W", "S": "N", "N": "S"}
DIR_ANG = {"E": 0, "N": 90, "W": 180, "S": 270}
CL = 1.7
OUT_LINES = []


def out(s=""):
    print(s, flush=True)
    OUT_LINES.append(s)


def macro(cls, ang):
    for hops, par in MAC[cls]:
        v = sum(h for h, _ in hops)
        if round(np.degrees(np.arctan2(v[1], v[0]))) % 360 == ang % 360:
            return hops, par
    raise KeyError((cls, ang))


def hop_angle(a, b, kind, flip):
    return (DIRS[(a, b)][kind] + flip) % 360


class Tile:
    """islands in local cell coordinates; ins entries are island names or '@<edge>' port refs"""

    def __init__(self, name):
        self.name = name
        self.isl = {}            # name -> [cls, pos, fn, ins]
        self.order = []
        self.outs = {}           # edge -> island name
        self.ins = []            # input edges
        self.paths = {}          # (in edge, out edge) -> (hops, parity)

    def add(self, nm, cls, pos, fn, ins):
        assert nm not in self.isl, nm
        self.isl[nm] = [cls, np.array(pos, float), fn, list(ins)]
        self.order.append(nm)

    def wire(self, start, start_pos, start_cls, angles, tag):
        """macros of the given directions from island `start`; returns (last name, pos, hops, parity)"""
        last, pos, cls, par, n = start, np.array(start_pos, float), start_cls, 0, 0
        for ang in angles:
            hops, mp = macro(cls, ang)
            for vec, kind in hops:
                pos = pos + vec
                cls = NXT[cls]
                nm = f"{tag}{n}"
                self.add(nm, cls, pos, ID if kind else NOT, [last])
                last, n = nm, n + 1
            par ^= mp
        return last, pos, n, par

    def hops(self, start, seq, tag, start_pos, start_cls):
        """single hops: seq = [(kind, flip)]"""
        last, pos, cls, par = start, np.array(start_pos, float), start_cls, 0
        for n, (kind, flip) in enumerate(seq):
            nx = NXT[cls]
            pos = pos + d(hop_angle(cls, nx, kind, flip))
            nm = f"{tag}{n}"
            self.add(nm, nx, pos, ID if kind else NOT, [last])
            last, cls, par = nm, nx, par ^ (1 - kind)
        return last, pos, par

    def check_ports(self):
        for e, nm in self.outs.items():
            cls, pos = self.isl[nm][0], self.isl[nm][1]
            assert cls == "A" and np.allclose(pos, PORT[e], atol=1e-9), (self.name, e, cls, pos)


# ---------------------------------------------------------------- wire tiles

def leg(src, dst):
    """macro angles from port src to the centre (2L, 2L) and on to port dst"""
    a = {"W": [0, 0], "S": [90, 90], "E": [180] * 3, "N": [270] * 3}[src]
    b = {"E": [0] * 3, "N": [90] * 3, "W": [180] * 2, "S": [270] * 2}[dst]
    return a + b


def t_wire(src, dst, extra=(), name=None):
    """straight wire (src opposite dst) or turn; extra macros (net-zero groups) are inserted after
    the first macro (delay / parity)"""
    angs = leg(src, dst)
    angs = angs[:1] + list(extra) + angs[1:]
    t = Tile(name or f"wire {src}->{dst}")
    t.ins = [src]
    last, pos, n, par = t.wire("@" + src, PORT[src], "A", angs, "w")
    t.outs[dst] = last
    t.paths[(src, dst)] = (n, par)
    t.check_ports()
    return t


def self_clear(t):
    """smallest distance between two islands of the tile that are not a hop apart (or a core pair)"""
    nms = t.order
    best = (np.inf, None)
    core = getattr(t, "core", set())
    for i, a in enumerate(nms):
        for b in nms[i + 1:]:
            if a in t.isl[b][3] or b in t.isl[a][3]:
                continue
            if a in core and b in core:
                continue
            r = np.linalg.norm(t.isl[a][1] - t.isl[b][1])
            if r < best[0]:
                best = (r, (a, b))
    return best


def search_extra(src, dst, groups, max_extra=4, want_par=None):
    """insert net-zero macro groups (with permutations) to get delay / parity, keep self clearance"""
    res = []
    for k in range(1, max_extra + 1):
        for combo in itertools.product(groups, repeat=k):
            flat = [a for g in combo for a in g]
            for perm in set(itertools.permutations(flat)):
                base = leg(src, dst)
                for at in range(1, len(base)):
                    angs = base[:at] + list(perm) + base[at:]
                    t = Tile("x")
                    try:
                        last, pos, n, par = t.wire("@" + src, PORT[src], "A", angs, "w")
                    except KeyError:
                        continue
                    if not np.allclose(pos, PORT[dst]):
                        continue
                    if want_par is not None and par != want_par:
                        continue
                    sc = self_clear(t)[0]
                    P = np.array([v[1] for v in t.isl.values()])
                    inside = P.min() > 1.0 - 1e-9 or True
                    m = min(P[:, 0].min(), P[:, 1].min(), S - P[:, 0].max(), S - P[:, 1].max())
                    if sc >= CL and m >= -1e-9:
                        res.append((n, -sc, angs, par))
        if res:
            break
    res.sort(key=lambda r: (r[0], r[1]))
    return res


def macro_route(src, dst, max_m=8, want_par=None, k_best=4):
    """macro sequences from port src to port dst (exact), each macro within 75 deg of the
    remaining direction, own islands >= CL apart (non-consecutive), inside the cell"""
    res = []
    goal = PORT[dst]

    def rec(angs, pos, t):
        if len(res) >= 200:
            return
        rem = max_m - len(angs)
        dv = goal - pos
        dist = np.linalg.norm(dv)
        if dist < 1e-6:
            return
        if dist > rem * L + 1e-9:
            return
        gdir = np.degrees(np.arctan2(dv[1], dv[0]))
        for a in range(0, 360, 30):
            if abs((a - gdir + 180) % 360 - 180) > 75:
                continue
            t2 = Tile("x")
            for k in t.order:
                t2.add(k, *t.isl[k])
            last = t.order[-1] if t.order else "@" + src
            last, p2, n, par = t2.wire(last, pos, "A", [a], f"m{len(angs)}_")
            P = np.array([v[1] for v in t2.isl.values()])
            if min(P[:, 0].min(), P[:, 1].min(), S - P[:, 0].max(), S - P[:, 1].max()) < -1e-9:
                continue
            if self_clear(t2)[0] < CL - 1e-9:
                continue
            if np.linalg.norm(p2 - goal) < 1e-6:
                res.append(angs + [a])
                continue
            rec(angs + [a], p2, t2)
    rec([], PORT[src].copy(), Tile("x"))
    out_ = []
    for angs in res:
        t = Tile("x"); _, _, n, par = t.wire("@" + src, PORT[src], "A", angs, "w")
        if want_par is None or par == want_par:
            out_.append((len(angs), -self_clear(t)[0], angs, par))
    out_.sort(key=lambda r: (r[0], r[1]))
    return out_[:k_best]


def t_route(src, dst, angs, name):
    t = Tile(name)
    t.ins = [src]
    last, pos, n, par = t.wire("@" + src, PORT[src], "A", angs, "w")
    t.outs[dst] = last
    t.paths[(src, dst)] = (n, par)
    t.check_ports()
    return t


# ---------------------------------------------------------------- composing tiles into a Clocked

def snap(grid, spectators=(), label_of=None):
    """grid: {(i, j): Tile}. Unconnected input ports get frozen sources (label_of[(i,j,edge)] or a
    fresh label). Returns the Clocked design and a name map."""
    c = new(alpha=ALPHA, E=E_FIELD, R=R_FIELD)
    label_of = dict(label_of or {})
    owner = {}
    for (i, j), t in grid.items():
        for e, nm in t.outs.items():
            owner[(i, j, e)] = f"t{i}{j}_{nm}"
    srcs = {}
    for (i, j), t in grid.items():
        for e in t.ins:
            di, dj = NEIGH[e]
            key = (i + di, j + dj, OPP[e])
            if key not in owner:
                nm = f"src{i}{j}{e}"
                lab = label_of.get((i, j, e), nm)
                pos = np.array([i * S, j * S]) + PORT[e]
                c.add(nm, "A", pos, copy_of=lab if lab != nm else None)
                srcs[(i, j, e)] = nm
                owner[key] = nm
    for (i, j), t in grid.items():
        off = np.array([i * S, j * S])
        for nm in t.order:
            cls, pos, fn, ins = t.isl[nm]
            rins = []
            for x in ins:
                if x.startswith("@"):
                    e = x[1:]
                    di, dj = NEIGH[e]
                    rins.append(owner[(i + di, j + dj, OPP[e])])
                else:
                    rins.append(f"t{i}{j}_{x}")
            c.add(f"t{i}{j}_{nm}", cls, off + pos, fn=fn, ins=rins)
    return c, srcs


def global_clear(c):
    """smallest distance between islands of DIFFERENT tiles (sources counted with the tile they
    feed); the cross-boundary clearance"""
    P = np.array(c.pos)
    tile = []
    for k, nm in enumerate(c.nm):
        if nm.startswith("src"):
            tile.append(nm[3:5])
        else:
            tile.append(nm[1:3])
    best = (np.inf, None)
    for a in range(len(P)):
        for b in range(a):
            if tile[a] == tile[b] or c.nm[a] in c.ins[b] or c.nm[b] in c.ins[a]:
                continue
            r = np.linalg.norm(P[a] - P[b])
            if r < best[0]:
                best = (r, (c.nm[a], c.nm[b]))
    return best


def longest(c):
    memo = {}

    def depth(k):
        if k not in memo:
            memo[k] = 0 if c.is_input(k) else 1 + max(depth(c.idx[x]) for x in c.ins[k])
        return memo[k]
    return max(depth(k) for k in range(len(c.nm)))


def certify_float(c, flat=False):
    c.finish(cycles=longest(c) // 3 + 3)
    r = c.run_certified()
    own = c.check()
    res = dict(n=len(c.nm), inputs=len(c.inputs), window=float(r["window"]),
               min_slack=min(float(v) for v in r.values()), slacks={k: float(v) for k, v in r.items()},
               own=own, tight=sorted(c.per_island.items(), key=lambda t: t[1])[:3])
    if flat:
        fs = sum(not np.array_equal(flatspin_final(c, dict(zip(c.inputs, b))),
                                    c.ideal_trace(dict(zip(c.inputs, b)))[-1])
                 for b in itertools.product((0, 1), repeat=len(c.inputs)))
        res["flatspin"] = fs
    return res


def certify_exact(c):
    from certify_exact import ExactCert
    X = ExactCert(c, ANG, "dyadic")
    X.collect()
    X.synth_hc()
    sl = X.slacks(X.hc)
    ok0 = all(s > 0 for _, _, s, _, _ in sl)
    win = min(X.window.values())
    eta = X.max_eta(X.hc) if ok0 else None
    ok_eta = X.holds(X.hc, eta) if eta is not None else False
    return dict(exact_window=float(win), ok0=ok0, eta=float(eta) if eta is not None else None,
                eta_ok=ok_eta, mem_viol=X.memoryless_violations, const=X.constant)


# ---------------------------------------------------------------- harness

def harness(t, spectators=True):
    """the tile at (1,1); a straight wire tile on every input and output side; spectator straight
    wires in the remaining edge-adjacent cells (all spectators share one input label)"""
    grid = {(1, 1): t}
    lab = {}
    for e in t.ins:
        di, dj = NEIGH[e]
        grid[(1 + di, 1 + dj)] = t_wire(e, OPP[e])
    for e in t.outs:
        di, dj = NEIGH[e]
        grid[(1 + di, 1 + dj)] = t_wire(OPP[e], e)
    if spectators:
        for e in "WESN":
            di, dj = NEIGH[e]
            cell = (1 + di, 1 + dj)
            if cell in grid:
                continue
            sp = t_wire("W", "E") if e in "SN" else t_wire("S", "N")   # runs parallel to the tile's edge
            grid[cell] = sp
            src_e = "W" if e in "SN" else "S"
            lab[(cell[0], cell[1], src_e)] = "spec"
    c, srcs = snap(grid, label_of=lab)
    return c, grid


def fmt(res):
    s = (f"n {res['n']:3d}, inputs {res['inputs']}, window {res['window']:+.4f}, min slack {res['min_slack']:+.4f}, "
         f"wrong own {res['own'][0]}/{res['own'][1]}")
    if "flatspin" in res:
        s += f", flatspin {res['flatspin']}/{res['own'][1]}"
    s += "; tightest " + ", ".join(f"{k} {v:+.4f}" for k, v in res["tight"])
    return s


# ---------------------------------------------------------------- routed pieces inside a tile (one-time design search)

def dfs(start_pos, start_cls, goal_pos, goal_cls, nmax, obst, cap=400, last_kind=None, near_ok=(), avoid_first=()):
    """single-hop paths start -> goal (exact landing), <= nmax hops, hop count matching the classes.
    Every new island keeps CL from the obstacles and from its own earlier islands (except its
    predecessor); the last island is the goal itself; near_ok: positions the last two islands may
    approach to 1.0. Returns lists of (kind, flip)."""
    goal_pos = np.array(goal_pos, float)
    sols = []
    O = np.array(obst) if len(obst) else np.zeros((0, 2))
    NO = np.array(near_ok) if len(near_ok) else np.zeros((0, 2))

    def rec(pos, cls, path, pts):
        if len(sols) >= cap:
            return
        rem = nmax - len(path)
        dist = np.linalg.norm(goal_pos - pos)
        if dist < 1e-6 and cls == goal_cls and path:
            if last_kind is None or path[-1][0] == last_kind:
                sols.append(list(path))
            return
        if rem <= 0 or dist > rem + 1e-9:
            return
        nx = NXT[cls]
        for kind in (1, 0):
            for flip in (0, 180):
                q = pos + d(hop_angle(cls, nx, kind, flip))
                final = np.linalg.norm(q - goal_pos) < 1e-6
                if not final:
                    if len(O) and np.min(np.linalg.norm(O - q, axis=1)) < CL - 1e-9:
                        if not (len(NO) and np.min(np.linalg.norm(NO - q, axis=1)) < 1.5 and
                                np.linalg.norm(q - goal_pos) < 1.05 and np.min(np.linalg.norm(O - q, axis=1)) >= 0.99):
                            continue
                    if any(np.linalg.norm(q - p) < CL - 1e-9 for p in pts[:-1]):
                        continue
                    if not path and any(np.linalg.norm(q - p) < 0.99 for p in avoid_first):
                        continue
                rec(q, nx, path + [(kind, flip)], pts + [q])
    rec(np.array(start_pos, float), start_cls, [], [np.array(start_pos, float)])
    return sols


def bfs(start_pos, start_cls, goal_pos, goal_cls, nmax, obst, last_kind=None, near_ok=(), first_cl=CL,
        box=(-0.5, S + 0.5), k_best=6):
    """breadth-first search over exact lattice sites (dedupe on rounded position + class + the
    previous hop), obstacles kept at CL (the first island at first_cl, islands within 1.05 of the
    goal next to near_ok at 1.0). Returns up to k_best shortest hop lists whose own islands keep
    CL from each other (except consecutive ones)."""
    goal_pos = np.array(goal_pos, float)
    O = np.array(obst) if len(obst) else np.zeros((0, 2))
    NO = np.array(near_ok) if len(near_ok) else np.zeros((0, 2))
    key = lambda p, c: (round(p[0], 6), round(p[1], 6), c)
    frontier = [(np.array(start_pos, float), start_cls, [])]
    seen = {key(start_pos, start_cls)}
    sols = []
    for depth in range(nmax):
        nxt_f = []
        for pos, cls, path in frontier:
            nx = NXT[cls]
            for kind in (1, 0):
                for flip in (0, 180):
                    q = pos + d(hop_angle(cls, nx, kind, flip))
                    if np.linalg.norm(q - goal_pos) < 1e-6:
                        if nx == goal_cls and (last_kind is None or kind == last_kind):
                            sols.append(path + [(kind, flip)])
                        continue
                    if not (box[0] <= q[0] <= box[1] and box[0] <= q[1] <= box[1]):
                        continue
                    lim = first_cl if not path else CL
                    if len(O):
                        m = np.min(np.linalg.norm(O - q, axis=1))
                        if m < lim - 1e-9:
                            ok = (len(NO) and m >= 0.99 and np.linalg.norm(q - goal_pos) < 1.05 + 1e-9)
                            if not ok:
                                continue
                    k = key(q, nx) + tuple(path[-1:]) + ((kind, flip),)
                    if k in seen:
                        continue
                    seen.add(k)
                    nxt_f.append((q, nx, path + [(kind, flip)]))
        good = []
        for p in sols:
            pts = [np.array(start_pos, float)] + path_pts(start_pos, start_cls, p)
            if all(np.linalg.norm(pts[a] - pts[b]) >= CL - 1e-9 for a in range(len(pts)) for b in range(a + 2, len(pts))):
                good.append(p)
        if len(good) >= 1 and depth >= len(min(good, key=len)) + 2:
            break
        frontier = nxt_f
    good = []
    for p in sols:
        pts = [np.array(start_pos, float)] + path_pts(start_pos, start_cls, p)
        if all(np.linalg.norm(pts[a] - pts[b]) >= CL - 1e-9 for a in range(len(pts)) for b in range(a + 2, len(pts))):
            good.append(p)
    good.sort(key=len)
    return good[:k_best]


def path_pts(start_pos, start_cls, seq):
    pos, cls, pts = np.array(start_pos, float), start_cls, []
    for kind, flip in seq:
        nx = NXT[cls]
        pos = pos + d(hop_angle(cls, nx, kind, flip))
        pts.append(pos); cls = nx
    return pts


def parity(seq):
    return sum(1 - k for k, _ in seq) % 2


def t_nand(variant="rS", g=None, max_try=6, verbose=True):
    """NAND gate in class B; inputs from W (to the NW slot) and S (to the SE slot); output to E.
    variant rS: NOT reader at g + (1, 0), next to the SE slot; rW: reader at g - (1, 0), next to
    the NW slot. The hop into the slot next to the reader is a copy hop (0.0525, compose_fanout2
    fix 2). Paths are chosen once by a small search and judged in the harness."""
    # g is placed so that reader + copy hop (60 deg) lands on the track at (3L, 2L): the output is
    # then the reader, one hop and two straight macros
    g = np.array([3 * L - 1.5, 2 * L - np.sqrt(3) / 2]) if g is None else np.array(g)
    sNW, sSE = g + np.array([-0.5, np.sqrt(3) / 2]), g + np.array([0.5, -np.sqrt(3) / 2])
    rd = g + (np.array([1.0, 0]) if variant == "rS" else np.array([-1.0, 0]))
    core = [g, sNW, sSE, rd]
    lkW = 1 if variant == "rW" else None
    lkS = 1 if variant == "rS" else None
    # interface rule: every path leaves an input port with one standard track macro and enters an
    # output port with one (no foreign hop at the cell edge)
    w0, s0, e0 = PORT["W"] + np.array([L, 0]), PORT["S"] + np.array([0, L]), PORT["E"] - np.array([L, 0])
    pre = [PORT["W"] + np.array([0.866025, 0.5]), PORT["W"] + np.array([1.866025, 0.5]),
           PORT["S"] + np.array([-0.5, 0.866025]), PORT["S"] + np.array([-0.5, 1.866025]),
           e0 + np.array([0.866025, 0.5]), e0 + np.array([1.866025, 0.5])]
    PW = dfs(w0, "A", sNW, "A", 15, [g, sSE, rd] + pre, last_kind=lkW, near_ok=[g, rd], cap=60)
    PS = dfs(s0, "A", sSE, "A", 15, [g, sNW, rd] + pre, last_kind=lkS, near_ok=[g, rd], cap=60)
    if not PS:          # no strong copy hop fits next to the reader: fall back to any hop (tie risk)
        PS = dfs(s0, "A", sSE, "A", 15, [g, sNW, rd] + pre, near_ok=[g, rd], cap=60)
        t_nand.weak_slot = True
    PW = [p for p in PW if parity(p) == 0] or PW
    PS = [p for p in PS if parity(p) == 1] or PS        # the S track macro is a NOT: keep S -> slot even
    PW.sort(key=len); PS.sort(key=len)
    cands = []
    for pw in PW[:20]:
        ptw = path_pts(w0, "A", pw)
        for ps in PS[:20]:
            pts_ = path_pts(s0, "A", ps)
            if min(np.linalg.norm(a - b) for a in ptw[:-1] for b in pts_[:-1]) < CL:
                continue
            obst = core[:3] + ptw + pts_ + [w0, s0] + pre
            PO = dfs(rd, "C", e0, "A", 10, obst, cap=20, avoid_first=[sNW, sSE])
            PO.sort(key=lambda p: (len(p), parity(p)))
            for po in PO[:3]:
                cands.append((len(pw) + len(ps) + len(po), pw, ps, po))
    cands.sort(key=lambda t: t[0])
    if verbose:
        print(f"   NAND {variant}: paths W {len(PW)}, S {len(PS)}, combos {len(cands)}", flush=True)
    best = None
    for tot, pw, ps, po in cands[:max_try]:
        t = Tile(f"NAND {variant}")
        t.ins = ["W", "S"]
        lw, _, _, _ = t.wire("@W", PORT["W"], "A", [0], "mw")
        lw, _, _ = t.hops(lw, pw, "iw", w0, "A")
        ls, _, _, _ = t.wire("@S", PORT["S"], "A", [90], "ms")
        ls, _, _ = t.hops(ls, ps, "is", s0, "A")
        t.add("g", "B", g, NAND, [lw, ls])
        t.add("r", "C", rd, NOT, ["g"])
        lo, _, _ = t.hops("r", po, "o", rd, "C")
        lo, _, _, _ = t.wire(lo, e0, "A", [0], "me")
        t.outs["E"] = lo
        t.core = {"g", "r", lw, ls}
        t.check_ports()
        t.paths = {("W", "E"): (len(pw) + 8 + len(po), f"out = NAND(W^{parity(pw)}, S^{(1 + parity(ps)) % 2}) ^ {(1 + parity(po)) % 2}"),
                   ("S", "E"): (len(ps) + 8 + len(po), "")}
        c, _ = harness(t)
        try:
            res = certify_float(c)
        except AssertionError as e:
            if verbose:
                print("   cand rejected:", e, flush=True)
            continue
        if verbose:
            print(f"   cand hops W {len(pw)} S {len(ps)} out {len(po)}: {fmt(res)}", flush=True)
        if best is None or res["window"] > best[1]["window"]:
            best = (t, res)
    return best


def t_fanout(fork=5, n_max=20):
    """W -> E straight; a second reader of island w<fork> routed to N"""
    t = t_wire("W", "E", name="fan-out W->E,N")
    fnm = f"w{fork}"
    fcls, fpos = t.isl[fnm][0], t.isl[fnm][1]
    obst = [v[1] for k, v in t.isl.items() if k != fnm] + [PORT["W"]]
    sols = bfs(fpos, fcls, PORT["N"], "A", n_max, obst, first_cl=0.99)
    sols.sort(key=lambda p: (len(p), parity(p)))
    return t, fnm, sols


def finish_fanout(t, fnm, seq):
    t2 = Tile(t.name)
    for k in t.order:
        t2.add(k, *t.isl[k])
    t2.ins = ["W"]; t2.outs = dict(t.outs)
    lo, _, par = t2.hops(fnm, seq, "f", t.isl[fnm][1], t.isl[fnm][0])
    t2.outs["N"] = lo
    t2.check_ports()
    t2.paths = dict(t.paths)
    fork = int(fnm[1:]) + 1
    t2.paths[("W", "N")] = (fork + len(seq), (sum(1 - (t.isl[f"w{m}"][2] is ID) for m in range(fork)) + par) % 2)
    return t2


def catalogue():
    cat = [("wire W->E", t_wire("W", "E")), ("wire S->N", t_wire("S", "N")),
           ("wire E->W", t_wire("E", "W")), ("wire N->S", t_wire("N", "S"))]
    for a, b in (("W", "N"), ("W", "S"), ("S", "E")):
        r = macro_route(a, b, max_m=7)
        if r:
            cat.append((f"turn {a}->{b}", t_route(a, b, r[0][2], f"turn {a}->{b}")))
    r = [x for x in macro_route("W", "E", max_m=6) if x[0] == 6]
    if r:
        cat.append(("delay W->E +1 macro", t_route("W", "E", r[0][2], "delay +1")))
    t, f, sols = t_fanout(7)
    if sols:
        cat.append(("fan-out W->E,N", finish_fanout(t, f, sols[0])))
    return cat


def composition(exact=True):
    """3 x 3 grid assembled ONLY by snapping catalogue tiles (no gate: the NAND tile is not built).
    row 1: a -> wire -> fan-out (E, N) -> delay -> out1;  N branch -> turn S->E -> wire -> out2
    row 0: b -> wire -> wire -> wire (a parallel, unrelated wire one cell below)"""
    cat = dict(catalogue())
    grid = {(0, 1): cat["wire W->E"], (1, 1): cat["fan-out W->E,N"], (2, 1): cat["delay W->E +1 macro"],
            (1, 2): cat["turn S->E"], (2, 2): cat["wire W->E"],
            (0, 0): cat["wire W->E"], (1, 0): cat["wire W->E"], (2, 0): cat["wire W->E"],
            (0, 2): cat["wire W->E"]}
    c, srcs = snap(grid, label_of={(0, 1, "W"): "a", (0, 0, "W"): "b", (0, 2, "W"): "c"})
    gc = global_clear(c)
    t0 = time.time()
    res = certify_float(c, flat=False)      # flatspin left out: too slow at 151 islands x 24 cycles
    tf = time.time() - t0
    outs = {"out1": "t21_" + grid[(2, 1)].outs["E"], "out2": "t22_" + grid[(2, 2)].outs["E"],
            "outb": "t20_" + grid[(2, 0)].outs["E"], "outc": "t02_" + grid[(0, 2)].outs["E"]}
    tab = {}
    for bits in itertools.product((0, 1), repeat=len(c.inputs)):
        asg = dict(zip(c.inputs, bits))
        tab[bits] = {k: c.value_after_eval(asg, v) for k, v in outs.items()}
    ok = all(v["out1"] == asg_a and v["out2"] == asg_a and v["outb"] == asg_b and v["outc"] == asg_c
             for bits, v in tab.items()
             for asg_a, asg_b, asg_c in [(bits[c.inputs.index("a")], bits[c.inputs.index("b")], bits[c.inputs.index("c")])])
    out("")
    out("composition (3 x 3 cells, snapped only): " + composition.__doc__.split(chr(10))[1].strip())
    out("  row 2: c -> wire (spectator-like, its own input); row 1: a -> wire, fan-out, delay -> out1, branch -> turn S->E -> wire -> out2;")
    out("  row 0: b -> three wires")
    out(f"  inputs {c.inputs}; cross-tile clearance {gc[0]:.3f} {gc[1]}; outputs equal their sources for all inputs: {ok}")
    out(f"  race events (gates only): {race_events(c) or 'none (no gate)'}")
    out(f"  islands {len(c.nm)}, cycles {c.cycles}")
    out(f"  float: {fmt(res)}  ({tf:.0f} s)")
    save()
    if exact:
        t0 = time.time()
        ex = certify_exact(c)
        out(f"  exact (dyadic): window {ex['exact_window']:+.6f}, all > 0 at eta 0: {ex['ok0']}, max eta {ex['eta']}, "
            f"re-verified {ex['eta_ok']}, evaluate-from-+1 {ex['mem_viol']}  ({time.time() - t0:.0f} s)")
        save()


def save():
    with open("tiles-2026-12-08.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT_LINES) + "\n")


def nand_attempt():
    out("")
    out("NAND tile (class B gate, reader next to the S slot, inputs W and S, output E, interface macros at all ports):")
    b = t_nand("rS", verbose=False)
    out("  " + ("no layout found by the path search (see tiles.md)" if b is None else fmt(b[1])))


def main(exact=True):
    out(f"tiles.py, alpha {ALPHA}, E {E_FIELD}, R {R_FIELD}; cell S = 5(1+sqrt3) = {S:.3f}, tracks at 2L = {2 * L:.3f}")
    out("harness: tile at cell (1,1), straight wire tiles on every input and output side (inputs from frozen")
    out("sources at the far edge), spectator straight wires in the other edge cells (one shared label)")
    out("")
    for name, t in catalogue():
        c, _ = harness(t)
        t0 = time.time()
        sc = self_clear(t)
        gc = global_clear(c)
        res = certify_float(c, flat=False)
        line = (f"{name:22s} islands {len(t.order):3d}, paths {t.paths}, self-clear {sc[0]:.3f}, cross-tile "
                f"{gc[0]:.3f} {gc[1]}\n    float: {fmt(res)}  ({time.time() - t0:.0f} s)")
        out(line)
        if exact:
            t0 = time.time()
            ex = certify_exact(c)
            out(f"    exact (dyadic): window {ex['exact_window']:+.6f}, all > 0 at eta 0: {ex['ok0']}, max eta {ex['eta']}, "
                f"re-verified {ex['eta_ok']}, evaluate-from-+1 {ex['mem_viol']}, constant {ex['const'] or 'none'}  "
                f"({time.time() - t0:.0f} s)")
    nand_attempt()
    save()
    composition(exact)
    save()


if __name__ == "__main__":
    if "comp" in sys.argv[1:]:
        composition()
    else:
        main(exact="float" not in sys.argv[1:])

"""A crossing tile that snaps into the tile grid of tiles.py (round 7).

Model as in tiles.py: point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03,
E 1, R 1.4, budrikis rule, all pairs coupled. Cell 5L, tracks at 2L, port islands class A. The
harness is tiles_cross.cross_harness: the tile at (2,2), straight wires W (input a), S (input b),
E and N (outputs), so every side carries a live wire.

GADGET. crossover.build(BEST) with its lead chains (L_in, L_out hops), rotated by 180 degrees
(positions negated; J(r) = J(-r) and the class axes are unchanged, so every coupling and hop
function is kept). Wire v then runs W->E (about 1 degree), wire u S->N (about 68 degrees). With
L_in = L_out = 3 this is exactly the 22-island gadget that compose_fanout2.md certified inside a
circuit (Su, Sv are its two lead sources).

WHY THE LEAD ENDS. Round 6 (tiles_cross.py) aimed standard lattice paths at the four CORE ends,
which sit inside the dense core; with clearance no path reached them. Here every path aims at a
LEAD end (Sv, Su on the input side, vout_last, uout_last on the output side), about three hops
out from the core, in open space.

OPTION 1 (snap, probe only). Every lead end moves onto a lattice site reached by a clearance-
respecting standard-hop path; one island per end moves, its hop function follows the sign of the
new coupling. Probed by the best snap distance over a translation grid (1x1 cell and 2x2 block).

OPTION 2 (free adapter, as compose_fanout.adapter). Lattice path port -> E; one free island Y;
then the lead end. Input side: E (class B) -> Y (C) -> port island at Sv (A, computed) -> gadget.
Output side: vout_last (B) -> Y (C) -> lattice site F (A) -> standard hops -> E0 -> track macro
-> port. Y keeps >= cl_y from every island except its two neighbours and maximises the smaller of
its two couplings; the hop functions follow the coupling signs.

Run from theory/:  python tiles_cross2.py [stage ...]      stages: probe adapt cert comp
writes tiles-cross2-2026-12-09.txt (appends per stage)
"""
import itertools
import os
import pickle
import sys
import time

import numpy as np
from scipy.spatial import cKDTree

import tiles as T
from tiles import Tile, PORT, S, L, CL, snap, certify_float, certify_exact, fmt, self_clear, global_clear
import tiles_cross as TC
import crossover as X
import compose_fanout as cf
from certify_gates import d, NOT, ID, NXT, DIRS, ANG, flatspin_final

OUTF = "tiles-cross2-2026-12-09.txt"
PRV = {"A": "C", "B": "A", "C": "B"}
LINES = []


def out(s=""):
    print(s, flush=True)
    LINES.append(s)
    with open(OUTF, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


# ---------------------------------------------------------------- gadget

def gadget(L_in=3, L_out=3):
    """crossover.build(BEST) rotated by 180 deg. Returns dict name -> [cls, pos, fn, ins] and the
    last island of each wire. Su, Sv are the source positions (fn None)."""
    w1, w2 = X.core_classes(0)
    g = X.build(np.array(X.BEST["P1"]), np.array(X.BEST["P2"]), w1, w2, L_in=L_in, L_out=L_out)
    G = {}
    for k, nm in enumerate(g.nm):
        G[nm] = [g.lat[k], -np.array(g.pos[k], float), g.fn[k], list(g.ins[k])]
    return G, dict(g.outname)


def wire_names(G, tag):
    """gadget islands of one wire in data order (without the source)"""
    order, cur = [], "S" + tag
    while True:
        nxt = [k for k, v in G.items() if cur in v[3]]
        if not nxt:
            return order
        cur = nxt[0]
        order.append(cur)


# ---------------------------------------------------------------- lattice reachability

def reach(start, cls, D, back, want, box, hard, cap_paths=4, max_states=400000):
    """lattice sites (class `want`) reached from (start, cls) by <= D standard hops (forward, or
    backward if back), along a path whose non-consecutive islands keep CL from each other and from
    the `hard` points, inside box = (lo, hi). Breadth first, deduplicated on (position, class,
    previous position). Returns (sites array, list of path lists, the path starting at `start`)."""
    hard = np.asarray(hard) if len(hard) else np.zeros((0, 2))
    fr = [(np.array(start, float), cls, [np.array(start, float)])]
    seen, sites = set(), {}
    nst = 0
    for _ in range(D):
        nf = []
        for p, c, path in fr:
            nx = PRV[c] if back else NXT[c]
            for k in (0, 1):
                for f in (0, 180):
                    q = p - d(DIRS[(nx, c)][k] + f) if back else p + d(DIRS[(c, nx)][k] + f)
                    if not (box[0] < q[0] < box[1] and box[0] < q[1] < box[1]):
                        continue
                    if len(hard) and np.min(np.linalg.norm(hard - q, axis=1)) < CL - 1e-9:
                        continue
                    if len(path) > 1 and np.min(np.linalg.norm(np.array(path[:-1]) - q, axis=1)) < CL - 1e-9:
                        continue
                    key = (round(q[0], 5), round(q[1], 5), nx, round(p[0], 5), round(p[1], 5))
                    if key in seen:
                        continue
                    seen.add(key)
                    nf.append((q, nx, path + [q]))
                    if nx == want:
                        lst = sites.setdefault((round(q[0], 5), round(q[1], 5)), (q, []))[1]
                        if len(lst) < cap_paths:
                            lst.append(path + [q])
        fr = nf
        nst += len(nf)
        if nst > max_states:
            break
    keys = list(sites)
    return np.array([sites[k][0] for k in keys]).reshape(-1, 2), [sites[k][1] for k in keys]


def interface(off=(0.0, 0.0), ports=("W", "S", "E", "N")):
    """the track macros at the given ports of a cell at offset off: W, S islands of the macro
    leaving the port, E, N the macro entering it (start island + two hops); the island at the
    tile-side end is returned separately as the path anchor"""
    off = np.asarray(off, float)
    pts, anchor = [], {}
    for e in ports:
        ang = T.DIR_ANG[{"W": "E", "S": "N", "E": "E", "N": "N"}[e]]
        rel = TC.REL[ang][0]
        if e in "WS":
            seq = [PORT[e] + off + r for r in rel]          # three islands, the last is the anchor
            anchor[e] = seq[-1]
            pts += seq
        else:
            st = PORT[e] + off - rel[-1]
            seq = [st] + [st + r for r in rel]               # anchor, two hops, the port island
            anchor[e] = st
            pts += seq
    return pts, anchor


# ---------------------------------------------------------------- tile assembly

def assemble(G, outn, t, ends, name="crossing", cells=(1, 1), port_cells=None, move=None):
    """tile from the gadget translated by t and four end specs:
       ends['v_in'] = ('adapt', path W0..E, Y) | ('snap', path W0..site)
       ends['v_out'] = ('adapt', Y, path F..E0) | ('snap', path site..E0)   (same for u)
    port_cells: {edge: (i, j)} cell of each port inside a block (default (0, 0))."""
    pc = port_cells or {e: (0, 0) for e in "WSEN"}
    off = {e: np.array([pc[e][0] * S, pc[e][1] * S]) for e in "WSEN"}
    tl = Tile(name)
    tl.ins = ["W", "S"]
    pos = {k: v[1] + t for k, v in G.items()}
    if move is not None:                           # control: move one gadget island towards the other wire
        nm, dist = move
        other = "u" if nm.startswith("v") else "v"
        tgt = (pos[other + "2"] + pos[other + "3"]) / 2
        v = tgt - pos[nm]
        pos[nm] = pos[nm] + dist * v / np.linalg.norm(v)
    info = {}
    for tag, ein, eout in (("v", "W", "E"), ("u", "S", "N")):
        last, _, _, _ = tl.wire("@" + ein, PORT[ein] + off[ein], "A", [T.DIR_ANG[{"W": "E", "S": "N"}[ein]]],
                                f"m{ein.lower()}")
        spec = ends[tag + "_in"]
        path = spec[1]
        assert np.allclose(path[0], PORT[ein] + off[ein] + TC.REL[T.DIR_ANG[{"W": "E", "S": "N"}[ein]]][0][-1])
        if len(path) > 1:
            last, _, _ = tl.hops(last, TC.seq_of(path, "A"), f"a{tag}", path[0], "A")
        wn = wire_names(G, tag)
        first = wn[0]
        if spec[0] == "adapt":
            Y = spec[2]
            E = path[-1]
            J1 = X.Jpair(Y, "C", E, "B")
            tl.add(f"y{tag}i", "C", Y, ID if J1 > 0 else NOT, [last])
            P = pos["S" + tag]
            J2 = X.Jpair(P, "A", Y, "C")
            tl.add(f"p{tag}", "A", P, ID if J2 > 0 else NOT, [f"y{tag}i"])
            last = f"p{tag}"
            info[tag + "_in"] = dict(J=(J1, J2), hops=len(path) - 1)
            srcpos, srccls = P, "A"
        else:
            srcpos, srccls = path[-1], "A"
            info[tag + "_in"] = dict(snap=float(np.linalg.norm(path[-1] - pos["S" + tag])), hops=len(path) - 1)
        prevpos, prevcls = srcpos, srccls
        for nm in wn:
            cls, _, fn, ins = G[nm]
            p = pos[nm]
            if nm == outn[tag] and ends[tag + "_out"][0] == "snap":
                p = ends[tag + "_out"][1][0]
            J = X.Jpair(p, cls, prevpos, prevcls)
            fn2 = ID if J > 0 else NOT
            if nm != first and spec[0] != "snap" and move is None:
                assert fn2 is fn or nm == outn[tag], (nm, J)
            tl.add("X" + nm, cls, p, fn2, [last])
            last, prevpos, prevcls = "X" + nm, p, cls
        so = ends[tag + "_out"]
        if so[0] == "adapt":
            Y, path = so[1], so[2]
            J1 = X.Jpair(Y, "C", prevpos, "B")
            tl.add(f"y{tag}o", "C", Y, ID if J1 > 0 else NOT, [last])
            J2 = X.Jpair(path[0], "A", Y, "C")
            tl.add(f"f{tag}", "A", path[0], ID if J2 > 0 else NOT, [f"y{tag}o"])
            last = f"f{tag}"
            if len(path) > 1:
                last, _, _ = tl.hops(last, TC.seq_of(path, "A"), f"b{tag}", path[0], "A")
            info[tag + "_out"] = dict(J=(J1, J2), hops=len(path) - 1)
        else:
            path = so[1]
            info[tag + "_out"] = dict(snap=float(np.linalg.norm(path[0] - pos[outn[tag]])), hops=len(path) - 1)
            if len(path) > 1:
                last, _, _ = tl.hops(last, TC.seq_of(path, "B"), f"b{tag}", path[0], "B")
        last, _, _, _ = tl.wire(last, path[-1], "A", [T.DIR_ANG[eout]], f"m{eout.lower()}")
        tl.outs[eout] = last
    tl.core = {"X" + k for k in G if not k.startswith("S")}
    for e, nm in tl.outs.items():
        assert tl.isl[nm][0] == "A" and np.allclose(tl.isl[nm][1], PORT[e] + off[e], atol=1e-9), (e, tl.isl[nm][1])
    tl.info = info
    tl.t = t
    return tl


def tile_paths(tl):
    """hops and parity per direction, from the islands (port reference to output port)"""
    res = {}
    for ein, eout in (("W", "E"), ("S", "N")):
        nm, n, par = tl.outs[eout], 0, 0
        while not nm.startswith("@"):
            fn = tl.isl[nm][2]
            par ^= 1 if fn is NOT else 0
            n += 1
            nm = tl.isl[nm][3][0]
        assert nm == "@" + ein
        res[(ein, eout)] = (n, par)
    return res


# ---------------------------------------------------------------- option 1: snap probe

BLOCKS = {
    "1x1": dict(cells=(1, 1), pc={e: (0, 0) for e in "WSEN"}),
    "2x2": dict(cells=(2, 2), pc={"W": (0, 0), "E": (1, 0), "S": (0, 0), "N": (0, 1)}),
}


def block_geometry(bk):
    B = BLOCKS[bk]
    pts, anc = [], {}
    for e in "WSEN":
        p, a = interface(np.array(B["pc"][e]) * S, (e,))
        pts += p
        anc[e] = a[e]
    box = (0.3, B["cells"][0] * S - 0.3)
    return pts, anc, box


def site_sets(bk, D, wants, max_states=400000):
    """wants: {'v_in': cls, 'u_in': cls, 'v_out': cls, 'u_out': cls}; paths in DATA order"""
    pts, anc, box = block_geometry(bk)
    res = {}
    for key, e, back in (("v_in", "W", False), ("u_in", "S", False), ("v_out", "E", True), ("u_out", "N", True)):
        hard = [p for p in pts if np.linalg.norm(p - anc[e]) > 0.5]
        s, P = reach(anc[e], "A", D, back, wants[key], box, hard, max_states=max_states)
        if back:
            P = [[list(reversed(p)) for p in ps] for ps in P]
        res[key] = (s, P)
    return res, pts, box


def gadget_pts(G, t, skip=()):
    return np.array([v[1] + t for k, v in G.items() if k not in skip])


def path_clear(path, obst, skip_last=True, cl=CL):
    Q = np.array(path[:-1] if skip_last else path)
    if not len(Q) or not len(obst):
        return True
    return np.min(np.linalg.norm(Q[:, None] - obst[None], axis=2)) >= cl - 1e-9


def probe_snap(bk, D, L_io=(3, 3), step=0.05, r_ok=0.1, out_=out):
    """option 1: best max snap distance of the four lead ends over a translation grid, first
    without clearance to the gadget, then for the best translations with clearance"""
    G, outn = gadget(*L_io)
    t0 = time.time()
    SS, pts, box = site_sets(bk, D, {"v_in": "A", "u_in": "A", "v_out": "B", "u_out": "B"})
    tr = {k: cKDTree(v[0]) for k, v in SS.items()}
    tgt = {"v_in": "Sv", "u_in": "Su", "v_out": outn["v"], "u_out": outn["u"]}
    P = np.array([v[1] for v in G.values()])
    lo, hi = box[0] + 0.5 - P.min(0), box[1] - 0.5 - P.max(0)
    xs, ys = np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step)
    TT = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2)
    dist = np.zeros(len(TT))
    for k, nm in tgt.items():
        dd, _ = tr[k].query(G[nm][1] + TT)
        dist = np.maximum(dist, dd)
    order = np.argsort(dist)
    out_(f"  option 1 probe, {bk}, leads {L_io}, BFS depth {D}: sites per end "
         + ", ".join(f"{k} {len(v[0])}" for k, v in SS.items())
         + f"; {len(TT)} translations; best max snap without clearance {dist[order[0]]:.3f} "
           f"(median {np.median(dist):.3f})  ({time.time() - t0:.0f} s)")
    # with clearance: the path (all but its last island) keeps CL from the gadget, the four paths CL apart
    best = None
    for i in order[:3000]:
        if dist[i] > 0.5:
            break
        t = TT[i]
        opts = []
        for k, nm in tgt.items():
            obst = gadget_pts(G, t, skip=(nm,))
            o = []
            for j in tr[k].query_ball_point(G[nm][1] + t, max(dist[i], 1e-6) + 1e-9):
                for pth in SS[k][1][j]:
                    pp = pth if k.endswith("_in") else list(reversed(pth))
                    if path_clear(pp, obst):
                        o.append((float(np.linalg.norm(SS[k][0][j] - G[nm][1] - t)), pth))
            opts.append(o)
        if not all(opts):
            continue
        for combo in itertools.product(*[o[:4] for o in opts]):
            ps = [np.array(c[1]) for c in combo]
            if all(np.min(np.linalg.norm(ps[a][:, None] - ps[b][None], axis=2)) >= CL - 1e-9
                   for a in range(4) for b in range(a)):
                m = max(c[0] for c in combo)
                if best is None or m < best[0]:
                    best = (m, t, combo)
                break
    if best is None:
        out_(f"    with clearance (paths 1.7 from the gadget and from each other): no translation with snap <= 0.5")
    else:
        out_(f"    with clearance: best max snap {best[0]:.3f} at t = {np.round(best[1], 3).tolist()} "
             f"({'<=' if best[0] <= r_ok else '>'} {r_ok})")
    return best, G, outn


def reach_goal(start, cls, D, back, want, box, hard, goal, goal_r, max_states=600000):
    """like reach(), but the hard points include the gadget; a site of class `want` within goal_r
    of `goal` is accepted as a terminal even if it is close to the gadget (it replaces the lead
    end). Returns the best (snap distance, path) or None."""
    hard = np.asarray(hard)
    fr = [(np.array(start, float), cls, [np.array(start, float)])]
    seen, best, nst = set(), None, 0
    for _ in range(D):
        nf = []
        for p, c, path in fr:
            nx = PRV[c] if back else NXT[c]
            for k in (0, 1):
                for f in (0, 180):
                    q = p - d(DIRS[(nx, c)][k] + f) if back else p + d(DIRS[(c, nx)][k] + f)
                    if not (box[0] < q[0] < box[1] and box[0] < q[1] < box[1]):
                        continue
                    if len(path) > 1 and np.min(np.linalg.norm(np.array(path[:-1]) - q, axis=1)) < CL - 1e-9:
                        continue
                    g = np.linalg.norm(q - goal)
                    if nx == want and g <= goal_r:
                        if best is None or g < best[0]:
                            best = (float(g), path + [q])
                        continue
                    if np.min(np.linalg.norm(hard - q, axis=1)) < CL - 1e-9:
                        continue
                    key = (round(q[0], 5), round(q[1], 5), nx, round(p[0], 5), round(p[1], 5))
                    if key in seen:
                        continue
                    seen.add(key)
                    nf.append((q, nx, path + [q]))
        fr = nf
        nst += len(nf)
        if nst > max_states:
            break
    return best


def probe_snap_goal(bk, D, L_io=(3, 3), step=0.03, r_ok=0.1, n_t=40, budget=600, out_=out):
    """option 1, second stage: translations whose snap (without clearance) is <= r_ok, distinct by
    0.3; for each a BFS with the gadget and the other paths as obstacles, end by end"""
    G, outn = gadget(*L_io)
    SS, pts, box = site_sets(bk, D, {"v_in": "A", "u_in": "A", "v_out": "B", "u_out": "B"})
    _, anc, _ = block_geometry(bk)
    tr = {k: cKDTree(v[0]) for k, v in SS.items()}
    tgt = {"v_in": "Sv", "u_in": "Su", "v_out": outn["v"], "u_out": outn["u"]}
    P = np.array([v[1] for v in G.values()])
    lo, hi = box[0] + 0.5 - P.min(0), box[1] - 0.5 - P.max(0)
    xs, ys = np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step)
    TT = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2)
    dist = np.zeros(len(TT))
    for k, nm in tgt.items():
        dist = np.maximum(dist, tr[k].query(G[nm][1] + TT)[0])
    cand = []
    for i in np.argsort(dist):
        if dist[i] > r_ok or len(cand) >= n_t:
            break
        if all(np.linalg.norm(TT[i] - c) > 0.3 for c in cand):
            cand.append(TT[i])
    t0 = time.time()
    res = []
    for t in cand:
        if time.time() - t0 > budget:
            break
        used, ends, worst = [], {}, 0.0
        for k, e, back in (("v_in", "W", False), ("u_in", "S", False), ("v_out", "E", True), ("u_out", "N", True)):
            nm = tgt[k]
            hard = np.vstack([gadget_pts(G, t, skip=(nm,)), np.array([p for p in pts if np.linalg.norm(p - anc[e]) > 0.5])]
                             + ([np.array(used)] if used else []))
            b = reach_goal(anc[e], "A", D, back, "A" if k.endswith("_in") else "B", box, hard, G[nm][1] + t, r_ok)
            if b is None:
                worst = None
                break
            pth = b[1] if not back else list(reversed(b[1]))
            ends[k] = ("snap", pth)
            used += list(pth)
            worst = max(worst, b[0])
        res.append((t, worst, ends))
    ok = [r for r in res if r[1] is not None]
    out_(f"  option 1, obstacle-aware BFS ({bk}, depth {D}): {len(cand)} translations with snap <= {r_ok} "
         f"(no clearance), {len(res)} tried, {len(ok)} with all four clear paths  ({time.time() - t0:.0f} s)")
    return ok, G, outn


# ---------------------------------------------------------------- block snapping and harness

def snap_block(grid, blocks=(), label_of=None):
    """tiles.snap for a grid that may hold blocks: blocks = [(i, j, tile, pc)], the tile placed at
    cell (i, j) with ports in cells (i, j) + pc[edge]. Port references of neighbours are resolved
    to the block's output islands, the block's input references to the neighbours' outputs."""
    from compose_buffer import new
    c = new(alpha=T.ALPHA, E=T.E_FIELD, R=T.R_FIELD)
    label_of = dict(label_of or {})
    items = [(i, j, t, {e: (0, 0) for e in "WSEN"}) for (i, j), t in grid.items()] + list(blocks)
    owner = {}
    for i, j, t, pc in items:
        for e, nm in t.outs.items():
            owner[(i + pc[e][0], j + pc[e][1], e)] = f"t{i}{j}_{nm}"
    for i, j, t, pc in items:
        for e in t.ins:
            ci, cj = i + pc[e][0], j + pc[e][1]
            di, dj = T.NEIGH[e]
            key = (ci + di, cj + dj, T.OPP[e])
            if key not in owner:
                nm = f"src{i}{j}{e}"
                lab = label_of.get((i, j, e), nm)
                c.add(nm, "A", np.array([ci * S, cj * S]) + PORT[e], copy_of=lab if lab != nm else None)
                owner[key] = nm
    for i, j, t, pc in items:
        off = np.array([i * S, j * S])
        for nm in t.order:
            cls, pos, fn, ins = t.isl[nm]
            rins = []
            for x in ins:
                if x.startswith("@"):
                    e = x[1:]
                    di, dj = T.NEIGH[e]
                    rins.append(owner[(i + pc[e][0] + di, j + pc[e][1] + dj, T.OPP[e])])
                else:
                    rins.append(f"t{i}{j}_{x}")
            c.add(f"t{i}{j}_{nm}", cls, off + pos, fn=fn, ins=rins)
    return c


def block_harness(tl, bk, spectators=True):
    """the crossing (1x1 tile or block) with its lower-left cell at (2,2); input wires W (label a)
    and S (label b), output wires E and N, spectator wires (label spec) parallel to every other
    edge cell of the block. Returns the finished design and the two output island names."""
    B = BLOCKS[bk]
    pc, (nx, ny) = B["pc"], B["cells"]
    i0, j0 = 2, 2
    grid, lab = {}, {}
    cw = (i0 - 1, j0 + pc["W"][1]); grid[cw] = T.t_wire("W", "E"); lab[(cw[0], cw[1], "W")] = "a"
    cs = (i0 + pc["S"][0], j0 - 1); grid[cs] = T.t_wire("S", "N"); lab[(cs[0], cs[1], "S")] = "b"
    ce = (i0 + nx, j0 + pc["E"][1]); grid[ce] = T.t_wire("W", "E")
    cn = (i0 + pc["N"][0], j0 + ny); grid[cn] = T.t_wire("S", "N")
    if spectators:
        ring = [(i0 - 1, j0 + k) for k in range(ny)] + [(i0 + nx, j0 + k) for k in range(ny)]
        ring_h = [(i0 + k, j0 - 1) for k in range(nx)] + [(i0 + k, j0 + ny) for k in range(nx)]
        for cell in ring:
            if cell not in grid:
                grid[cell] = T.t_wire("S", "N"); lab[(cell[0], cell[1], "S")] = "spec"
        for cell in ring_h:
            if cell not in grid:
                grid[cell] = T.t_wire("W", "E"); lab[(cell[0], cell[1], "W")] = "spec"
    c = snap_block(grid, [(i0, j0, tl, pc)], label_of=lab)
    c.finish(cycles=T.longest(c) // 3 + 3)
    oe = f"t{ce[0]}{ce[1]}_" + grid[ce].outs["E"]
    on = f"t{cn[0]}{cn[1]}_" + grid[cn].outs["N"]
    return c, oe, on


def semantics(c, oe, on):
    return TC.wire_parity(c, "a", oe, "b"), TC.wire_parity(c, "b", on, "a")


# ---------------------------------------------------------------- certificates

def full_cert(c, name, exact=True, strict=True, flat=False):
    import certify_strict as CS
    t0 = time.time()
    res = certify_float(c, flat=flat)
    out(f"  {name}: float: {fmt(res)}  ({time.time() - t0:.0f} s)")
    r = dict(float=res)
    if strict:
        t0 = time.time()
        sf = CS.strict_float(c).result()
        out(f"    strict float: ok {sf['ok']}, window {sf['window']:+.4f}, min slack {sf['min_slack']:+.4f}; per kind "
            + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(sf["kinds"].items()))
            + f"  ({time.time() - t0:.0f} s)")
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


def describe(tl, bk):
    pth = tile_paths(tl)
    sc = TC.tile_scores(tl)
    out(f"  tile {tl.name}: block {bk}, islands {len(tl.order)}, translation t = {np.round(tl.t, 5).tolist()}, "
        f"self-clear {self_clear(tl)[0]:.3f} (gadget pairs exempt), tile screen {min(sc.values()):+.3f} at {min(sc, key=sc.get)}")
    for k, v in tl.info.items():
        out(f"    {k}: " + ", ".join(f"{a} {np.round(b, 4).tolist() if not isinstance(b, int) else b}" for a, b in v.items()))
    for (a, b), (n, p) in pth.items():
        out(f"    path {a}->{b}: {n} hops = {n // 3} cycles, parity {'NOT' if p else 'copy'}")
    return pth


def solutions_option1(bk="2x2", D=20):
    ok, G, outn = probe_snap_goal(bk, D, (3, 3), r_ok=0.3, n_t=25, budget=120)
    return [assemble(G, outn, t, e, name=f"cross {bk} #{i}", cells=BLOCKS[bk]["cells"], port_cells=BLOCKS[bk]["pc"])
            for i, (t, w, e) in enumerate(ok)], G, outn


def stage_probe():
    out("== option 1 (lattice adapters aimed at the LEAD ends; one hop per end becomes non-standard by the snap)")
    for L_io in ((3, 3), (2, 2), (1, 1)):
        probe_snap("1x1", 16, L_io)
    probe_snap_goal("1x1", 16, (3, 3), r_ok=0.3)
    probe_snap("2x2", 20, (3, 3), step=0.03)


def stage_cert(exact=True, flat=False):
    out("")
    out("== option 1 in a 2x2 block: obstacle-aware search, assembly, harness certificates")
    tiles_, G, outn = solutions_option1()
    good = None
    for tl in tiles_:
        describe(tl, "2x2")
        c, oe, on = block_harness(tl, "2x2")
        pv, pu = semantics(c, oe, on)
        out(f"    harness: {len(c.nm)} islands, inputs {c.inputs}, cross-tile clearance {global_clear(c)[0]:.3f}; "
            f"ideal semantics out_E = a ^ {pv}, out_N = b ^ {pu}")
        assert pv is not None and pu is not None
        r = full_cert(c, tl.name, exact=False, strict=False)
        if r["float"]["window"] > 0 and r["float"]["own"][0] == 0 and (good is None or r["float"]["window"] > good[2]):
            good = (tl, c, r["float"]["window"])        # the widest float window is kept
    if good is None:
        out("  no option-1 tile certifies in float")
        return None
    tl, c, _ = good
    out("")
    out(f"== full certificate of {tl.name} (float, strict float, exact, strict exact{', flatspin' if flat else ''})")
    full_cert(c, tl.name, exact=exact, strict=True, flat=flat)
    out("  controls:")
    for nm, dist in (("v2", 0.2), ("u2", 0.2)):
        tl2 = assemble(G, outn, tl.t, ENDS[tl.name], name=tl.name + f" control {nm} moved {dist}",
                       cells=(2, 2), port_cells=BLOCKS["2x2"]["pc"], move=(nm, dist))
        c2, oe2, on2 = block_harness(tl2, "2x2")
        full_cert(c2, tl2.name, exact=False, strict=False)
    return tl


ENDS = {}
KEEP = 1          # index of the solution kept by stage_cert (widest float window), for "comp" run alone
_assemble = assemble


def assemble(G, outn, t, ends, **kw):       # noqa: F811  (keeps the end specs for the controls)
    tl = _assemble(G, outn, t, ends, **kw)
    ENDS[tl.name] = ends
    return tl


def draw(tl, fname="tiles-cross2.png"):
    """picture of the block: cell grid, tracks, islands by class (gadget islands larger), hops"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 9))
    for i in range(3):
        ax.axvline(i * S, color="0.6", lw=0.8)
        ax.axhline(i * S, color="0.6", lw=0.8)
    for k in (0, 1):
        ax.axhline(k * S + 2 * L, color="0.85", lw=0.6, ls="--")
        ax.axvline(k * S + 2 * L, color="0.85", lw=0.6, ls="--")
    col = {"A": "tab:red", "B": "tab:green", "C": "tab:blue"}
    pc = BLOCKS["2x2"]["pc"]
    for nm in tl.order:
        cls, p, fn, ins = tl.isl[nm]
        src = ins[0]
        if src.startswith("@"):
            e = src[1:]
            q = PORT[e] + np.array(pc[e]) * S
        else:
            q = tl.isl[src][1]
        ax.plot([q[0], p[0]], [q[1], p[1]], color="k" if fn is ID else "tab:orange", lw=0.8)
        big = nm in tl.core
        ax.plot(*p, "o", color=col[cls], ms=6 if big else 4, mec="k" if big else col[cls], mew=0.5)
    ax.set_aspect("equal")
    ax.set_xlim(-0.5, 2 * S + 0.5); ax.set_ylim(-0.5, 2 * S + 0.5)
    ax.set_title("crossing block 2x2 (cells 5L): W->E and S->N, lattice adapters to the lead ends; "
                 "red A, green B, blue C; black copy hop, orange NOT hop; ringed: gadget (crossover.BEST + leads)")
    fig.savefig(fname, dpi=110, bbox_inches="tight")
    plt.close(fig)


def spacer_front(c, name):
    """evaluations of island `name` in the ideal traces of every input: the longest prefix on which
    all inputs agree (the spacer front), the spacer value sigma (its last value) and the arrival
    index (the first evaluation, counted from 0, at which the inputs differ)"""
    k = c.idx[name]
    ts = [t for t, (lat, h) in enumerate(c.steps) if lat == c.lat[k] and h > 0]
    seqs = []
    for bits in itertools.product((0, 1), repeat=len(c.inputs)):
        tr = c.ideal_trace(dict(zip(c.inputs, bits)))
        seqs.append("".join(str(int(tr[t][k])) for t in ts))
    n = 0
    while n < len(ts) and len({s[n] for s in seqs}) == 1:
        n += 1
    return seqs[0][:n], (seqs[0][n - 1] if n else None), n


def kept(tiles_):
    """the block kept by stage_cert (widest float window); asserted by its translation so that a
    change in the search order cannot swap in block #0 (whose S->N parity is copy)"""
    tl = tiles_[KEEP]
    assert np.allclose(tl.t, (12.56805081, 12.00005081), atol=1e-4), tl.t
    return tl


def stage_spacer():
    out("")
    out("== spacer front at the two output ports of the kept block (harness ideal traces; the input wire")
    out("   adds 15 hops, so arrival is expected at evaluation (15 + hops) / 3, counted from 0)")
    tiles_, _, _ = solutions_option1()
    tl = kept(tiles_)
    c, oe, on = block_harness(tl, "2x2")
    pth = tile_paths(tl)
    for e, key in (("E", ("W", "E")), ("N", ("S", "N"))):
        front, sigma, arr = spacer_front(c, "t22_" + tl.outs[e])
        out(f"  {tl.name} port {e} ({tl.outs[e]}): front {front} ({len(front)} evaluations), spacer sigma {sigma}, "
            f"arrival at evaluation {arr}; expected (15 + {pth[key][0]}) / 3 = {(15 + pth[key][0]) / 3:.0f}")


def main(argv):
    stages = [a for a in argv if a in ("probe", "cert", "comp")] or (
        [] if any(a in ("spacer", "draw") for a in argv) else ["probe", "cert", "comp"])
    exact = "noexact" not in argv
    out(f"tiles_cross2.py {' '.join(argv)}  ({time.strftime('%Y-%m-%d %H:%M')}); alpha {T.ALPHA}, E {T.E_FIELD}, "
        f"R {T.R_FIELD}; cell S = 5L = {S:.3f}, tracks at 2L")
    T0 = time.time()
    tl = None
    if "probe" in stages:
        stage_probe()
    if "cert" in stages or "comp" in stages:
        tl = stage_cert(exact=exact and "cert" in stages, flat="flat" in argv) if "cert" in stages else None
    if "spacer" in argv:
        stage_spacer()
    if "draw" in argv:
        tiles_, _, _ = solutions_option1()
        draw(kept(tiles_))
    if "comp" in stages:
        stage_comp(tl, exact=exact)
    out(f"total {time.time() - T0:.0f} s")


PARITY_WE = [0, 60, 90, 60, 0, 300, 270, 210, 240, 300, 330, 0, 60, 90]     # tiles_cross.md, parity NOT W->E
PARITY_SN = [90, 30, 90, 90, 150, 90]                                        # parity copy S->N


def composition(tl, swap=None):
    """snap-only composition around the 2x2 crossing block at cells (1..2, 1..2):
         a -> (0,1) wire W->E -> block W ... block E -> (3,1) parity NOT W->E -> (4,1) turn W->N
           -> (4,2) wire S->N -> out_a
         b -> (1,0) wire S->N -> block S ... block N -> (1,3) wire S->N -> (1,4) turn S->E
           -> (2,4) wire W->E -> out_b
         spectators (label s): (2,0), (3,0) wires W->E below the block
       swap 'we': the parity tile is replaced by a plain W->E wire (control, other function)"""
    pwe = T.t_wire("W", "E") if swap == "we" else T.t_route("W", "E", PARITY_WE, "parity W->E")
    tw_n = T.t_route("W", "N", [0, 0, 30, 90, 90, 150], "turn W->N")
    ts_e = T.t_route("S", "E", [90, 90, 0, 0, 0], "turn S->E")
    grid = {(0, 1): T.t_wire("W", "E"), (1, 0): T.t_wire("S", "N"), (3, 1): pwe, (4, 1): tw_n,
            (4, 2): T.t_wire("S", "N"), (1, 3): T.t_wire("S", "N"), (1, 4): ts_e, (2, 4): T.t_wire("W", "E"),
            (2, 0): T.t_wire("W", "E"), (3, 0): T.t_wire("W", "E")}
    lab = {(0, 1, "W"): "a", (1, 0, "S"): "b", (2, 0, "W"): "s", (3, 0, "W"): "s"}
    c = snap_block(grid, [(1, 1, tl, BLOCKS["2x2"]["pc"])], label_of=lab)
    c.finish(cycles=T.longest(c) // 3 + 3)
    pc = tile_paths(tl)
    route_a = [(grid[(0, 1)], ("W", "E")), (pwe, ("W", "E")), (tw_n, ("W", "N")), (grid[(4, 2)], ("S", "N"))]
    route_b = [(grid[(1, 0)], ("S", "N")), (grid[(1, 3)], ("S", "N")), (ts_e, ("S", "E")), (grid[(2, 4)], ("W", "E"))]
    pa = pc[("W", "E")][1] ^ (sum(t.paths[k][1] for t, k in route_a) % 2)
    pb = pc[("S", "N")][1] ^ (sum(t.paths[k][1] for t, k in route_b) % 2)
    lat = {"a": pc[("W", "E")][0] + sum(t.paths[k][0] for t, k in route_a),
           "b": pc[("S", "N")][0] + sum(t.paths[k][0] for t, k in route_b)}
    oa, ob = "t42_" + grid[(4, 2)].outs["N"], "t24_" + grid[(2, 4)].outs["E"]
    return c, (pa, pb), (oa, ob), lat


def stage_comp(tl, exact=True):
    out("")
    out("== composition, snapped only: " + composition.__doc__.split(chr(10))[0].strip())
    for line in composition.__doc__.split(chr(10))[1:9]:
        out("     " + line.strip())
    if tl is None:
        tiles_, _, _ = solutions_option1()
        tl = kept(tiles_)
    target = None
    for nm, sw in (("composition", None), ("control: parity NOT W->E replaced by a plain wire", "we")):
        c, (pa, pb), (oa, ob), lat = composition(tl, sw)
        target = target or (pa, pb)
        ga, gb = TC.wire_parity(c, "a", oa, "b"), TC.wire_parity(c, "b", ob, "a")
        out(f"  {nm}: islands {len(c.nm)}, inputs {c.inputs}, cross-tile clearance {global_clear(c)[0]:.3f}, "
            f"path hops a {lat['a']}, b {lat['b']}")
        out(f"    from tile attributes: out_a = a ^ {pa}, out_b = b ^ {pb}; ideal semantics: out_a = a ^ {ga}, "
            f"out_b = b ^ {gb}; equals the intended function (out_a = a ^ {target[0]}, out_b = b ^ {target[1]}): "
            f"{(ga, gb) == target}")
        full_cert(c, nm, exact=exact and sw is None, strict=sw is None)


if __name__ == "__main__":
    main(sys.argv[1:])

# A tile catalogue on a square grid (8 December 2026)

Script: `tiles.py`, output `tiles-2026-12-08.txt`. Model as in `certify_gates.py`: point dipoles,
classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03, E 1, R 1.4, all pairs coupled.
Budget about 90 minutes. Scope was cut; the cuts are listed under "Not done".

## Why tiles

A P-hardness proof needs a fixed, finite set of tiles. A simple (logspace) layout procedure must
be able to snap them together. A search router per circuit, as in `compose_*.py`, does not count.
This file builds the grid, the port convention and the wire-type tiles, and certifies each tile
embedded between neighbour tiles. The gate tiles are not done (see below).

## Grid and ports

- **Macro.** Three hops X -> X+1 -> X+2 -> X form a straight macro of length L = 1 + sqrt(3)
  (`compose_macro.MAC`).
  - Measured: the 0 and 180 degree macros are copies (even parity). The 90 and 270 degree macros
    are NOT macros (odd parity).
  - In general, macros at even multiples of 30 degrees are copies and odd multiples are NOT.
  - Pairs with a useful net vector: 60 + 300 = one 0 degree macro (copy, +1 macro). 30 + 150 = one
    90 degree macro (copy). 30 + 150 + 270 = 0 (odd parity, net zero).
- **Cell.** A square of side **S = 5L = 13.66**, inside the requested 12 to 16.
  - Every coordinate stays in Q(sqrt 3).
  - Every cell offset (iS, jS) is a sum of macros, so tiles snap together exactly. The exact
    check reads the snapped binary64 coordinates (dyadic).
- **Tracks and ports.** The horizontal track is y = 2L and the vertical track x = 2L (local
  coordinates, cell [0, S]^2). Ports sit where a track meets a cell edge: W (0, 2L), E (5L, 2L),
  S (2L, 0), N (2L, 5L).
  - Every port island is **class A**.
  - Every in-to-out path is a multiple of three hops. So the clock phase is the same at every port,
    the arrival offset mod 3 is 0 everywhere, and a tile's latency is a whole number of cycles
    (hops/3, listed below).
- **Why 2L and not the edge midpoint.** A turn from W to N needs the displacement (S/2, S/2) as a
  sum of hops between class-A islands. With S/2 = 2.5L, no turn built from 0 and 90 degree macros
  reaches it. With the tracks at 2L, the turn is (2L, 3L), which is whole macros.
  - The price: a 180 degree rotation (which is exact for the couplings) maps the track 2L to 3L.
    So rotated tiles are not reused; every orientation is built and certified on its own.
  - The alternatives are S = 4L = 10.9 (midpoint at 2L) and S = 6L = 16.4 (midpoint at 3L).
- **Ownership.** A port island belongs to the tile that drives it. A tile refers to its inputs
  as `@W`, `@S`, and so on; `snap()` resolves them to the neighbour's output island. An
  unconnected input becomes a frozen source at the port position.
- **Interface rule** (found while building the NAND): every tile leaves each input port with the
  standard track macro.
  - Otherwise a first hop can fold back onto the neighbour's last C island at 0.518, below the
    0.7 hard minimum.
  - With this rule, the straight neighbour on each output side of the harness stands in for any
    downstream tile at that edge.
  - Tiles do NOT all enter an output port with a standard macro (turn W->N enters N with a
    150 degree macro). The cross-tile clearance is 1.732 in every harness.
- **Pitch.** S = 13.66 lies above the b = 1 pitch of `farfield_wires.md` (7.4 to 11.6) but inside
  its b = 4 range (14 to 23). The far field beyond the certified harness is not bounded here.

## Harness

The tile sits at cell (1, 1).
- Every input side gets a straight-wire tile from a frozen source at its far edge.
- Every output side gets a straight-wire tile.
- The remaining edge cells get **spectator** wires running parallel to the shared edge. They all
  share one input label (`spec`), so a tile is certified with live, unrelated wires on all four
  sides.

The certificates are:
- float: `Clocked.run_certified` plus the own simulation of every step for all inputs;
- exact: `certify_exact.ExactCert`, dyadic geometry, hc synthesised, max eta re-verified.

Spacer: every computed island starts at 0 (no `init_one`). The spacer front at each output port
was measured from the ideal traces in the harness: the first six evaluations of the port island,
before the signal arrives, are the same for all inputs.

| tile | output port: first six evaluations (spacer front) |
| --- | --- |
| wire W->E, wire E->W | 111111 |
| wire S->N, wire N->S | 010101 (alternating) |
| turn W->N | 110111 |
| turn W->S | 011111 |
| turn S->E | 111010 |
| delay +1 | 111101 |
| fan-out | E 111111, N 110111 |

The spacer is a property of the port island's last hops, not of the path parity. A copy-parity
path into a port through a NOT hop (330 degrees) shows spacer 1. So the convention is "spacer per
port, measured", not one value for the whole catalogue. Rule (R) of `compose_sched.md` needs this
value at every gate input.

## Results (from `tiles-2026-12-08.txt`)

| tile | islands | ports (hops, parity) | float window | exact window | max eta | wrong own |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| wire W->E | 15 | W->E (15, copy) | +0.0738 | +0.073791 | 0.0331 | 0/4 |
| wire E->W | 15 | E->W (15, copy) | +0.0738 | +0.073774 | 0.0331 | 0/4 |
| wire S->N | 15 | S->N (15, NOT) | +0.0658 | +0.065752 | 0.0294 | 0/4 |
| wire N->S | 15 | N->S (15, NOT) | +0.0657 | +0.065724 | 0.0294 | 0/4 |
| turn W->N (0,0,30,90,90,150) | 18 | W->N (18, copy) | +0.0482 | +0.048182 | 0.0218 | 0/4 |
| turn W->S (0,0,270,270) | 12 | W->S (12, copy) | +0.0648 | +0.064799 | 0.0288 | 0/4 |
| turn S->E (90,90,0,0,0) | 15 | S->E (15, copy) | +0.0576 | +0.057588 | 0.0260 | 0/4 |
| delay W->E, +1 macro (0,60,0,300,0,0) | 18 | W->E (18, copy) | +0.0487 | +0.048692 | 0.0215 | 0/4 |
| fan-out W->E,N (second reader at w7, class C; branch of 10 routed hops) | 25 | W->E (15, copy), W->N (18, copy) | +0.0478 | +0.047757 | 0.0216 | 0/4 |
| NAND (B gate, reader next to S, W,S -> E) | not built | | | | | |
| parity / NOT wire W->E | not found | | | | | |
| crossing | not done | | | | | |

Each harness has 75 to 87 islands. Two inputs: the tile's source and the shared spectator label.
Every exact check reports zero evaluate steps that start at +1 and no constant island. Each
max eta is re-verified exactly.

Notes:
- The naive turn W->N (macros 0, 0, 90, 90, 90) puts the corner's C and B islands **0.518**
  apart. `macro_route()` finds the 6-macro corner (0, 0, 30, 90, 90, 150) instead.
- The fan-out forks at the class-C island w7. The branch's first island comes from a C->A copy
  hop perpendicular to the wire's next hop w8, 1.414 from it (self-clearance waived for that
  pair). A flipped hop would sit at 2.0 but was not tried. The tightest island of the fan-out is f6 on the
  routed branch (+0.0478).
- Turns, delay and fan-out cost about a third of the straight wire's window (0.074 down to 0.048).
  The spectators never set the tightest island.
- **Delay.** The +1 macro delay works. A +2 macro delay (60 + 300 twice) was not run.
- **Parity wire.** A W->E wire with odd parity needs a net-zero odd group (30 + 150 + 270).
  `macro_route(..., want_par=1)` returned nothing, but that search could not have found one: it
  only allows macros within 75 degrees of the remaining direction, which excludes the 150 and 270
  degree macros heading east. So this is "not searched with a search that could find it", not
  "does not exist". Vertical wires are odd by construction, so path parity is a tile attribute
  the layout has to track. A NOT tile is not in the catalogue.

## Composition (3 x 3 cells, snapped only)

- Row 1: a -> wire -> fan-out -> delay -> out1. The fan-out's N branch -> turn S->E -> wire -> out2.
- Row 0: b -> three wires.
- Row 2, left cell: c -> one wire.

Every cell holds a catalogue tile. The design is assembled by `snap()` with no search.

| design | islands | inputs | cycles | float window | exact window | max eta | wrong own |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 3 x 3 composition | 151 | 3 (a, b, c) | 24 | +0.0471 | +0.047118 | 0.0213 | 0/8 |

- All four outputs equal their sources for all eight inputs.
- Cross-tile clearance: 1.732.
- The tightest island is the fan-out's branch island f6 (+0.0471, against +0.0478 in its harness).
  So the embedding into the larger grid costs less than 0.001.
- Run times: float 53 s, exact 31 s.
- flatspin was left out: a first run with flatspin did not finish in about 20 minutes and was
  stopped.

**This composition contains no gate and no crossing.** It tests the grid, the ports, fan-out,
turn and delay, and unrelated wires one cell apart. It is not the requested gates + crossing +
fan-out circuit, because the NAND tile is missing.

## Why the NAND tile failed (and what to try next)

The gate in class B (rule (G)) has slots NW and SE at distance 1 and a NOT reader at g + (1, 0),
next to the SE slot. Fix 2 of `compose_fanout2.md` requires a copy hop into the slot next to the
reader.

- **Placement 1** (NW slot on the W track, g = (2L + 0.5, 2L - 0.87)). No output path from the
  reader to the E port within 13 hops keeps 1.7 from the core.
- **Placement 2** (the reader's copy hop lands on the track at (3L, 2L), so the output is straight).
  - The NW slot then lies at (3L - 2, 2L). Reaching it from W needs 15 hops.
  - The copy hop into the SE slot from below coincides with the reader position (sSE - d(240) is
    the reader). A copy hop from the other side is blocked by clearance. Only NOT hops fit, which
    reproduces the 0.0375 vs 0.0375 tie of round 4.
- With the interface macros added as obstacles, the depth-first search finds no W or S path within
  15 hops. Not resolved in the time budget.

Next steps:
- The requirement of a copy hop into the slot next to the reader is what forced placement 2 and the
  long W path. So try first a gate in class C: its admissible reader is a copy reader (rule (G)),
  and the slot geometry differs.
- Search the gate position g over a small set of lattice sites near the centre.
- Use the reader at g - (1, 0), next to the W slot, and route the output around the gate.

The search code (`t_nand`, `dfs`, `bfs`) is in the file. `bfs` was too slow and missed paths that
`dfs` found, so treat it as unreliable.

## Not done (cut for time)

- NAND tile, so no gate-level composition and no race-event check on tiles.
- Crossing tile: `crossover.BEST` with standard adapters; snapping the four port islands to
  lattice sites and re-optimising the interior was planned but not started.
- Rotations by ±60/120 degrees: these permute the classes. The axis of C maps to 180 degrees,
  which is -u_A, so spin signs and the reset direction flip. They need their own certificates.
- One threshold per tile: `run_certified` synthesises hc per design. A tile certified in two
  contexts gets two thresholds, so this is not yet a catalogue in the strict sense. The fix is to
  re-certify a composite with `certify_strict.strict_float(c, hc_override=...)` using each tile's
  standalone hc.
- Memoryless tile certificate (open step 1): everything here is trace-based from one start state
  (all computed islands 0).
- flatspin was not run (too slow for the composition at 151 islands x 24 cycles). The own
  simulation checks every field step for all inputs.

## Reproduce

```
cd theory
python tiles.py          # catalogue + harness, float + exact, NAND attempt, composition (about 4 min)
python tiles.py float    # without the exact checks
python tiles.py comp     # composition only
```

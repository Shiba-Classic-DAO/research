# A certified crossing block for the tile grid (9 December 2026)

Script: `tiles_cross2.py`, output `tiles-cross2-2026-12-09.txt`, picture `tiles-cross2.png`.
Model, grid, ports and certificates as in `tiles.md`: point dipoles, classes A/B/C at 0/60/120
degrees, six-step clock, alpha 0.03, E 1, R 1.4. Cell 5L, tracks at 2L, port islands class A.
This closes the gap left by `tiles_cross.md`, section 2.

## Result in one table

| tile | cells | islands | W->E (hops, cycles, parity) | S->N (hops, cycles, parity) | float window | exact window | strict exact min slack | max eta | wrong own |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | --- |
| **crossing block #1 (kept)** | 2 x 2 | 105 | 54, 18, NOT | 51, 17, NOT | +0.0096 | +0.009637 | +0.004694 | 0.00438 (strict 219/50000) | 0/8 |
| crossing block #0 (float only) | 2 x 2 | 105 | 54, 18, NOT | 51, 17, copy | +0.0087 | | | | 0/8 |

The harness has 231 islands and three inputs (a on W, b on S, a shared spectator label on every
other edge cell of the block), so every side of the block carries a live wire.

## What changed against round 6: aim at the LEAD ends

- The gadget is `crossover.build(BEST)` with its 3/3 lead chains, rotated by 180 degrees
  (positions negated). That keeps every coupling and every hop function. It is the 180-degree
  rotation of the 22-island gadget that `compose_fanout2.md` certified inside a circuit. Wire v
  runs W->E, wire u S->N.
- Round 6 aimed standard lattice paths at the four CORE ends. Those sit inside the dense core, and
  no clearance-respecting path reached them.
- Here the paths aim at the four LEAD ends: the sources Sv, Su and the last lead-out islands
  vout2, uout2. They lie about three hops out from the core, in open space.
- One island per end is snapped onto the lattice site the path reaches. The hop into the gadget
  (input side) or out of it (output side) is then off-lattice by at most 0.044 in length and
  direction. Its function follows the sign of the coupling, as in `crossover.build`.
- Every other hop outside the gadget is a standard lattice hop. There is no free adapter island.
- So "lattice adapters" does NOT mean that every island sits on the lattice. The gadget's 20
  islands are on their own coset, and four hops are off-length by at most 0.044.

**Search (`probe_snap`, `probe_snap_goal`).**
1. Breadth-first reachability over standard hops from the four interface points (one track macro
   in from each port). Paths keep 1.7 between their own non-consecutive islands and from the
   interface macros.
2. A translation grid (step 0.03) ranks the gadget positions by the largest of the four snap
   distances, ignoring the gadget as an obstacle.
3. For the 25 best translations (distinct by 0.3), a second breadth-first search per end treats
   the gadget and the earlier paths as obstacles at 1.7. Only a site within 0.3 of the lead end
   may come closer: it replaces that end.

**Measured (from the output file):**

| geometry | leads | BFS depth | sites per end | best snap, no clearance | with clearance |
| --- | --- | ---: | --- | ---: | --- |
| 1 x 1 cell | 3/3 | 16 | 213 to 256 | 0.341 | none <= 0.5 |
| 1 x 1 cell | 2/2 | 16 | 213 to 256 | 0.215 | none <= 0.5 |
| 1 x 1 cell | 1/1 | 16 | 213 to 256 | 0.161 | none <= 0.5 |
| 2 x 2 block | 3/3 | 20 | 1058 to 1858 | 0.036 | 2 of 25 translations, max snap 0.040 and 0.044 |

- **1 x 1 does not fit.** The 3/3 gadget spans 9.7 x 8.7, but W0 to E0 is only 8.2. Shorter leads
  fit, but no translation has all four ends within 0.3 of a reached site.
- **2 x 2 fits.** Longer paths make the reachable set dense enough: about five times as many
  sites per end.

## The kept block (#1)

Port cells inside the block (lower-left cell = (0, 0)):

| port | block cell | position in block coordinates |
| --- | --- | --- |
| W (input) | (0, 0) | (0, 2L) |
| S (input) | (0, 0) | (2L, 0) |
| E (output) | (1, 0) | (2S, 2L) |
| N (output) | (0, 1) | (2L, 2S) |

- The horizontal signal uses the track of row 0 and the vertical signal the track of column 0.
  Cell (1, 1) holds only part of the u output path and no port.
- Gadget translation t = (12.568, 12.000). Snaps: v_in 0.038, v_out 0.031, u_in 0.044, u_out 0.023.
- Lattice adapter hops: v_in 18, v_out 20, u_in 18, u_out 17.
- Self-clearance outside the gadget: 1.732. Cross-tile clearance in the harness: 1.732.
- **Paths: W->E 54 hops = 18 cycles, NOT. S->N 51 hops = 17 cycles, NOT.** Both are multiples of
  3, so the port phase convention of `tiles.md` holds.
- **Spacer front** (`stage_spacer`). This is the longest prefix of the port island's evaluations
  on which all eight inputs agree, measured in the harness, whose input wire adds 15 hops.

  | port | front | spacer sigma | arrival (evaluation, from 0) | expected (15 + hops) / 3 |
  | --- | --- | --- | ---: | ---: |
  | E | `11111000000001111000000` | **0** | 23 | 23 |
  | N | `0010001111110001010101` | **1** | 22 | 22 |

  - The arrivals match the hop counts, which checks the latencies independently.
  - A plain W->E wire measured the same way has sigma 1 (front `1111111111`, arrival 10).
  - So the block's E port has spacer 0, unlike WIRE_WE. Rule (R) of `compose_sched.md` must use
    this value.
  - The "first six evaluations" convention of `tiles.md` is too short for an 18-cycle path.
- Tightest island: the core island Xu3, +0.0096 here against +0.0226 standalone in `crossover`.
  Next come Xv3 (+0.0165) and Xu4 (+0.0192). The cause of the drop was not isolated: the
  no-spectator control was cut.

**Certificates of block #1 in the harness (231 islands, 8 inputs):**
- float (`run_certified` + own simulation of every field step): window +0.0096, 0/8 wrong;
- strict float: ok, window +0.0096, min slack +0.0048 (on/off at Xu3; idle +0.052, reset +0.232);
- exact (`ExactCert`, dyadic): window +0.009637, all conditions > 0 at eta 0, max eta 0.00438,
  re-verified; no evaluate-from-+1, no constant island;
- strict exact (dyadic): ok, window +0.009637, min slack +0.004694, max eta 219/50000.

## For layout.py

`layout.md` asks for a 1 x 1 CROSS with W->E even, S->N odd, latencies free (multiples of 3).
- **S->N:** block #1 is odd, as required.
- **W->E:** block #1 is odd. Put the parity NOT W->E tile (42 hops, `tiles_cross.md`) on the
  horizontal path, or on its neighbour cell, to make it even. That is what the composition below
  does.
- **Size:** the block is 2 x 2 cells, not 1 x 1. A layout that doubles its grid (every abstract
  cell becomes 2 x 2 cells, the other tiles padded with straight wires) can place it unchanged.
  This is not done here.
- **Latencies per span** (only these feed the potential steps H and V):

  | span | cells crossed | hops | cycles | parity | two / three plain wires |
  | --- | ---: | ---: | ---: | --- | --- |
  | W->E, block alone | 2 | 54 | 18 | NOT | 30 hops, copy |
  | W->E, block + parity NOT W->E tile | 3 | 96 | 32 | copy | 45 hops, copy |
  | S->N, block alone | 2 | 51 | 17 | NOT | 30 hops, copy (two NOT wires) |

- **Placement constraint, as certified.** In the harness, the block's four non-port edge cells
  border only straight wires running parallel to that edge, never a port:
  - the W side of block cell (0,1) and the E side of (1,1) border S->N wires;
  - the S side of (1,0) and the N side of (1,1) border W->E wires.

  A doubled grid must keep this. A port of another tile on those edges is not covered.

## Composition (snapped only)

`composition()` places block #1 at cells (1..2, 1..2). Every other cell holds a catalogue tile,
joined by `snap_block`, which is `tiles.snap` extended to a multi-cell tile. No search is run.

- a -> (0,1) wire W->E -> block W ... block E -> (3,1) parity NOT W->E -> (4,1) turn W->N ->
  (4,2) wire S->N -> out_a
- b -> (1,0) wire S->N -> block S ... block N -> (1,3) wire S->N -> (1,4) turn S->E ->
  (2,4) wire W->E -> out_b
- spectators (label s): (2,0) and (3,0), wires W->E below the block

| design | islands | inputs | function (from tile attributes / ideal) | float window | exact window | strict exact min slack | max eta | wrong own |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| composition | 288 | 3 (a, b, s) | out_a = NOT a, out_b = NOT b (both agree) | +0.0096 | +0.009585 | +0.004724 | 0.00441 (strict 441/100000) | 0/8 |
| control: parity tile -> plain W->E wire | 261 | 3 | out_a = a, out_b = NOT b (intended: NOT a): False | +0.0097 | | | | 0/8 |

- Path lengths: a 144 hops (48 cycles), b 111 hops (37 cycles).
- Cross-tile clearance: 1.732.
- The tightest island is the block's Xu3 (+0.0096), as in the harness. Snapping into the larger
  grid costs nothing measurable.
- Strict float: ok, min slack +0.0048 (on/off at Xu3).
- Run times on a shared machine: float 420 s, strict float 250 s, exact 348 s.

## Controls

Moved-island controls on block #1 in the same harness. One gadget island is moved 0.2 toward the
other wire's crossing hop, and the hop functions are re-derived from the coupling signs.

| control | float window | wrong own | tightest |
| --- | ---: | --- | --- |
| Xv2 moved 0.2 | -0.1189 | 8/8 | Xv2 -0.1189, Xu3 -0.0705 |
| Xu2 moved 0.2 | -0.0906 | 8/8 | Xv3 -0.0906, Xu2 -0.0900 |

- Both controls fail with every input wrong. The certificate can fail, and the crossing depends
  on the BEST geometry.
- The semantic control of the composition (row "control" above) checks the other direction: the
  function check is not vacuous.

## Not done (scope cut)

- **Option 2 (free adapter islands) and option 3 (re-designed core on fixed lattice ends)** were
  not run. Option 1 certified first, and the task stops there.
- **No 1 x 1 crossing.** In one cell, the gadget with 3/3 leads is too wide, and shorter leads
  leave no translation with all four ends within 0.3. Option 2 in one cell (free adapters, shorter
  leads) is the next thing to try if the layout needs 1 x 1.
- **flatspin** was not attempted on the 231-island harness or on the composition. The cost was
  estimated from the 151-island run in `tiles.md`, which did not finish in 20 minutes. The own
  simulation checks every field step for all 8 inputs.
- **One threshold per tile** (`hc_override`) and the memoryless form were not checked, as in
  `tiles.md`.
- **The margin is thin:** +0.0096 against +0.074 for a plain wire. The binding island is a core
  island of BEST (Xu3). Standalone in `crossover` it has +0.0226; why it is lower here was not
  measured.
- Only block #1 got the strict and exact checks. Block #0 is float only.

## Reproduce

```
cd theory
rm -f tiles-cross2-2026-12-09.txt  # the script APPENDS to its output file
python tiles_cross2.py              # probe, block certificates, controls, composition (3036 s on a shared machine)
python tiles_cross2.py cert noexact # block certificates, float only
python tiles_cross2.py spacer draw  # spacer fronts and the picture
```

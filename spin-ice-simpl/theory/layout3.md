# Layout procedure 3: the real crossing block (9 December 2026)

Script: `layout3.py`. Output: `layout3-2026-12-09.txt`. Picture: `layout3-xor.png`.

This revises `layout2.md`. Layout2 used a 1 x 1 CROSS placeholder (W->E even, S->N odd, latency
<= 21). Here the layout uses the crossing that exists: block #1 of `tiles_cross2.md`.

- 2 x 2 cells, 105 islands.
- W->E 54 hops, NOT. S->N 51 hops, NOT.
- Ports W and S in block cell (0,0), E in (1,0), N in (0,1).
- The horizontal signal stays in the block's bottom row and the vertical in its left column.

Everything else is layout2's: the NAND tile, the retimer under every S operand, the closed-form
potential, the A0 to A4 rules. `layout3.py` imports `layout2.py`, `certify_local3.py` and
`tiles_cross2.py` and edits none of them. Budget about 2.5 hours; the cuts are listed at the end.

## 1. What changes against `layout2.md`

**The abstract layout is kept cell for cell.** Gate j still owns abstract columns c_j - 2 .. c_j and
rows R_j - 2 .. R_j + 2, with bus row B(j) = R_j + 2. The a-branch, b-branch and constant column
are where layout2 puts them. Only the map to the physical grid changes:

- every abstract column becomes **wc** physical columns: wc = 3 with the ring switch on, 2 with it off;
- every abstract **bus row** becomes **wb = 2** physical rows; every other row stays 1 row high.

Closed forms (R0 = 2, m gates):

    X(i) = wc i
    Y(r) = r + (wb - 1) nb(r),   nb(r) = min(m, max(0, floor((r - R0 - 3) / 6) + 1))   (bus rows below r)

The inverse (`Layout3.inv`) is also closed form. Write Y' = Y - (R0 + 2) and divide Y' by the
period 6 + wb - 1 = 7, giving quotient q and remainder ρ.

- If Y' < 0: the abstract row is r = Y.
- If q >= m: r = Y - (wb - 1) m.
- If ρ < wb: r is the bus row R0 + 2 + 6q, at height ρ inside its macro.
- Otherwise: r = R0 + 2 + 6q + ρ - wb + 1.

**Macro of an abstract cell.** The cell's tile sits in the macro's lower-left physical cell.

- If the tile has an E output, W->E padding wires fill the rest of the bottom row.
- If it has an N output and sits in a bus row, one S->N padding cell fills the upper row.
- A CROSS becomes the block, filling the whole 2 x 2 lower-left corner of its macro. Its E output
  continues through the remaining wc - 2 padding wires; the block's top row is already the macro's
  top row.
- **W input operands enter through ONE wire,** placed in the last physical cell before the NAND. The
  other cells of that macro stay empty.
  - Reason: a 3-cell input wire would put P(W port) = 46 against P(S port) = 16 at a NAND with two
    source operands.
  - That breaks the tile condition P(S) >= P(W) - 6. The first run of the checker would catch it;
    the rule avoids it.

**Why the block fits without moving anything.** Its horizontal path enters and leaves in its bottom
row, which is the bus row. Its vertical path enters and leaves in its left column, which is the
abstract column. So a crossing at abstract (i, B) becomes the block at (X(i), Y(B)). The cell to its
east is padding (wc = 3) or the next abstract cell (wc = 2). The cell above is the next abstract row.

## 2. Parity

The block is NOT on both paths. Layout2 assumed W->E even and S->N odd.

- **Vertical.** A crossing fills the whole bus macro, so it stays odd, as in layout2.
  - A plain vertical pass through a bus row is WIRE_SN + COPY_SN padding: odd (33 hops), as layout2's
    single WIRE_SN.
  - Every abstract cell of a vertical therefore keeps layout2's parity, and the constant column keeps
    parity N_j mod 2. The constant source value of layout2 holds unchanged.
- **Horizontal.** Every crossing flips the bus. The bus parity on arrival at abstract column x is

      p(s, x) = (# crossings of bus s at columns start(s) .. x - 1) mod 2

  computed by one counting loop (`cross_par`). A crossing is an active bus cell with a vertical and
  no tap.
  - **Tap padding.** The tap (FANOUT or TURN_WN, even) gets the upper padding cell COPY_SN (even)
    if p = 0 and WIRE_SN (odd) if p = 1. That cancels the flip, so every branch delivers layout2's
    slot values: W slot (g_a, spacer 1), retimer W slot (g_b, 1).
  - **Read-out.** The bus carries (NOT g) XOR p, so the read-out polarity is 1 XOR p(s, 3m + 1).
- **Spacers** follow the same parities (sigma_out = sigma_in XOR parity on every one-input path,
  including both block paths). The checker propagates them, and the island network agrees at
  every port (section 6).

## 3. Timing

Layout2's potential is reused on the abstract grid, with the macro latencies as the cell latencies
(`eff_cat`):

| abstract cell | macro latency (ring on, wc 3) | ring off (wc 2) |
| --- | ---: | ---: |
| WIRE_WE, FANOUT W->E, TURN_SE | 15 + 15 (wc - 1) = 45 | 30 |
| CROSS W->E (block + wc - 2 wires) | 54 + 15 = 69 | 54 |
| CROSS S->N (block) | 51 | 51 |
| plain vertical pass of a bus row (WIRE_SN + COPY_SN) | 33 | 33 |
| TURN_WN, FANOUT W->N (+ padding <= 18) | 36 | 36 |

So `layout2.potential` gives, with the real NAND (e 6, δ 42, K 92):

    ring on:   H = 69, V = 51, D = 0     (growth per gate 3H + 6V = 513 hops)
    ring off:  H = 54, V = 51, D = 0     (468 hops)

Layout2 had 195 hops per gate. V = 51 comes from the block's S->N path; every abstract row pays it.
A row-dependent V (51 in bus rows, about 21 elsewhere) would bring the growth to about 363. It is
not implemented.

**Constant column of gate j.** The fixed part above row R0 holds j bus rows:

- X_j crossings at 51 hops each;
- j - X_j plain passes at 15 + cp = 33 hops each;
- normal cells at 15 hops each.

The extra cells all sit below row R0 + 1, so they are normal cells. Hence

    P_k(j) = 1 + 15 (N_j - j) + (15 + cp)(j - X_j) + x_s X_j                                 (exact)
    N_j    = max( R_j - R0 - 3 ,  j + ceil( (t_j - 1 - (15 + cp)(j - X_j) - x_s X_j) / 15 ) )

Here t_j is layout2's target, with one change: a W source enters through one 15-hop wire, so
P(W port) <= 16. As in layout2, t_j <= P_k(j) <= t_j + 14 whenever the second term binds. The
checker asserts P_k at every retimer and P_k + δ at every NAND S port.

**Area and clock.**
- Width: at most wc (3m + 1) (the bounding box). Measured: 34 for the XOR, where the formula gives
  39; 358 at m = 40, where it gives 363.
- Height: 7m + margin. The margin is about max_j (N_j - 6j) ≈ (513 - 33) / 15 · m - 6m ≈ 26m rows.
  Measured: m = 40 gives 1332 rows.
- So the bounding box is about 3 · 3m · 33m ≈ 300 m² cells, and the occupied cells are about 17 m²
  (27232 at m = 40, input chain).
- That is O(m²), independent of n. The constant columns are again almost all of it.
- max P <= Phi(3m, 6m + 4) + O(1) ≈ 513 m hops, so the clock needs O(m) cycles.

## 4. The ring switch (A5)

Another agent may add a keep-clear rule A5 around crossing blocks. The geometry is built so that a
one-cell empty ring is possible. It is a switch: `Layout3(..., ring=True)`.

**What the checker asserts for every block** (`adjacency3`):

- **P (always): the certified placement of `tiles_cross2.md`.**
  - The four port neighbours are straight wires in the port direction: W and E WIRE_WE, S and N
    WIRE_SN. Under S, the const tile also counts, because it is the harness's own straight wire with
    a frozen source.
  - The four non-port edge cells face an empty cell or a straight wire parallel to that edge.
- **A5 (ring on):** the other eight cells of the 4 x 4 ring around the block are empty.

**Ring on (wc 3, wb 2) gives P and A5 by construction.**
- Padding occupies only the bottom row of a macro, for E outputs, and the left column of a bus
  macro, for N outputs.
- So physical columns 1 and 2 of every macro are empty above row 0. A block's E neighbour is
  padding, and its W neighbour is the padding of the macro to its west.
- The abstract rows directly below and above a bus row hold no horizontal signal in layout2's
  scheme. Rows R_j + 1 and R_j + 3 contain only verticals and the output copy tile. So the ring's
  bottom and top rows are empty except the S and N port neighbours.
- Those neighbours are verticals. A crossing lies at least 4 rows from a branch's turn and at least
  5 rows above its tap, so they are straight WIRE_SN.
- Parity-fixing COPY_SN cells sit only in the padding row of bus macros and at the NAND (rcopy and
  ocopy). The checker confirms that none of them is in a ring.
- **One remark for A5.** Two blocks on the same bus with one padding wire between them share that
  wire: it is the E neighbour of one block and the W neighbour of the next. The XOR has this once,
  at physical (23, 11). If A5 also demands that a port feeder is not fed by another block, use
  wc = 4. That is not implemented; the parameter is wc.

**Ring off (wc 2).** This is the compact variant, about 2/3 of the width. Semantics and timing pass
(section 6). It violates P wherever the next abstract cell on a bus is not a plain wire. The hits
are:
- block to block, at the port and at the non-port edge;
- a block's E port into a FANOUT or TURN_WN;
- a COPY_SN tap padding next to a block's (1,1) cell.

None of these junctions is certified, so ring off needs those junctions certified before it is used.
The XOR is built with the ring on.

## 5. Logspace

Every physical cell is computed from O(log m)-bit counters:

- `pcell(X, Y)` = `inv` (closed form), then `macro(i, r)`.
- `macro` uses layout2's `cell(i, r)`: counters, end(s) by a running maximum, X_j by a nested
  loop.
- For a tap it also uses `cross_par(s, i)`: one loop over the columns of the bus, with the vertical
  test inside.
- N_j, P_k, t_j, the source values and the read-out polarities are arithmetic on O(log m)-bit
  numbers.

The test compares `pcell` with the expanded grid on every cell of the bounding box (section 6).

## 6. Results (from `layout3-2026-12-09.txt`)

### Abstract layout and checker (`python layout3.py tests`)

**Potential.** Ring on: H 69, V 51, D 0, so 513 hops per gate. Ring off: H 54, V 51, D 0, so
468 hops per gate.

**Hand-written circuits, every input assignment.**

| circuit | ring | ok | physical grid | cells | blocks | COPY_SN | retimers | min lateness S - W: NAND / retimer | max P | rule hits |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| XOR | on | 4/4 | 34 x 112 | 308 | 4 | 13 | 3 | 6 / 285 | 1789 | none |
| half adder | on | 4/4 | 43 x 145 | 540 | 9 | 20 | 4 | 6 / 285 | 2305 | none |
| majority | on | 8/8 | 52 x 180 | 605 | 4 | 26 | 3 | 6 / 225 | 2815 | none |
| XOR | off | P fails | 23 x 102 | 269 | 4 | 13 | 3 | 6 / 279 | 1609 | P 7 |
| half adder | off | P fails | 29 x 132 | 474 | 9 | 20 | 4 | 6 / 279 | 2080 | P 16 |
| majority | off | P fails | 35 x 164 | 532 | 4 | 26 | 3 | 6 / 225 | 2545 | P 4 |

**Logspace cell function.** `pcell(X, Y)`, computed from counters, equals the expanded grid on every
cell of the bounding box:

- 4408 / 7003 / 10304 cells with the ring on;
- 2862 / 4488 / 6552 with the ring off;
- 0 differences.

**Random circuits.**
- **Setup.** 2000 seeds, ring on, n 2..6, m 5..30. Each seed has random inputs, a random NAND
  interface, a random copy latency and random block latencies, x_w and x_s in [30, 90]
  (multiples of 3). Block parities are the real ones.
- **Result.** All 2000 pass every check: A0-A4, P, A5, timing, exactness and the read-out.
  - 35253 NAND tiles, 30945 retimers, 258886 blocks.
  - 27173 taps sit behind an odd number of crossings and got the WIRE_SN padding.
  - 4494 read-outs have a flipped polarity.
- **Minimum slot lateness.** NANDs 0 hops (two source operands with aS = aW in the seed's
  catalogue); retimers 30 hops.
- **Largest grid.** 268 x 1541 (n 3, m 30): 27124 cells, 371 blocks, max P 24118. The run took
  751 s on the shared machine.

**Ring off.** 300 random circuits with the real catalogue.
- Semantics, timing and A0-A4 pass 300/300.
- Hits of the certified placement rule P:
  - block to block: 21340 at a port and 21340 at the non-port edge;
  - block E port into a TURN_WN 2219, into a FANOUT 2145;
  - COPY_SN tap padding at a block's non-port edge 1703.

**Mutations** (200 random circuits each, random catalogues and block latencies, ring on). Each must
be detected.

| mutation | detected |
| --- | --- |
| constant of one retimer = 1 tile | 200 of 200 |
| one output copy tile -> plain wire (parity) | 161 of 161 applicable (the gate has a consumer) |
| layout correct, checked with block W->E parity flipped | 200 of 200 |
| layout correct, checked with block S->N parity flipped | 200 of 200 |
| block S->N 3 hops slower than the layout assumes (a constant column crosses) | 200 of 200 |
| one tap padding of the wrong kind (bus parity ignored) | 200 of 200 |
| read-out polarity computed without the crossings (output bus with odd crossings) | 73 of 73 |
| one constant source spacer flipped | 200 of 200 |
| a WIRE_WE in an empty ring cell (A5) | 200 of 200 |
| a WIRE_SN in an empty ring cell (A5) | 200 of 200 |
| block W port fed by a FANOUT instead of a straight wire (P) | 200 of 200 |
| a tile under a constant tile (A1) | 200 of 200 |
| INFO (not required): the same ring-cell wires with the ring off, caught by A0 or P | 400 of 400 |
| INFO (not required): one constant one tile shorter than the closed form | 0 of 200 (the potential leaves more than one tile of slack) |

**Growth** (real catalogue, ring on).

| m | grid (input chain) | non-empty: input / deep chain | blocks: input / deep | max P (input chain) |
| ---: | --- | --- | --- | ---: |
| 5 | 43 x 142 | 422 / 497 | 0 / 6 | 2242 |
| 10 | 88 x 312 | 1702 / 1902 | 0 / 16 | 4807 |
| 20 | 178 x 652 | 6812 / 7262 | 0 / 36 | 9937 |
| 40 | 358 x 1332 | 27232 / 28182 | 0 / 76 | 20197 |

Width, height and max P grow linearly, and the occupied cells quadratically (about 17 m²).

### XOR at island level (`python layout3.py inst`)

**Tiles, by hop tracing.** The tiles are those of `certify_local3.build_catalogue`, so the island
names match its fixed thresholds. Block #1 of `tiles_cross2` is rebuilt from its search, and its
translation is asserted.

| tile | traced | equals |
| --- | --- | --- |
| WIRE_WE, WIRE_SN, TURN_WN, TURN_SE, FANOUT, COPY_SN | (15,0), (15,1), (18,0), (15,0), (15,0)/(18,0), (18,0) | the physical catalogue |
| NAND | aW 7, aS 13, gO 10, parities 0/0/1 | yes |
| CONST one / zero | (15, 1), frozen island at the S port | yes |
| CROSS2 | W->E (54, NOT), S->N (51, NOT), 105 islands | BLOCK_WE / BLOCK_SN |

**The XOR**, gates (0,1), (0,2), (1,2), (3,4), ring on.

- **Size.** 34 x 112 physical cells: 308 cells, 4 blocks, 7 NAND tiles (3 retimers), 3 constant
  columns. 4977 islands, inputs x0, x1, n1 (n1 = NOT x1, the odd S input wire), 600 cycles.
- **Ports.** 1228 port comparisons over the 4 inputs: the abstract checker's (P, spacer, ideal final
  value) against `phase_pos`, `compose_sched.spacers` and the ideal trace of the island network.
  P mismatches 0, spacer 0, value 0.
- **Read-out.** The ideal trace with the polarity applied equals XOR for all 4 inputs.
- **Clearance.** Minimum cross-cell clearance 1.732.
- **The four blocks**, read from the abstract checker; the island spacers agree.

  | block | crossing | spacer W, S | offset P(S) - P(W) |
  | --- | --- | --- | ---: |
  | (15, 4) | bus g0 x constant of gate 1 | 0, 0 | +273 |
  | (21, 11) | bus g1 x b-branch of gate 3 | 0, 1 | -291 |
  | (24, 11) | bus g1 x constant of gate 2 | **1**, 0 | +204 |
  | (27, 18) | bus g2 x a-branch of gate 4 | 0, 1 | -219 |

  - Block (24, 11) is fed through the padding wire behind block (21, 11). Its bus has passed one
    crossing, so its W spacer is 1.

### Local certificate on every island (`python layout3.py inst lc`)

**What was run.** `certify_local3`'s LC(k, 3) at shift D = 3, with absolute patches at D = 0 as
there. `LocalCert2.certify_island` is used unchanged; only its inputs are built for a large design
(`make_lc`):

- the exact dyadic couplings are computed for pairs inside a patch only, from a two-island
  `ExactCert` (the same arithmetic);
- the labels are the structural sigma and `phase_pos`, as in `LocalCert2`;
- the own far sum is the float |J| × (1 + 1e-6) + 1 unit per island, as in `far_bound`, not an
  exact integer bound.

**Counts.**

- 4970 computed islands, every one certified directly, in 305 s. That is linear in the island
  count, about 0.06 s per island.
- (S) is consistent. Structural sigma equals the `compose_sched` spacers at all 4963 islands that
  have a pre-arrival index.
- There are 433 patch-signature classes (`sig3`); 18 of them are absolute. Within every class the
  near bounds agree to 2.4e-14. This checks the congruence argument on this design.
- **LC with own thresholds and own far sum: all 4970 pass.**
  - Smallest window +0.004100, at block (24, 11) island Xv3.
  - Smallest margin +0.004100, at the same island.
  - Local L1 failures: 0.
- **Fixed thresholds of `certify_local3`** (its table, hc as the exact rational of the printed
  binary64), own far sum: **4550 catalogue islands checked, 0 failing, 0 without a threshold.**
  The smallest slack is +0.006350, at a NAND reader r (t24_14_r).
- **Block islands** (105 names x 4 blocks) have no catalogue threshold.
  - Each instance passes with its own window.
  - One hc per block island over the four blocks is **impossible for Xv3**. Its intervals
    [lower + far, upper - far] are [0.92652, 0.93405], [0.92659, 0.93398] and [0.92653, 0.93404] at
    the three blocks with W spacer 0, and [0.93434, 0.93844] at block (24, 11), which has W
    spacer 1. They are disjoint, by -0.000183 in half-width.
  - Xu3 is the next tightest, and the S spacer does not matter for it: windows +0.0043 / +0.0117
    with a common hc.
  - **Measured cause** (a one-off diff, appended to the output file). It compares the `sig3` patch
    signature of Xv3 at each block against block (15, 4):
    - **(21, 11) and (27, 18)** differ only in the six u-path islands of the patch: their sigma
      (S spacer 1) and their arrival relative to Xv3 (-291 and -219 instead of +273). Their Xv3
      intervals still coincide with (15, 4). So neither the S spacer nor the offset or its sign
      matters to Xv3.
    - **(24, 11)** additionally differs in the six v-path islands next to Xv3: their sigma is
      flipped, and two C islands start at 0 instead of 1. Its u-path offset is +204 instead of
      +273.
    - The split is therefore the W spacer. The 204-vs-273 offset is not separated by a control; both
      lie far beyond the NAND-style plateau.
  - So the block is not a context-free tile. **Its v core island Xv3 needs a fixed W input spacer.**
    The harness of `tiles_cross2` certified one spacer only. `certify_cross.py` (another agent)
    varies both input spacers in its harness; it is the place to confirm the per-spacer windows
    independently.

**What this certifies.** Every island of this XOR layout passes LC(k, 3) with a threshold inside its
window: the fixed hc for the catalogue islands, and its own window midpoint for the block islands.
By Theorem 3 of `certify_local2.md`, that certifies the dynamics of this layout from the spacer
start state, for every input and every flip order. Two caveats:

- the far sum is float with a 1e-6 inflation;
- the block islands use per-instance thresholds, not one per tile island.

## 7. Reproduce

```
cd theory
python layout3.py tests     # abstract layout, checker, 2000 random circuits, ring-off census, mutations, growth
python layout3.py inst      # real tiles + block, XOR at island level, port comparison, picture
python layout3.py inst lc   # the same, then LC(k, 3) on every island of the XOR layout
```

- Each run writes `layout3-2026-12-09.txt`, or the path given as the last argument, and overwrites
  it with its own part only.
- The committed file is a `tests` run, then an `inst lc` run, then a one-off `sig3` diff of Xv3. The
  diff is not a stage of the script: it runs `make_lc` and `certify_local3.sig3` on the four
  blocks.
- The block search of `tiles_cross2` (`probe_snap_goal`, about 1 to 2 minutes) runs once. Its result
  (translation and adapter paths, plain numbers) is cached as JSON in the system temp directory, and
  the translation is asserted against block #1.
- `tiles_cross2.out` appends to that script's own output file, so `layout3` silences it.
- Needs `certify-local3-2026-12-09.txt` for the fixed thresholds.

## 8. Limits and what remains

- **The block needs a spacer contract on its W input** (main finding). In the XOR, Xv3 has
  disjoint threshold windows for W spacer 0 and 1. Two remedies:
  1. Certify the block in a `certify_cross` with both input spacers and report the per-spacer hc.
     A single fixed hc is then impossible for Xv3, so the layout must fix the spacer.
  2. Restore the bus parity after every block, so every block sees W spacer 0 (the bus starts with
     spacer 0). With wc = 4: block, WIRE_WE, parity W->E (42 hops, NOT).
     - That needs A1 (its N and S edges face empty cells). In this geometry they do, because rows
       next to a bus row hold no horizontals.
     - It costs H = 54 + 15 + 42 = 111, so 639 hops per gate.
     - It also removes the tap padding rule and the read-out polarity.

  Neither is implemented. The S input spacer varies too (0 or 1), and the S-path core Xu3 tolerates
  both here.
- **A5 here versus `certify_cross.py`.** That script's A5, as read in its source on 9 December, says:
  every block input is fed by a straight wire (wire W->E at (-1, 0), wire S->N at (0, -1)); no block
  cell lies in another block's ring; plus a per-ring-cell table of allowed tiles. The ring-on rule
  here is stronger: all four port neighbours are straight, and the other eight ring cells are empty.
  So ring-on layouts satisfy it, as long as its table allows an empty cell. Two blocks on one bus
  may share the padding wire between them; that is allowed there. A rule that forbids it needs
  wc = 4, which is the same cost as remedy 2 above.
- **Ring off is not certifiable as it stands.** It puts blocks next to blocks and next to
  FANOUT/TURN_WN ports. Those junctions are not certified.
- **The potential is loose.**
  - V = 51 is paid in every abstract row, but only bus rows need it. A row-dependent V would give
    about 363 instead of 513 hops per gate.
  - The measured retimer lateness is 225 hops or more. One constant tile less would still pass
    (0 of 200 detected).
- **Block latencies enter H and V.** The random tests vary them in [30, 90]. The XOR certificate is
  for the real block (54 / 51) only.
- **LC caveats.**
  - The far sum is float (x (1 + 1e-6)), not the exact integer bound of `certify_local3`.
  - Patch congruence against `certify_local3`'s certified contexts (its `FILE`) was not recomputed,
    since that needs its 123 context builds. The fixed-hc check here is a direct check on this
    design, not a congruence argument.
  - No far-field bound for growing layouts with blocks: `far_bound` knows only the 16 catalogue
    tiles.
- **Not done (scope cut).**
  - A trace certificate on a cropped region around one crossing. The block alone is
    trace-certified in its harness and in the composition of `tiles_cross2.md`.
  - The XOR as a full trace certificate (4977 islands, 600 cycles; far beyond the 1 h of the
    499-island chain).
  - The half adder and majority at island level.
  - flatspin.

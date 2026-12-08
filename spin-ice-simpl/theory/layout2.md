# Layout procedure 2: the real gate interface (9 December 2026)

Script: `layout2.py`. Output: `layout2-2026-12-09.txt`. This revises `layout.md` so that the
layout uses the NAND tile that exists (`tiles_gate.md`) instead of an abstract placeholder. The
wire, turn and fan-out tiles come from `tiles.md`, and the S->N copy tile from `tiles_cross.md`.
Only the crossing stays abstract. Budget about 2 hours; the cuts are listed at the end.

**Port contract and adjacency rules come from `certify_local3`.**
- `layout2.py` imports `CONTRACT`, `KEEP_CLEAR` and `RULES` from `certify_local3.py` and derives
  every latency and parity from them. Hop tracing of the island tiles re-checks them.
- The NAND contract gives port-to-port values only: W->N 18, S->N 24, delta_min -6, spacers
  W 1 / S 0 / N 0. The split aW = 7, aS = 13, gO = 10 is read from the tile and asserted against
  that contract.
- The generator obeys the adjacency rules A0-A4, and the checker asserts them:
  - **A0.** Every port faces the matching port. A non-port edge faces a non-port edge or an empty
    cell. Open ports are allowed only at the declared sources and sinks, and those face empty
    cells.
  - **A1.** A KEEP_CLEAR edge faces an empty cell. This is checked conservatively. Here it applies
    to the S edge of the constant tile.
  - **A2, A3.** These concern only the W->E and E->W parity tiles, which the scheme does not use.
    The checker asserts them anyway.
  - **A4.** Every circuit input enters through a straight wire tile whose far port holds the
    source.

**Deviation from the brief, up front.**
- The brief asked for an inverter after every gate, with an N->E detour for the output and for
  the inverter, and parity set by the parity tiles.
- What is built instead:
  - **a retimer under every S port** (the same NAND + constant stage, moved to the consumer);
  - **two S->N copy tiles per gate**;
  - **no W->E NOT tile**.
- Reason, in one line: with the real tile only the S operand needs the spacer-0 form, and only a
  retimer placed at the consumer can be made late by a local closed form. Details follow.

## What changes against `layout.md`, and why

The real NAND tile is a class-C gate with this interface (measured again here by hop tracing, see
Results):

| path | hops | parity |
| --- | ---: | ---: |
| W port -> W slot (early input) | aW = 7 | 0 |
| S port -> S slot (late input, strong hop) | aS = 13 | 0 |
| gate -> N port | gO = 10 | 1 |

The gate's arrival is max(slot P) + 1. Its certificate assumes two things:

- the S slot carries spacer 0;
- the S slot arrives no earlier than the W slot, i.e. **P(S port) >= P(W port) - e** with e = aS - aW = 6.

The gate's spacer is then NAND(·, 0) = 1. So the N port carries (NOT g, spacer 0), and an even path
from it carries (g, spacer 1).

- **A W operand** may be (g, spacer 1), because W is the early input. So it can come **directly**
  from the producing gate over an even path. No inverter is needed.
- **An S operand** must be (g, spacer 0) and late. Only a NAND(g', 1) stage produces it: the
  inverter of `compose_inv.md`, with g' even and early on W, and the constant late on S.
  - The output of that stage is exact: P = P(constant) + aS + 1 + gO, because the constant is the
    late input.
  - Its time is therefore set by the length of its constant column alone.
- **Why `layout.md`'s "inverter after every gate" does not carry over.** The inverter sits at the
  producer. Its output time T(b) is then compared at the consumer with the W operand's arrival,
  which can come from anywhere in the grid.
  - The only closed form that makes T(b) late enough is an index-based schedule,
    T(b) >= T(a) + (grid diameter) for a < b.
  - That forces constant columns of length O(m × diameter) and an area of O(m³). This was argued
    on paper and rejected; it is **not implemented**.
- **The revision: a retimer under every S port.** The retimer is the same NAND(g', 1) stage. It
  sits directly below the consumer, so its constant is sized from the potential at the consumer.
  This is local, closed form, and gives area O(m²). There are still at most 2m NAND tiles.
- **Inputs are local frozen sources**, one per use, each entering through one straight wire tile
  (A4).
  - A W operand uses WIRE_WE at (c_j - 1, R_j), whose source carries x_a.
  - An S operand uses WIRE_SN at (c_j, R_j - 1). That wire is odd, so its source carries NOT x_b.
    At island level it has its own label `n<b>`; the readout check assigns `n<b>` = 1 - x_b.
  - CVP inputs are constants of the instance, so the reduction can place such a source wherever
    x_i is an operand.
  - This removes the input buses, and with them most crossings.
  - Orientation: a = min(operands) goes on W and b = max(operands) on S. So an input operand
    lands on W whenever the other operand is a gate, and then needs no timing at all
    (P(W port) = 16 <= anything + 6, because every S port is reached only after at least
    16 hops).

## Tile catalogue used

| tile | paths (hops, parity) | source |
| --- | --- | --- |
| WIRE_WE | W->E (15, 0) | `tiles.py` |
| WIRE_SN | S->N (15, 1) | `tiles.py` |
| TURN_WN | W->N (18, 0) | `tiles.py` |
| TURN_SE | S->E (15, 0) | `tiles.py` |
| FANOUT | W->E (15, 0), W->N (18, 0) | `tiles.py` |
| COPY_SN | S->N (18, 0), macros 90,30,90,90,150,90 | `tiles_cross.py` (parity S->N copy) |
| NAND | W, S -> N as above | `tiles_gate.py` (`nand_tile()`, first search candidate) |
| CONST (constant source) | `const one` / `const zero`: WIRE_SN with the frozen island at its S port, N (15, 1); KEEP_CLEAR S edge | `tiles_gate.t_const` |
| CROSS | W->E (x_h, 0), S->N (x_v, 1), independent | **placeholder** (`tiles_cross2.*`) |

The W->E NOT tile (42 hops) is **not** used. The row arithmetic below makes every parity right
with the two copy tiles per gate. A 42-hop horizontal tile would have raised H, and with it every
constant column, by about 3×.

## The scheme

Gate j (signal n + j) owns the columns c_j - 2, c_j - 1, c_j and the rows R_j - 2 .. R_j + 2, with

    c_j = 3j + 2,   R_j = 2 + 6j,   bus row B(j) = R_j + 2.

Write a = min(operands) and b = max(operands) (signal ids).

| column | cells |
| --- | --- |
| c_j - 2 | **a-branch** if a is a gate: tap on a's bus at row B(a) (FANOUT, or TURN_WN at the bus's last tap), WIRE_SN in rows B(a)+1 .. R_j - 1, TURN_SE at R_j |
| c_j - 1 | WIRE_WE at R_j (a-branch into the NAND's W). **b-branch** if b is a gate: tap at B(b), WIRE_SN in rows B(b)+1 .. R_j - 3, TURN_SE at R_j - 2 |
| c_j | **constant column** rows y0_j .. R_j - 3 (frozen source at the S port of the bottom cell), **retimer** NAND at R_j - 2 (W = b, S = constant), COPY_SN at R_j - 1, **the NAND** at R_j, COPY_SN at R_j + 1, TURN_SE at R_j + 2 |
| c_j + 1 onwards, row B(j) | **bus of gate j**: WIRE_WE, FANOUT / TURN_WN at taps, CROSS where a vertical passes an active bus; it ends at its last tap, or at column 3m (read-out at the E port) if j is an output |

- When b is an input, there is no retimer, no copy tile below and no constant column. The input
  wire WIRE_SN sits at (c_j, R_j - 1).
- When a is an input, the input wire WIRE_WE sits at (c_j - 1, R_j), and (c_j - 2, R_j) stays
  empty.
- The bottom cell of a constant column is the CONST tile. The cell below it is always empty (A1),
  because constant columns are the lowest cells of their column.
- A wire carries signal s on bus row B(s) from start(s) = c_s + 1 to end(s) = its largest tap
  column (3m if s is an output).
- A gate with no consumer that is not an output still runs its bus to the east edge, ending in a
  sink there.
  - An open output at its TURN_SE would face the next gate's a-branch, which A0 forbids. The
    checker found exactly that in the first version.

**Planarity apart from CROSS.**
- A column holds at most one vertical: the a-branch, the b-branch or the constant.
- Block rows (R_j - 2 .. R_j + 1, ≡ 0, 1, 4, 5 mod 6 relative to R0) never coincide with bus rows
  (≡ 2 mod 6).
- A vertical of gate j meets only bus rows below its top. It meets a bus only where the bus is
  active, and there the cell is a CROSS.
- Signals move only E and N, so the grid is acyclic.

## Parity (closed form, no fixers)

- The NAND gate is (g, 1). The N port flips it (parity 1), the copy and the TURN_SE do not.
  **So the bus of j carries (NOT g, 0).**
- From the bus to a slot, the path is a tap (even), k WIRE_SN / CROSS cells (each odd), then a
  TURN_SE and possibly a WIRE_WE (even), and the slot path (0). Its parity is k mod 2.
- a-branch: k_a = R_j - 1 - B(a) = 6(j - a') - 3, where a' is the gate index of a. That is odd,
  so the W slot sees (g_a, spacer 1).
- b-branch: k_b = R_j - 3 - B(b) = 6(j - b') - 5, also odd and at least 1. So the retimer's W slot
  sees (g_b, 1).
- Retimer: NAND(g_b, 1) = NOT g_b with spacer 1. The N port gives (g_b, 0), and the copy (0) passes
  it on. **So the NAND's S slot sees (g_b, spacer 0).**
- Constant: N_j cells, each odd. The source has value 1 XOR (N_j mod 2) and "spacer" N_j mod 2, so
  the retimer's S slot sees (1, 0).
- Read-out: the bus carries NOT g, so the read-out polarity is 1.

**Why stride 6 and the copy tiles.**
- **Without the copy tile above the NAND**, the TURN_SE would sit at R_j + 1 and the bus would be
  B(a) = R_a + 1. Then k_a = R_j - R_a - 2 must be odd for **every** pair a < j, i.e.
  R_j - R_a odd pairwise. Three gates cannot satisfy that.
- **With the copy tile** (even, 18 hops), B(a) = R_a + 2. Now k_a is odd exactly when
  R_j - R_a is even, so any even stride works.
- **The copy tile between the retimer and the NAND** puts the b-branch's turn row two rows below
  the a-branch's (R_j - 2 against R_j), so k_b ≡ k_a.
- The smallest even stride with k_b >= 1 is 6.
- The W->E NOT tile would be the alternative fixer. It is not used.

## Timing (closed form)

**Potential.**

    Phi_W(i, r) = H (i - 1) + V (r - 1),     Phi_S(i, r) = Phi_W(i, r) + D.

(The origin sits one column and one row before gate 0's NAND, so the input wires and their
sources at P = 1 lie inside Phi >= 0.)

**Claim.** Every signal port has P <= Phi + 1. Signal ports are all ports except the constant
column, the retimer's S port, the retimer -> NAND copy, and the NAND's own N port inside its block.

**Constraints** (cp = 18 is the copy tile, δ = aS + 1 + gO + cp = 42, K = 15 - e + δ + aS + gO + cp = 92):

| constraint | covers |
| --- | --- |
| V >= max(15, x_v) | WIRE_SN, CROSS S->N |
| H >= max(15, x_h) | WIRE_WE, FANOUT W->E, CROSS W->E |
| V + D >= 18 | TURN_WN, FANOUT W->N (W port of row r -> S port of row r + 1) |
| H - D >= 15 | TURN_SE (S port -> W port of the next column) |
| 2V + D >= aW + 1 + gO + cp | NAND output when W is the later input |
| 2V + D >= max(aW, aS) + 1 + gO + cp | NAND with two source inputs |
| 4V + D >= K and 2V + D >= K - δ | NAND output after a retimed S (constant sized by the retimer term / the NAND term) |
| 5V + D >= δ + aS + 1 + gO + cp | constant at its minimum length |

The procedure picks the V that minimises the growth per gate, 3H + 6V; D and H are then the
smallest admissible values. With the real tiles and CROSS 18 / 18:

    H = 23, V = 21, D = 8      (3H + 6V = 195 hops per gate)

**Constant column of gate j (only when b is a gate).**

    t_j  = max( Phi_W(c_j, R_j - 2) + 1 - e ,  PWbar_j - e - δ )
           PWbar_j = Phi_W(c_j, R_j) + 1 if a is a gate, 16 if a is an input (source + WIRE_WE)
    X_j  = number of buses active at column c_j in rows below R_j - 2   (the crossings)
    N_j  = max( R_j - 5 ,  X_j + ceil( (t_j - 1 - x_v X_j) / 15 ) )
    P_k  = 1 + 15 (N_j - X_j) + x_v X_j          (exact)
    y0_j = R_j - 2 - N_j

**Why it works.**
1. **Retimer (R).** P_k >= t_j >= Phi_W(retimer W) + 1 - e >= P(retimer W) - e. So the constant
   is late with spacer 0, and the retimer's output is exact: P_k + aS + 1 + gO.
2. **NAND (R) and the tile condition.**
   - P(S port) = P_k + δ >= t_j + δ >= PWbar_j - e >= P(W port) - e.
   - Both bounds are closed forms; nothing about the operands' actual times is used.
3. **Potential induction.**
   - Every cell path is covered by a constraint row above.
   - For the gate block: P_k <= t_j + 14 when the second term of N_j binds. When the first term
     binds, P_k <= 1 + V (R_j - 5), which the last constraint covers. With V >= 16 the first term
     never binds, because t_j - 1 > V (R_j - 5).
   - The NAND's N port is at most max(PWbar + aW, P_k + δ + aS) + 1 + gO. The constraints make
     it, plus the copy tile, at most Phi_S(c_j, R_j + 2) + 1.
4. **X_j is the true crossing count.** The column always reaches row R0 + 1, below every bus
   row: N_j >= R_j - 5 cells ending at row R_j - 3.

The checker re-verifies every one of these points per port: P <= Phi + 1, P_k equal to the
closed form, the NAND S port equal to P_k + δ, and the tile condition at every NAND.

**Area and clock.**
- Width 3m + 1. Height 6m + margin.
- The margin is max_j (N_j - (R_j - 5)) ≈ max_j (t_j / 15 - 6j) ≈ (195/15 - 6) m = 7m rows.
- So the area is O(m²) cells, independent of n (inputs are local). Of the non-empty cells,
  98 % are constant-column wires.
- max P <= Phi(3m, 6m + 4) + O(1) = O(m) hops, so the clock needs O(m) cycles. That is also a
  closed form.

## Logspace

`Layout.cell(i, r)` is computed from counters of O(log m) bits:

- j = i div 3 and t = i mod 3 select the gate and its role. The row residue mod 6 decides bus
  row versus block row.
- **end(s)** is one loop over the gates with a running maximum.
- **"Bus s active at column i"** is start(s) <= i <= end(s).
- **X_j** is a loop over the rows below R_j with the active test inside (nested counters).
- **t_j, N_j, y0_j, P_k** and the source values are arithmetic on O(log m)-bit numbers. H, V, D,
  e and δ are constants of the catalogue.
- There is no recursion over depth: no longest path and no gate evaluation.
- The sources and sinks are emitted by a loop over the gates.

A per-instance cache (`_memo`) only saves time.

## Checker (independent of the formulas)

`check()` reads the grid, the sources and sinks, the tile semantics and the circuit (for the CVP
values only). It propagates (value, spacer, P) through every cell and asserts:

1. **Structure.** Every input port has exactly one driver and every output port exactly one
   consumer. Every cell is evaluated, so there is no cycle and no gap.
2. **Ports.** P ≡ 1 (mod 3) at every port.
3. **At every NAND tile, retimers included.**
   - Rule (R).
   - The tile condition: S slot spacer 0, and S slot no earlier than W, i.e. P(S) >= P(W) - 6.
   - Gate spacer 1.
4. **Slot contents.**
   - NAND: W = (value of a, spacer 1) and S = (value of b, 0), as in the contract's spacer rule.
   - Retimer: W = (g_b, 1), S = (1, 0).
5. **Arrivals.**
   - P <= Phi + 1 at every signal port.
   - The retimer's S port and the NAND's S port equal the closed forms.
6. **Outputs.** Read-out XOR polarity equals the CVP value.
7. **Counts.** NAND tiles = m; retimers = the number of gates whose b is a gate.
8. **Adjacency A0-A4** of `certify_local3.RULES`, checked on the grid alone (`adjacency()`).

## Results (from `layout2-2026-12-09.txt`)

**Default catalogue** (from `certify_local3.CONTRACT`, CROSS placeholder 18 / 18).
- e = 6, δ = 42, K = 92.
- H = 23, V = 21, D = 8, giving 195 hops of potential growth per gate.

**Hand-written circuits**, every input assignment, default catalogue. All checks pass, A0-A4
included.

| circuit | n, m | grid | cells | CROSS | NAND tiles (retimers) | margin rows | min S - W slot lateness: NAND / retimer | max P |
| --- | --- | --- | ---: | ---: | --- | ---: | --- | ---: |
| XOR | 2, 4 | 13 × 44 | 131 | 4 | 7 (3) | 24 | 6 / 33 hops | 700 |
| half adder | 2, 5 | 16 × 57 | 236 | 9 | 9 (4) | 31 | 6 / 33 | 898 |
| majority | 3, 6 | 19 × 70 | 257 | 4 | 9 (3) | 38 | 6 / 33 | 1090 |

**Random circuits.**
- **Setup.** 2000 seeds with n = 2..6 and m = 5..50, biased towards recent operands. Each seed
  draws random inputs and its own random catalogue:
  - aW <= aS and gO in [4, 40], ≡ 1 (mod 3);
  - copy tile in [12, 36];
  - CROSS x_h and x_v in [12, 36].
- **Result.** All 2000 pass every check, A0-A4 included. 55640 NAND tiles and 51239 retimers
  were checked; 663138 CROSS cells occur.
- Minimum S - W slot lateness (>= 0 needed), split by NAND kind:
  - retimers: 12 hops;
  - NANDs whose S is retimed: 24 hops;
  - NANDs with two source operands: 0 hops. That is e of the seed's catalogue, which is 0 when
    aS = aW; it is 6 with the real tile.
- **Largest grid.** 151 × 1320 (n 4, m 50), 37145 non-empty cells, of which 35181 are WIRE_SN.
  Max P is 20071 hops. The run took 1300 s on the loaded shared machine.

**Mutations** (200 random circuits each, random catalogues). Each must be detected.

| mutation | detected |
| --- | --- |
| constant of one retimer = 1 tile | 200 of 200 |
| one output copy tile -> plain wire (parity) | 162 of 162 applicable (the gate has a consumer) |
| layout correct, checked with CROSS S->N parity flipped | 200 of 200 |
| one constant source spacer flipped | 200 of 200 |
| one S input source spacer flipped | 200 of 200 |
| inputs as direct sources at the NAND ports (the pre-contract variant) | 200 of 200, as A4 violations |
| a tile placed under a constant tile | 200 of 200, as A1 violations |
| **constant sized from the measured retimer W arrival only, where that leaves the NAND's S port early** | **55 of 55**, flagged at the NAND (role gate) and not at the retimer |
| INFO (not required): one constant one tile shorter than the closed form | 0 of 200 (the potential leaves more than one tile of slack) |

- The bold row shows that the NAND-level tile condition can fail, and that the checker catches it
  where the retimer itself is fine.
- **A0 caught a real fault in the first version.** An unused gate ended in an open output at its
  TURN_SE, facing the next gate's a-branch. Unused buses now run to the east edge.

**Growth** (default catalogue).

| m | grid | non-empty cells (input chain) | WIRE_SN | CROSS: input chain / deep chain | margin | max P |
| ---: | --- | ---: | ---: | --- | ---: | ---: |
| 5 | 16 × 57 | 176 | 131 | 0 / 6 | 31 | 895 |
| 10 | 31 × 122 | 681 | 586 | 0 / 16 | 66 | 1870 |
| 20 | 61 × 252 | 2666 | 2471 | 0 / 36 | 136 | 3820 |
| 40 | 121 × 512 | 10536 | 10141 | 0 / 76 | 276 | 7720 |
| 80 | 241 × 1032 | 41876 | 41081 | 0 / 156 | 556 | 15520 |

- The input chain is gate j = NAND(x_j, g_{j-1}); the deep chain is gate j = NAND(g_{j-1}, g_{j-2}).
- Margin and max P grow linearly, and the non-empty cells quadratically, as derived.
- **The input chain is crossing-free for every m.**

**Real tiles.**
- **Interface read back by hop tracing** on the island tiles (`tiles.catalogue()`,
  `tiles_gate.nand_tile()`, the S->N copy route of `tiles_cross.py`, the S->N wire as CONST):
  - every entry equals the contract-derived table;
  - the NAND reads aW 7, aS 13, gO 10, parities 0, 0, 1, inputs W and S, output N.
- **Crossing-free circuits of the scheme** (enumerated; m <= 3, n <= 3; every input used; only the
  last gate is an output):
  - 2 with m = 1, 10 with m = 2, 50 with m = 3.
  - Examples: single NANDs; chains whose side operands are inputs; trees whose inner gates have
    only input operands and whose buses end before the next vertical.
  - XOR, the half adder and majority all need CROSS.
- **All 62 were snapped with the real tiles** (`python layout2.py install`). Per circuit:
  - at every port island, the abstract (P, spacer, ideal final value) of the checker against
    `phase_pos`, `compose_sched.spacers` and the ideal trace of the island network, for every
    input;
  - the read-out against the CVP value;
  - the cross-cell clearance.
- **Aggregate.** 62 circuits and 22986 port comparisons:
  - 0 mismatches in P, in spacer and in value;
  - the read-out equals CVP in 62 of 62;
  - minimum cross-cell clearance 1.732;
  - the largest has 1220 islands.
- **CROSS range of the instantiated layouts.**
  - The layouts of the certified chains are identical for every CROSS latency pair with
    x_h <= 21 and x_v <= 21 (multiples of 3), because (H, V, D) stays (23, 21, 8) there.
  - Six further pairs, with x_v = 24, are identical too.
  - So the certificates below are the scheme's output for any crossing tile in that range. A
    slower CROSS changes H or V, and with them the constant lengths.

**Certificates.** These are trace certificates from the spacer start state, as in
`tiles_gate.md`:
- float: `Clocked.run_certified`;
- strict: `certify_strict.strict_float`, whose hc drives the own simulation of every field step
  for all inputs;
- exact: `StrictExact`, dyadic geometry, max eta re-verified.

Input labels: `x0` is a W source. `n1` is an S source, which carries NOT x1 because its input
wire is odd. All four combinations are certified.

| circuit | islands | cells | inputs | cycles | float window | strict (min slack) | wrong own | exact window | max eta | (R) / race / L1 | clearance |
| --- | ---: | ---: | --- | ---: | ---: | --- | --- | ---: | ---: | --- | ---: |
| one NAND, two input wires (NAND, copy, turn, read-out wire) | 111 | 6 | x0, n1 | 33 | +0.0223 | ok (+0.0111) | 0/4 | +0.022265 | 0.00931 | 0 / (0, 0) / (0, 0, 0) | 1.732 |
| chain of two: g1 = NAND(x0, g0), g0 = NAND(x0, x1) (retimer, 10-cell constant, branch, bus, three input wires) | 499 | 29 | x0, n1 | 107 | +0.0220 | ok (+0.0110) | 0/4 | +0.021979 | 0.00921 | 0 / (0, 0) / (0, 0, 0) | 1.732 |
| chain of three (one more retimer, 23-cell constant) | 1082 | 65 | x0, n1 | 172 | not run | | | | | | 1.732 |

**Pre-contract variant, kept as a record.** This is the earlier version of the same two circuits,
with the inputs as sources directly at the NAND ports. It violates A4 and is no longer generated.
Its certificates passed too:

| circuit | islands | float | strict (min slack) | wrong own | exact window | max eta | (R) / race / L1 |
| --- | ---: | ---: | --- | --- | ---: | ---: | --- |
| one NAND | 81 | +0.0229 | ok (+0.0114) | 0/4 | +0.022879 | 0.00956 | 0 / (0, 0) / (0, 0, 0) |
| chain of two | 409 | +0.0220 | ok (+0.0110) | 0/4 | +0.022005 | 0.00929 | 0 / (0, 0) / (0, 0, 0) |

**Chain of three.** It is instantiated and consistency-checked: 0 mismatches at 280 ports, and the
read-out equals CVP. It is not certified. The cost estimate is
(1082/499)² × 172/107 ≈ 7.6 times the chain of two.

**The tightest island** in every certified design is a NAND reader `r`, as in `tiles_gate.md`.

## Reproduce

```
cd theory
python layout2.py tests            # abstract layout, checker, mutations, growth (about 9 min idle, 25 min loaded)
python layout2.py inst             # real tiles: interface, crossing-free enumeration, snap and compare (about 1 min)
python layout2.py install          # all 62 crossing-free circuits snapped and compared, CROSS range (about 20 min)
python layout2.py cert1 exact      # certificate of the 1-gate circuit (about 1.5 min)
python layout2.py cert2 exact      # certificate of the 2-gate chain (long, see Results)
```

- Each run writes `layout2-2026-12-09.txt`, or the path given as the last argument.
- The committed file is assembled from parallel runs: tests, inst, install, cert1, cert2, and the
  mutation table re-run after a filter fix. The certificate sections are taken without their
  repeated inst headers.
- `layout2.py` needs `certify_local3.py` for the contract.

## Limits and what remains

- **CROSS is a placeholder.**
  - The scheme needs W->E even and S->N odd, with latencies ≡ 0 (mod 3); x_h and x_v enter H and V.
  - Its A0 / A1 / A2 behaviour (ports on all four edges, any KEEP_CLEAR collar) is not known yet.
    Once `tiles_cross2` defines it, the adjacency check applies to it unchanged.
  - Most crossings come from constant columns and branches passing active buses.
  - Crossing-free circuits exist for every m (chains with input side operands), but not, for
    example, for XOR.
- **A1 is checked conservatively.** A KEEP_CLEAR edge must face an empty cell, not just an empty
  collar. The layout satisfies the stronger form.
- **Interface assumption e = aS - aW >= 0** (real: 6). It is needed only when both operands are
  sources, and it is asserted.
- **The certificates are trace certificates from the spacer start state**, as in `tiles_gate.md`:
  - hc is synthesised per design;
  - they are not the memoryless form of `certify_local*`;
  - the far field beyond the layout is not bounded.
  - The local3 far-field verdict needs A0/A1, which the layout now obeys. Its NAND reader margin
    of +0.0006 is not re-examined here.
- **The potential is loose.** Measured slot lateness at the NANDs is much larger than needed.
  - An exact closed form would shorten the constants; arrivals are already exact at every retimer
    output.
  - It would need the operands' exact times, i.e. counting loops over the operands' paths.
  - Not done.
- **Not done:**
  - flatspin on the instantiated layouts;
  - certification of anything larger than the 2-gate chain (cost grows by about 13 constant
    cells, about 200 islands, per gate).

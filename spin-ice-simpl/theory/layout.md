# Layout procedure: from a NAND circuit to a grid of tiles (8 December 2026)

Script: `layout.py`. Output: `layout-2026-12-08.txt`. This builds on `compose_sched.md` (rule (R),
spacers, arrival P, lemmas L1 and L2), `compose_inv.md` (the inverter NAND(g, 1) with a late
constant) and `tiles.md` (grid of cells of side 5L, class-A ports on the tracks, real wire tiles).
The NAND, inverter and crossing tiles are built elsewhere (`tiles_gate.*`, `tiles_cross.*`). Here
they are **abstract placeholders**, with the interface below. Budget about 90 minutes; the cuts
are listed at the end.

## Input and output

- **Input.** A CVP instance: n input bits x_0..x_{n−1}, then m gates in topological order,
  gate j = NAND(s, s') with s, s' < n + j (signal ids: input i is i, gate j is n + j). Fan-out is
  unbounded. Some gates are marked as outputs.
- **Output.** A finite map (i, r) → (tile type, role) on a square grid, plus the frozen sources
  (port, value, spacer) and the readout ports. Every port is class A on the track of its edge
  (`tiles.md`). Cell (i, r) is column i, row r; N is +r, E is +i.

## Tile interface (what the layout assumes, asserted in `check_interface`)

A signal at a port is a triple (value v, spacer σ, arrival P in hops). A path of latency λ and
parity π maps (v, σ, P) to (v ⊕ π, σ ⊕ π, P + λ). Every port is class A, so every λ ≡ 0 (mod 3)
and every port has P ≡ 1 (mod 3) (a class-A source has P = 1).

| tile | paths (latency in hops, parity) | status |
| --- | --- | --- |
| WIRE_WE | W→E (15, 0) | real (`tiles.py`) |
| WIRE_SN | S→N (15, 1) | real |
| TURN_WN | W→N (18, 0) | real |
| TURN_SE | S→E (15, 0) | real |
| FANOUT | W→E (15, 0), W→N (18, 0) | real |
| CROSS | W→E (x_h, 0), S→N (x_v, 1), independent | placeholder |
| PAR_H | W→E (p, 1) | placeholder (the parity tile `tiles.md` names as missing) |
| NAND | W, S → E | placeholder; also used as the inverter |

The NAND tile (as in the `tiles_gate.py` docstring): the gate is in class C, its slots in class B.
Port X → slot has latency a_X ≡ 1 (mod 3) and parity π_X (X = W, S). Gate → E port has latency
b_E ≡ 1 (mod 3) and parity π_E, with **π_E ⊕ π_W = 0**. Slot values are (v ⊕ π_X, σ ⊕ π_X,
P + a_X). The gate computes g = NAND, spacer NAND of the slot spacers, and P_g = max slot P + 1.
E carries (g ⊕ π_E, σ_g ⊕ π_E, P_g + b_E).

The CROSS tile must be a drop-in replacement for the two wires it crosses. Its horizontal path is
even and its vertical path odd, like WIRE_WE and WIRE_SN. Only the latencies are free.

## The scheme

**Every NAND input carries spacer 0 and the intended value.** Then (R) holds at every NAND,
whatever the timing: the late input has spacer 0, and on a tie both do. The inverter of
`compose_inv.md` makes this possible. After every gate g comes inv = NAND(g', k): g' is the even
wire from g (value g, spacer 1), k a constant-1 chain with spacer 0 that arrives no earlier. inv
has spacer 1 and value ¬g. An odd path from inv carries g with spacer 0. **So the only timing
condition in the whole layout is "k no earlier than g'" at each inverter.** Depth doubles; m gates
become 2m NAND tiles.

**Rows.** Signal s owns the bus on row 2s + 1. Inputs come first, then gates in topological
order, so gate j has row G_j = 2(n + j) + 1. Even rows never carry a bus. G_j is both the row of
gate j's NAND and inverter and the row of its bus.

**Columns.** Gate j owns the columns 5j + t, t = 0..4. Write (a, b) for its operands. b is the one
with the larger signal id, so it tends to be the later one: `tiles_gate` puts the late input on
S. The cell contents are:

| t | rows below G_j | row G_j |
| --- | --- | --- |
| 0 | tap of a's bus at row 2a+1: FANOUT (TURN_WN at a's last tap); above it, up to G_j − 1: CROSS where a bus is active, else WIRE_SN | TURN_SE (a-branch → E) |
| 1 | buses pass (WIRE_WE) | a-branch fixer: PAR_H if π_W ⊕ π_S = 1, else WIRE_WE |
| 2 | the same for b, from row 2b+1 | NAND (W = a, S = b) |
| 3 | constant column: WIRE_SN from row −M_j up to G_j − 1, CROSS where a bus is active | inverter = NAND (W = g' from the NAND, S = constant) |
| 4 | buses pass | bus fixer: PAR_H if π_E ⊕ π_S = 1, else WIRE_WE; gate j's bus starts here |

- **Bus of s.** It occupies row 2s + 1 from start(s) to end(s). start(s) is column 0 for an
  input (its source sits at the W port of (0, 2s + 1)) and 5j + 4 for gate j. end(s) is the
  largest tap column of s (5j for operand a, 5j + 2 for b), or the last column 5m − 1 if s is an
  output. An unused input has no bus. An unused gate's bus is its fixer cell, with a sink at E.
  A bus cell is WIRE_WE, FANOUT or TURN_WN at a tap, or CROSS where a vertical passes.
- **Constant column.** It holds a frozen source at the S port of (5j + 3, −M_j). The rows below
  row 0 form a bottom margin; it holds nothing but constant columns.
- **Readout.** It is the E port of (5m − 1, 2s + 1) for every output s.

**Why it is consistent.**

- A column has at most one vertical (t = 0, 2 or 3), so verticals never meet each other.
- Earlier gates have lower rows, so a vertical of gate j crosses only bus rows below G_j: input
  buses and the buses of gates j' < j. The crossing happens exactly where such a bus is still
  active.
- Row G_j west of column 5j is empty: no earlier vertical reaches it, and the bus of j starts at
  5j + 4.
- The constant columns never meet each other or a branch.
- So a bus meets a vertical only at a crossing, the grid is planar except for CROSS cells, and
  signals only move E and N. The grid is acyclic.

## Parity and spacer (closed form)

A branch runs from row 2s + 1 to G_j, both odd. The cells strictly between are rows
2s + 2 .. G_j − 1, an **odd** number. Each is WIRE_SN or CROSS, each of parity 1, so the vertical
part of every branch has parity 1. Taps and turns are even.

| path | parity |
| --- | --- |
| inverter gate → NAND slot of a consumer, via S | π_E ⊕ f_bus ⊕ 1 ⊕ π_S |
| inverter gate → NAND slot, via W | π_E ⊕ f_bus ⊕ 1 ⊕ f_a ⊕ π_W |

- **Fixers.** f_bus = π_E ⊕ π_S and f_a = π_W ⊕ π_S make both paths odd. Then every consumer
  slot sees value g with spacer 0.
- **Input source.** The source of input s reaches every slot with parity 1 ⊕ π_S. So its
  (value, spacer) is (x_s ⊕ 1 ⊕ π_S, 1 ⊕ π_S), and one source serves every slot it feeds.
- **Constant source.** The constant of gate j passes G_j + M_j cells of parity 1. Its source has
  (value, spacer) = (1 ⊕ q, q) with q = (G_j + M_j + π_S) mod 2, so the inverter's S slot sees
  (1, 0).
- **Readout polarity.** The bus itself carries ¬g ⊕ π_S, so the readout polarity is 1 ⊕ π_S.
- **NAND to inverter.** The path is NAND E → inverter W, adjacent cells, with parity
  π_E ⊕ π_W = 0. So g' is even (value g, spacer 1), as the inverter lemma needs.

## Arrival bookkeeping (closed form, no recursion over depth)

**Potential bound.** Let

    Phi(W port of (i, r)) = H i + V r,     Phi(S port of (i, r)) = H i + V r + D

with

    V = max(15, x_v)
    D = max(0, 18 − V)                       (TURN_WN, FANOUT W→N)
    H = max(15, x_h, p, 15 + D, a_W + 1 + b_E, a_S + 1 + b_E + D, a_W + 15 + b_E)

**Claim.** Every port that carries a signal (not a constant column) has P ≤ Phi + 1.

The proof is by induction over cells in signal order:

- Every path latency is at most the potential step it spans: W→E ≤ H, S→N ≤ V, W→N ≤ V + D,
  S→E ≤ H − D.
- A NAND output is max over slots + 1 + b_E, so it obeys the same bound.
- A source at the W port of (0, r) has P = 1 ≤ Phi + 1.
- The inverter is the special case. Its output is P_k + a_S + 1 + b_E (see below), and
  P_k + a_S ≤ Phi_W + 1 + a_W + 14. So it stays below Phi(E) + 1 because H ≥ a_W + 15 + b_E.

**Margin.** Let X_j be the number of active buses below G_j in column 5j + 3, i.e. the crossings
of the constant column. The constant arrives at the inverter's S port at

    P_k(j) = 1 + 15 (M_j + G_j − X_j) + x_v X_j

and M_j is the smallest M ≥ 0 with

    P_k(j) + a_S ≥ H (5j + 3) + V G_j + 1 + a_W,     i.e.
    M_j = ceil( (H(5j+3) + V G_j + a_W − a_S − 15 (G_j − X_j) − x_v X_j) / 15 ).

(M_j ≥ 1 always, since H(5j + 3) > a_S.) Then P_k + a_S ≥ P(g') + a_W, by the potential bound
on g'. So the constant arrives no earlier than g' at slot level, and (R) holds at the inverter.

**Corollary (exact arrivals).**

- Since k is the late input, every inverter output arrives at exactly P_k(j) + a_S + 1 + b_E.
  That is a closed form in j, n, M_j and X_j.
- A bus therefore has an exact closed-form arrival at every column: its start value plus the sum
  of the latencies of the bus cells passed. That sum is a count of crossings, fan-outs and
  fixers.
- So does every slot.
- The checker asserts this exactness at every inverter (`exact_viol`). The margin could be
  computed from these exact arrivals instead of the bound, which would make it smaller. The
  bound was kept because it is simpler to argue.

**Area.**

- The grid is 5m columns by 2(n + m) + max M_j rows.
- M_j ≤ (5H m + 2V(n + m))/15 + O(1) = O(n + m), so the area is O(m (n + m)) cells. A cell
  holds a constant number of islands.
- Most cells are WIRE_SN of the constant columns: the constant must be as long as the arrival of
  g', which is O(H m + V(n + m)) hops. This is the O(size × depth) cost noted in
  `compose_inv.md`, here O(size²).
- The clock needs ceil(max P / 3) + O(1) cycles, max P ≤ H · 5m + V · 2(n + m) + O(H). That is a
  closed form, so the field sequence is logspace too.

## Logspace

The procedure writes cells in the order (i, r), row-major over the bounding box. For one cell it
needs only these counters, each of O(log(n + m)) bits:

- **i, r, j = ⌊i/5⌋ and t = i mod 5.** The operands of gate j are read from the input tape.
- **end(s).** A loop over all gates j′ with one running maximum.
- **"Is a bus active at (i, r)?"** It is s = (r − 1)/2, with start(s) ≤ i ≤ end(s).
- **X_j.** A loop over r′ < G_j, with the bus test inside. Nested loops are fine: each is a
  counter.
- **M_j, q and the source values.** Arithmetic on O(log)-bit numbers: H, V, D and the
  catalogue latencies are constants.
- **Island numbering.** For the island-level output, the island index of a cell's islands is a
  prefix count of the islands in earlier cells. That is a loop over cells with an adder.
- **No recursion over circuit depth.** There is no longest path and no gate evaluation. The only
  timing condition is met by the potential bound, which is a closed form. The spacers are closed
  forms by parity.

`Layout.cell(i, r)` in `layout.py` is written that way. A per-instance memo of end, X and M_j saves
time only; the grid is produced by calling `cell` for every (i, r).

## Checker (independent of the formulas)

`check()` reads only these things:

- the grid;
- the sources and sinks;
- the tile semantics of the catalogue;
- the circuit, for the CVP values (`cvp_eval`, a plain loop).

It verifies:

1. **Structure.** Every input port has exactly one driver (a neighbour's output or a source).
   Every output port has exactly one consumer (a neighbour's input or a declared sink). All cells
   are evaluated, so there is no cycle and no gap.
2. **Ports.** Every port has P ≡ 1 (mod 3), i.e. class A at a consistent phase.
3. **(R) at every NAND tile.** The late slot has spacer 0; on a tie, at least one slot does.
   Every gate has spacer 1.
4. **Slot contents.**
   - At every circuit NAND, the slots carry the CVP values of its operands with spacer 0.
   - At every inverter, W carries (g_j, spacer 1) and S carries (1, spacer 0).
   - The inverter's S slot arrives no earlier than W.
5. **Arrivals.** At every inverter's W port, P ≤ Phi + 1. The inverter's S-port and output
   arrivals equal the closed forms.
6. **Outputs.** Readout value ⊕ polarity equals the CVP value, for every output.
7. **Counts.** NAND tiles = m, inverter tiles = m, circuits run = requested.

## Results (from `layout-2026-12-08.txt`)

Every row passes all checks of the list above.

**Hand-written circuits**, every input assignment. Each is run against three catalogues:
default; π_W = π_E = 1; π_S = 1 (which uses both PAR_H fixers).

| circuit | n, m | outputs | grid (columns × rows) | margin rows | non-empty cells | min inverter lateness |
| --- | --- | --- | --- | ---: | ---: | ---: |
| XOR, 4 NANDs, shared n | 2, 4 | a ⊕ b | 20 × 67 | 55 | 225 (12 CROSS) | 96 hops |
| half adder | 2, 5 | sum, carry | 25 × 84 | 70 | 337 | 96 hops |
| majority, 6 NANDs | 3, 6 | maj(a, b, c) | 30 × 104 | 86 | 476 | 105 hops |

**Random circuits.**

- **Setup.** 2000 seeds with n = 2..6 and m = 5..50, biased towards recent operands (deep
  circuits). Each seed draws random input bits and its own random admissible placeholder
  catalogue: a_W, a_S, b_E ∈ [4, 40] ≡ 1 (mod 3), π_W = π_E and π_S random, CROSS latencies in
  [12, 36], PAR_H in [12, 30].
- **Result.** All 2000 pass, and 54780 of 54780 NAND gates were checked (plus as many
  inverters). The minimum inverter lateness is 33 hops (≥ 0 needed), so the potential bound is
  loose, as intended.
- **Largest grid.** It is 250 × 1720 cells (n 2, m 50), with 46314 non-empty cells, of which
  43947 are WIRE_SN of the constant columns. Max P is 25876 hops (≈ 8600 cycles).
- **The S-late convention of `tiles_gate`** is broken at 6767 of 54780 NANDs with the
  "larger id on S" rule, and at 6948 with the naive orientation (every 4th seed). The logic does
  not need S late; see "What remains".

**Mutations** (200 random circuits each, random catalogues). Each must be detected; all are.

| mutation | detected |
| --- | --- |
| margin 0 at the last inverter (constant early) | 200 of 200, as an (R) violation or the inverter's constant early |
| layout built correctly, checked with CROSS S→N parity flipped | 200 of 200 |
| π_E ⊕ π_S = 1 and one bus fixer dropped | 200 of 200 |
| one input source spacer flipped | 200 of 200 |

The last one is caught by the slot invariant "spacer 0 at every NAND input". (R) itself may still
hold when that input is early.

**Growth** (default catalogue, chain gate j = NAND(s_{j−1}, s_{j−2})).

| m | grid | non-empty cells | margin rows | max P (hops) |
| ---: | --- | ---: | ---: | ---: |
| 5 | 25 × 84 | 309 | 70 | 1297 |
| 10 | 50 × 169 | 1044 | 145 | 2572 |
| 20 | 100 × 340 | 3796 | 296 | 5137 |
| 40 | 200 × 681 | 14418 | 597 | 10252 |
| 80 | 400 × 1364 | 56144 | 1200 | 20497 |

- Margin and max P grow linearly in m, and the non-empty cells quadratically, as derived.
- About 98 % of the cells are constant-column wire.

**Instantiation with the real tiles.**

- The five real tile types of `tiles.catalogue()` have exactly the latencies and parities of the
  abstract table.
- **XOR layout.** It has 225 cells: 205 real, plus 8 NAND and 12 CROSS placeholders. Snapped with
  the real tiles, it gives 3152 islands. The placeholder cells are left empty, and a frozen
  source is placed where they would drive.
- **Per real cell**, the island hop count and NOT-parity port to port equal the abstract table:
  208 paths in 205 cells.
- **Cross-cell clearance** is 1.732, the value of `tiles.md`.
- **Trace certificate** (float, all-zero start as in `tiles.py`) of the largest real-only patch
  around gate 0's operand branches:
  - 10 cells: two fan-outs, a turn S→E, wires in both directions;
  - 173 islands, 3 frozen sources;
  - window +0.0480, 0/8 wrong;
  - tightest islands: the fan-out branch islands f6.
- **No gate and no crossing is instantiated**, so no complete circuit is certified at island
  level.

## What remains to plug in real tiles

- **NAND / inverter tile** (`tiles_gate.py`, in progress).
  - It must meet: ports W, S → E; a_X ≡ b_E ≡ 1 (mod 3); π_E ⊕ π_W = 0.
  - Its certificate must hold when **both** slots carry spacer 0. In this scheme the S input is
    not always the later one (counts above), whereas the `tiles_gate` docstring certifies with
    S late.
    - Option 1: certify the tile in the memoryless form (`certify_local`), which does not depend
      on the order.
    - Option 2: delay the S operand. That would be a vertical delay tile (none exists), or a
      closed-form padding of the operand's bus with DELAY_WE cells before the tap.
  - The inverter needs the constant from S and late. That is exactly the `tiles_gate` convention
    (a stack of S→N wire tiles); here the stack is the constant column with its bottom margin.
  - **Mismatch with the tile as built so far.** `tiles_gate.md` (read at 21:00, not edited
    here) reports a NAND tile with these properties:
    - the output is on port **N**, not E, with gate → port 10 hops and parity **1**;
    - W → slot takes 7 hops, parity 0;
    - S → slot takes 13 hops, parity 0.

    So π_out ⊕ π_W = 1, and the output edge differs from the interface assumed here. The layout
    adapts with a local change of gate j's cells:
    - NAND N → WIRE_SN (odd) → TURN_SE → inverter W gives g' parity 1 ⊕ 1 ⊕ 0 = 0 (even);
    - the inverter's output, also on N, needs the same detour onto its bus row.

    This costs one or two more rows per gate (G_j changes from 2(n + j) + 1 to a stride of 4
    rows) and changes the parity formulas only by constants. **Not implemented.** Until then the
    abstract NAND placeholder is not that tile.
- **CROSS tile** (`tiles_cross.*`). It must be W→E even and S→N odd, with latencies ≡ 0 (mod 3).
  The latencies may be anything else: H and V absorb them.
- **PAR_H** (a W→E NOT tile). It is needed only if π_W ≠ π_S (a-branch fixer) or
  π_E ≠ π_S (bus fixer). If the NAND tile is built with π_W = π_S = π_E, the layout uses no
  parity tile at all.
- **Physical side, not addressed here.**
  - Tile thresholds per type: the certificates in `tiles.py` synthesise hc per design.
  - The memoryless tile certificate.
  - The far field of an O((n + m)²)-cell layout: the wire-pitch lemma needs the measured κ and b
    on these layouts.
  - Bus rows are 2 cells (27 lattice units) apart and vertical columns 1 cell apart.

## Reproduce

```
cd theory
python layout.py tests inst cert     # about 15 min; writes layout-2026-12-08.txt
python layout.py tests               # abstract layout + checker only
python layout.py inst                # instantiation check only (about 10 s; add cert: +70 s)
```

## Limits and cuts

- **Abstract only for gates and crossings.** No complete circuit can be instantiated at island
  level yet: every circuit needs NAND tiles, and almost every circuit needs crossings.
- **Instantiation stops at the skeleton.** The real cells are snapped, and their hops and
  parities are compared with the abstract table. One small real-only region is certified.
- **The margin bound is loose.** Measured inverter lateness is shown above. The exact closed
  form (corollary) would shrink the margins; it was not implemented as the margin rule.
- **The orientation rule is a heuristic.** "Larger signal id on S" does not guarantee S late
  (counts above). The logic does not need it; only the `tiles_gate` certificate convention does.
- **The start state is the spacer state of `compose_sched`.** It is structural: source spacer
  ⊕ path parity. The island-level region certified here contains no gate. It uses the all-zero
  start of `tiles.py`, which is safe for pure wires only.

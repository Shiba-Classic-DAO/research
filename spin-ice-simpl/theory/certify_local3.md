# Theorem 4 for the catalogue: fixed thresholds, collars, arrival offsets, far field

Code: `certify_local3.py`. Output: `certify-local3-2026-12-09.txt`. This continues
`certify_local2.md` (the check LC(k, r), theorems 1 to 4, port conditions P1 to P5). It closes,
for the existing catalogue, the four conditions that `certify_local2.md` left open:

- one threshold per tile island;
- the collar condition P3;
- the arrival offsets of two-input tiles;
- the far-field hypothesis (H_far).

It imports `tiles.py`, `tiles_cross.py`, `tiles_gate.py` and `certify_local2.py` and changes
none of them.

Reproduce, from `theory/` (about 6 minutes on a shared machine):

    python certify_local3.py            # everything, writes certify-local3-2026-12-09.txt
    python certify_local3.py contract   # contracts and collar report only (about 30 s)
    python certify_local3.py quick      # wire W->E and the NAND tile only, no file (about 1 min)

Setting as before: point dipoles, classes A, B, C at 0, 60 and 120 degrees, the six-step clock,
α = 0.03, E = 1, R = 1.4, cell S = 5L = 13.66, tracks at 2L, every port island in class A.
LC is run at r = 3, at shift D = 3 (tile-relative), with exact integer bounds for the near part.
The far part enters as a budget Φ.

**Catalogue (16 tile types):**

- wire W→E, E→W, S→N, N→S;
- turn W→N, W→S, S→E;
- delay W→E (+1 macro);
- fan-out W→E,N;
- parity W→E, E→W, S→N, N→S;
- NAND tile (W early, S late, output N);
- constant source "one" and "zero".

The inverter is not a separate type. It is the NAND tile with a column of n_k − 1 wires S→N and a
constant tile under its S port.

## 0. What is closed

| open condition (`certify_local2.md`) | status here |
| --- | --- |
| one fixed threshold per tile island | **closed** for every island of the 16 types, over every legal context class under rules A0 to A4 (section 3). A4 (circuit inputs enter through a straight wire tile) is needed: a source directly at a NAND port is not a certified context |
| collar condition P3 | **replaced** by P3′: collar types plus the adjacency rules A0 to A4. Every junction type was certified once (section 2) |
| arrival offsets of two-input tiles | **closed**: offsets −6 to +24 certified; the configuration sets are equal from +6 on; a plateau argument covers every larger offset (section 4) |
| port contract for layout2 | `CONTRACT`, `KEEP_CLEAR`, `INVERTER` in `certify_local3.py`, importable (about 1 s, module imports only; section 5) |
| far field (H_far) | **holds** for every island of every legal layout of these tiles on the 5L grid, with the fixed thresholds. Thinnest: the NAND reader, +0.0006 (section 7) |

The fixed thresholds were tested on two hold-out designs that were not used to fit them: the
snapped full NAND of `tiles_gate.py` and the 3 × 3 composition of `tiles.py`. Both pass with the
own far sum and with the far bound. All four controls fail.

## 1. The contexts

An island's LC result depends only on its patch N(k, 3), the labels of the patch and its boundary
(σ, P − P(k), start value), and the far part. So a fixed threshold is valid in every layout if
every patch that can occur in a legal layout is congruent to a patch that was certified. Congruent
means: the same relative geometry, classes, functions, input structure and labels, compared with
`sig3`.

The script runs 123 context builds (r = 3, D = 3): 117 certified, of which 112 are filed into
the thresholds (the 4 open-output builds of parity W→E/E→W are not filed, rule A3, and the
δ = −9 build is a control); 6 more are rejected before certification. Each build is a tile at cell (1, 1) with
neighbours. Every island of every non-spectator tile in the build is filed under its pair (tile
type, local island name). The builds:

- **harness**: straight wires on every port side, spectator wires elsewhere. For one-input tiles,
  both input spacers σ_in ∈ {0, 1}. For the const tiles, both spacers at the N port.
- **junction**: one context per non-standard facing collar type (section 2) and per allowed
  spacer. The neighbour is a representative tile of that collar type.
- **open output**: an output port with nothing behind it (the read-out end of a circuit), both
  spacers.
- **NAND offsets**: δ = P(S port) − P(W port) from −6 to +24 (section 4).

Spacers are structural (`assign_spacers`): seeds walk back to the source, and the rest is
propagated forward. A build whose seeds contradict the port contract is rejected before
certification. There are six such builds: a spacer that the downstream NAND's late slot forbids.
A build where (S) fails is not filed. That happened in no filed context: every filed build has
(S) consistent, 0 structural-σ disagreements and 0 local L1 failures.

## 2. Collars (P3′) and the adjacency rules

**Collar.** The collar of tile T at edge e is the set of T's islands within r = 3 of e. Its
signature records, for each island, the position relative to the edge's port point, the class,
the function, and the hop index along the port chain. Two facts make collars sufficient:

- Patches have radius 3. So a patch of an island of T contains islands of a neighbour only inside
  the neighbour's collar at the shared edge.
- The boundary labels of those islands are fixed by their hop index and the port spacer.

**Measured on the catalogue** (`collar_report`, asserted against `CONTRACT`/`KEEP_CLEAR`):

- **Input collars: standard everywhere except the NAND's S port** (4 islands instead of 3).
- **Output collars: non-standard at seven ports.** These are:
  - parity E→W at W (11 islands);
  - parity W→E at E (8);
  - parity N→S at S (4);
  - turn W→N and fan-out at N (one 5-island type);
  - parity S→N and NAND at N (one 4-island type).
- **Non-port edges with islands within r:**
  - parity W→E at S and at N (closest 0.37 and 0.23 from the edge);
  - parity E→W at S and at N (2.60 and 0.37);
  - const at S (the frozen island sits on the edge).

  Every other tile keeps every non-port edge clear by at least r.
- **Corner squares (3 × 3) with islands:** only parity W→E (SE: w34 to w38) and parity E→W (NW:
  w28 to w32). No other catalogue island lies within r of two edges.

**Rules for a legal layout** (layout obligations, exported as `KEEP_CLEAR` and
`CONTRACT[..]["open_output"]`):

- **(A0, P2)** Every port faces the matching port: an output faces an input of the same edge pair.
  A non-port edge faces a non-port edge or an empty cell.
- **(A1)** A non-port edge with a nonempty collar faces an empty collar. These edges are parity
  W→E N/S, parity E→W N/S and const S.

  Consequences:
  - Two parity W→E/E→W tiles are never stacked vertically.
  - A parity W→E/E→W tile never has a tile with an N or S port directly above or below it, since
    every port edge has a nonempty collar.
  - Nothing with an N collar sits under a const tile.
- **(A2)** The SE corner square of a parity W→E and the NW corner square of a parity E→W never
  face each other diagonally.
- **(A3)** The output of parity W→E and parity E→W is never left open. A circuit output is read
  through another tile. Measured: an open end would cut their Φ_tol to 0.0088 at the port island.
  Every other tile may end a circuit with an open output; those contexts are in the intersection.
- **(A4)** Every circuit input enters through a straight wire tile whose far input port holds the
  frozen source (the certified feeding configuration). A source directly at a NAND port is not
  a certified context (section 2, hold-out coverage).

**Why single-edge variation suffices.** Under A1 and A2, a patch meets at most one neighbour cell,
across one edge. Only parity corner-square islands are within r of two edges, and A1 empties the
second of those edges. A context that varies one edge at a time, with standard collars elsewhere,
therefore covers every patch. Both sides of a junction are certified in the same build: the
upstream tile's islands near the edge, and the downstream tile's.

**Junction types certified** (one representative per collar type, both spacers where the contract
allows):

- upstream parity W→E into W ports;
- upstream parity E→W into E ports;
- upstream parity N→S into N ports;
- upstream turn W→N type and upstream parity S→N/NAND type into S ports;
- downstream NAND (S collar) after every tile with an N output (wire S→N, turn W→N, fan-out,
  parity S→N, NAND, const);
- NAND → NAND (the inverter-to-x connection);
- const → NAND (the inverter with n_k = 1).

**Coverage measured on the hold-outs (patch congruence, `sig3`):**

- Snapped full NAND (279 islands): **249/249 source-free patches are congruent to a certified
  context.** 13/25 absolute patches match. The 12 unmatched absolute patches are the first islands
  of u and v next to the circuit inputs a, b, c, d, which sit directly at the NAND ports. No
  context has a source directly at a NAND S port. Those islands pass the fixed-threshold check
  anyway, but they are covered only by the direct certificate of this design.
- 3 × 3 composition of `tiles.py`: **133/133 source-free and 15/15 absolute patches congruent.**

`certify_local2.signature` names functions by `__name__`, and every gate function of
`certify_gates` is a lambda (`'<lambda>'`). So it cannot tell NOT from ID, and its `str` sort
separates −0.0 from 0.0. `sig3` fixes both. The 106/148 congruence count in `certify_local2.md`
may therefore be off in both directions.

## 3. One fixed threshold per tile island (P5)

For every pair (type, island), hc is the midpoint of the intersection of all its certified
threshold intervals (`lower` < hc < `upper`, exact integers), with hc > 0. The far budget this
fixed hc tolerates in every context is

    Φ_tol(k) = min(hc − max lower, min upper − hc).

No intersection is empty. No filed context has an L1 failure. The full table of all 326 tile
islands (hc, interval, Φ_tol, Φ_far, number of contexts) is at the end of the output file.

| tile | islands | contexts per island | min Φ_tol (island) | min interval width | Φ_far at that island |
| --- | ---: | ---: | --- | ---: | ---: |
| NAND | 31 | 23 | 0.012907 (r, the reader; hc 1.068499) | 0.025814 | 0.012311 |
| wire W→E | 15 | 70 | 0.021316 (w14) | 0.042632 | 0.011592 |
| wire E→W | 15 | 20 | 0.021316 (w14) | 0.042632 | 0.010819 |
| wire S→N | 15 | 68 | 0.016023 (w14) | 0.032046 | 0.010135 |
| wire N→S | 15 | 26 | 0.016023 (w14) | 0.032046 | 0.008118 |
| turn W→N | 18 | 14 | 0.024086 (w14) | 0.048172 | 0.009875 |
| turn W→S | 12 | 6 | 0.016023 (w11) | 0.032046 | 0.009257 |
| turn S→E | 15 | 8 | 0.021316 (w14) | 0.042632 | 0.011388 |
| delay W→E | 18 | 6 | 0.021316 (w17) | 0.042632 | 0.011735 |
| fan-out W→E,N | 25 | 9 | 0.021316 (w14) | 0.042632 | 0.012127 |
| parity W→E | 42 | 17 | 0.025614 (w1) | 0.051227 | 0.011854 |
| parity E→W | 39 | 8 | 0.024694 (w21) | 0.049388 | 0.010325 |
| parity S→N | 18 | 16 | 0.016023 (w17) | 0.032046 | 0.010564 |
| parity N→S | 18 | 10 | 0.016023 (w17) | 0.032046 | 0.008547 |
| const one / zero | 15 + frozen | 5 | 0.016023 (w14) | 0.032046 | 0.010104 |

The context that binds each minimum was not identified per island. The NAND minimum is the
reader, which pays for the waived 1.414 pair (`tiles_gate.md`).

## 4. Arrival offsets of the NAND tile (P2)

**Why only multiples of 3.** Every port island is class A, so by Lemma A of `certify_local2.md`
P(port) ≡ 1 (mod 3) and δ = P(S port) − P(W port) ≡ 0 (mod 3).

**Contract.** δ ≥ −6, i.e. P(S slot) ≥ P(W slot), so the S input is the late one under (R).

**Certified.** δ = −6, −3, 0, +3, …, +24, with the δ > 0 cases built by extra S macros outside
the cell and δ < 0 by extra W macros. The exact configuration sets of the 31 tile islands:

- They change between −6, −3, 0, +3 and +6, in 4, 2, 6 and 3 islands around the gate and the
  entry macros.
- They are **equal for every δ from +6 to +24**.
- Every offset from −6 to +24 is in the intersection that defines hc.

**Every larger offset (argued, with a computed threshold).** Split the islands of a patch and its
boundary into the early cone (fed by W only) and the late cone (fed by S, including the gate and
everything after it). For δ ≥ −6 the gate is late-driven, so its arrival moves with S.

- Patches with only one cone keep all their relative labels when δ grows, so their configuration
  set is fixed (Theorem 2 of `certify_local2.md`, applied to that cone).
- 14 patches see both cones. In each of them, once

      δ ≥ δ*(k) = max P(early) − min P(late) + 3,

  there is a whole cycle in which every early-cone island is final and every late-cone island
  shows its spacer. Raising δ by 3 inserts one more copy of exactly this cycle, whose
  configurations already occur. So Conf(δ + 3) = Conf(δ).
- The script computes max δ*(k) = **10** (at ml2). The measured sets are equal from +6 on, and
  +12 to +24 lie inside the plateau regime. **All δ ≥ −6 are covered.**

**The inverter inherits this.** n_k = max(1, ⌈(P(W) − 7)/15⌉) gives δ = 1 + 15 n_k − P(W port),
which is ≡ 0 (mod 3) and ≥ −6. A constant late input is one value of the enumerated S boundary
bit. The const tile itself is certified with both port spacers. The contexts with the NAND above
it (n_k = 1) and with a wire above it (n_k ≥ 2) are both certified.

**Control.** δ = −9 makes (S) fail at the gate: the late input carries spacer 1. That is a label
or contract rejection. The near window is still +0.0258; with the own far sum LC still fails on
the margin, and the fixed hc fails at 4 islands.

## 5. Port contract (importable: `from certify_local3 import CONTRACT, KEEP_CLEAR, INVERTER`)

Every port island is class A. Relative arrival is in hops (divide by 3 for cycles). For one-input
tiles σ_out = σ_in ⊕ parity, and both σ_in values are certified.

| tile | in → out | hops | parity | spacer | collars (non-standard) | layout rules |
| --- | --- | ---: | ---: | --- | --- | --- |
| wire W→E / E→W | W→E / E→W | 15 | 0 (copy) | free, both | – | – |
| wire S→N / N→S | S→N / N→S | 15 | 1 (NOT) | free, both | – | – |
| turn W→N | W→N | 18 | 0 | free | out N | – |
| turn W→S | W→S | 12 | 0 | free | – | – |
| turn S→E | S→E | 15 | 0 | free | – | – |
| delay W→E | W→E | 18 | 0 | free | – | – |
| fan-out | W→E / W→N | 15 / 18 | 0 / 0 | free | out N | – |
| parity W→E | W→E | 42 | 1 | free | out E | A1 (N, S), A2 (SE), A3 |
| parity E→W | E→W | 39 | 1 | free | out W | A1 (N, S), A2 (NW), A3 |
| parity S→N / N→S | S→N / N→S | 18 | 0 | free | out N / out S | – |
| NAND | W, S → N | W→N 18, S→N 24 | out = NAND(W, S) ⊕ 1 | σ(W) = 1, σ(S) = 0, σ(N) = 0 | in S, out N | δ = P(S) − P(W) ≥ −6; P(N) = P(S) + 24 |
| const one / zero | frozen at own S port → N | 15 (P(N) = 16) | value at N: 0 / 1 | σ(N) free, set by the reader | – | A1 (S) |
| inverter | NAND + (n_k − 1) wire S→N + const | W→N 18 | N port carries **W** (gate g = NOT W; NOT W appears after one further odd tile, e.g. a wire S→N) | as NAND | – | n_k = max(1, ⌈(P(W) − 7)/15⌉) |

Spacer constraints that the NAND imposes on its feeders are not extra rules. They are the parity
rule applied backwards. The six rejected builds of section 1 are exactly the feeders whose spacer
would put spacer 1 on the late slot.

## 6. Hold-out designs (not used to fit hc)

| design | islands | LC r = 3 (own thresholds) | fixed hc, own far sum | fixed hc, Φ_far | congruent patches |
| --- | ---: | --- | --- | --- | --- |
| snapped full NAND x = NAND(NAND(a,b), NAND(c,d)), n_k = 4 | 279 | pass; smallest near window +0.025814 (t33_r); (S), L1 clean | 274/274 pass, min slack +0.006190 (t32_r) | 274/274 pass, min slack +0.000596 (t33_r) | 249/249 source-free, 13/25 absolute |
| 3 × 3 composition of `tiles.py` | 151 | pass; +0.047902 (t11_f1) | 148/148, +0.015997 | 148/148, +0.009190 | 133/133, 15/15 |

## 7. Far field on the 5L grid (H_far)

**The bound Φ_far(k)** (`far_bound`). It is valid for every legal layout of catalogue tiles, with
frozen sources at any port. It sums Σ_{j ∉ N(k,3)} |J_kj| as follows:

- the own tile exactly;
- for every other cell within 8 rings, the worst catalogue tile allowed there. The four
  edge-adjacent cells are restricted by A0 and A1; the diagonal cells allow any tile;
- a frozen source of unknown class at every W and S port (Lemma 0: 2α/r³);
- beyond 8 rings, Lemma 0 with N_max = 44 islands per cell at distance ≥ (m − 1)·5L. That tail
  adds 0.00118.

The couplings inside 8 rings are binary64 values inflated by 10⁻⁶, not exact integer bounds.

**Result.** Φ_far ranges over 0.0070 to 0.0173. **(H_far) holds with the fixed thresholds for
every island of every type.** The slack Φ_tol − Φ_far by tile:

- NAND +0.0006 (the reader r);
- parity S→N +0.0055;
- wire S→N +0.0059;
- const +0.0059;
- turn W→S +0.0068;
- parity N→S +0.0075;
- wire N→S +0.0079;
- fan-out +0.0092;
- delay +0.0096;
- wire W→E +0.0097;
- turn S→E +0.0099;
- parity E→W +0.0099;
- wire E→W +0.0105;
- parity W→E +0.0115;
- turn W→N +0.0142.

Without the edge restriction (every catalogue tile allowed in every neighbour cell), the NAND
reader fails by 0.0010. That measurement came from an earlier run of this script, before the
restriction was added; it is not in the output file. So the verdict for the NAND depends on A0
and A1 being enforced.

**Against the wire-pitch lemma** of `farfield_wires.md` at P = 5L, κ = √3/2:

- The unrelated term is 0.0060·b.
- Measured chains per tile: NAND 4, fan-out 3, all others 1. A disk of diameter 5L meets at most
  4 cells, so b ≤ 16, which gives 0.096. That is above every Φ_tol.
- The lemma's pitch hypotheses ((A3)/(A4) of `farfield_wires.md`, not the layout rules here) also fail literally on this grid. Islands of different
  tiles come within 1.73 at junctions, and parity tiles run within 0.23 of a cell edge.
- So the lemma does not certify the tile grid. The direct cell bound does, and it needs none of
  the lemma's hypotheses (n0, κ, κ₀, b).

## 8. Controls (all fail)

| control | why it fails |
| --- | --- |
| NAND tile, reader moved by (0.2, 0) | LC with its own thresholds: near window −0.0185, with own far −0.0316 (t11_r); fixed hc fails at r |
| fan-out, branch island f0 moved 0.62 towards w8 | LC own: −0.0196 (t11_f1); fixed hc fails at w7, f0, f1 |
| parity W→E with a second parity W→E stacked on top (A1 broken) | closest cross-tile pair 1.157 (above P5's 0.7, below the 1.7 clearance); LC own −0.0144 (w13); fixed hc fails at w13 and at the upper tile's w30, w41 |
| NAND at offset −9 (outside the contract) | (S) fails at the gate (label rejection); LC own margin +0.0125 > 0 but (S) and L1 fail; fixed hc fails at 4 islands |

The three physical controls fail LC itself, not only the fixed thresholds.

## 9. What is proved, computed, argued, open

**Computed and asserted by the script:**

- the contract values (hops, parity) from the tile structure;
- the collar facts against `CONTRACT`/`KEEP_CLEAR`;
- (S) and L1 on every filed context;
- nonempty threshold intersections;
- exact LC near bounds;
- configuration-set stabilisation for δ = +6 to +24, and δ* = 10;
- the hold-out checks, and that the controls fail.

**Argued in this text, not machine-checked:**

- that single-edge variation plus A0 to A3 covers every patch of a legal layout. The hold-outs
  measure it: 382/382 source-free patches congruent;
- the plateau argument for δ > 24;
- that a frozen constant late input is a special case of the enumerated boundary.

**Still open:**

- **Absolute patches at circuit inputs.** These are a NAND with a source directly at its S (or W)
  port. They are certified only per design (12 unmatched islands in the full NAND, which pass).
  Either feed every circuit input through one wire tile (then the patches are congruent to the
  certified feeding contexts), or certify "source at NAND port" contexts. Recommended for layout2:
  the first option.
- **The NAND reader margin.** Φ_tol − Φ_far is +0.0006. It is thin, float with a 10⁻⁶ inflation,
  and it depends on A0/A1. An exact far bound, or the on-lattice weak-hop tile of
  `tiles_gate.md`, would widen it.
- **No crossing tile** (as in `tiles_cross.md`). So no planar circuit with crossings can yet be
  laid out from this catalogue.
- **Not checked:** no own simulation, `certify_strict` or flatspin run with the fixed hc. Noise η
  is not included. Boundary bits are treated as independent (conservative). Theorems 1 to 4 are
  written, not machine-checked.
- **Scope cut for the budget:** junction contexts use one representative per collar type and do
  not vary the representative's own other ports. Spectators are straight wires only. That is
  enough by the collar argument, but each collar type was certified with only its
  representative's own tile.

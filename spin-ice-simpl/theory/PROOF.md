# Predicting clocked artificial spin ice: membership in P and a conditional P-hardness reduction

**Draft, 9 December 2026. Not a proof of P-hardness.** This document assembles, in paper form,
what the files of `theory/` contain. Membership in P is proved. P-hardness is stated as a
**conditional theorem** (Theorem 0): it holds if the hypotheses H1 to H11 of section 6 hold. Several
of them are open, two of them are being worked on in parallel strands at the time of writing, and
none of the written proofs is machine-checked. Every step carries one of four labels:

- **PROVED**: a written proof exists in this repository (on paper, not machine-checked);
- **COMPUTED**: a finite check was run by a script, in the arithmetic named in section 5;
- **ARGUED**: a sketch or an argument in prose, not a complete proof and not a computation;
- **OPEN**: neither.

The model is point dipoles with the parallel-threshold ("budrikis") switching rule at zero
temperature. Nothing here says anything about micromagnetic islands, the Stoner–Wohlfarth astroid,
thermal switching or a fabricated sample.

All results were produced with Claude (Anthropic) in Claude Code, like the rest of this repository.
File references are relative to `theory/` unless stated otherwise.

---

## 1. Model and decision problem

### 1.1 Islands and couplings

**Definition 1.1 (array).** An array is a finite set of islands i = 1, …, N. Island i has

- a position p_i ∈ ℝ² (the instance gives rational coordinates, see Remark 1.6);
- a class c(i) ∈ {A, B, C} with unit axis u_A = (1, 0), u_B = (1/2, √3/2), u_C = (−1/2, √3/2)
  (0°, 60°, 120°, the orientations of kagome spin ice; `certify_gates.py:4`);
- a spin s_i ∈ {−1, +1} (value 1 ⇔ s_i = +1);
- a threshold hc_i > 0.

Some islands are **frozen**: they carry a threshold so large (hc = 50 in the code,
`asi_clock.py:36`, against fields of order 1) that they never flip. Frozen islands encode the
circuit inputs and the constant sources.

**Definition 1.2 (coupling).** For i ≠ j, with r = p_i − p_j and r̂ = r/|r|,

    J_ij = α [3 (u_i·r̂)(u_j·r̂) − u_i·u_j] / |r|³,       J_ii = 0.

J is symmetric. All pairs are coupled (no cut-off). The constants used throughout are the
rationals α = 3/100, E = 1, R = 7/5 (`certify_exact.py:12-13`).

**Lemma 1.3 (kernel bound; PROVED, `farfield.md` Lemma 0).** |J_ij| ≤ 2α/|r|³. The bracket
equals ½cos(a−b) + (3/2)cos(a+b−2t) for axis angles a, b and bond angle t.

### 1.2 Field and switching rule

**Definition 1.4 (switching rule).** Under an external field h ∈ ℝ², the field along the axis of
island i is

    F_i = h·u_i + Σ_j J_ij s_j.

Island i **may flip** if −s_i F_i > hc_i (strict). Under one field value, flips are applied one at
a time until no island may flip. The component of the field perpendicular to u_i is ignored
(parallel-threshold rule; flatspin's `switching='budrikis'`).

**Order of flips.** For membership in P (section 2) the order is fixed: flatspin's `max` rule
(flip the island with the largest excess −s_iF_i − hc_i; ties to the lower index). The
correctness statements of section 4 hold for **every sequential order** (one flip at a time,
any choice among the islands that may flip). Simultaneous flips are not covered.

### 1.3 The clock

**Definition 1.5 (clock).** A field step applies a field of magnitude E or R along the axis of one
class. One cycle is six field steps (`certify_gates.py:11`):

    1 reset B (−R u_B)   2 evaluate A (+E u_A)   3 reset C (−R u_C)
    4 evaluate B (+E u_B)  5 reset A (−R u_A)   6 evaluate C (+E u_C)

Since u_X·u_Y ∈ {1, ½, −½}, the external part h·u_i of every field is an exact rational
(E, ±E/2, R, ±R/2). The evaluation order A → B → C makes C the predecessor of A, A of B and B of C.

**Remark 1.6 (what is irrational).** Only J is irrational. The tile geometry is designed on the
lattice Z/2 + (√3/2)Z (`tiles.md:23-25`), whose coordinates are irrational. The exact checks of
section 5 are run on the **binary64 (dyadic) coordinates** that the scripts actually place
(`certify_exact.py:7-10`), which are rational. So the instance a reduction outputs has dyadic
coordinates, and the question of how far a translated copy of a tile may differ from the
certified one is a real step (H6 in section 6).

### 1.4 Design conventions used by every gadget

These are properties of the arrays the reduction produces, not of the model.

- **(D1) Predecessor reads.** Every computed island reads only islands of its predecessor class
  (C → A → B → C) or frozen islands. There are no same-class inputs (asserted in
  `certify_local.py`, `certify_local2.md:18-19`).
- **(D2) Ideal semantics.** At an evaluate step of class X, every non-frozen X island takes
  f_i(values of its inputs), with f_i ∈ {copy, NOT, NAND}. At a reset step of X, every non-frozen
  X island takes −1 (value 0). All other islands keep their values.
- **(D3) Evaluation index.** τ counts evaluate steps: A of cycle m has τ = 3m − 2, B has 3m − 1,
  C has 3m. The start values of C have τ = 0 (`certify_local.md:27`).
- **(D4) Memoryless evaluation.** When class X evaluates, its successor class was reset one step
  earlier, and X itself three steps earlier, and neither has been evaluated since. So the new
  values of X depend only on the values of the predecessor class (THEORY.md "Memoryless
  evaluation"). In particular, only the **start values of C** are ever read before being
  overwritten (`compose_sched.md:12-14`).

### 1.5 Start state

**Definition 1.7 (arrival, spacer, spacer state).**

- *Arrival.* A frozen island of class C, A, B has P = 0, 1, 2. A computed island has
  P = 1 + max P(inputs) (`certify_local2.md:26-27`).
- *Structural spacer σ.* Defined by induction over P (`certify_local2.md:43-63`): an input i of j is
  *late* if P(i) = P(j) − 1 and then shows σ_i at every pre-arrival index of j; other inputs are
  unknown (frozen constants show their constant); v_j = f_j(…) if this is the same for every
  completion of the unknown inputs, else ⊥. For C islands σ_j is the start value; for A and B,
  σ_j = v_j when j has a pre-arrival evaluation, otherwise undefined and never shown.
- *Condition (S).* Every computed island with a pre-arrival evaluation has a defined σ, and every
  C island with a pre-arrival evaluation has v_j equal to its start value.
- *Spacer state.* Every C island starts at σ, every A and B island at −1. Frozen islands start at
  their bit.

### 1.6 The decision problem

**Definition 1.8 (ASI-PRED).** Input: N; for every island its class, threshold and start spin;
the matrix (J_ij) given as rationals rounded to b bits, **rounded symmetrically**
(J_ij and J_ji receive the same value); a finite sequence of field steps (class, amplitude); an
island j. Question: is s_j = +1 after the last field step, under the `max` rule?

Remarks.

- The instance gives J, not only positions, because J is irrational (THEORY.md "The model").
  Symmetric rounding is needed: the energy argument of section 2 uses J_ij = J_ji.
- **Read-out convention.** The read-out island of the reduction is a class-A port island
  (section 3). Class A is reset in step 5 of every cycle. The field sequence of the reduction
  therefore **ends with the evaluate-A step** of the final cycle (steps 1 and 2 only), so that j
  shows the value of its last evaluation. The scripts read the value "after the last evaluation of
  its class" (`asi_clock.py:254-259`); the decision problem as stated in THEORY.md asks about the
  final state. Truncating the sequence closes that difference, because Theorem 3 holds after
  every field step.
- **Polarity.** In the layout of section 3 the bus of gate g carries ¬g (`layout2.md:150`,
  read-out polarity 1), so s_j = +1 ⇔ the output gate is 0. The reduction therefore maps an
  instance of the complement of NAND-CVP (P-complete, since P is closed under complement), or,
  alternatively, appends one wire S→N (odd) before the read-out port so that s_j = +1 ⇔ output 1
  (an open output of a non-parity tile is a certified context, `certify_local3.md` A3).
- **Bounded ratio.** The claim is restricted to instances where (max |J|, max field)/min hc is
  polynomially bounded. All instances of the reduction have constant ratio: |J| ≤ 2α, fields
  ≤ 7/5, frozen thresholds 50, and the thresholds of computed islands near E = 1 (for example
  1.000 to 1.075 for the const tile, `certify-local3-2026-12-09.txt` threshold table; the full
  range over all 326 tile islands was not extracted for this draft).

---

## 2. Membership in P

**Theorem 2.1 (PROVED; THEORY.md "In P (proof)").** ASI-PRED restricted to instances with
polynomially bounded ratio Σ_i|h·u_i| + Σ_{i,j}|J_ij| over min hc is in P, for the `max` rule and in
fact for any sequential rule computable in polynomial time per flip.

*Proof.* Fix a field h. Let E(s) = −Σ_i (h·u_i) s_i − ½ Σ_{i≠j} J_ij s_i s_j. Since J is symmetric
and J_ii = 0, flipping s_i changes E by ΔE = 2 s_i F_i. A flip is allowed only when
−s_iF_i > hc_i, so ΔE < −2hc_i ≤ −2 min hc. E takes values in [−M, M] with
M = Σ_i|h·u_i| + ½Σ_{i≠j}|J_ij|. Hence at most M/min hc flips occur under one field, and the
relaxation terminates. Each flip costs O(N) additions of b-bit numbers to update the fields and
O(N) comparisons to choose the next flip. Over a sequence of L field steps the total time is
polynomial in N, L, b and M/min hc. Frozen islands (hc = 50) are included in the count; they never
flip. ∎

*Remarks.* (1) Without the ratio bound the number of flips can be exponential, as for Hopfield
networks (Haken & Luby, cited at CITING level only in `literature/06`). (2) The rounding of J to b
bits must keep J symmetric; otherwise ΔE is not 2s_iF_i and the bound fails. (3) The proof does
not use the clock or any design convention.

---

## 3. The reduction from the circuit value problem

### 3.1 Source problem

**NAND-CVP.** Input: n bits x_0 … x_{n−1} and m gates in topological order, gate j = NAND(s, s′)
with s, s′ < n + j, unbounded fan-out, one gate marked as output. Question: is the output 1?

NAND-CVP is P-complete under logspace reductions: CVP is P-complete (Ladner 1975) and NAND is a
complete basis, by a local gate-by-gate substitution (NOT x = NAND(x, x)). Equal operands a = b are
allowed: the random-circuit generator of `layout2.py:154-155` can produce them and the layout
taps the same bus twice; how often they occurred in the 2000 runs was not counted. **Read level:** both CVP results are CITING
in `literature/06` (section 4); no paper was read in full. The layout of section 3.4 takes general
(non-planar) circuits and builds crossings in; it does not use planar CVP. THEORY.md
("P-hard (proof plan)") speaks of planar CVP with fan-out 2: that plan was superseded by
`layout.md` and `layout2.md`, which accept unbounded fan-out and route crossings explicitly.

### 3.2 Grid, tracks, ports

**Definition 3.1 (cell, macro, ports; `tiles.md` "Grid and ports").** A *macro* is three hops
X → X+1 → X+2 → X of unit length between consecutive classes, net length L = 1 + √3. A *cell* is a
square of side S = 5L ≈ 13.66. Each cell has a horizontal track y = 2L and a vertical track x = 2L
(local coordinates). A *port* sits where a track meets an edge: W (0, 2L), E (5L, 2L), S (2L, 0),
N (2L, 5L). Every port island is class A. Every port-to-port path inside a tile is a multiple of
three hops, so its latency is a whole number of cycles.

**Lemma 3.2 (arrival mod 3; PROVED, `certify_local2.md` Lemma A).** P(j) ≡ O(c(j)) (mod 3) with
O(C, A, B) = 0, 1, 2. In particular every port island has P ≡ 1 (mod 3), and the offset
δ = P(S port) − P(W port) of a two-input tile is ≡ 0 (mod 3).

**Lemma 3.3 (lattice parity; PROVED, `tiles_cross.md` §1).** Macros at even multiples of 30° are
copies and sum to points of Z[ω]·L; macros at odd multiples are NOT macros and sum to points of
iZ[ω]·L; the two lattices meet only in 0. Hence a horizontal W→E NOT wire must contain a westward
macro and spiral, and an S→N copy wire must contain a 30°+150° bump.

### 3.3 Tile catalogue and port contract

The catalogue of `certify_local3.md` (16 types) plus the crossing block. Hops are port to port,
parity 1 = NOT. Source of each row: the file named; the contract is exported by
`certify_local3.py` as `CONTRACT`, `KEEP_CLEAR`, `INVERTER`, `RULES` (`certify_local3.md` §5).

| tile | in → out | hops | parity | spacer rule | built in |
| --- | --- | ---: | ---: | --- | --- |
| wire W→E / E→W | W→E / E→W | 15 | 0 | σ_out = σ_in, both certified | `tiles.py` |
| wire S→N / N→S | S→N / N→S | 15 | 1 | σ_out = ¬σ_in | `tiles.py` |
| turn W→N | W→N | 18 | 0 | as wire | `tiles.py` |
| turn W→S | W→S | 12 | 0 | | `tiles.py` |
| turn S→E | S→E | 15 | 0 | | `tiles.py` |
| delay W→E (+1 macro) | W→E | 18 | 0 | | `tiles.py` |
| fan-out | W→E / W→N | 15 / 18 | 0 / 0 | | `tiles.py` |
| parity W→E / E→W (spiral) | W→E / E→W | 42 / 39 | 1 | | `tiles_cross.py` |
| parity S→N / N→S (bump) | S→N / N→S | 18 | 0 | | `tiles_cross.py` |
| NAND | W, S → N | W→N 18, S→N 24 | N = NAND(W, S) ⊕ 1 | σ(W) = 1, σ(S) = 0, σ(N) = 0; δ ≥ −6 | `tiles_gate.py` |
| const one / zero | frozen island at own S port → N | 15 (P(N) = 16) | value at N: 0 / 1 | σ(N) set by the reader | `tiles_gate.py` |
| **crossing block (2 × 2 cells)** | W→E, S→N | 54, 51 | 1, 1 | E port σ = 0, N port σ = 1 (measured) | `tiles_cross2.py` |

The crossing block is **not** in the fixed-threshold catalogue of `certify_local3.md`; see
section 4.7 and the placeholder there.

**The NAND tile (`tiles_gate.md`).** A class-C gate g with slots g ∓ (1, 0) in class B; a copy
reader in class A at g + d(60°), next to the late slot; early input W (7 hops to its slot, parity
0); late input S (13 hops, parity 0), whose last hop is the strong copy hop A → B (J = +0.0525)
from a source 1.414 from the reader (the one waived clearance pair per tile); output N (gate →
port 10 hops, parity 1). Port condition: P(S port) ≥ P(W port) − 6, i.e. δ ≥ −6.

**Definition 3.4 (port contract).** A port carries a triple (value v, spacer σ, arrival P). A tile
path of latency λ and parity π maps (v, σ, P) to (v ⊕ π, σ ⊕ π, P + λ). The NAND tile maps
(v_W, 1, P_W), (v_S, 0, P_S) with P_S ≥ P_W − 6 to (¬NAND(v_W, v_S), 0, P_S + 24).

**Definition 3.5 (adjacency rules A0–A4; `certify_local3.md` §2).**

- (A0) Every port faces the matching port (output faces input, same edge pair); a non-port edge
  faces a non-port edge or an empty cell.
- (A1) A non-port edge with a nonempty collar (islands within r = 3 of the edge) faces an empty
  collar: parity W→E N/S, parity E→W N/S, const S.
- (A2) The SE corner square of a parity W→E and the NW corner square of a parity E→W never face
  each other diagonally.
- (A3) The outputs of parity W→E and E→W are never left open.
- (A4) Every circuit input enters through a straight wire tile whose far input port holds the
  frozen source.

(These are not the hypotheses (A1)–(A4) of `farfield_wires.md`, which use the same labels for
something else; that lemma is not used in the proof chain, see section 4.8.)

### 3.4 Layout procedure (`layout2.md`, `layout2.py`)

Let a = min(operands), b = max(operands) of gate j (signal ids). Gate j owns columns c_j − 2 … c_j
and rows R_j − 2 … R_j + 2 with

    c_j = 3j + 2,    R_j = 2 + 6j,    bus row B(j) = R_j + 2.

- **Column c_j − 2:** if a is a gate, the a-branch: a tap on a's bus at row B(a) (fan-out, or
  turn W→N at the last tap), wire S→N up to R_j − 1, turn S→E at R_j.
- **Column c_j − 1:** wire W→E at R_j into the NAND's W port. If b is a gate, the b-branch: tap at
  B(b), wire S→N up to R_j − 3, turn S→E at R_j − 2.
- **Column c_j:** the constant column (const tile at the bottom, wires S→N above), the
  **retimer** NAND at R_j − 2 (W = b, S = constant), parity S→N at R_j − 1, **the NAND** at R_j,
  parity S→N at R_j + 1, turn S→E at R_j + 2.
- **Row B(j), from column c_j + 1:** the bus of j: wire W→E, fan-out or turn W→N at taps, CROSS
  where a vertical passes an active bus; it ends at its last tap, or at column 3m (read-out, E
  port) if j is the output; an unused gate's bus also runs to the east edge.
- **Inputs:** one local frozen source per use, each behind one straight wire (A4): W operands
  through wire W→E (source carries x_a), S operands through wire S→N (odd, so the source carries
  ¬x_b).

**Lemma 3.6 (planarity apart from CROSS, acyclicity; ARGUED, `layout2.md` "Planarity").** A column
holds at most one vertical; block rows (≡ 0, 1, 4, 5 mod 6) never coincide with bus rows (≡ 2 mod
6); a vertical meets a bus only where the bus is active, and there the cell is CROSS; signals move
only E and N.

**Lemma 3.7 (parity; ARGUED in closed form, `layout2.md` "Parity").** The bus of j carries
(¬g_j, 0). An a-branch crosses k_a = 6(j − a′) − 3 odd cells, so the NAND's W slot sees (g_a, 1).
A b-branch crosses k_b = 6(j − b′) − 5 odd cells, so the retimer's W slot sees (g_b, 1); the
retimer outputs (¬g_b, 1) at its gate, (g_b, 0) at its N port, and the copy passes it: the NAND's S
slot sees (g_b, 0). The constant column has N_j odd cells and its source value 1 ⊕ (N_j mod 2), so
the retimer's S slot sees (1, 0).

The stride 6 and the two parity S→N tiles per gate are forced: without the copy above the NAND,
R_j − R_a would have to be odd for every pair a < j, which three gates cannot satisfy
(`layout2.md:154-163`).

**Lemma 3.8 (timing; ARGUED in closed form, `layout2.md` "Timing").** With potentials
Φ_W(i, r) = H(i − 1) + V(r − 1), Φ_S = Φ_W + D and, for the real tiles and a CROSS of latencies
x_h, x_v ≤ 21, (H, V, D) = (23, 21, 8):

1. every signal port has P ≤ Φ + 1 (induction over cells in signal order, one constraint per
   tile path, `layout2.md:177-188`);
2. the constant column of gate j has N_j = max(R_j − 5, X_j + ⌈(t_j − 1 − x_v X_j)/15⌉) cells,
   X_j = number of active buses it crosses, and the constant arrives at
   P_k = 1 + 15(N_j − X_j) + x_v X_j ≥ t_j;
3. hence the retimer satisfies (R) and δ ≥ −6, and the NAND's S port arrives at P_k + 42 ≥ P(W port)
   − 6. Both bounds are closed forms; no actual arrival time is used.

**Lemma 3.9 (logspace; ARGUED, `layout2.md` "Logspace").** Every cell is a function of O(log m)-bit
counters: j = ⌊i/3⌋, the row residue mod 6, end(s) by one loop with a running maximum, "bus s
active at column i", X_j by a nested loop, and t_j, N_j, P_k by arithmetic with the catalogue
constants. There is no recursion over depth and no gate evaluation. The island-level output adds:
island numbering by a prefix count over cells; island coordinates = cell offset + a constant table
per tile; start values = the port spacer (a closed form by parity) propagated through the tile's
constant internal structure; J_ij to b = O(log N) bits from two coordinates (arithmetic on
O(log m)-bit numbers); the field sequence, a closed form in max P.

**Lemma 3.10 (size; ARGUED, measured).** The grid has 3m + 1 columns and 6m + O(m) rows (margin
about 7m rows), so O(m²) cells, at most 44 islands each (`certify_local3.md` §7): N = O(m²). The
clock needs max P/3 + O(1) = O(m) cycles. The instance has N² = O(m⁴) entries of O(log m) bits.
Measured growth: `layout2.md` "Growth" (linear margin and max P, quadratic cells, 98 % of the cells
constant-column wire).

**Status of the layout as built.** The layout uses a CROSS **placeholder** with W→E even and S→N
odd and free latencies (`layout2.md:96`). The real crossing block is W→E odd (54 hops), S→N odd (51
hops), 2 × 2 cells (`tiles_cross2.md:12`). So the procedure above is not yet the procedure with
real tiles.

> **[PLACEHOLDER: layout3.*, integration of the real crossing block, strand running in parallel;
> no file `layout3.*` is in the repository as of 9 December 2026.]**
> To be filled in: how the 2 × 2 block enters the grid (grid doubling or local padding), how its
> W→E parity is corrected (parity W→E tile, 42 hops, or a changed row arithmetic), the new
> constraints on (H, V, D), the adjacency of the block's four non-port edges (as certified, they
> border only straight wires parallel to the edge, `tiles_cross2.md:119-124`), the new area and
> clock bounds, and the checker results (random circuits, mutations, island-level snapping of a
> circuit with crossings such as XOR).

---

## 4. Correctness

**Theorem 0 (conditional P-hardness).** If hypotheses H1–H11 of section 6 hold, then ASI-PRED (in
the parallel-threshold model, classes at 0°, 60°, 120°, constant ratio of field and coupling to
threshold) is P-hard under logspace reductions; with Theorem 2.1 it is then P-complete.

*Proof structure.* The reduction is section 3. Correctness is the chain

    Lemma 3.2 (Lemma A) → condition (S) on the layout → Theorem 1 (ideal trace satisfies H1)
      → Theorem 2 (shift) → Theorem 3 (physical = ideal under LC and H_far)
      → Theorem 4 (composition from tile certificates)
      → its hypotheses discharged by certify_local3 (fixed thresholds, P3′ with A0–A4, offsets,
        H_far) and by the layout (A0–A4, port contract, δ ≥ −6, spacer start).

Rule (R), lemmas L1 and L2 and the inverter lemma (sections 4.1–4.2) are the **design rules**
that make (S) true on the layout. They are not separate steps of the chain: by
`certify_local2.md:102-111`, the late-input clause of (R) *is* (S), and the tie clause is caught by
the field conditions of the local certificate.

### 4.1 Rule (R), lemmas L1 and L2 (`compose_sched.md`)

**Definition 4.1 (rule (R)).** Start from the spacer state. At every NAND gate, the input that
arrives last must have spacer 0; on a tie, at least one input must have spacer 0.

**Lemma L1 (one change; ARGUED, superseded by Theorem 1).** Under (R), island i shows its spacer at
every evaluation before its arrival and its final value from then on. *Sketch*
(`compose_sched.md:50-58`): induction over P; for a gate with s early and t late, between the two
arrivals g = NAND(s_final, σ_t) = NAND(·, 0) = 1 = σ_g.

**Lemma L2 (no reader race; ARGUED, superseded).** Under (R) the race event "an input s of g falls
while g's reader still holds f_r(0)" cannot occur (`compose_sched.md:60-72`).

*Status.* L1 is reproved as Theorem 1 below, with the timing made explicit. L2 is not used in the
chain: the race it excludes shows up as a field condition of LC, which is computed per tile. The
sketches remain as the design intuition.

**Corollary 4.2 (gate set; PROVED as a remark, `compose_inv.md:10-14`).** Under (R), a wire of
parity π from a gate g carries (g ⊕ π, 1 ⊕ π). A gate-driven late input therefore arrives on an odd
wire, and a gate can only compute ¬s ∨ y. That set is not complete without the inverter.

### 4.2 Inverter and retimer (`compose_inv.md`, `layout2.md`)

**Lemma 4.3 (inverter / retimer; PROVED on the ideal traces, `compose_inv.md` "Lemma").** Let
inv = NAND(g′, k), g′ an even wire from gate g (value g, spacer 1), k a chain from an island frozen
at +1 with spacer 0 and P(k) ≥ P(g′). Then (1) (R) holds at inv; (2) inv has spacer 1 and value
¬g, and changes at most once; (3) an odd wire from inv carries (g, spacer 0), a legal late input.

Both properties of k are needed: with spacer 1, inv's spacer becomes 0 and (R) breaks
downstream; with k early, g′ is the late input with spacer 1 and the race of L2 occurs. The
controls in `compose_inv.md` (table) and `tiles_gate.md` (composition controls) show both.

In the layout the inverter is used as a **retimer**: it sits directly under the consumer's S port,
and its constant is sized from the potential at the consumer (Lemma 3.8). The output time of the
retimer is exact: P_k + aS + 1 + gO, set by the length of its constant column alone.

### 4.3 Labels and Theorem 1

**Theorem 1 (PROVED, `certify_local2.md` §2).** Let an array satisfy (D1)–(D4) and (S), and start in
the spacer state. Then for every input assignment the ideal trace satisfies

    H1(j): j shows its start value before its first evaluation, σ_j at every evaluation index
           τ < P(j), and one final bit f_j at every τ ≥ P(j),

and f_j is the value of j's Boolean formula on the inputs.

*Proof (summary of the written proof).* Induction over τ. For τ < P(j), every late input shows its
spacer by the induction hypothesis and the value of f_j does not depend on the other inputs, so
j shows v_j = σ_j by (S). For τ ≥ P(j) every input is final. ∎

### 4.4 The local certificate and Theorem 2

**Definition 4.4 (LC(k, r); `certify_local.md`, `certify_local2.md` §3).** For island k:

- patch N(k, r): every island within distance r of k (r = 3 in the catalogue);
- boundary B: islands outside N that feed a patch island, plus frozen sources;
- for every bit vector β ∈ {0, 1}^B: run the ideal semantics inside the patch, each boundary island
  following H1 with bit β_b; collect the set Conf(k) of configurations (step pattern, condition
  kind, value of k, value code of each patch island: ±1 if fixed, 0 = hull [−1, 1] of an acting
  island);
- six condition kinds per configuration, each an interval bound on the near part of F_k: **on**
  (lo > hc), **off** (hi < hc), **hold** (−lo < hc at +1), **reset** (hc < −hi), **idle** (|F| below hc
  in a resting class), **frozen**; every evaluate step must start at −1;
- far part: every island outside N moves each bound by at most Φ_k.

LC(k, r) passes with threshold hc_k and budget Φ if every condition holds with margin > Φ.

**Theorem 2 (shift invariance; PROVED, `certify_local2.md` §3).** For a source-free patch (no frozen
island in or read by the patch, every patch and boundary island has a σ), the configuration sets at
shifts D, D + 3, … satisfy Conf_D ⊆ Conf_{D+3} = Conf_D ∪ Σ_k, so Conf_0 ⊆ Conf_3 = Conf_6 = ….
Hence a source-free patch certified at D = 3 passes at every absolute arrival with the same
relative labels. (COMPUTED as a check: Conf_0 ⊆ Conf_3 = Conf_6 on every source-free patch of every
rule design at r = 3; the check fails where the hypothesis fails.)

**Translation (PROVED for exact geometry).** J depends only on p_k − p_j and the two classes, so a
translated patch has the same near bounds. Rotations by ±60°/±120° permute classes and are not
symmetries; the 180° rotation moves the tracks from 2L to 3L. Every orientation is therefore its
own tile type. For dyadic coordinates translation is not exact (H6).

### 4.5 Theorem 3: physical state equals ideal state

**Theorem 3 (PROVED, `certify_local2.md` §4).** Let an array satisfy (S) and start in the spacer
state. Let every island k pass LC(k, r) with threshold hc_k and budget Φ_k such that

    (H_far)   Φ_k ≥ Σ_{j ∉ N(k, r)} max |J_kj|.

Then for every input assignment and every sequential flip order, the physical state after every
field step equals the ideal state.

*Proof (summary).* Induction over field steps. (a) The ideal configuration of each patch at step t
is in Conf(k), taking β_b = f_b (Theorem 1). (b) Box invariant: every island of the acting class X
sits at its ideal before or after value, all others at their ideal value. Then the near field of
any island lies in its certified interval and the far field in [−Φ, Φ]; the six conditions forbid
every flip that is not before → after, so each island flips at most once and the step terminates.
(c) At termination, an "on" island at −1 or a reset island at +1 could still flip, a contradiction.
Nothing depends on the flip order. ∎

Fabrication noise is not included. `certify_exact.py` defines a relative noise budget η; it is
not carried into the catalogue certificate.

### 4.6 Theorem 4: composition, and the conditions discharged for the catalogue

**Theorem 4 (composition; PROVED conditionally, `certify_local2.md` §5).** Let a layout be
assembled by snapping tile instances, with source tiles at the circuit inputs. Suppose every tile
type satisfies

- (P1) port label: every output port island is class A, with defined structural σ_out and
  relative arrival given by the tile's paths; its final value is the tile function;
- (P2) port typing: every connection carries the σ the downstream tile was certified with, and
  the offsets of a two-input tile lie in its certified set;
- (P3′) collar types and adjacency rules: every patch that occurs in a legal layout is congruent to
  a certified patch (this replaces the original P3, which the catalogue does not meet;
  `certify_local3.md` §2);
- (P4) LC(k, 3) at D = 3 for every island, with near margins above the budget;
- (P5) one threshold per tile island, minimum distance ≥ 0.7, no same-class inputs;

that the start state is the spacer state, and that (H_far) holds with Φ_k = Φ_tol(k). Then for
every input and every flip order the physical state after every field step equals the ideal
state, and every output port carries the circuit value from its arrival on.

*Proof (summary).* (S) holds globally because labels are passed tile to tile by (P1)–(P2). Every
island's patch is congruent to a certified one by (P3′); Theorem 2 and translation give the same
near bounds; the far part is bounded by (H_far); Theorem 3 applies. ∎

**What `certify_local3.md` establishes for the 16-type catalogue (without the crossing block):**

- **Fixed thresholds (P5; COMPUTED).** 123 context builds, 117 certified, 112 filed: harnesses with
  both input spacers, one junction context per non-standard facing collar type, open outputs, NAND
  offsets. For each (type, island) hc is the midpoint of the intersection of all certified
  intervals; no intersection is empty; Φ_tol(k) = min(hc − max lower, min upper − hc). Thinnest:
  the NAND reader, Φ_tol = 0.012907 (`certify_local3.md` §3).
- **Collars and adjacency (P3′; COMPUTED facts + ARGUED coverage).** Collar facts are computed and
  asserted. The argument that single-edge variation covers every patch under A1–A2 (a patch meets
  at most one neighbour cell, except parity corner islands whose second edge A1 empties) is
  ARGUED (`certify_local3.md` §2, "Why single-edge variation suffices"). Measured on two hold-outs
  with the corrected signature `sig3`: 249/249 and 133/133 source-free patches congruent.
- **Offsets (P2; COMPUTED to +24, ARGUED beyond).** NAND certified at δ = −6, −3, …, +24;
  configuration sets equal from +6 to +24; plateau argument for δ > 24 with computed
  δ* = max P(early) − min P(late) + 3 = 10 (`certify_local3.md` §4).
- **Inverter / retimer.** A constant late input is one value of the enumerated S boundary bit
  (ARGUED); the const tile and the NAND-above-const and wire-above-const contexts are certified.
- **Hold-outs (COMPUTED).** Snapped full NAND (279 islands) and the 3 × 3 composition pass with
  the fixed thresholds, with their own far sums and with Φ_far. The 12 absolute patches of the full
  NAND that are not congruent (sources directly at NAND ports) are excluded in layouts by A4.
- **Controls (COMPUTED).** Reader moved by 0.2, fan-out island moved 0.62, two parity tiles stacked
  (A1 broken), NAND at δ = −9: all fail.

### 4.7 The crossing block

What exists (`tiles_cross2.md`): `crossover.build(BEST)` with 3/3 leads, rotated by 180°, in a
2 × 2-cell block; lattice paths aim at the lead ends; four hops off-length by at most 0.044; no
free adapter island. In its harness (231 islands, 8 inputs): float window +0.0096; exact
(dyadic) window +0.009637; **strict exact minimum slack +0.004694**; max η 0.00438; 0/8 wrong in
the own simulation; moved-island controls fail. A snapped composition with turns and a parity tile
(288 islands) gives exact window +0.009585.

These are **trace certificates in one harness**, with thresholds synthesised for that design.
They are not LC certificates, not fixed thresholds, and not a far-field bound.

**Expected difficulty (an expectation, not a result of the running strand).** The comparable
quantity to a far budget is the per-side slack, +0.0047, not the window +0.0096. On the 5L grid
every catalogue island has Φ_far between 0.0070 and 0.0173 (`certify-local3-2026-12-09.txt`,
"far field"). The trace slack already contains the signed field of the harness's own islands, so
the two numbers are not directly comparable; still, a worst-case |J| budget of 0.007 or more
against a slack of 0.0047 suggests that (H_far) may bind at the block's core islands (tightest
Xu3) and may fail for the block as built.

> **[PLACEHOLDER: certify_cross.*, LC, fixed thresholds, junction contexts and far field for the
> crossing block, strand running in parallel; `certify_cross.py` is present in the working tree
> but no result has been assembled into this draft.]**
> To be filled in: the block's contexts (harness and junctions on its four port edges and four
> non-port edges), whether every island has a nonempty threshold intersection, its collar types
> and any new adjacency rules, its Φ_tol against a Φ_far that includes the block as a neighbour of
> every catalogue tile (the existing ring sum assumes ≤ 44 islands per cell and only catalogue
> tiles in the rings), and whether the catalogue's Φ_far values change when the block is admitted.

### 4.8 Far field

**Lemma 4.5 (packing bound; PROVED, `farfield.md` Theorem).** With minimum distance d,
Σ_{r_j > R} |J_ij| ≤ 16α/(d²R) + 20α/(dR²) for R ≥ d/2. A grid-density version is also proved. This
bound falls like 1/R and needs R ≈ 97 at d = 1 for a budget of 0.005; it is not used in the chain.

**Lemma 4.6 (wire-pitch bound; PROVED under its hypotheses, `farfield_wires.md` Theorem).** For
islands on wires with chord-arc constant κ and junction multiplicity b at pitch P, the far sum is at
most T_rel + 32αb⌈P/κ⌉/P³. Its pitch hypotheses fail on the tile grid (islands of different tiles
come within 1.73 at junctions; parity tiles run within 0.23 of a cell edge), so it is **not used**
(`certify_local3.md` §7).

**Lemma 4.7 (direct ring sum on the 5L grid; COMPUTED in floating point, `certify_local3.md` §7,
`certify_local3.py:557-595`).** For every island k of every catalogue type, Φ_far(k) bounds
Σ_{j ∉ N(k, 3)} |J_kj| in every legal layout of catalogue tiles: the own tile exactly (islands
beyond the patch radius 3); in each other cell within 8 rings the worst catalogue tile allowed
there (edge cells restricted by A0/A1, diagonal cells unrestricted) or the empty cell; a frozen
source of any class at every W and S port within the rings (Lemma 1.3); beyond 8 rings, Lemma 1.3
with N_max = 44 islands per cell at distance ≥ (m − 1)·5L (tail 0.001176). Result: Φ_far between
0.007036 and 0.017259, and Φ_tol(k) − Φ_far(k) > 0 for every island; thinnest the NAND reader,
+0.000596. The couplings inside 8 rings are binary64 values multiplied by (1 + 10⁻⁶), not exact
outward enclosures. The verdict for the NAND reader depends on A0/A1; without the edge restriction
it fails by 0.0010 (measured in an earlier run, not in the output file).

### 4.9 Supporting evidence (not steps of the chain)

These results are trace certificates of single designs from one start state, or simulations.
They are evidence that the gadgets behave as designed; the proof chain does not rest on them.

- Gadgets (`certify_gates.py`, `certify_exact.py`, `certify_strict.py`): NOT chains, NAND and NOR
  with fan-out, NAND with computed inputs; exact windows +0.0505 down to +0.0210.
- Rule (R) designs (`compose_sched.md`): trees and ripples to depth 4; controls breaking (R) fail.
- Inverter, full NAND, 4-NAND XOR with shared n (`compose_inv.md`).
- Tiles in harnesses and snapped compositions (`tiles.md`, `tiles_gate.md`, `tiles_cross.md`,
  `tiles_cross2.md`), including a full NAND assembled only from tiles (279 islands, exact window
  +0.021821).
- The layout on real tiles: 62 crossing-free circuits snapped with 0 port mismatches; one NAND
  (111 islands, exact window +0.022265) and a chain of two (499 islands, +0.021979) certify
  (`layout2.md` "Certificates").
- flatspin runs (final state only) on the small designs agree with the own simulator.

---

## 5. The computer-assisted part

All scripts are in `theory/`, run from that folder with Python 3 and the packages already used in
the repository (numpy; flatspin only for the cross-checks). Output files are committed next to the
scripts.

### 5.1 Arithmetic

- **Exact couplings (`certify_exact.py:1-40`).** Positions in two readings: "ideal" (snapped to
  a + b√3, a, b ∈ Z/2) and "dyadic" (the binary64 coordinates as exact rationals). Axes exact in
  Q(√3). r² and the numerator exact in Q(√3); √3 and √(r²) enclosed by integer square roots at
  2⁻²⁰⁰; the quotient enclosed by interval division and rounded **outward** to integers in units
  of 10⁻³⁰. All later operations are integer additions. Thresholds rational. The tile and layout
  certificates use the **dyadic** reading only.
- **Local certificate (`certify_local2.py`, `certify_local3.py`).** The near part of every LC
  condition is an exact integer bound in units of 10⁻³⁰ from `ExactCert(…, "dyadic")`; thresholds
  are exact integer midpoints.
- **Far ring sum (`certify_local3.py:557-595`).** Floating point (numpy binary64), inflated by a
  factor (1 + 10⁻⁶), plus an analytic tail. **Not an exact enclosure.**
- **Layout checker (`layout2.py`).** Integer arithmetic on (value, spacer, P) triples; no
  floating point in the logic.

### 5.2 Which finite checks the chain uses

| check | script, command | arithmetic | output | what it establishes |
| --- | --- | --- | --- | --- |
| port contract (hops, parity) of every tile, from the island structure | `python certify_local3.py contract` (≈ 30 s) | exact combinatorics | `certify-local3-2026-12-09.txt` | (P1) values in the table of §3.3 |
| collars, non-port edges, corner squares | same | float positions, compared to 10⁻⁶ | same | the facts behind A0–A3 |
| LC(k, 3) at D = 3 on 123 context builds; (S), L1, threshold intersections | `python certify_local3.py` (≈ 6 min) | exact near bounds | same | (P4), (P5) for 16 types |
| NAND offsets δ = −6 … +24, Conf-set equality from +6, δ* = 10 | same | exact sets | same | (P2) up to +24 |
| far ring sum Φ_far vs Φ_tol | same | float × (1 + 10⁻⁶) | same | (H_far) for 16 types |
| hold-outs and controls | same | exact near, float far | same | cross-check of fixed hc and P3′ |
| Theorem 2 check Conf_0 ⊆ Conf_3 = Conf_6 | `python certify_local2.py` (≈ 15 min) | exact sets | `certify-local2-2026-12-08.txt` | sanity of Theorem 2 on all rule designs |
| structural σ = measured spacer (13 designs) | same | exact | same | sanity of (S) |
| layout checker: 2000 random circuits, A0–A4, (R), δ ≥ −6, closed forms; 8 mutation types | `python layout2.py tests` (≈ 9–25 min) | integers | `layout2-2026-12-09.txt` | tests of Lemmas 3.6–3.8 (not a proof) |
| 62 crossing-free circuits snapped at island level, 22 986 port comparisons | `python layout2.py install` (≈ 20 min) | float geometry, exact labels | same | layout ↔ tiles agreement |

Supporting checks (section 4.9): `certify_gates.py`, `certify_exact.py`, `certify_strict.py`
(`python certify_strict.py`, ≈ 5 min), `compose_sched.py`, `compose_inv.py`, `tiles.py`,
`tiles_gate.py`, `tiles_cross.py`, `tiles_cross2.py`, `layout2.py cert1 exact` and
`cert2 exact`, `farfield.py`, `farfield_wires.py`. Each file's `.md` gives its exact command.

### 5.3 Reproduction caveats

- Some searches are capped by wall-clock time and can return other layouts on a loaded machine:
  `compose_fanout2.py` (300 s cap, reached through `certify_local2.py`; `certify_local2.md:10-12`).
  The catalogue searches stop on counts, not on time (`tiles_gate.md:188-189`).
- Several committed output files are concatenations of parallel runs (`tiles_gate.md:184-185`,
  `layout2.md:404-407`). `tiles_cross2.py` appends to its output file; delete it first
  (`tiles_cross2.md:185`).
- Some numbers quoted in the `.md` files are not in any output file: the absolute-patch analysis
  of `certify_local2.md:376`, the evaluation sequences of `compose_inv.md:127-128`, the NAND reader
  failing by 0.0010 without edge restriction (`certify_local3.md:300-303`), and the `path_cl=1.7`
  run of `tiles_cross.md:82-83`.
- The certificates run on the binary64 coordinates the scripts produce; a different platform's
  libm could change the last bits of those coordinates and therefore the dyadic instance.

---

## 6. Gaps

### 6.1 Hypotheses of Theorem 0

| # | hypothesis | status | where |
| --- | --- | --- | --- |
| H1 | the crossing block satisfies (P1)–(P5) with fixed thresholds in every legal junction context | **OPEN** (strand `certify_cross.*` running) | `tiles_cross2.md` "Not done"; §4.7 |
| H2 | a layout procedure that uses the real crossing block (W→E odd, 54 hops, 2 × 2), keeps A0–A4 and the port contract, is logspace and polynomial | **OPEN** (strand `layout3.*` running) | `layout2.md` "Limits"; §3.4 |
| H3 | (H_far) for every island, crossing block included as island and as neighbour, with an **exact** enclosure | **OPEN** (block); COMPUTED in float for the 16 types | `certify_local3.md` §7 |
| H4 | single-edge variation under A0–A3 covers every patch of every legal layout | **ARGUED**, measured on two hold-outs | `certify_local3.md` §2, §9 |
| H5 | the NAND offset plateau for δ > 24 | **ARGUED**, δ* computed | `certify_local3.md` §4 |
| H6 | geometry robustness: the dyadic coordinates of a translated tile, and J rounded to b = O(log N) bits symmetrically, stay within every margin (thinnest +0.000596) | **ARGUED** (THEORY.md "The model" for rounding; translation checked to 3.6·10⁻¹⁵ on one harness) | `certify_local2.md:385-386`; route: the gradient bound \|∇(g/r³)\| ≤ 6/r⁴ (`farfield.md:204-209`) plus an N·2⁻ᵇ rounding term |
| H7 | the spacer start state per tile type is given by a structural rule computable in logspace | **ARGUED**; partly measured by congruence (start values are in the signature) | `certify_local2.md:436-442`; `layout.md:350-351` |
| H8 | a frozen constant late input is a special case of the enumerated boundary | **ARGUED** | `certify_local3.md` §9 |
| H9 | NAND-CVP (general, unbounded fan-out) is P-complete under logspace reductions | literature, **CITING** level only | `literature/06` §4 |
| H10 | layout correctness for every circuit: planarity apart from CROSS and acyclicity, closed-form parity, closed-form timing with δ ≥ −6 and (R) at every NAND and retimer (Lemmas 3.6–3.8) | **ARGUED** in closed form; tested on 2000 random circuits and 8 mutation types (placeholder CROSS) | `layout2.md` "Planarity", "Parity", "Timing" |
| H11 | the island-level instance (coordinates, numbering, start values, J to O(log N) bits, field sequence) is logspace computable and of polynomial size (Lemmas 3.9, 3.10) | **ARGUED** | `layout2.md` "Logspace", "Area and clock"; §3.4 |

### 6.2 Every step, labelled

| step | status | file |
| --- | --- | --- |
| model, kernel bound \|J\| ≤ 2α/r³ | PROVED | `farfield.md` Lemma 0 |
| membership in P (energy argument, symmetric J, bounded ratio) | PROVED | THEORY.md "In P (proof)"; §2 |
| read-out at a class-A island: truncate the field sequence after evaluate A | PROVED (Theorem 3 holds after every field step) | `asi_clock.py:254-259`; §1.6 |
| Lemma A (arrival mod 3) | PROVED | `certify_local2.md` §1 |
| lattice parity of macros | PROVED | `tiles_cross.md` §1 |
| rule (R), L1 | ARGUED, superseded by Theorem 1 | `compose_sched.md` |
| L2 (no race under (R)) | ARGUED, not used in the chain (race is a field condition of LC) | `compose_sched.md`; `certify_local2.md:102-111` |
| inverter lemma | PROVED on ideal traces | `compose_inv.md` |
| structural σ, condition (S) | PROVED (definition) and COMPUTED (agrees with measured spacers on 13 designs) | `certify_local2.md` §1 |
| Theorem 1 (H1 from (S)) | PROVED | `certify_local2.md` §2 |
| Theorem 2 (shift) | PROVED; COMPUTED as a check | `certify_local2.md` §3 |
| translation invariance, exact geometry | PROVED | `certify_local2.md` §3 |
| translation invariance, dyadic geometry | ARGUED (H6) | `certify_local2.md:385-386` |
| Theorem 3 (physical = ideal) | PROVED | `certify_local2.md` §4 |
| Theorem 4 (composition) | PROVED, conditional on (P1)–(P5) and (H_far) | `certify_local2.md` §5 |
| P3′: collar facts | COMPUTED | `certify_local3.md` §2 |
| P3′: coverage by single-edge variation | ARGUED (H4) | `certify_local3.md` §2 |
| fixed thresholds for 16 types | COMPUTED (exact near bounds) | `certify_local3.md` §3 |
| NAND offsets −6 … +24 | COMPUTED | `certify_local3.md` §4 |
| NAND offsets > +24 | ARGUED (H5) | `certify_local3.md` §4 |
| constant late input covered by enumeration | ARGUED (H8) | `certify_local3.md` §9 |
| far field on the grid, 16 types | COMPUTED in float × (1 + 10⁻⁶), not exact | `certify_local3.md` §7 |
| NAND reader far-field slack +0.000596 depends on A0/A1 | COMPUTED (with A0/A1); the "without" case not in any output | `certify_local3.md:300-303` |
| packing and wire-pitch far-field lemmas | PROVED, not used | `farfield.md`, `farfield_wires.md` |
| tile catalogue as islands (16 types) | COMPUTED (trace certificates, exact dyadic) | `tiles*.md` |
| crossing block, trace certificate in one harness | COMPUTED (strict exact slack +0.004694) | `tiles_cross2.md` |
| crossing block in the LC / fixed-threshold / far-field framework | **OPEN** (H1, H3; placeholder §4.7) | `certify_cross.*` (running) |
| layout procedure, parity and timing in closed form | ARGUED in detail (H10); tested on 2000 random circuits and 8 mutations | `layout2.md` |
| layout logspace | ARGUED (H11) | `layout2.md` "Logspace"; §3.4 |
| island-level output logspace (coordinates, numbering, start values, J to O(log N) bits) | ARGUED (H11) | §3.4 Lemma 3.9 |
| layout with the real crossing block | **OPEN** (H2; placeholder §3.4) | `layout3.*` (running) |
| a circuit with crossings (e.g. XOR) certified at island level from the layout | **OPEN** | `layout2.md` "Limits" |
| area O(m²) cells, O(m) cycles | ARGUED (H11), measured to m = 80 (placeholder CROSS) | `layout2.md` "Area and clock" |
| proofs machine-checked | **OPEN** (applies to every PROVED row) | THEORY.md open step 5 |
| fabrication noise η in the catalogue certificate | **OPEN** (budget left: Φ_tol − Φ_far ≥ +0.000596); outside Theorem 0, which is about the exact model | `certify_local3.md` §9 |

Every row above that is not PROVED or COMPUTED maps to one of H1–H11: dyadic translation → H6;
P3′ coverage → H4; offsets > 24 → H5; constant input → H8; far field in float and for the block →
H3; crossing block → H1; layout with the block and crossing circuits → H2; layout parity and timing
→ H10; logspace, size, area → H11; start state → H7. Rows marked "ARGUED, superseded" or "not
used" (L1, L2) are not hypotheses. The float far field of the 16 types (COMPUTED, not exact) is
part of H3.

### 6.3 Scope of the model

These limit what Theorem 0 would mean even if H1–H11 were closed.

- **Point dipoles.** Real islands are extended; the near couplings at distance 1 would change.
- **Parallel-threshold rule.** The perpendicular field component is ignored. Under the
  Stoner–Wohlfarth astroid a perpendicular component lowers the switching field; the clock
  applies ±E/2 and ±R/2 to the non-addressed classes, so this would change every hold condition.
- **Zero temperature, sequential flips.** No thermal switching, no simultaneous flips, no
  dynamics inside a flip.
- **Designed arrays and a designed start state.** Positions, thresholds and the spacer start state
  are chosen by the reduction. An arbitrary start state is not covered (the all-zero start fails
  for some designs, `compose_sched.md` table). Nothing is said about random or disordered samples.
- **Per-island thresholds.** The construction uses one threshold per tile island (fixed per type),
  with margins down to about 10⁻³ of E. A fabricated sample has a threshold spread far larger.
- **Worst case, asymptotic.** P-completeness would give no concrete time gap.

### 6.4 Inconsistencies found between documents

Listed for correction; none of them is load-bearing for the chain as stated here.

1. **Source problem.** THEORY.md:102-103 reduces from planar CVP with fan-out 2; `layout.md:12-14`
   and `layout2.md` take general NAND-CVP with unbounded fan-out and route crossings. The plan text
   is stale.
2. **"At the end" vs read-out.** THEORY.md:78-79 asks for s_j "at the end"; the scripts read an
   island after the last evaluation of its class (`asi_clock.py:254-259`), and the read-out port
   is class A, which is reset in step 5 of each cycle (`certify_gates.py:11`). Needs the
   truncation of §1.6.
3. **Coordinate bits.** THEORY.md:81-82 says coordinates have O(log n) bits; the designed lattice
   is in Q(√3) (`tiles.md:23-25`) and the certificates use binary64 coordinates
   (`certify_exact.py:7-10`), so the instance geometry is the dyadic one and translation is not
   exact (H6).
4. **Clock projection sign.** THEORY.md:107 says the other classes see "half its amplitude
   (cos 60°)"; one of them sees −½ (cos 120°) (`certify_exact.py:22`: "h times 1, 1/2 or -1/2").
   Magnitude correct, sign omitted.
5. **Stale statements in `certify_local2.md`.** Line 422 says "No gate tile and no crossing tile
   exist"; the NAND tile was built in the same round (`tiles_gate.md`) and the crossing block in
   the next (`tiles_cross2.md`). Line 264-265 (P3) requires "no island within r of a cell corner";
   the parity W→E/E→W tiles have such islands (`certify_local3.md:105-107`), handled by A2.
6. **Congruence count.** `certify_local2.md:387-391` reports 106/148 congruent patches; the
   signature used cannot tell NOT from ID and separates −0.0 from 0.0, so the count may be off in
   both directions (`certify_local3.md:158-161`). Only the `sig3` counts should be cited.
7. **Far-field claim scope.** `certify_local3.md:47` says (H_far) holds "for every island of every
   legal layout of these tiles"; this is true only for layouts of the 16 catalogue types (no
   crossing block) and in floating point × (1 + 10⁻⁶) (`certify_local3.md:279`). THEORY.md:15-16
   repeats it as "a far-field sum that holds on the tile grid", and THEORY.md:497-498 as "(H_far)
   holds on the 5L grid … for every island".
8. **Label clash.** `farfield_wires.md` (A1)–(A4) (hypotheses of the wire-pitch lemma) and
   `certify_local3.md` A0–A4 (adjacency rules) share labels; `certify_local3.md:310` notes it.
9. **Spacer of a source-fed W input.** `tiles_gate.md:46-47` allows any spacer on a W input fed by
   a source; the contract fixes σ(W) = 1 (`certify_local3.md:252`). The layout uses spacer 1 for W
   sources (`layout2.py:477`), so the two agree in practice.
10. **CROSS interface.** `layout2.md:96` assumes a CROSS with W→E even; the real block is W→E odd
    (`tiles_cross2.md:12`, `:75`). Known; it is the subject of H2.
11. **Spacer-front convention.** `tiles.md:67-70` measures the spacer from the first six
    evaluations; `tiles_cross2.md:89` shows this is too short for an 18-cycle path. The tile
    spacers used by the chain are the structural ones of `certify_local2.md`, so this affects
    only the `tiles.md` table.
12. **Status line.** THEORY.md:3 is dated 8 December; its seventh round runs to 9 December.
13. **Outdated "argued, not built".** `compose_sched.md:83-84` and `:131-132` say the inverter is
    not built; it was built in `compose_inv.md`.
14. **Size of the instance.** THEORY.md:146-147 says "polynomially many islands, cycles and bits"
    without the matrix size; with J given explicitly the instance has N² = O(m⁴) entries
    (Lemma 3.10). Still polynomial.

---

## 7. Related work

Taken only from `literature/06-complexity-of-asi-prediction.md`. That file is the report of an
automated search (7 December 2026), not re-checked by hand. Read levels: ABSTRACT, FULL (first
pages only), SUMMARY (automatic summary), CITING (seen only as cited elsewhere). Almost nothing was
read in full. "Not found" is not "does not exist".

- **Spin ice, NML, QCA.** No paper was found that proves P-, NP- or PSPACE-hardness for predicting
  artificial spin ice, nanomagnetic logic, magnetic QCA or dipolar nanomagnet arrays. Placement
  and routing of field-coupled nanocomputing circuits is NP-complete (Walter, Wille, Drechsler et
  al., ACM JETC 2019; CITING), a layout result, not a dynamics result.
- **Circuit value problem.** CVP is P-complete (Ladner 1975; CITING); planar CVP with negation and
  monotone CVP are P-complete (Goldschlager 1977; CITING); planar monotone CVP is in NC (Delcher &
  Kosaraju 1995, CITING; Yang 1991, CITING; Ramachandran & Yang, ABSTRACT/CITING). So hardness in
  the plane needs negation or crossings; the construction here has both.
- **Threshold and majority networks.** Sequential and synchronous threshold networks P-complete
  (Goles & Montealegre, TCS 2014; ABSTRACT, the P-completeness CITING; whether symmetric weights
  are used is unverified); majority on planar graphs (Goles & Montealegre 2015; ABSTRACT, claim
  CITING); non-uniform symmetric signed majority on the 2D grid P-complete (Goles, Montealegre,
  Perrot, Theyssier, JCSS 2018; ABSTRACT), the closest known result to a frustrated spin system;
  the 2D majority rule P-complete with crossing by temporal encoding (Montealegre & Ríos-Wilson,
  arXiv:2610.04311; ABSTRACT and SUMMARY). Our crossing is geometric, not temporal
  (THEORY.md "Native wire crossing").
- **Sandpiles.** P-complete for d ≥ 3, open for d = 2 (Moore & Nilsson 1999, ABSTRACT; Formenti &
  Perrot survey 2020, ABSTRACT); no crossing in the von Neumann 2D sandpile (Gajardo & Goles 2006,
  ABSTRACT via a citing source).
- **Ising and Hopfield dynamics.** Zero-temperature Ising dynamics P-complete for d ≥ 3 (Moore
  1997, ABSTRACT). Planar Hopfield networks with exponential convergence time (Haken & Luby 1988,
  CITING), which is why the claim bounds the ratio; polynomial convergence with polynomially
  bounded weights (Parberry & Tseng 1996, ABSTRACT and SUMMARY); stable states PLS-complete
  (Schäffer & Yannakakis 1991, CITING).
- **Logic and clocking in spin ice and NML (no complexity results).** NAND/NOR in kagome spin ice
  (Gypens et al. 2018, ABSTRACT); chains and NAND/NOR prototypes in square rings (Arava et al.
  2018, ABSTRACT); gate embedding in ASI (Caravelli & Nisoli 2020, ABSTRACT); a coplanar crossing
  in magnetic cellular automata (Pulecio & Bhanja 2010, ABSTRACT); clocked dynamics of ASI with a
  global field (Jensen et al., Nat. Commun. 2024, ABSTRACT).

What this draft would add if Theorem 0's hypotheses were closed: a P-completeness result for a
clocked dipolar array under a global field sequence, with a geometric crossing, a written
composition theorem and a finite, exact (near-part) certificate. Until then it is a reduction with
named gaps.

# Predicting clocked artificial spin ice: membership in P and a conditional P-hardness reduction

**Draft 2, 9 December 2026. Not a proof of P-hardness.** This is the second version of `PROOF.md`.
It adds the results of rounds 8 and 9 (`certify_cross.md`, `certify_cross2.md`, `layout3.md`,
`layout4.md`). `PROOF.md` stays as it was.

What it establishes:

- **Membership in P** is proved.
- **P-hardness** is stated as a **conditional theorem** (Theorem 0). It holds if the hypotheses H1 to H12 of
  section 6 hold.
- New in this version, as written proofs:
  - the layout theorem for layout procedure 4 (Theorem L, section 3.5);
  - the per-island patch radius in Theorems 3 and 4 (Theorems 3′ and 4′, section 4.6).
- What remains open is listed in section 6. The central open item is an exact far-field bound for
  layouts that contain crossing blocks (H3). A parallel strand is working on it (`farfield_exact.*`).
  Section 4.8 holds a placeholder for its result.

No proof here is machine-checked. Every step carries one of five labels:

- **PROVED**: a written proof exists, here or in the file named (on paper, not machine-checked);
- **COMPUTED**: a finite check was run by a script, in the arithmetic named in section 5;
- **ARGUED**: a sketch or an argument in prose, not a complete proof and not a computation;
- **CITING**: a literature result that was seen only as cited elsewhere;
- **OPEN**: none of these.

**Scope of the model.** Point dipoles, the parallel-threshold ("budrikis") switching rule, zero
temperature. Nothing here is about micromagnetic islands, the Stoner–Wohlfarth astroid, thermal
switching or a fabricated sample.

**Conventions.** All results were produced with Claude (Anthropic) in Claude Code, like the rest of
this repository. File references are relative to `theory/`. A reference `file:n` or `file:n-m`
names line numbers as of 9 December 2026.

**What changed against `PROOF.md`** is summarised in Appendix B. Appendix A resolves its 14 listed
inconsistencies and nine new ones.

---

## 1. Model and decision problem

### 1.1 Islands and couplings

**Definition 1.1 (array).** An array is a finite set of islands i = 1, …, N. Island i has:

- a position p_i ∈ ℝ²;
- a class c(i) ∈ {A, B, C}, with unit axis u_A = (1, 0), u_B = (1/2, √3/2), u_C = (−1/2, √3/2).
  These are 0°, 60° and 120°, the orientations of kagome spin ice (`certify_gates.py:4`);
- a spin s_i ∈ {−1, +1}. "Value 1" means s_i = +1;
- a threshold hc_i > 0.

Some islands are **frozen**. A frozen island has a threshold so large that it never flips
(hc = 50 in the code, `asi_clock.py:36`, against fields of order 1). Frozen islands encode the circuit
inputs and the constant sources.

**Definition 1.2 (coupling).** For i ≠ j, let r = p_i − p_j and r̂ = r/|r|. Then

    J_ij = α [3 (u_i·r̂)(u_j·r̂) − u_i·u_j] / |r|³,       J_ii = 0.

- J is symmetric.
- All pairs are coupled; there is no cut-off.
- The constants are the rationals α = 3/100, E = 1, R = 7/5 (`certify_exact.py:12-13`).

**Lemma 1.3 (kernel bound; PROVED, `farfield.md` Lemma 0).** |J_ij| ≤ 2α/|r|³.

### 1.2 Field and switching rule

**Definition 1.4 (switching rule).** Under an external field h ∈ ℝ², the field along the axis of
island i is F_i = h·u_i + Σ_j J_ij s_j.

- Island i **may flip** if −s_i F_i > hc_i (strict inequality).
- Under one field value, flips are applied one at a time until no island may flip.
- The field component perpendicular to u_i is ignored.

**Order of flips.**

- For membership in P the order is flatspin's `max` rule: flip the island with the largest excess,
  ties to the lower index.
- The correctness statements of section 4 hold for **every sequential order**.
- Simultaneous flips are not covered.

### 1.3 The clock

**Definition 1.5 (clock).** A field step applies a field of magnitude E or R along the axis of one
class. One cycle is six field steps (`asi_clock.py:263`, the schedule of `new`):

    1 reset B (−R u_B)    2 evaluate A (+E u_A)   3 reset C (−R u_C)
    4 evaluate B (+E u_B)  5 reset A (−R u_A)    6 evaluate C (+E u_C)

The external part h·u_i of a field along class X is one of three values:

- h·u_i = a for an island of class X, where a is the step's amplitude;
- a/2 for one of the other two classes;
- −a/2 for the third.

This is because u_A·u_B = u_B·u_C = ½ and u_A·u_C = −½ (`certify_exact.py:22`: "h times 1, 1/2 or -1/2").
All these values are exact rationals. The evaluation order A → B → C makes C the predecessor of A,
A of B and B of C.

**Remark 1.6 (what is irrational).** Only J is irrational.

- The tiles are designed on points a + b√3 with a, b ∈ ½Z (`certify_exact.py:7-10`; `tiles.md:22-25`).
- The certificates run on the **binary64 (dyadic) coordinates** that the scripts place. These are
  rational.
- The relation between the two readings, and the rounding of J in the instance, is hypothesis H6.

### 1.4 Design conventions used by every gadget

These are properties of the arrays the reduction produces, not of the model.

- **(D1) Predecessor reads.** A computed island reads only islands of its predecessor class or
  frozen islands.
- **(D2) Ideal semantics.** At an evaluate step of class X, every non-frozen X island takes
  f_i(values of its inputs), with f_i ∈ {copy, NOT, NAND}. At a reset step of X, every non-frozen X
  island takes −1. All other islands keep their values.
- **(D3) Evaluation index.** τ counts evaluate steps:
  - A of cycle m has τ = 3m − 2;
  - B of cycle m has τ = 3m − 1;
  - C of cycle m has τ = 3m;
  - the start values of C have τ = 0.
- **(D4) Memoryless evaluation.** When class X evaluates, its successor class was reset one step
  earlier, X itself three steps earlier, and neither has been evaluated since. So only the start
  values of C are ever read before being overwritten (`compose_sched.md:12-14`).

### 1.5 Start state

**Definition 1.7 (arrival, spacer, spacer state).**

- **Arrival.** A frozen island of class C, A or B has P = 0, 1 or 2. A computed island has
  P = 1 + max P(inputs) (`certify_local2.md:26-27`).
- **Structural spacer σ.** Defined by induction over P (`certify_local2.md:43-63`).
  - An input i of j is *late* if P(i) = P(j) − 1. It then shows σ_i at every pre-arrival index of j.
  - Other inputs are unknown.
  - v_j = f_j(…) if this is the same for every completion of the unknown inputs, else ⊥.
  - For C islands σ_j is the start value. For A and B islands, σ_j = v_j when j has a pre-arrival
    evaluation; otherwise σ_j is undefined and never shown.
- **Condition (S).** Every computed island with a pre-arrival evaluation has a defined σ, and every
  C island with a pre-arrival evaluation has v_j equal to its start value.
- **Spacer state.** Every C island starts at σ, every A and B island at −1, every frozen island at its
  bit.

**Remark 1.7a (the spacer of a chain fed by a frozen source is a free choice).**

- Take a chain that starts at a frozen source: a circuit input, or a constant tile.
- Its first C island has no pre-arrival evaluation. Its start value is therefore free, and it fixes
  σ along the rest of the chain.
- The layout records that choice as the "spacer" of the source (`layout2.py:365`, `:370`, `:373`).
- This is why `certify_local3.md` lists σ(N) of the constant tile as "set by the reader". The
  contract value σ(W) = 1 at a W port fed by a source is met by that choice (Appendix A, item 9).

### 1.6 The decision problem

**Definition 1.8 (ASI-PRED).**

- **Input:**
  - N;
  - for every island, its class, threshold and start spin;
  - the matrix (J_ij), given as rationals rounded to b bits and **rounded symmetrically** (J_ij and
    J_ji receive the same value);
  - a finite sequence of field steps, each a class and a signed amplitude;
  - an island j.
- **Question:** is s_j = +1 after the last field step, under the `max` rule?

Remarks.

- **Why J and not positions.** The instance gives J, because J is irrational. Positions are not
  part of the instance.
- **Why symmetric rounding.** The energy argument of section 2 uses J_ij = J_ji.
- **Read-out convention.** The read-out island of the reduction is a class-A port island. Class A is
  reset in step 5 of every cycle. The field sequence of the reduction therefore **ends with the
  evaluate-A step** of its last cycle. Theorem 3 holds after every field step, so the final state
  shows the read-out island's last evaluation. This matches the scripts, which read "the value right
  after the last evaluation step of its class" (`asi_clock.py:254-259`).
- **Polarity.** Lemma L9 shows that after the normalisation of section 3.1, s_j = +1 exactly when
  the circuit's output is 1. Neither the complement of CVP nor an extra uncertified tile is needed.
- **Bounded ratio.** The claim is restricted to instances where (max |J|, max field) / min hc is
  polynomially bounded. All instances of the reduction have a constant ratio:
  - |J| ≤ 2α;
  - fields ≤ 7/5;
  - frozen thresholds 50;
  - thresholds of computed islands near E = 1.

---

## 2. Membership in P

**Theorem 2.1 (PROVED; THEORY.md "In P (proof)").** ASI-PRED is in P when restricted to instances
whose ratio (Σ_i |h·u_i| + Σ_{i,j} |J_ij|) / min hc is polynomially bounded. This holds for the
`max` rule, and for any sequential rule that is computable in polynomial time per flip.

*Proof.*

1. Fix a field h. Let E(s) = −Σ_i (h·u_i) s_i − ½ Σ_{i≠j} J_ij s_i s_j.
2. Since J is symmetric and J_ii = 0, flipping s_i changes E by ΔE = 2 s_i F_i.
3. A flip is allowed only when −s_i F_i > hc_i, so ΔE < −2 hc_i ≤ −2 min hc.
4. E takes values in [−M, M], with M = Σ_i |h·u_i| + ½ Σ_{i≠j} |J_ij|.
5. Hence at most M / min hc flips occur under one field.
6. Each flip costs O(N) operations on b-bit numbers.
7. Over L field steps the total time is polynomial in N, L, b and M / min hc. ∎

*Remarks.*

1. Without the ratio bound the number of flips can be exponential, as for Hopfield networks (CITING).
2. The rounding must keep J symmetric, or the bound fails.
3. The proof uses neither the clock nor any design convention.

---

## 3. The reduction from the circuit value problem

### 3.1 Source problem and normalisation

**NAND-CVP.**

- **Input:** n bits x_0 … x_{n−1}, and m gates in topological order. Gate j = NAND(s, s′) with
  s, s′ < n + j. Fan-out is unbounded and equal operands are allowed. One gate is marked as output.
- **Question:** is the output 1?

NAND-CVP is P-complete under logspace reductions. CVP is P-complete (Ladner 1975), and NAND is a
complete basis by a local gate-by-gate substitution. Both results are at **CITING** level
(`literature/06` §4); this is H9.

- The construction takes **general, non-planar** circuits and routes their crossings through a
  crossing block.
- It does not use planar CVP. THEORY.md:105-106 still describes the superseded planar,
  fan-out-2 plan (Appendix A, item 1).

**Normalisation (logspace; PROVED).** From an instance with output gate o:

1. Drop the gates after o. They do not influence o.
2. Append the gate NAND(o, o) = ¬o as the new last gate m − 1, and mark it as the only output.

Both steps are a single pass with O(log m)-bit counters. After normalisation:

- **(N1)** the output is the last gate, and it is the only output;
- **(N2)** the output value is the negation of the original output.

Lemma L9 uses both.

### 3.2 Grid, tracks, ports

**Definition 3.1 (cell, macro, ports; `tiles.md` "Grid and ports").**

- A *macro* is three unit hops between consecutive classes. Its net length is L = 1 + √3.
- A *cell* is a square of side S = 5L ≈ 13.66, with a horizontal track at y = 2L and a vertical track
  at x = 2L.
- A port sits where a track meets an edge. Every port island is class A.

**Lemma 3.2 (arrival mod 3; PROVED, `certify_local2.md` Lemma A).** P(j) ≡ O(c(j)) (mod 3), with
O(C, A, B) = 0, 1, 2. So every port island has P ≡ 1 (mod 3). The offset δ = P(S port) − P(W port)
of any two-input tile, the crossing block included, is ≡ 0 (mod 3).

**Lemma 3.3 (lattice parity; PROVED, `tiles_cross.md` §1).** Macros at even multiples of 30° are
copies and macros at odd multiples are NOT macros, and the two lattices they generate meet only in 0.
Hence:

- a horizontal NOT wire must spiral;
- an S→N copy wire must contain a bump.

### 3.3 Tile catalogue and port contract

The tile types used by layout procedure 4 are below. Hops are counted port to port, and parity 1
means NOT. The contract of the 16 catalogue types is exported by `certify_local3.py` (`CONTRACT`,
`KEEP_CLEAR`, `RULES`). The block's contract is exported by `certify_cross2.py`
(`CONTRACT_CROSS_S0/S1`, `HX_S0/S1`, `RADIUS`).

| layout name | catalogue type | in → out | hops | parity | spacer contract | source |
| --- | --- | --- | ---: | ---: | --- | --- |
| WIRE_WE | wire W→E | W→E | 15 | 0 | σ free, σ_out = σ_in | `tiles.py` |
| WIRE_SN | wire S→N | S→N | 15 | 1 | σ free, σ_out = ¬σ_in | `tiles.py` |
| TURN_WN | turn W→N | W→N | 18 | 0 | free | `tiles.py` |
| TURN_SE | turn S→E | S→E | 15 | 0 | free | `tiles.py` |
| FANOUT | fan-out W→E,N | W→E / W→N | 15 / 18 | 0 / 0 | free | `tiles.py` |
| COPY_SN | parity S→N (bump) | S→N | 18 | 0 | free | `tiles_cross.py` |
| NAND | NAND | W, S → N | W→N 18, S→N 24 | N = ¬NAND(W, S) | σ(W) = 1, σ(S) = 0, σ(N) = 0; δ ≥ −6 | `tiles_gate.py` |
| CONST | const one / zero | frozen island at own S port → N | 15 (P(N) = 16) | value at N: 0 / 1 | σ(N) set by the reader (Remark 1.7a) | `tiles_gate.py` |
| CROSS2, variant S0 | crossing block, 2 × 2 cells | W→E, S→N | 54, 51 | 1, 1 | **σ(S) = 0**, σ(W) free; σ(E) = σ(W) ⊕ 1, σ(N) = 1; δ any multiple of 3; **must not feed a NAND at N** | `tiles_cross2.py`, `certify_cross2.py` |
| CROSS2, variant S1 | the same islands, other thresholds | W→E, S→N | 54, 51 | 1, 1 | **σ(S) = 1**, σ(W) free; σ(E) = σ(W) ⊕ 1, σ(N) = 0 | the same |

Sources: the hops and parities are from `layout3.py:70-71` and `certify_cross.md` §9. The variant
contract is from `certify_cross2.md:3-8` and `:41-45`.

- **Two block variants.** They have the same 105 islands and different thresholds (for example Xu3:
  hc 0.966102 in S0, 0.972752 in S1). Each variant's thresholds fail in the other variant's contexts
  (`certify_cross2.md:30-33`, `:126-127`). So a layout must place, at every block, the variant that
  matches the σ arriving at the S port.
- **Unused types.** The catalogue types not listed (wire E→W and N→S, turn W→S, delay, parity W→E /
  E→W / N→S) are not used by layout procedure 4.

**The NAND tile (`tiles_gate.md`).**

- The gate is a class-C island with slots in class B. A copy reader sits in class A.
- W is the early input: 7 hops to its slot, parity 0.
- S is the late input: 13 hops to its slot, parity 0. Its last hop is the strong copy hop.
- The output path runs from the gate to the N port: 10 hops, parity 1.
- Port condition: δ = P(S port) − P(W port) ≥ −6.

**Definition 3.4 (port contract).** A port carries a triple (value v, spacer σ, arrival P).

- A one-input tile path of latency λ and parity π maps (v, σ, P) to (v ⊕ π, σ ⊕ π, P + λ). The
  block consists of two such paths.
- The NAND tile maps (v_W, 1, P_W) and (v_S, 0, P_S), with P_S ≥ P_W − 6, to
  (¬NAND(v_W, v_S), 0, max(P_W + 7, P_S + 13) + 11).

**Definition 3.5 (adjacency rules).** The rules come from three files, and three labels clashed
across them (Appendix A, item 8). This draft uses these names:

- **(A0)** Every port faces the matching port (an output faces an input of the same edge pair). A
  non-port edge faces a non-port edge or an empty cell (`certify_local3.py:134`).
- **(A1)** A KEEP_CLEAR edge faces an empty collar. For the types used, that is the S edge of the
  constant tile (`certify_local3.py:119-122`).
- **(A1x)** The KEEP_CLEAR edge of the block: the W edge of block cell (0, 1) faces an empty
  collar (`certify_cross.py:667`).
- **(A2)** KEEP_CLEAR corner squares never face each other diagonally.
- **(A3)** No open output on a tile with `open_output == False`. Only parity W→E and parity E→W have
  that flag.
- **(A4)** Every circuit input enters through a straight wire tile whose far input port holds the
  source.
- **(A5)** Every block input is fed by a straight wire tile: wire W→E in the cell west of block cell
  (0, 0), wire S→N in the cell south of it (`certify_cross.py:673`). A constant tile is **not** a
  straight feeder here.
- **(RING)** The 12 cells of the one-cell ring around a block that are not port neighbours are
  empty. (`layout3.md` §4 calls this "A5"; that is the clash.) The four port neighbours are straight
  wires in the port direction, called rule P in `layout3.py:497-509`.
- **(KX)** A block's N output never feeds a NAND when the block is variant S0 (`certify_cross2.md:44-45`).

**Hypotheses (W1)–(W4).** These are the hypotheses of the wire-pitch lemma, `farfield_wires.md`
(A1)–(A4) there. They are not used in the chain.

### 3.4 Layout procedure 4 (`layout2.py`, `layout3.py`, `layout4.py`)

The procedure has three layers: layout2's abstract cells, layout3's physical expansion with the
real block and ring, and layout4's declared variant per block. Only the ring-on variant is used:
wc = 3 physical columns per abstract column, wb = 2 physical rows per bus row.

**Abstract grid (`layout2.py:107-110`, `:197-205`).**

    C0 = R0 = 2,   c_j = 3j + 2,   R_j = 2 + 6j,   B(s) = R_{s−n} + 2   (s a gate signal),
    W = 3m (last column),   start(s) = c_{s−n} + 1.

- end(s) is the largest tap column of s, or W if s is the output or is unused (`layout2.py:219-229`).
- Bus s is *active* at column i if start(s) ≤ i ≤ end(s).
- Let a = min(operands) and b = max(operands) of gate j.
- The cell function `_cell(i, r)` (`layout2.py:315-355`) places these paths:
  - **Bus(j):** TURN_SE at (c_j, B(j)), then at every active column of row B(j) one of: a tap (FANOUT
    if i < end, TURN_WN at i = end), a CROSS if a vertical passes, or a WIRE_WE.
  - **Branch a** (when a is a gate): a tap at (c_j − 2, B(a)), WIRE_SN cells in rows B(a)+1 … R_j − 1,
    TURN_SE at (c_j − 2, R_j), and WIRE_WE ("ain") at (c_j − 1, R_j).
  - **Branch b** (when b is a gate): a tap at (c_j − 1, B(b)), WIRE_SN cells in rows B(b)+1 … R_j − 3,
    and TURN_SE at (c_j − 1, R_j − 2).
  - **Constant column** (when b is a gate): CONST at (c_j, y0_j), then WIRE_SN cells in rows
    y0_j + 1 … R_j − 3.
  - **Gate block:** retimer NAND at (c_j, R_j − 2) when b is a gate, COPY_SN ("rcopy") at
    (c_j, R_j − 1), the NAND at (c_j, R_j), and COPY_SN ("ocopy") at (c_j, R_j + 1).
  - **Input wires:**
    - if a is an input: WIRE_WE ("inW") at (c_j − 1, R_j), with the source x_a at its W port and
      spacer 1;
    - if b is an input: WIRE_SN ("inS") at (c_j, R_j − 1), with the source ¬x_b at its S port and
      spacer 1 (`layout2.py:357-377`).

**Physical expansion (`layout3.py:153-225`).**

    X(i) = 3i,   Y(r) = r + nb(r),   nb(r) = min(m, max(0, ⌊(r − R0 − 3)/6⌋ + 1)).

The macro of abstract cell (i, r) is 3 physical columns wide. It is 2 rows high if r is a bus row,
1 otherwise. Its content (`macro`, `layout3.py:189-225`):

- the tile sits at (0, 0) of the macro;
- a tile with an E output gets WIRE_WE padding at (1, 0) and (2, 0);
- a tile with an N output in a bus row gets one padding cell at (0, 1):
  - a tap gets COPY_SN if p = 0 and WIRE_SN if p = 1, where p = cross_par(s, i)
    (`layout3.py:181-187`);
  - a vertical pass gets COPY_SN;
- a CROSS becomes the block CROSS2 on (0, 0), (1, 0), (0, 1), (1, 1), with WIRE_WE padding at (2, 0);
- an inW wire is placed at (2, 0) only.

**Constant column (`layout3.py:128-151`; real catalogue).** H = 69, V = 51, D = 0, e = 6, δ = 42 and
K = 92 come from `layout2.potential` (`layout2.py:111-140`) on the macro latencies of `eff_cat`
(`layout3.py:84-103`). They are printed in `layout4-2026-12-09.txt`. With these constants:

    Φ_W(i, r) = H(i − C0 + 1) + V(r − R0 + 1),   Φ_S = Φ_W + D       (layout2.py:264-265)
    t_j   = max(Φ_W(c_j, R_j − 2) + 1 − e,  PW̄_j − e − δ),
            PW̄_j = Φ_W(c_j, R_j) + 1 if a is a gate, 16 if a is an input
    fix_j = 33(j − X_j) + 51 X_j,  X_j = #{s : B(s) < R_j − 3, s active at column c_j}
    need_j = ⌈(t_j − 1 − fix_j)/15⌉,   N_j = max(R_j − R0 − 3, j + need_j),   y0_j = R_j − 2 − N_j
    P_k(j) = 1 + 15(N_j − j) + fix_j

**Variant (`layout4.py:69-84`).** A block at abstract (i, B(s)) on the vertical v = vertical(i, B(s))
is declared S0 if v is a constant column, and S1 if v is a branch.

**Read-out.** The sink is the E port of the padding cell (2, 0) of macro (W, B(m − 1)).

### 3.5 The layout theorem

**Theorem L (layout procedure 4; PROVED here, on paper).** Take a normalised NAND-CVP instance with
n inputs and m ≥ 1 gates, and run layout procedure 4 with the real catalogue and wc = 3. Then:

1. **(structure)** The physical cells are disjoint. Every tile port faces exactly its path
   neighbour, a source or the sink. Signal flow is acyclic. Signals cross only inside blocks.
2. **(rules)** A0, A1, A1x, A2, A3, A4, A5, RING and KX hold.
3. **(contract)** Every port satisfies its contract:
   - P ≡ 1 (mod 3) at every port;
   - every NAND sees (g_a, 1) at its W slot and (g_b, 0) at its S slot, and every retimer sees
     (g_b, 1) and (1, 0);
   - the gate spacer is 1;
   - δ ≥ −6 at every NAND and retimer, and (R) holds;
   - the S spacer at every block equals its declared variant.
4. **(read-out)** The read-out port carries the circuit's output value.
5. **(size, logspace)** The grid has O(m²) cells, the read-out arrives at P = O(m), and every cell is
   a logspace function of (instance, X, Y).

The proof is the sequence of lemmas L0–L10 below. Several facts are only true for the real constants,
and the proof says where. For the abstract layer, `layout2.md` "Planarity", "Parity" and "Timing" argued
most of these points in prose. Here they are proved, with the block added.

#### Lemma L0 (column-length inequality)

For every gate j whose b-operand is a gate:

- N_j = j + need_j > R_j − R0 − 3;
- hence y0_j ≤ R0;
- and t_j ≤ P_k(j) ≤ t_j + 14.

*Proof.*

1. Φ_W(c_j, R_j − 2) = 69(3j + 1) + 51(6j − 1) = 513j + 18. Hence t_j ≥ 513j + 18 + 1 − 6 = 513j + 13.
2. X_j ≤ j, so fix_j ≤ 51j.
3. Therefore t_j − 1 − fix_j ≥ 462j + 12, and need_j ≥ (462j + 12)/15 > 5j − 3.
4. So j + need_j > 6j − 3 = R_j − R0 − 3. The maximum in N_j takes the second term, and need_j ≥ 1.
5. Then y0_j = R_j − 2 − N_j ≤ R_j − 2 − (6j − 2) = R0.
6. With N_j − j = need_j, we get P_k(j) = 1 + 15 need_j + fix_j. Since
   15 need_j ∈ [t_j − 1 − fix_j, t_j − 1 − fix_j + 14], the bounds follow. ∎

*Remarks.*

- `layout4.md` §3 argued "the timing term always dominates". This is the proof.
- The inequality needs 3H + 6V − 51 > 6·15. The real constants give 462 > 90.
- Measured: no gate in 30 random circuits (m ≤ 40) violates it.

#### Lemma L1 (abstract paths are disjoint except at crossings)

The cell sets of all paths in section 3.4 are pairwise disjoint, with one exception: a vertical cell
in a bus row B(s) where s is active and the cell is not a tap of s. That cell is shared by the
vertical and Bus(s), and `_cell` makes it a CROSS.

*Proof.* Work with row residues ρ = (r − R0) mod 6 and column residues t = i mod 3.

1. **Gate block and bus rows.** Gate j's block cells lie in rows R_j − 2 … R_j + 1, which have
   ρ ∈ {4, 5, 0, 1}. Bus rows have ρ = 2. So bus cells never meet block cells.
2. **Verticals and columns.**
   - Verticals of gate j lie only in columns c_j − 2, c_j − 1 and c_j (t = 0, 1, 2), one kind per
     column. Hence a column carries at most one vertical, and only of gate ⌊i/3⌋.
   - Their ranges end below that gate's block cells in the same column: a at R_j − 1, under the
     TURN_SE at R_j; b at R_j − 3, under the TURN_SE at R_j − 2; k at R_j − 3, under the retimer at
     R_j − 2.
   - The cells (c_j − 1, R_j − 1) and (c_j − 2, R_j ± 1, R_j + 2) belong to no path.
3. **The bus start.** The TURN_SE of Bus(j) is at (c_j, B(j)). Bus j becomes active only at
   start = c_j + 1. No vertical reaches (c_j, B(j)), since the k range ends at R_j − 3. The cells
   (c_j − 2, B(j)) and (c_j − 1, B(j)) are empty, since both branch ranges end below R_j.
4. **Taps.** A tap of s at column i belongs to the a-branch (t = 0) or the b-branch (t = 1) of gate
   ⌊i/3⌋ whose operand is s. That branch's vertical starts strictly above B(s). So at any bus row
   that the vertical does pass, the bus is not tapped at i. Taps and crossings never coincide.
5. **Rows.** One bus per bus row, so two buses never share a cell.
6. **Input wires.**
   - inW sits at (c_j − 1, R_j) only when a is an input; then branch a does not exist.
   - inS sits at (c_j, R_j − 1) only when b is an input; then the retimer, rcopy and constant column
     do not exist.
7. **The constant column.** It occupies rows ≥ y0_j in column c_j only. No other path uses column
   c_j below R_j − 2. ∎

#### Lemma L2 (physical expansion)

1. The macros tile the plane without overlap, since Y(r + 1) = Y(r) + h(r).
2. In every macro the cells (1, 1) and (2, 1) are empty, except the block's (1, 1).
3. The cells (1, 0) and (2, 0) are E padding, the block's (1, 0), the inW wire, or empty. They are
   empty exactly when the macro's tile has no E output.
4. `pcell(X, Y)` = `macro(inv(X, Y))`, with the check Y(r) = Y − sy, is the cell function of the
   expanded grid.

*Proof.*

1. nb(r + 1) − nb(r) = 1 exactly when r = R0 + 2 + 6q with q < m, that is, when r is a bus row.
2. Parts 2 and 3 are a reading of `macro` (`layout3.py:189-225`):
   - padding is added only in row 0 (E) and at (0, 1) (N);
   - the block covers (0..1, 0..1);
   - the else branch asserts that every non-tap N-output tile in a bus row is a WIRE_SN.
3. For part 4, `inv` (`layout3.py:166-179`) divides Y − (R0 + 2) by the period 7 = 6 + wb − 1. It
   returns the bus row and height ρ < 2, or the non-bus row. This is the inverse of
   (r, sy) ↦ Y(r) + sy on its range. ∎

COMPUTED: `pcell` equals the expansion on all 4408, 7003 and 10304 cells of the three hand circuits
(`layout4-2026-12-09.txt`, "pcell").

#### Lemma L3 (structure, A0, A4, acyclicity)

Every input port of every physical tile faces exactly one output port or one source. Every output
port faces exactly one input port or the sink. Every non-port edge faces a non-port edge or an empty
cell. Every source sits at the far port of a straight wire (inW, inS) or at the S port of a CONST.
The port graph is acyclic.

*Proof.*

1. **Physical successors.** Write each path of Lemma L1 as a physical sequence.
   - A tile at (0, 0) of macro (i, r) with an E output: the padding (1, 0) → (2, 0) follows, and the
     E port of (2, 0) faces the W port of (0, 0) of macro (i + 1, r).
   - With an N output:
     - in a non-bus row, its N port faces the S port of (0, 0) of macro (i, r + 1);
     - in a bus row, the padding (0, 1) follows, and its N port faces (0, 0) of (i, r + 1);
     - for a block, the N port of block cell (0, 1) faces (0, 0) of (i, r + 1).
   - inW at (2, 0) faces the NAND's W port at (0, 0) of (c_j, R_j).
2. **Path successors.** In each path of section 3.4, the next abstract cell of (i, r) is (i + 1, r)
   for an E output and (i, r + 1) for an N output. It holds a tile with the matching input:
   - a vertical's range is contiguous;
   - every active bus column holds a tile with a W input (Lemma L1);
   - the end cells are as listed: tap → first vertical cell; last vertical cell → TURN_SE or
     retimer S; TURN_SE → WIRE_WE or retimer W; WIRE_WE → NAND W; retimer N → rcopy → NAND S;
     NAND N → ocopy → Bus TURN_SE.
3. **Ends.** Every output port is matched except the E port of the last padding at (W, B(m − 1)),
   which is the sink. Every input port is matched except the three source ports. The cells beyond
   the sources and the sink are empty:
   - west of inW, the cells (0, 0) and (1, 0) of macro (c_j − 1, R_j) and macro (c_j − 2, R_j) are
     empty, since a is an input;
   - below inS, the cell (c_j, R_j − 2) is empty, since b is an input;
   - below a CONST, see Lemma L4;
   - east of column W, nothing is placed (`vertical` and `taps` return None for i ≥ W).
4. **Non-port edges.** Suppose a port edge of tile T faces tile T′. By steps 1–3, T′ is T's path
   neighbour and the facing edge of T′ is the matching port. So any facing pair with a port on one
   side is a matched port pair, and a non-port edge never faces a port. That is A0.
5. **A4.** This follows from the placement of the sources (`layout2.py:357-377`; the W source at the
   inW cell, `layout3.py:255-262`).
6. **Acyclicity.** Every matched port pair goes E or N, so X + Y strictly increases along the port
   graph. ∎

#### Lemma L4 (the rules around constants and blocks: A1, A1x, A2, A3, A5, RING, KX)

*Proof.* Let a block sit at abstract (i, B(s)) with physical anchor (X, Y) = (3i, Y(B(s))). Let v be
the vertical of gate j that passes there.

1. **A1 (constant S edge).** The cell below CONST is (c_j, y0_j − 1). By Lemma L0, y0_j − 1 < R0.
   Below R0 only constant columns and inS cells exist: inS of gate j′ is at row R_{j′} − 1 ≥ 1, and
   it lies only in a column without a constant column. A column holds one constant column. So the
   cell is empty. Below R0 + 2, Y(r) = r, so the physical cell is the same.
2. **A2, A3.** They are vacuous: no parity W→E or E→W tile is placed (the image of `_cell` and
   `macro`).
3. **Bus rows crossed by a vertical satisfy B(s) ≤ R_j − 4.** The a-range ends at R_j − 1 (ρ = 5),
   and the b- and k-ranges end at R_j − 3 (ρ = 3). Bus rows have ρ = 2.
4. **A5, W side.** The cell (X − 1, Y) is (2, 0) of macro (i − 1, B(s)). Since start(s) ≤ i ≤ end(s),
   column i − 1 ≥ c_{s−n} holds the bus TURN_SE or a bus cell with an E output: a FANOUT, a WIRE_WE
   or a block. It is not a TURN_WN, because i − 1 < end. So (2, 0) is E padding, a WIRE_WE.
5. **A5, S side.** The cell (X, Y − 1) is (0, 0) of macro (i, B(s) − 1), a non-bus row (ρ = 1).
   - It is a vertical cell of v: B(s) − 1 > B(a) or B(b) for a branch, and B(s) − 1 ≥ R0 + 1 > y0_j
     for a constant column (Lemma L0).
   - It is neither a tap nor a turn nor the CONST. So it is a WIRE_SN.
   - Lemma L0 is the step that excludes the CONST feeder, which `straight()` in `layout3.py:434-438`
     would have accepted.
6. **N and E readers, KX.**
   - The cell (X, Y + 2) is (0, 0) of macro (i, B(s) + 1). By step 3, B(s) + 1 ≤ R_j − 3, so it is a
     vertical cell of v, a WIRE_SN.
   - So no block ever feeds a NAND at N, and KX holds for both variants. The block's downstream
     context at N is always the wire of its harness.
   - The cell (X + 2, Y) is the block's E padding, a WIRE_WE.
7. **A1x and RING.**
   - Rows with ρ ∈ {1, 3} contain no tile with an E output. The tiles with E outputs are the TURN_SE
     cells (ρ = 0, 4, 2), ain and inW (ρ = 0), and bus cells (ρ = 2). So in the macros of rows
     B(s) − 1 and B(s) + 1, the cells (1, 0) and (2, 0) are empty.
   - The 16 cells (X − 1 … X + 2) × (Y − 1 … Y + 2) are:
     - the block (4 cells);
     - the four port neighbours: W feeder, S feeder, E reader, N reader;
     - (X − 1, Y − 1), (X + 1, Y − 1), (X + 2, Y − 1) and (X − 1, Y + 2), (X + 1, Y + 2),
       (X + 2, Y + 2): the cells (2, 0), (1, 0), (2, 0) of macros in rows with ρ ∈ {1, 3}, all empty;
     - (X − 1, Y + 1) and (X + 2, Y + 1): cells (2, 1) of bus macros, empty by Lemma L2.
   - So RING holds. A1x holds, because the W edge of block cell (0, 1) faces (X − 1, Y + 1).
   - The non-port edge cells of rule P are among the empty ring cells.
8. **Catalogue tiles that meet a block.** The only tiles within one cell of a block are its four
   port neighbours, all straight wires. These are exactly the neighbours in the block's harness and
   in the catalogue contexts of `certify_cross.md` §4. ∎

*Remark (shared padding).* Two blocks on one bus at adjacent abstract columns share one cell: the
E reader of the first is the W feeder of the second. The XOR has one such pair, at physical
(21, 11) and (24, 11).

- A5 asks only for a straight feeder, so the rule holds.
- The feeder's own W side then faces the E output collar of a block. That collar is the standard
  one (`certify_cross.md:71`).
- Whether the feeder's patch is congruent to a certified one is the single-edge coverage argument,
  H4. `certify_cross.md:170` lists block-to-block junctions as forbidden by A5; that contradicts the
  rule's text (Appendix A, item 16).

#### Lemma L5 (potential bound)

Call a port *signal* if it is not one of: the constant column's ports, the retimer's S port, the
rcopy ports, the NAND's S port when b is a gate, the S port of a block on a constant column, and
the block's N port on a constant column. Every signal input port at the (0, 0) cell of macro (i, r)
on edge e has

    P ≤ Φ_e(i, r) + 1.

*Proof.* Induction along the acyclic port order of Lemma L3.

1. **Base.** A source has P = 1, and an inW wire's NAND W port gets P = 16 ≤ Φ_W(c_j, R_j) + 1.
2. **Steps.** For each step to the next macro the latency λ (`eff_cat`, `layout3.py:84-103`) satisfies
   the needed inequality:
   - E steps need λ ≤ H = 69: WIRE_WE or FANOUT + 2 pads is 45; block W→E + 1 pad is 54 + 15 = 69;
     TURN_SE + 2 pads after an S input needs λ ≤ H − D: 45 ≤ 69.
   - N steps need λ ≤ V = 51: WIRE_SN 15 in a non-bus row; WIRE_SN + COPY_SN 33 in a bus row;
     block S→N 51.
   - W→N steps (tap at a bus row: FANOUT or TURN_WN 18 + pad ≤ 18 = 36) need λ ≤ V + D = 51.
3. **The block.** The block consists of two one-input paths, so its E arrival depends only on its W
   arrival. This is why a block on a constant column still satisfies the E bound.
4. **The gate block.** The NAND's N port is followed by ocopy (18) and reaches the TURN_SE of Bus(j)
   at (c_j, B(j)). It must arrive by Φ_S(c_j, R_j + 2) + 1 = Φ_W(c_j, R_j) + 2V + D + 1. Its arrival
   is max(P_W + 7, P_S + 13) + 11 + 18.
   - **W term.** P_W + 36 ≤ Φ_W(c_j, R_j) + 37 ≤ Φ_W(c_j, R_j) + 103.
   - **S term, b a gate.**
     - P_S = P_k + 42 (Lemma L6). With P_k ≤ t_j + 14 (Lemma L0), P_S + 42 ≤ t_j + 98.
     - Case t_j = Φ_W(c_j, R_j − 2) + 1 − e = Φ_W(c_j, R_j) − 107: the bound is Φ_W(c_j, R_j) − 9.
     - Case t_j = PW̄_j − 48: the bound is PW̄_j + 50 ≤ Φ_W(c_j, R_j) + 51.
     - Both are ≤ Φ_W(c_j, R_j) + 103. This is the constraint 4V + D ≥ K = 92, with margin.
   - **S term, b an input.** Then a is also an input, since a ≤ b. P_S = 16, so the arrival is
     16 + 42 = 58.
   - This step needs one fact from Lemma L6: the NAND's S port arrival is exactly P_k + 42. ∎

The checker's `bound_viol` (`layout3.py:403-418`) tests exactly this set of ports.

#### Lemma L6 (exact constant arrival, δ ≥ −6, rule (R))

For every gate j:

1. P(retimer S port) = P_k(j).
2. P(NAND S port) = P_k(j) + δ, with δ = 42, when b is a gate.
3. At the retimer, P(S) ≥ P(W) − 6.
4. At the NAND, P(S port) ≥ P(W port) − 6.
5. The S slot is never earlier than the W slot. Hence rule (R) holds at every NAND and retimer:
   - the later input is S, with spacer 0 by Lemma L7;
   - on a tie at the slots, S still carries spacer 0.

*Proof.*

1. **Retimer S arrival.**
   - The constant column has N_j cells in rows y0_j … R_j − 3 (Lemma L0: it reaches below R0 + 1).
   - Its rows above R0 are R0 + 1 … R_j − 3, which is 6j − 3 rows. Among them are exactly the j bus
     rows B(0) … B(j − 1) (B(j − 1) = R_j − 4).
   - X_j of these are crossings (51 hops each) and j − X_j are plain passes (WIRE_SN + COPY_SN,
     33 hops each). The other N_j − j cells are WIRE_SN or CONST, 15 hops each.
   - The source has P = 1. Summing gives P_k(j). Lemma L0 guarantees that X_j counts every crossed
     bus.
2. **NAND S arrival.** The path retimer S → retimer gate → N port → rcopy → NAND S has
   13 + 1 + 10 + 18 = 42 hops. The retimer's S input is late by part 3, so the gate fires at
   P_k + 13 + 1.
3. **Retimer.** P_k ≥ t_j ≥ Φ_W(c_j, R_j − 2) + 1 − e ≥ P(retimer W) − e (Lemma L5).
4. **NAND.**
   - If b is a gate: P(S port) = P_k + 42 ≥ t_j + 42 ≥ PW̄_j − e ≥ P(W port) − e. The last step uses
     Lemma L5, or P(W) = 16 for an input.
   - If b is an input, then a is an input too: both ports have P = 16 and δ = 0.
5. **Slots.** The slot arrivals are P(W) + 7 and P(S) + 13. So δ ≥ −6 means the S slot is not
   earlier than the W slot. ∎

*What is not proved here.* The NAND is certified at δ ∈ {−6, …, +24} only
(`certify_local3.md` §4). The block is certified at δ ∈ {−36, …, +48} only (`certify_cross.md` §5).
The layout produces far larger offsets:

- retimers ≥ +225 and NANDs up to several hundred (`layout3.md` table);
- blocks −291 … +273 in the XOR (`layout3.md` §6).

Above the measured range, the plateau argument is needed (H5).

#### Lemma L7 (values and spacers at every port)

Let p(s, x) = cross_par(s, x) be the number of crossings of Bus(s) in columns start(s) … x − 1, mod 2.
Write g_s for the value of gate s. Then:

1. Bus(s) carries (¬g_s ⊕ p, p) on arrival at column x.
2. Every tap delivers (¬g_s, 0) to the first cell of its branch.
3. Branch a delivers (g_a, 1) to the NAND's W slot. Branch b delivers (g_b, 1) to the retimer's W
   slot.
4. The constant delivers (1, 0) to the retimer's S slot.
5. The retimer delivers (g_b, 0) to the NAND's S slot.
6. Every gate has spacer 1, and its N port carries (¬g, 0).
7. A block at (i, B(s)) on vertical v has σ(W) = p(s, i), and σ(S) = 1 if v is a branch, 0 if v is
   a constant column. This is the declared variant.

*Proof.* Induction over j, using Lemma L6 for the timing.

1. **Gate output.** Gate j's slots carry (g_a, 1) and (g_b, 0), and S is late or tied (L6). The
   structural spacer is NAND(·, 0) = 1 or NAND(1, 0) = 1. So the gate is (g_j, 1). The N port has
   parity 1, giving (¬g_j, 0). ocopy and TURN_SE are even.
2. **Bus.** Each block on the bus is W→E odd, so it flips value and spacer. WIRE_WE, FANOUT and the
   padding are even. This gives part 1.
3. **Taps.** A tap is even, and its padding has parity p (`layout3.py:216-221`). So the branch's
   first cell sees (¬g_s, 0).
4. **Vertical rows.** Every abstract row of a vertical is odd: WIRE_SN, WIRE_SN + COPY_SN, or the
   block S→N.
   - **Branch a** has k_a = R_j − 1 − B(a) = 6(j − a′) − 3 rows, which is odd. Then TURN_SE and
     WIRE_WE are even, and the slot path has parity 0. So the W slot sees (g_a, 1).
   - **Branch b** has k_b = R_j − 3 − B(b) = 6(j − b′) − 5 rows, also odd. So the retimer's W slot
     sees (g_b, 1).
5. **Retimer.** It computes NAND(g_b, 1) = ¬g_b with spacer NAND(·, 0) = 1. Its N port gives
   (g_b, 0), and rcopy is even. This is part 5.
6. **Constant.** The column has N_j odd cells, and its source is (1 ⊕ q, q) with q = N_j mod 2
   (`layout2.py:372-373`, Remark 1.7a). So the retimer's S slot sees (1, 0).
7. **Blocks.**
   - The W input of a block at column i is the bus value at i: σ(W) = p(s, i).
   - Its S input sees the vertical's spacer before row B(s).
   - Counting backwards from the consumer slot: rows B(s) … R_j − 1 (a) or B(s) … R_j − 3 (b, k)
     number 6(j − s′) − 2 or 6(j − s′) − 4, which is even.
   - So σ(S) equals the spacer at the consumer slot: 1 at a W slot (a, b), 0 at the retimer's S
     slot (k).
   - This is the parity count of `layout4.md` §2. ∎

#### Lemma L8 (port arrival mod 3)

Every port has P ≡ 1 (mod 3).

*Proof.* Sources sit at class-A ports with P = 1. Every tile path is a multiple of three hops
(section 3.3). The NAND adds max(slot) + 1 + 10 with slots ≡ 2, giving ≡ 1. This is Lemma 3.2
applied to the layout. ∎

#### Lemma L9 (read-out)

After normalisation, the read-out port carries the circuit's output value, with spacer 0.

*Proof.*

1. By (N1) the output is gate m − 1, so start(s) = c_{m−1} + 1 = 3m = W = end(s).
2. Bus s has one column, W. There, `vertical` returns None, so the bus has no crossing and
   p(s, W + 1) = 0.
3. By Lemma L7 the bus carries (¬g_{m−1}, 0). By (N2), ¬g_{m−1} is the original output.
4. The sink polarity printed by `psinks` (`layout3.py:264-269`) is 1 ⊕ p = 1. It describes the
   normalised gate, and is consistent with this. ∎

COMPUTED check: 60 random circuits with the appended NAND(o, o) gave polarity 1 at every sink, and
a read-out equal to the original output.

- This was a one-off run, not in any output file. It used the scripts unchanged, so it can be
  repeated.
- Without normalisation the polarity is 1 ⊕ p and depends on the circuit. `layout3.md` measured
  4494 flipped read-outs. PROOF.md's statement "polarity 1" was wrong for layouts with blocks
  (Appendix A, item 15).

#### Lemma L10 (size, clock, logspace)

1. **Width.** At most 3(W + 1) = 9m + 3 physical columns.
2. **Height.** N_j ≤ 33j + 6, so y0_j ≥ −27j − 6. The grid spans abstract rows y0 … 6m + 1, plus m
   bus rows of extra height. So the height is at most 34m + O(1) rows, and there are O(m²) cells.
   - Each cell holds at most 48 islands (a block quarter, `certify_cross2.md:101`). So N = O(m²)
     islands, and the J matrix has N² = O(m⁴) entries.
   - Measured: height/m ≤ 33.3 on 30 random circuits; 1332 rows at m = 40 (`layout3.md`, growth).
3. **Clock.**
   - The read-out arrives at P_out ≤ Φ_W(W + 1, B(m − 1)) + 1 = 69·3m + 51(6m − 1) + 1 = 513m − 50.
   - The reduction runs T = ⌈(513m − 48)/3⌉ cycles, the last one truncated after evaluate A. The
     last evaluation index is then 3T − 2 ≥ P_out, so the read-out shows its final value (Theorem 1).
   - This is O(m) cycles.
4. **Logspace.** Every quantity used by `pcell` is either arithmetic with catalogue constants on
   numbers of size O(m), hence O(log m) bits, or a loop with O(log m)-bit counters:
   - j = ⌊i/3⌋ and residues;
   - end(s): one loop with a running maximum;
   - active, taps, vertical;
   - X_j: a nested loop;
   - t_j, need_j, N_j, y0_j, P_k;
   - cross_par: one loop over the bus columns with `vertical` inside;
   - inv, macro, svar;
   - the source values and spacers.
   There is no recursion over depth and no gate evaluation. Logspace functions compose, so the
   physical grid, the source list and the sink are logspace.
5. **Island level (H11).**
   - The island index is a prefix count over cells in a fixed order: a loop calling `pcell`.
   - Positions are the cell offset (3i·S, Y·S) plus a constant per-type table.
   - Start values follow from Lemma L7 and a constant per-type table indexed by the port spacers
     (and the variant for blocks).
   - Thresholds come from a constant table per (type, variant, island).
   - The field sequence is T − 1 copies of the 6-step cycle plus steps 1 and 2.
   - J_ij is computed to b = O(log N) bits from two positions with coordinates of O(log m) bits.
     Arithmetic on O(log m)-bit numbers runs in O(log m) space.
   - Which positions (ideal Q(√3) or binary64) and how b relates to the margins is H6. ∎

*Proof of the height bound.*

1. t_j ≤ max(513j + 13, PW̄_j − 48) ≤ 513j + 73, since PW̄_j ≤ Φ_W(c_j, R_j) + 1 = 513j + 121.
2. fix_j ≥ 33j.
3. So need_j ≤ (480j + 72)/15 + 1 < 32j + 6, and N_j < 33j + 6.

#### What the checker asserts, and which lemma covers it

The checker is `check3` + `adjacency3` + `verdict3` of `layout3.py`, extended by `check4` and
`s_feed` of `layout4.py`. It ran on 1000 random circuits (`layout4.py tests`) and 2000
(`layout3.py tests`) with 0 failures. The mutation runs show that every check can fail.

| code check | line | covered by |
| --- | --- | --- |
| no overlap of physical cells | `layout3.py:307` | L1, L2 |
| one driver per input, one consumer per output | `layout3.py:321`, `:326` | L3 |
| every item evaluated (no cycle, no gap) | `layout3.py:399` | L3 (acyclicity) |
| P ≡ 1 mod 3 at every port (`P_mod`) | `layout3.py:388` | L8 |
| rule (R) at every NAND and retimer (`R_viol`) | `layout3.py:355` | L6, L7 |
| S slot spacer 0 and S slot not earlier than W (`tile_cond`) | `layout3.py:357` | L6, L7 |
| gate spacer 1 (`spacer_viol`) | `layout3.py:360` | L7 |
| slot values: NAND (g_a, 1, g_b, 0), retimer (g_b, 1, 1, 0) (`slot_mismatch`) | `layout3.py:369`, `:374` | L7 |
| P_k equals the closed form and t_j ≤ P_k ≤ t_j + 14; NAND S = P_k + δ (`exact_viol`) | `layout3.py:377`, `:423` | L0, L6 |
| P ≤ Φ + 1 at signal ports (`bound_viol`) | `layout3.py:418` | L5 |
| read-out equals the circuit (`outputs_ok`) | `layout3.py:429` | L7, L9 |
| A0 (ports, open ports) | `layout3.py:469`, `:474`, `:476` | L3 |
| A1 (KEEP_CLEAR edges) | `layout3.py:471` | L4 step 1 |
| A2, A3 | `layout3.py:487`, `:478` | L4 step 2 (vacuous) |
| A4 (sources in straight wires / CONST) | `layout3.py:492`, `:494` | L3 step 5 |
| P (block port neighbours straight, non-port edge cells empty or parallel) | `layout3.py:505`, `:509` | L4 steps 4–7 |
| RING (`A5` in the code) | `layout3.py:518` | L4 step 7 |
| `s_contract`: propagated σ(S) = declared variant | `layout4.py:98-113` | L7 part 7 |
| `s_feed`: S feeder of every block is a WIRE_SN | `layout4.py:87-95` | L4 step 5 (via L0) |
| `pcell` = expansion | `layout4.py:157-172` | L2, L10 |

What the lemmas cover that the checker does not:

- the logspace claim, which the checker tests only as the equality of `pcell` and the expansion;
- the general m, where the checker covers m ≤ 30;
- the real constants: the random tests vary the block latencies in [30, 90], and Lemma L0 is proved
  only for the real catalogue.

What the checker covers that the lemmas do not need: the random-catalogue variants.

---

## 4. Correctness

**Theorem 0 (conditional P-hardness).** Suppose hypotheses H1–H12 of section 6 hold. Then ASI-PRED is
P-hard under logspace reductions, in the parallel-threshold model with classes at 0°, 60° and 120°
and a constant ratio of field and coupling to threshold. With Theorem 2.1 it is then P-complete.

*Proof structure.* The reduction is normalisation (section 3.1) followed by layout procedure 4 and
the island-level instantiation (Lemma L10.5). Correctness is the chain:

    Theorem L (this draft): rules, contract, (S) inputs, read-out
      → Theorem 1 (ideal trace satisfies H1)
      → Theorem 2 (shift) + translation
      → Theorem 3′ (physical = ideal under LC(k, r_k) and H_far, per-island radius)
      → Theorem 4′ (composition from tile certificates, block variants included)
      → its hypotheses: certify_local3 (16 types), certify_cross2 (two block variants),
        far field (H3), coverage (H4), plateau (H5), geometry (H6).

### 4.1 Rule (R), lemmas L1 and L2 of `compose_sched.md`

**Definition 4.1 (rule (R)).** Start from the spacer state. At every NAND gate, the input that
arrives last must have spacer 0. On a tie, at least one input must have spacer 0.

These are design rules, not steps of the chain. By `certify_local2.md:102-111`, the late-input
clause of (R) *is* condition (S) at a gate. The race of L2 is a field condition of LC. Lemma L6
proves (R) on every layout. (To avoid a name clash with the layout lemmas, the lemmas of
`compose_sched.md` are written here as "L1cs" and "L2cs". Both are ARGUED and superseded by
Theorem 1.)

**Corollary 4.2 (gate set; PROVED as a remark, `compose_inv.md:10-14`).** Under (R), a gate-driven
late input arrives on an odd wire. The inverter, used as a retimer, completes the gate set.

### 4.2 Inverter and retimer

**Lemma 4.3 (inverter / retimer; PROVED on the ideal traces, `compose_inv.md`).** Let
inv = NAND(g′, k), where:

- g′ is an even wire from gate g (value g, spacer 1);
- k is a chain from a frozen +1 source with spacer 0;
- P(k) ≥ P(g′).

Then (R) holds at inv, inv has spacer 1 and value ¬g, and an odd wire from inv carries (g, 0).

In layout procedure 4 the retimer sits under every NAND's S port. Lemmas L6 and L7 are the in-layout
proof of the hypotheses of Lemma 4.3.

### 4.3 Theorem 1

**Theorem 1 (PROVED, `certify_local2.md` §2).** Let an array satisfy (D1)–(D4) and (S), and start in
the spacer state. Then for every input assignment, the ideal trace satisfies

    H1(j): j shows its start value before its first evaluation, σ_j at every evaluation index
           τ < P(j), and one final bit f_j at every τ ≥ P(j),

and f_j is the value of j's Boolean formula on the inputs. ∎

(S) holds on a layout of procedure 4 by Theorem 4′, step 1. Its inputs are Lemma L7 at every port,
and each tile's certified (S) inside.

### 4.4 The local certificate and Theorem 2

**Definition 4.4 (LC(k, r)).** For island k and radius r:

- **patch** N(k, r): the islands within distance r of k;
- **boundary** B: the islands outside N that feed a patch island, plus frozen sources;
- **configurations**: for every β ∈ {0, 1}^B, the ideal semantics inside the patch, with every
  boundary island following H1 with bit β_b. Conf(k) is the resulting set of configurations;
- **six condition kinds**, interval bounds on the near part of F_k: on, off, hold, reset, idle,
  frozen;
- **far part**: islands outside N.

LC(k, r) passes with threshold hc_k and budget Φ if every condition holds with margin > Φ.

The boundary islands lie outside N(k, r), so their couplings to k are part of the far part. They
enter the near bounds only through their labels (σ, P relative to k).

**Theorem 2 (shift invariance; PROVED, `certify_local2.md` §3).** For a source-free patch,
Conf_0 ⊆ Conf_3 = Conf_6 = … Hence a source-free patch certified at D = 3 passes at every absolute
arrival with the same relative labels. ∎

**Translation (PROVED for exact geometry).** J depends only on p_k − p_j and the two classes. For
dyadic coordinates, translation is not exact (H6).

### 4.5 Theorem 3 (common radius)

**Theorem 3 (PROVED, `certify_local2.md` §4).** Let an array satisfy (S) and start in the spacer
state. Let every island k pass LC(k, r) with threshold hc_k and budget Φ_k, where

    (H_far)   Φ_k ≥ Σ_{j ∉ N(k, r)} max |J_kj|.

Then for every input assignment and every sequential flip order, the physical state after every
field step equals the ideal state. ∎

### 4.6 Per-island radius: Theorems 3′ and 4′

`certify_cross.md` §2 argues that the proof of Theorem 3 never uses one radius for all islands. Here
that argument is written as a proof.

**Definition 4.5 (radius assignment).** A radius assignment gives every island k a radius r_k > 0.
LC(k, r_k) is Definition 4.4 with r = r_k. (H_far)′ is

    Φ_k ≥ Σ_{j ∉ N(k, r_k)} max |J_kj|      for every k.

**Theorem 3′ (PROVED).** Theorem 3 holds with LC(k, r) and (H_far) replaced by LC(k, r_k) and
(H_far)′.

*Proof.* We go through the proof of Theorem 3 (`certify_local2.md` §4) and record, for each step,
which radius it uses.

1. **Step (a) (the ideal patch is enumerated).** This is a statement about one island k.
   - It takes β_b = f_b for the boundary B_k of N(k, r_k).
   - It uses Theorem 1 for the boundary islands. Theorem 1 does not involve any radius.
   - It uses the equality of the local and the global ideal semantics on the islands of
     N(k, r_k).
   - None of this refers to the radius of another island. So the ideal configuration of N(k, r_k)
     at step t lies in Conf(k), the set LC(k, r_k) enumerated.
2. **Step (b) (box invariant).** The invariant I is global: every island of the acting class at
   its ideal before or after value, every other island at its ideal value. But the step "island i
   flips" uses only island i's data:
   - its near field lies in the interval that LC(i, r_i) computed for the configuration of
     (a). Under I, every island of N(i, r_i) sits at a value that LC enumerated: fixed islands
     exactly, acting islands over their hull;
   - its far field lies in [−Φ_i, Φ_i] by (H_far)′ for i, because I bounds nothing outside
     N(i, r_i) except by |s_j| = 1;
   - its threshold is hc_i.
   The case analysis (idle, frozen, off, on with hold, reset) then forbids every flip of i other
   than before → after. Different islands may use different radii, because each case is checked
   against the flipping island's own certificate.
3. **Step (c) (termination at the ideal state).** This is again per island: an "on" island at −1
   or a reset island at +1 could flip, by its own on or reset condition, with its own radius.
4. The induction over field steps is unchanged. ∎

**Lemma 4.6 (interior patches are layout-independent; PROVED).** Let Q be the closed 2 × 2-cell
square of a block, k a block island, and d_k the distance from k to ℝ² ∖ Q. Assume:

- (i) every island of another tile lies in ℝ² ∖ int(Q);
- (ii) r_k < d_k.

Then N(k, r_k) consists of block islands only. As a set, with positions and classes, it is the same
in every layout.

*Proof.* An island j of another tile lies in ℝ² ∖ int(Q), so |p_j − p_k| ≥ d_k > r_k. The block's
own islands have fixed positions relative to its anchor. ∎

For the rule r_k = min(8, max(3, ⌊d_k⌋ − 1)) (`certify_cross.md:53`), every island with r_k > 3
has r_k ≤ ⌊d_k⌋ − 1 < d_k. So (ii) holds.

- Hypothesis (i) is a property of the grid: tiles are confined to their cells. The script asserts it
  in every context and in the layout4 XOR ("no patch with r_k > 3 leaves the block").
- Islands with r_k = 3 are treated like catalogue islands, by collar types (P3′ and H4).

**Theorem 4′ (composition with per-island radii and block variants; PROVED conditionally).** Let a
layout be produced by procedure 4 (Theorem L) and instantiated with the fixed thresholds:

- `certify_local3` for catalogue islands;
- HX_S0 or HX_S1 by declared variant for block islands.

Use radius r = 3 for catalogue islands and r_k for block islands. Suppose:

- (P1)–(P5) hold for the 16 catalogue types (COMPUTED, `certify_local3.md`);
- (P1)–(P5) hold for CROSS_S0 and CROSS_S1 under their contracts (COMPUTED, `certify_cross2.md`,
  H1);
- the coverage argument holds: every r = 3 patch in a legal layout is congruent to a certified one
  (H4);
- the plateau holds for the offsets beyond the certified ranges (H5);
- (H_far)′ holds with Φ_k = Φ_far(k) < Φ_tol(k) for every island (H3);
- the geometry is robust (H6).

Then for every input and every flip order the physical state after every field step equals the
ideal state, and the read-out carries the circuit value from its arrival on.

*Proof.*

1. **(S) and labels.** By Theorem L (Lemma L7), every tile receives at its input ports the spacers
   its contract names:
   - NAND: σ(W) = 1, σ(S) = 0;
   - block: σ(S) equal to its variant, σ(W) ∈ {0, 1}, both certified;
   - wires: free.
   By Lemma L6 every NAND's offset is ≥ −6. By Lemma L8 every block's offset is ≡ 0 mod 3, and both
   kinds are covered by the certified range or by H5. So each tile's certified (S) applies inside
   it, and (S) holds globally. Theorem 1 applies.
2. **Catalogue islands.** By Theorem L part 2 the layout obeys A0–A5, RING and KX. Then:
   - by H4 the patch is congruent to a certified patch of `certify_local3` or of `certify_cross`
     (the 21 catalogue islands whose r = 3 patch contains block islands, checked against both
     variants, `certify_cross2.md:88-90`);
   - by Theorem 2 and translation (H6 for dyadic geometry) the near bounds are the certified ones.
3. **Block islands with r_k > 3.** By Lemma 4.6 the patch is the same island set in every layout.
   Its labels are determined by:
   - the variant's σ(S);
   - σ(W) ∈ {0, 1};
   - the relative arrival through the offset δ;
   - the fixed hop structure.
   All of these are enumerated by the variant's 66 or 68 contexts, up to H5 for |δ| outside
   −36 … +48. Feeders and readers are the harness's straight wires (Lemma L4). So LC(k, r_k) holds
   with the variant's threshold.
4. **Block islands with r_k = 3.** These are treated as in step 2, with the block's collar types
   (`certify_cross.md` §3) and A5.
5. **Far part.** (H_far)′ by H3.
6. **Conclusion.** Theorem 3′ applies. The ideal semantics of the layout is the circuit by
   Theorem 1 and Theorem L parts 3 and 4. ∎

### 4.7 The crossing block (H1)

**History.** `certify_cross.md` ran the block through the machinery of `certify_local3`. At
r = 3 the far field fails at Xu3, because the block's own dense core is too close. With the
per-island radius r_k, 130 contexts certify, but the tolerance of one threshold over all four input
spacer pairs fails at Xu3: 0.004430 against Φ_far 0.005613, slack −0.001183. **Verdict: not
certified** (`certify_cross.md:164`).

**Result: two variants under a σ(S) contract (`certify_cross2.md`; COMPUTED, exact near bounds,
float far field).**

| variant | contexts | tightest island | Φ_tol | Φ_far | slack | verdict |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| CROSS_S0 (σ(S) = 0) | 66 | Xv3 | 0.007271 | 0.005599 | +0.001671 | CERTIFIED |
|  |  | Xu3 | 0.007766 | 0.005613 | +0.002153 |  |
| CROSS_S1 (σ(S) = 1) | 68 | Xv3 | 0.007303 | 0.005599 | +0.001704 | CERTIFIED |
|  |  | Xu3 | 0.007744 | 0.005613 | +0.002130 |  |

Source: `certify_cross2.md:20-26`.

What the result covers:

- **All 105 islands hold** in both variants. Every other island has slack ≥ +0.0052.
- **Contexts per variant:**
  - the harness;
  - offsets −36 … +48 for both σ(W);
  - open outputs at E and N;
  - turn S→E and parity S→N at N;
  - a NAND at N (S1 only).
- **Checks in every context:** (S) consistent, 0 σ disagreements, 0 L1 failures, no patch with
  r_k > 3 leaving the block.
- **Plateau** reached on both sides: the configuration sets are equal for δ ≥ +39 and δ ≤ −27.

**Controls (all fail, as required).**

- One threshold set over all contexts fails (−0.001183).
- Cross-variant thresholds fail at Xu3 (−0.004520 and −0.004497).
- Moved islands fail.

**Anchoring.** The four harness contexts are recomputed and equal the cache. The 130 original
contexts reproduce all 105 thresholds of `certify_cross`.

**Status of H1.** COMPUTED (exact near bounds), conditional on:

- H3 (far field: float, and Φ_far computed for every layout of catalogue tiles and blocks under
  A0–A5 and KEEP_CLEAR_CROSS by a worst case per cell, not for one layout);
- H4 (single-edge variation for the block's r = 3 islands);
- H5 (offset plateau beyond −36 … +48).

The layout's side of the contract (σ(S) by variant, straight feeders, KX) is proved in Theorem L.

**In-layout evidence (COMPUTED, `layout4.md` §4).** The XOR at island level has 4977 islands and 4
blocks, 2 of each variant.

- Ports: 1228 port comparisons with 0 mismatches.
- Measured σ(S) equals the declared variant at all 4 blocks.
- The variant's σ convention equals `certify_cross.build_x` at 4 × 105 islands.
- LC(k, r_k) at D = 3 on all 4970 computed islands, with the fixed thresholds and the design's own
  far sum (float): 0 failures.
- Smallest slack: crossing +0.005181 (S1, Xv3); NAND reader +0.006350.

This is one layout. It is evidence for Theorem 4′, not a substitute for it.

### 4.8 Far field (H3)

**Lemma 4.7 (packing bound; PROVED, `farfield.md`).** Σ_{r_j > R} |J_ij| ≤ 16α/(d²R) + 20α/(dR²). It
falls like 1/R and is not used in the chain.

**Lemma 4.8 (wire-pitch bound; PROVED under (W1)–(W4), `farfield_wires.md`).** Its pitch hypotheses
fail on the tile grid, so it is not used.

**Lemma 4.9 (direct ring sum with blocks; COMPUTED in floating point, `certify_cross2.md` §2,
`certify_cross.py` `far_x`).** The bound covers every island of every catalogue type and of both block
variants, in every layout that obeys A0–A5 and KEEP_CLEAR_CROSS. Φ_far(k), computed outside
N(k, r_k), bounds the far sum. It is computed as follows:

- the own tile is taken exactly;
- every cell within 8 rings takes the worst catalogue tile or block quarter allowed there, or the
  empty cell;
- a frozen source of any class sits at every W and S port;
- beyond 8 rings, Lemma 1.3 with N_max = 50, which is the largest option plus 2
  (`certify_cross.py:366`). The tail is 0.001337.

The couplings are binary64 values multiplied by (1 + 10⁻⁶), not exact outward enclosures.

**Results.** Every island holds in float:

- the thinnest catalogue island is the NAND reader: Φ_far 0.012629 against Φ_tol 0.012907, slack
  **+0.000278** (`certify_cross2.md:72`);
- the thinnest block island is Xv3, at +0.001671 (S0) and +0.001704 (S1);
- with RING imposed, which layout procedure 4 does (Lemma L4), the NAND reader's slack is +0.000330
  and Xu3's Φ_far drops to 0.004705. The verdict does not use the ring (`certify_cross2.md:109-117`).

> **[PLACEHOLDER: H3, `farfield_exact.*`, strand running in parallel.]**
> To be filled in:
> - an exact (outward-rounded, integer) far-field enclosure for every island of the 16 catalogue
>   types and both block variants, in every layout that obeys A0–A5, KEEP_CLEAR_CROSS (and RING, if
>   used);
> - the resulting slacks Φ_tol − Φ_far, in particular for the NAND reader (+0.000278 in float, and
>   +0.000330 with RING) and Xv3;
> - whether the tail is charged with the true block density or with N_max = 50 per cell;
> - the status line for H3: PROVED / COMPUTED-exact / failed.

### 4.9 Supporting evidence (not steps of the chain)

- Gadgets: `certify_gates.py`, `certify_exact.py`, `certify_strict.py`.
- Rule (R) designs: `compose_sched.md`.
- Inverter, full NAND, 4-NAND XOR: `compose_inv.md`.
- Tiles in harnesses and snapped compositions: `tiles*.md`.
- The crossing-free layouts at island level: `layout2.md`.
- The layout3 XOR with per-instance thresholds at r = 3: `layout3.md`.
- The layout4 XOR with fixed variant thresholds at r_k: section 4.7.
- flatspin runs, final state only.

---

## 5. The computer-assisted part

### 5.1 Arithmetic

- **Exact couplings** (`certify_exact.py:1-40`). Positions are taken in two readings, ideal
  (Q(√3)) and dyadic (binary64). Every quotient is enclosed and rounded **outward** to integers in
  units of 10⁻³⁰. The tile and layout certificates use the dyadic reading.
- **Local certificate** (`certify_local2/3.py`, `certify_cross.py`, `certify_cross2.py`). The near
  bounds are exact integers. The thresholds are exact integer midpoints. The block thresholds are
  exact in `CONTRACT_CROSS_S*[...]["hc_exact"]`; the `HX_S*` exports are printed floats
  (`layout4.md` §5 item 5).
- **Far ring sums.** Floating point × (1 + 10⁻⁶) plus an analytic tail. **Not exact (H3).**
- **In-layout far sums** (`layout3.py` `make_lc`, `layout4.py` `lc4`). Float |J| × (1 + 10⁻⁶) plus
  one unit per island.
- **Layout checkers.** Integer arithmetic on (value, spacer, P).

### 5.2 Which finite checks the chain uses

| check | script, command | arithmetic | output | establishes |
| --- | --- | --- | --- | --- |
| port contract, collars, LC on 123 contexts, thresholds, NAND offsets, far field (16 types) | `python certify_local3.py` (≈ 6 min) | exact near, float far | `certify-local3-2026-12-09.txt` | (P1)–(P5) for 16 types |
| block through LC at r_k, 130 contexts, offsets −36 … +48, controls | `python certify_cross.py` (≈ 43 min) | exact near, float far | `certify-cross-2026-12-09.txt` | contexts reused by the next row |
| two block variants, fixed thresholds, far field with blocks, controls | `python certify_cross2.py` (≈ 45 min; `CX_CACHE` ≈ 4 min) | exact near, float far | `certify-cross2-2026-12-09.txt` | H1 (given H3–H5) |
| Theorem 2 check, structural σ vs measured | `python certify_local2.py` | exact sets | `certify-local2-2026-12-08.txt` | sanity of Theorems 1, 2 |
| layout3 checker: 2000 random circuits, 11 mutations, ring-off census, growth | `python layout3.py tests` | integers | `layout3-2026-12-09.txt` | tests of Theorem L (without the variant) |
| layout4 checker: hand circuits, `pcell`, 1000 random circuits, 4 mutations | `python layout4.py tests` (≈ 6 min) | integers | `layout4-2026-12-09.txt` | tests of Theorem L |
| XOR at island level, LC(k, r_k) with fixed variant thresholds | `python layout4.py inst lc` (≈ 6 min) | exact near, float far | same | in-layout evidence (§4.7) |

The `.md` of each script gives its exact command and caveats. Supporting checks are listed in
section 4.9.

### 5.3 Reproduction caveats

- **Concatenated outputs.** Several committed output files are concatenations of runs:
  `layout3-2026-12-09.txt` and `layout4-2026-12-09.txt` (a `tests` run, then `inst lc`).
- **Appending outputs.** `tiles_cross2.py` appends to its own output file.
- **Import side effects.** `layout3.save()` writes from almost every function. `layout4.py` silences
  it (`layout4.py:40-42`). `certify_cross` rebinds `certify_local3.p` at import (`layout4.md` §5).
- **Cached block search.** The block search of `tiles_cross2` stops on wall-clock time.
  `certify_cross.py` stores block #1 as literals, and `layout3.py` caches it as JSON in the temp
  directory.
- **Platform.** The certificates run on the binary64 coordinates the scripts produce. Another libm
  could change their last bits.
- **One-off run.** The normalisation check of Lemma L9 (60 circuits) is not in any output file.

---

## 6. Gaps

### 6.1 Hypotheses of Theorem 0

| # | hypothesis | status | where |
| --- | --- | --- | --- |
| H1 | the crossing block satisfies (P1)–(P5) with fixed thresholds, as two variants CROSS_S0/S1 under the σ(S) contract, in every legal junction context | **COMPUTED** (exact near bounds; 66 / 68 contexts; slack ≥ +0.001671 against float Φ_far); conditional on H3, H4, H5 | `certify_cross2.md`; §4.7 |
| H2 | a layout procedure with the real block that keeps A0–A5, RING, KX, the port contract incl. the S contract, is logspace and polynomial | **PROVED** here (Theorem L, on paper); tested on 1000 + 2000 random circuits and 15 mutation types | §3.5; `layout4.md`, `layout3.md` |
| H3 | (H_far)′ for every island, catalogue and both block variants, every legal layout, with an **exact** enclosure | **OPEN** for exact. COMPUTED in float: thinnest NAND reader +0.000278, block Xv3 +0.001671. **[PLACEHOLDER: `farfield_exact.*`]** | §4.8; `certify_cross2.md` §2 |
| H4 | single-edge variation under A0–A5, KEEP_CLEAR_CROSS covers every r = 3 patch of every legal layout (catalogue and block edge islands, including the shared padding wire between two blocks) | **ARGUED**; measured on two hold-outs (249/249, 133/133) and congruence classes in the layout3 XOR | `certify_local3.md` §2; `certify_cross.md` §3; Lemma L4 remark |
| H5 | offset plateau: NAND for δ > +24 (layout δ up to several hundred), block for δ outside −36 … +48 (layout δ e.g. −291, +273) | **ARGUED**; plateaus measured (NAND equal from +6 to +24; block equal for δ ≥ +39 and ≤ −27) | `certify_local3.md` §4; `certify_cross.md` §5 |
| H6 | geometry: dyadic coordinates of translated tiles (coordinates of size O(m)·S in binary64) and J rounded symmetrically to b = O(log N) bits stay within every margin (thinnest +0.000278 in float) | **ARGUED** (translation checked to 3.6·10⁻¹⁵ on one harness) | `certify_local2.md:385-386` |
| H7 | the spacer start state is logspace computable | **PROVED** at the port level (Lemma L7 gives every port spacer in closed form) + **COMPUTED** per-tile tables (incl. the block convention, 0 mismatches over 4 × 105 islands) | §3.5; `layout4.md` §4 |
| H8 | a frozen constant late input is a special case of the enumerated boundary | **ARGUED** | `certify_local3.md` §9 |
| H9 | NAND-CVP (general, unbounded fan-out) is P-complete under logspace reductions | **CITING** | `literature/06` §4 |
| H10 | layout correctness for every circuit: planarity apart from blocks, acyclicity, parity, timing, δ ≥ −6, (R), S contract, read-out | **PROVED** here (Theorem L, Lemmas L0–L9) | §3.5 |
| H11 | island-level instance logspace and polynomial (numbering, coordinates, start values, thresholds, J to O(log N) bits, field sequence) | **PROVED** up to H6 (Lemma L10) | §3.5 |
| H12 | Theorems 3 and 4 with a per-island radius r_k | **PROVED** here (Theorems 3′, 4′, Lemma 4.6); hypothesis (i) of Lemma 4.6 asserted in every context | §4.6 |

### 6.2 Every step, labelled

| step | status | file |
| --- | --- | --- |
| model, kernel bound | PROVED | `farfield.md` |
| membership in P | PROVED | §2 |
| normalisation (output last, appended NAND(o, o)) | PROVED | §3.1 |
| Lemma A (arrival mod 3) | PROVED | `certify_local2.md` §1 |
| lattice parity | PROVED | `tiles_cross.md` §1 |
| inverter lemma | PROVED on ideal traces | `compose_inv.md` |
| Theorem 1 | PROVED | `certify_local2.md` §2 |
| Theorem 2 | PROVED; COMPUTED as a check | `certify_local2.md` §3 |
| translation, exact / dyadic | PROVED / ARGUED (H6) | `certify_local2.md` §3 |
| Theorem 3 / 3′ (per-island radius) | PROVED / PROVED here | `certify_local2.md` §4; §4.6 |
| Theorem 4 / 4′ | PROVED conditionally | `certify_local2.md` §5; §4.6 |
| 16 catalogue types: thresholds, collars, NAND offsets to +24 | COMPUTED | `certify_local3.md` |
| block: two variants, thresholds, offsets −36 … +48 | COMPUTED (H1) | `certify_cross2.md` |
| coverage by single-edge variation | ARGUED (H4) | `certify_local3.md` §2 |
| offset plateaus | ARGUED (H5) | §6.1 |
| far field with blocks | COMPUTED in float; exact OPEN (H3) | §4.8 |
| layout theorem (Theorem L) | PROVED here; tested | §3.5 |
| layout logspace and size | PROVED here (Lemma L10), measured to m = 40 | §3.5 |
| a circuit with crossings certified at island level with fixed thresholds | COMPUTED (XOR, float far sum) | `layout4.md` §4 |
| half adder at island level | OPEN (stage exists, not run) | `layout4.md` §7 |
| proofs machine-checked | **OPEN** (every PROVED row) | THEORY.md open step 5 |
| fabrication noise η | OPEN, outside Theorem 0; the float budget left is +0.000278 | §4.8 |

Every row that is not PROVED or COMPUTED maps to one of H3–H9.

### 6.3 Scope of the model

These limits hold even if H1–H12 are closed.

- **Point dipoles.** Real islands are extended.
- **Parallel-threshold rule.** The clock applies ±E/2 and ±R/2 to the classes it does not address.
  Under the Stoner–Wohlfarth astroid this would change every hold condition.
- **Zero temperature, sequential flips.** No thermal switching, no simultaneous flips.
- **Designed arrays and start state.** An arbitrary start state is not covered.
- **Per-island thresholds.** One per tile island and variant, with margins down to about 3·10⁻⁴
  of E (float).
- **Worst case, asymptotic.** The result would give no concrete time gap.

---

## 7. Related work

Unchanged from `PROOF.md` §7. All of it is taken from `literature/06-complexity-of-asi-prediction.md`,
whose read levels are mostly ABSTRACT or CITING:

- No hardness result is known for spin ice, nanomagnetic logic or QCA prediction.
- CVP is P-complete (Ladner; CITING). Planar CVP with negation is P-complete, while planar monotone
  CVP is in NC. So hardness in the plane needs negation or crossings, and this construction has both.
- Threshold and majority networks: P-completeness results by Goles, Montealegre et al., including the
  2D grid.
- Sandpiles: P-complete for d ≥ 3, open for d = 2.
- Zero-temperature Ising dynamics: P-complete for d ≥ 3.
- Hopfield convergence and the ratio bound (Haken & Luby).
- Logic gates in spin ice and NML, with no complexity results.

---

## Appendix A. The inconsistencies of `PROOF.md` §6.4, resolved

Each entry has the same parts:

- the correct statement and its evidence;
- where this draft uses it;
- whether the source document is still stale.

This task edited only this file, so "still stale" means the source still needs the correction.

1. **Source problem.**
   - **Correct:** general NAND-CVP with unbounded fan-out and equal operands. Crossings are routed
     through blocks.
   - **Evidence:** the generator draws any earlier signal (`layout2.py:150-158`). `end(s)` takes any
     number of taps (`layout2.py:219-229`). The XOR's four crossings are blocks
     (`layout4-2026-12-09.txt`).
   - **Here:** §3.1.
   - **Still stale:** THEORY.md:105-106 (planar CVP, fan-out 2).
2. **"At the end" vs read-out.**
   - **Correct:** the decision problem asks about the final state. The reduction's field sequence
     ends after evaluate A of its last cycle, so the class-A read-out island shows its last
     evaluation.
   - **Evidence:** the scripts read "right after the last evaluation step of its class"
     (`asi_clock.py:254-259`), and A is reset in step 5 (`asi_clock.py:263`).
   - **Here:** §1.6, Lemma L10 part 3.
   - **Still stale:** THEORY.md:82 states the question without the truncation.
3. **Coordinate bits.**
   - **Correct:** the instance contains J, not coordinates. The designed coordinates are a + b√3 with
     a, b ∈ ½Z of size O(m), so O(log m) bits in that representation. The certified coordinates
     are their binary64 roundings.
   - **Evidence:** `certify_exact.py:7-10`.
   - **Here:** Definition 1.8, Lemma L10 part 5. The gap between the readings is H6.
   - **Still stale:** THEORY.md:84 ("coordinates have O(log n) bits", without naming the
     representation).
4. **Clock projection sign.**
   - **Correct:** the two other classes see +a/2 and −a/2.
   - **Evidence:** `certify_exact.py:22`.
   - **Here:** §1.3.
   - **Still stale:** THEORY.md:110 ("half its amplitude (cos 60°)").
5. **Stale statements in `certify_local2.md`.**
   - **Correct:** a gate tile and a crossing block exist (`tiles_gate.md`, `tiles_cross2.md`,
     certified in `certify_local3.md` and `certify_cross2.md`). P3 with "no island within r of a
     corner" is replaced by P3′ with A2.
   - **Here:** P3′ in Theorem 4′.
   - **Still stale:** `certify_local2.md:422` and `:265`.
6. **Congruence count.**
   - **Correct:** only the `sig3` counts are reliable: 249/249 and 133/133. `certify_local2.signature`
     cannot tell NOT from ID and separates −0.0 from 0.0.
   - **Evidence:** `certify_local3.md:149-161`.
   - **Here:** H4.
   - **Still stale:** `certify_local2.md:387-391` (106/148).
7. **Far-field claim scope.**
   - **Correct:** (H_far) holds in floating point × (1 + 10⁻⁶), not exactly. It holds for the 16
     catalogue types in `certify_local3`, and for the catalogue plus both block variants under
     A0–A5 and KEEP_CLEAR_CROSS in `certify_cross2` §2. The thinnest island then drops from
     +0.000596 to +0.000278.
   - **Evidence:** `certify_local3.md:279`; `certify_cross2.md:62-90`.
   - **Here:** Lemma 4.9, H3.
   - **Still stale:**
     - `certify_local3.md:47` ("holds for every island of every legal layout");
     - THEORY.md:500-501 ("8 rings exact"; the couplings inside 8 rings are float, not exact).
   - **Fixed in the source:** THEORY.md:15, which now scopes it to "(float) … for the catalogue".
8. **Label clashes.**
   - **Correct:** three files use overlapping labels:
     - `farfield_wires.md` (A1)–(A4) are the wire-pitch hypotheses;
     - `certify_local3.py:134` A0–A4 are the adjacency rules;
     - `certify_cross.py:673` A5 is the straight-feeder rule;
     - `layout3.md` §4 and `layout3.py:518` "A5" is the empty ring.
   - **Here:** Definition 3.5 renames them W1–W4, A0–A5, RING.
   - **Still stale:** the "A5" key in `layout3.py:518` and `layout3.md` §4.
9. **Spacer of a source-fed W input.**
   - **Correct:** the contract requires σ(W) = 1 (`certify_local3.md:252`). A source-fed chain's
     spacer is a free choice of its first C island's start value (Remark 1.7a). The layout chooses 1
     (`layout2.py:365`).
   - **Evidence:** `tiles_gate.md:46-47` ("anything when it comes from a source") is right about the
     physics. The contract is the certified choice, and the layout makes it.
   - **Here:** Remark 1.7a, Lemma L7.
   - **Still stale:** no document contradicts this any more once the free choice is stated.
10. **CROSS interface.**
    - **Correct:** the real block is 2 × 2, W→E 54 NOT, S→N 51 NOT (`layout3.py:70-71`,
      `certify_cross.md` §9).
    - **Here:** §3.3, §3.4.
    - **Resolved:** `layout2.md:96` is history, superseded by layout3 and layout4.
11. **Spacer-front convention.**
    - **Correct:** the chain uses the structural σ. The "first six evaluations" convention of
      `tiles.md:67-70` is too short for long paths (`tiles_cross2.md:89`).
    - **Evidence:** the block's structural σ was checked against `certify_cross.build_x`, with 0
      mismatches over 4 × 105 islands (`layout4.md` §4).
    - **Here:** Definition 1.7, H7.
    - **Still stale:** the `tiles.md` table only.
12. **Status line.**
    - **Correct:** THEORY.md:3 now reads "9 December 2026".
    - **Resolved in the source.**
13. **Outdated "argued, not built".**
    - **Correct:** the inverter is built and certified (`compose_inv.md`), and it is used as the
      retimer.
    - **Here:** §4.2.
    - **Still stale:** `compose_sched.md:84` and `:131-132`.
14. **Size of the instance.**
    - **Correct:** N = O(m²) islands. The J matrix has N² = O(m⁴) entries of O(log N) bits. The
      clock has O(m) cycles.
    - **Here:** Lemma L10.
    - **Still stale:** THEORY.md:149-150 (no matrix size).

**New inconsistencies found in this revision.**

15. **Read-out polarity.**
    - **Correct:** the polarity is 1 ⊕ cross_par(s, W + 1) (`layout3.py:264-269`). It depends on the
      circuit: `layout3.md` §6 counts 4494 flipped read-outs. With normalisation it is always 1, and
      the appended NAND(o, o) makes s_j = +1 equivalent to the original output being 1.
    - **Here:** §3.1, Lemma L9.
    - **Was stale:** `PROOF.md` §1.6 and Lemma 3.7 ("read-out polarity 1").
16. **Block-to-block junctions.**
    - **Correct:** A5 (`certify_cross.py:673`) only asks for a straight feeder. A padding wire shared
      by two blocks satisfies it (`layout3.md:154-157`), and the XOR has one.
    - **Here:** Lemma L4 remark. Its LC coverage is part of H4.
    - **Still stale:** `certify_cross.md:170` ("A5 forbids them").
17. **CONST as a block feeder.**
    - **Correct:** it never occurs. Lemma L0 + L4 step 5 prove it, and `layout4.py:87-95` asserts it.
    - **Still stale:** `layout3.py:434-438` (`straight` accepts CONST) and `certify_cross2.md:160-163`
      ("a gap to close if layout4 keeps CONST feeders"). Both are moot.
18. **Patch radius in layout3's certificate.**
    - **Correct:** block islands need r_k. The Xv3 disjointness at r = 3 (−0.000183) was an artefact
      of using r = 3.
    - **Evidence:** `layout4.md` §5 item 2; layout4 has a common hc over four blocks with half-width
      +0.005622.
    - **Still stale:** `layout3.md` §6 "The block needs a W spacer contract" (its main finding) is
      superseded.
19. **"The S spacer varies".**
    - **Correct:** it is a fixed function of the vertical's kind (Lemma L7 part 7).
    - **Still stale:** `layout3.md:385`.
20. **Thinnest far-field slack.**
    - **Correct:** +0.000278 with blocks admitted (`certify_cross2.md:72`), not +0.000596.
    - **Here:** Lemma 4.9, H6.
    - **Was stale:** `PROOF.md` §4.8, §6.
21. **Potential origin.**
    - **Correct:** the code uses Φ_W(i, r) = H(i − C0 + 1) + V(r − R0 + 1) (`layout2.py:264-265`),
      which equals H(i − 1) + V(r − 1) with C0 = R0 = 2.
    - **Still stale:** the docstring `layout2.py:113` writes H(i − C0) + V(r − R0).
22. **N_max.**
    - **Correct:** a block quarter holds 48 islands. The far-field tail charges
      N_max = (largest option) + 2 = 50 (`certify_cross.py:366`).
    - **Evidence:** `certify_cross2.md:101` states the two numbers without the "+2"; the code
      explains it.
23. **"Exact" in THEORY.md's ring-sum line.**
    - **Correct:** float (`certify_local3.md:279`). See item 7.

## Appendix B. What changed against `PROOF.md`

- **Placeholders filled.**
  - §3.4: layout procedure 4 with the real block, ring and variants.
  - §4.7: the block as two certified variants.
  - H1 is now COMPUTED (conditional on H3–H5). H2 and H10 are PROVED.
- **New proofs.**
  - Theorem L with Lemmas L0–L10 (§3.5), including the check-to-lemma table.
  - Theorems 3′, 4′ and Lemma 4.6 (§4.6), the per-island radius as a proof.
- **Corrected.**
  - The read-out polarity, by normalisation (§3.1, L9).
  - The thinnest far-field slack (+0.000278).
  - The catalogue table: block variants; E/N spacers as σ ⊕ 1 instead of "measured".
  - The rule names (A1x, A5, RING, KX, W1–W4).
  - The free spacer at sources (Remark 1.7a).
  - The size bounds (Lemma L10: height ≤ 34m + O(1), ≤ 48 islands per cell, O(m) cycles).
- **Gap table.** It now has H1–H12. H12 is new (per-island radius) and PROVED. H3 holds the
  placeholder for the exact far field.
- **Not claimed.**
  - P-hardness: Theorem 0 stays conditional.
  - The proofs are not machine-checked.
  - H3, H4, H5, H6, H8 and H9 are open, argued or citing.

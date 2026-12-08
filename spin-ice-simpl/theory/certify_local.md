# A local certificate in the memoryless form (open step 1)

Code: `certify_local.py`. Output: `certify-local-2026-12-08.txt`. It builds on `certify_exact.py`
(exact couplings), `certify_strict.md` (the three logic gaps), and `compose_sched.md` (rule (R)
and lemma L1).

Reproduce, from `theory/` (about 4 min; it rebuilds the compose_sched layouts):

    python certify_local.py          # all designs, writes certify-local-2026-12-08.txt
    python certify_local.py quick    # NOT chain, NAND, failing example; writes no file (seconds)

## Why a new certificate

Every earlier certificate follows the ideal traces of ONE design from ONE start state, over all
of its inputs. That proves the design. It does not prove anything about a larger circuit built
from the same pieces, because the set of states a piece sees depends on the whole circuit. A
reduction needs a condition per island that looks only at a bounded neighbourhood, plus an
induction that carries it to any circuit assembled from certified pieces.

## Setting and labels

- **Model.** The three-class clock of `THEORY.md`: classes A, B and C; six field steps per cycle
  (reset B, evaluate A, reset C, evaluate B, reset A, evaluate C); the parallel-threshold rule;
  any flip order.
- **Design.** Every computed island reads only islands of its predecessor class (C → A → B → C)
  or frozen sources. There are no same-class copies (asserted).
- **Evaluation index τ.** τ counts the evaluate steps: A of cycle m is 3m−2, B is 3m−1, C is 3m.
  The C start values carry index 0.
- **Class states.** Before each field step, every class is in one of two states:
  - **R**: all −1, after a reset, or the A/B start;
  - **τ**: it shows the values of its evaluation τ.

  One class acts during the step and goes from its old state to its new one.
- **Phase position P** (`compose_sched.phase_pos`). A frozen C, A or B source has P = 0, 1 or 2.
  A wire island has P(pred) + 1. A gate has max P(inputs) + 1.
- **Spacer σ.** σ is the value an island shows before its arrival. Under (R), σ is computed from
  structure alone (`compose_sched.spacers`). Here it is measured on the global traces and
  compared with that function: it agrees on all four compose_sched designs.
- **Start state s0 (the spacer state).** Every C island starts at σ, and A and B start at −1.
  For the NOT chain and the NAND fan-out, which were built with an all-−1 start, s0 is obtained
  by a fixpoint: each C start is set to its own pre-arrival value, upstream first.

**H1(b), the history hypothesis for island b with final bit f_b.** A frozen source always shows
f_b. A computed island shows:
- its start value before its first evaluation;
- σ_b at every index τ < P(b), and the start equals σ_b for C;
- f_b at every index τ ≥ P(b).

This is L1 of `compose_sched.md`, written in τ instead of cycles.

## The certificate LC(k, r)

For an island k and a radius r:

- **Patch N(k, r).** Every island within distance r of k.
- **Boundary B(k, r).** Every island outside the patch that is a logical input of a patch
  island, plus the frozen sources inside the patch, keyed by their source name.
- **Far term Φ_k(r).** Φ_k(r) = Σ_{j ∉ N} max|J_kj|, using the outward integer enclosure of
  `ExactCert`.

**Enumerated.** The certificate enumerates every bit vector β ∈ {0,1}^B. For each β it runs the
ideal semantics **inside the patch only**:
- it starts from s0 restricted to N;
- each boundary island follows its H1 sequence with bit β_b;
- it runs for all cycles of the design.

Interior islands are computed, not enumerated; this is the cut. The number of states is 2^|B|
times the number of field steps. Configurations that give the same field term are merged.

**Checked, for every β:**

1. **Local L1.** k's own local history is σ_k before P(k), including its start if k is in C,
   and constant from P(k) on.
2. **Field conditions at every field step.** These are the conditions of `ExactCert.collect`:
   - on, off and hold for k in the evaluating class;
   - reset;
   - idle for k in a resting class;
   - frozen.

   Each patch island enters at its value, and the acting class enters over the hull of its old
   and new value. Every island outside the patch moves the bound by at most Φ_k: lower bounds go
   down by Φ_k, and upper bounds go up by Φ_k.
3. **A threshold exists.** hc_k is chosen inside the interval left by all conditions of k, as in
   `certify_strict.md` gap 1. A constant island is compared with its own hc. Every evaluate step
   must start at −1, which is asserted from the local trace.

Bounded, not enumerated: everything outside N(k, r), through Φ_k(r).

## Lemma (local certificate)

Let a design D satisfy the setting above, carry labels (P, σ) and start in s0. Suppose every
island k of D satisfies LC(k, r) with threshold hc_k, where Φ_k(r) is taken over all islands of
D outside N(k, r). Then for every input assignment and every flip order:

- (i) the ideal trace of D satisfies H1 for every island;
- (ii) the physical state after every field step equals the ideal state.

In particular, every gate island carries its gate value from evaluation index P on.

**Proof sketch.**

*(i), by induction over τ.* At τ = 0 the C islands show s0 = σ. Assume every island satisfies H1
at all indices below τ, and let k evaluate at τ.
- The global ideal values inside N(k, r) are produced by the same deterministic semantics as the
  local trace.
- The boundary islands of the patch follow H1 sequences by the hypothesis, with β = their true
  final bits (for an island not yet arrived, any bit; its value does not depend on it yet).
- So k's global ideal value at τ is the local trace's value for one β. Check 1 says that value
  is σ_k before P(k) and constant after it.

*(ii), by induction over field steps.* Assume physics equals the ideal state before step t. By
(i) and the determinism argument above, the islands in the patch show exactly one of the
enumerated configurations, and the others move k's field by at most Φ_k. Box argument
(`certify_strict.md`): take the first flip in step t that goes against the ideal semantics.
- Before it, every acting island lies between its old and new value, and all other islands sit
  at their values.
- So k's field lies in the certified interval, and check 2 forbids that flip.
- Hence each acting island flips at most once and the others never, so the step terminates.
- At the end, the on and reset conditions force every acting island to its target.

So physics equals the ideal state after step t. ∎

**Where (R) enters.** The lemma does not assume (R); the two checks carry its two clauses.

- **Late-input clause: check 1.** With a free bit on the early input, NAND(f_s, σ_t) must be
  constant before arrival, so a late input must have spacer 0.
- **Tie clause: check 2 only.** A tie of two spacer-1 inputs gives σ_g = 0, and L1 still holds:
  the gate moves 0 → final once. The race then shows up only in the field check.
  - The reader r of g sits in the patch of the input s, and r's value comes from the local
    trace, not from a free bit.
  - So the combination "s falls while r still holds f_r(0)" is enumerated exactly when the
    labels allow it.

Measured on the compose_sched spacer controls (output file, section "rule (R) controls"; trace
windows −0.0101, −0.0074, −0.0072):

- The tie gates (v in the trees, g1 in ripple-3) never appear among the check-1 failures.
- The downstream gate whose late input now carries spacer 1 (x, g2) fails check 1, together
  with the islands after it.
- Check 2 is negative at r = 3: −0.0177 at wux_10, −0.0161 at vi0, −0.0087 at g1i1. The last
  two are inputs of the tie gate. In tree BB the tightest island is an input of x, so that
  control does not separate the two clauses.
- A boundary island whose spacer is undefined (σ = None) also counts as a check-1 failure, for
  every patch that contains it.

**How the far field enters (η).** Φ_k(r) is the whole far-field budget. For an island of a
routed circuit, Φ_k(r) counts every island of the circuit beyond r, not only those of this
design. The wire-pitch lemma of `farfield_wires.md` bounds it: about 32αb⌈P/κ⌉/P³ for unrelated
wires, plus the related-wire-end term. The certificate therefore states what margin is left for
that bound:
- a design certified with its own Φ_k(r) and margin μ tolerates a further far field of μ/2 per
  island;
- fabrication noise η adds η·M_k on top, as in `ExactCert`. That term is not computed here.

**Locality.** LC(k, r) reads only the following: the geometry of N(k, r); fn of the patch
islands; the labels (σ, P) of patch and boundary islands; hc_k; and the number Φ_k(r). The
design-specific inputs are Φ and the absolute P (see the gaps).

## The radius

Scan r ∈ {1.05, 2, 3, 4, 6, 8, 12, ∞}; every number below is from the output file.

- **r = 1.05 (only the nearest neighbours) fails on all four compose_sched designs.** The loss
  comes from the hull far term (0.045 to 0.059), not from the logic: with the exact −1 class the
  windows stay positive (+0.006 to +0.019).
- **r = 2 passes everywhere.** The race structure fits inside it: gate and reader at distance 1
  from the reader-side input, the other input at distance 2 at most, and the input's own source
  at distance 1.
- **The chosen radius is r = 3.** It passes with margin on every rule design. Its far term in
  these layouts is at most 0.011, and |B| ≤ 4.

## Results (α = 0.03, E = 1, R = 1.4; exact integer bounds, shown as floats)

The NOT chain and the NAND fan-out run from their spacer start. Their trace windows from the
all-−1 start of `certify_exact` are +0.050519 and +0.039513.

| design | islands | trace window | local window, r = 3 | local, r = 6 | local, r = ∞ | max far Σ\|J\|, r = 3 | max \|B\| (r = 3) | states, r = 3 (unique / raw) | pass (r = 3) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| NOT chain 12 | 13 | +0.050979 | +0.047804 | +0.050407 | +0.050979 | 0.0026 | 1 | 278 / 936 | yes |
| NAND fan-out 2 + chains | 12 | +0.039513 | +0.038434 | +0.039513 | +0.039513 | 0.0030 | 2 | 384 / 1056 | yes |
| tree, x in B | 50 | +0.035742 | +0.027990 | +0.034033 | +0.035742 | 0.0093 | 4 | 2283 / 17292 | yes |
| tree, x in C | 52 | +0.024885 | +0.017788 | +0.022214 | +0.024885 | 0.0108 | 4 | 2443 / 18216 | yes |
| ripple, depth 3 | 32 | +0.034809 | +0.031149 | +0.033325 | +0.034809 | 0.0087 | 4 | 1270 / 8640 | yes |
| ripple, depth 4 | 40 | +0.035491 | +0.027517 | +0.033599 | +0.035491 | 0.0091 | 4 | 1552 / 11880 | yes |
| failing example (below) | 25 | +0.044377 | **−0.023977** | **−0.020185** | +0.044377 | 0.0056 | 2 | 733 / 3360 | **no** |

How to read the table:
- **Local window** is min over gates of (on_lo − off_hi), with the hull far term. With the exact
  −1 class instead (valid for this layout only), r = 3 gives +0.050348, +0.039513, +0.032346,
  +0.021725, +0.033719, +0.031418.
- **States** are summed over all islands. "Unique" counts configurations after merging; "raw"
  counts boundary vectors × field steps.

**Self-checks that can fail, all passed:**
- local window ≤ local (exact −1 class) ≤ trace window, for every design and every r (asserted);
- at r = ∞ the local window equals the exact trace window of `ExactCert` as the same integer, on
  every design (asserted; this is the regression of the step and condition code);
- the measured spacers agree with `compose_sched.spacers`;
- L1 holds on the global traces, and local L1 holds for every boundary vector.

**Contrast H0.** Drop the labels: k's inputs are enumerated freely and every other non-reset
island is free. At r = 3 this fails on every gate design: NAND −0.032, tree B −0.031,
tree C −0.033, ripple-3 −0.019, ripple-4 −0.023. It passes only the NOT chain. So the memoryless
form needs the spacer and arrival labels; free predecessor values are not enough.

## A design that passes the trace certificate and fails the local one

`correlated_example()`. A NOT chain runs from a frozen A source x through g0 … g13. Take
k = g9 (class B), whose input is g8 (class A).
- An A island y sits 0.95 from k, at an angle where J(k, y) = −0.043, the sign of k's own NOT
  input (−0.0375).
- y ends a second chain of 9 hops whose frozen source is a copy of x, placed 9.1 units from k,
  with odd parity. Globally, y = NOT x = g8 always, and both arrive at P = 10.
- y is **off-lattice**: it sits at distance 0.95, below the lattice unit and inside the 1.7
  foreign clearance of every compose layout. This is a crafted counter-example, not a legal
  lattice tile. It shows what the certificate does, not a layout that could occur.

| check | result |
| --- | --- |
| trace certificate (inputs: x) | +0.044377 (float = exact), 0/2 wrong at any step |
| local, r = 1.05 / 2 / 3 / 4 / 6 / 8 | −0.051 / −0.027 / −0.024 / −0.022 / −0.020 / −0.019, all at g9 |
| local, r = 12 and r = ∞ | +0.044377 (the patch now holds both chains back to x) |
| same geometry, y's chain fed by an independent source z | trace −0.019216, 3/4 wrong in simulation |

**Explanation.** The trace certificate passes because y always equals k's true input, so y
reinforces it. That equality is a fact about the far source x, nine hops away, not about the
neighbourhood. In the patch of g9, the chains of y and of g8 enter through two different
boundary islands, so the certificate enumerates y ≠ g8. y then cancels the true input, and the
window drops by about 4|J(k, y)|. As soon as the patch reaches the shared source (r = 12), the
correlation is visible again and the certificate passes; that rules out a bug. When the tile is
reused with an independent signal on the second chain, which is exactly what a composition does,
the same geometry fails in the simulator (3/4 wrong). The local certificate rejects it before it
is reused.

**Start states that are not the spacer state.** These pass the trace certificate, but H1 does
not hold for them, so the lemma does not apply:

| design, all-−1 start | trace window | islands violating L1 | local L1 failures |
| --- | ---: | ---: | ---: |
| NOT chain 12 | +0.050519 | 8 | 16 |
| NAND fan-out | +0.039513 | 2 | 8 |
| tree, x in B | +0.035794 | 17 | 272 |
| tree, x in C | +0.025286 | 22 | 352 |

The NOT chain and the NAND are false rejections: their glitches are harmless and the spacer start
removes them. The trees are the known lucky case of `compose_sched.md`: the same gates fail from
the all-−1 start in the ripples.

## Gaps (honest)

- **Absolute arrival.** The labels use absolute P, and the patch trace runs from the design's
  own start. A finite tile catalogue needs P relative to the tile, and a proof that LC is
  invariant under a common shift of P by 3 (one cycle). That invariance is plausible, because
  the extra cycles repeat the all-σ configuration, but it is not checked.
- **Far term is per design.** Φ_k(r) is summed over the islands of this design. For an embedding
  in a large circuit it must come from `farfield_wires.md`, whose hypotheses (window depth n0,
  measured κ, κ₀, b) are still unmet. The tolerated extra far field at r = 3 is margin/2: about
  0.009 for the tightest design (tree C) and 0.024 for the NOT chain. Noise η is not added.
- **Boundary bits are treated as independent.** This is sound but conservative, and it is the
  reason the correlated example fails. A circuit that relies on reconvergence near a gate needs
  a larger patch.
- **σ is measured on the global traces** and compared with `compose_sched.spacers`. It is not
  recomputed by the structural rule inside the certificate. Under (R), σ = 1 at every gate,
  which makes it logspace. For the NOT chain and the NAND, σ comes from a fixpoint start.
- **Thresholds are chosen per island** from the local interval. A catalogue needs one hc per
  tile island, valid in every context the tile is used in.
- **Same-class copies are excluded** by assertion. The two-class square ice and its non-monotone
  copies are not covered.
- **Only these six designs and one counter-example.** No rotations, no tile catalogue, and no
  crossing or fan-out compositions (`compose_fanout*`) were run.
- **The lemma's proof is a sketch.** Checks 1 and 2 are computed; the two inductions are argued.
  The induction step of (i) depends on the determinism of the patch semantics, which holds
  because each island reads only predecessor-class values from the previous index.

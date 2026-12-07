# Theory track: is predicting a spin-ice response P-complete?

**Status, 7 December 2026: work in progress.** Proven: the problem is in P. Not proven: that
it is P-hard. What exists for hardness is a proof plan and a floating-point check of single gate
gadgets; a gate with computed inputs is checked in isolation, a dense XOR fails, a spaced-out
XOR is not yet built. All of it is for the parallel-threshold
(`budrikis`) switching rule, not the Stoner–Wohlfarth astroid. Everything here was produced
with Claude (Anthropic) in Claude Code, like the rest of this repository.

## Why this question

The public model (SIMPL) needs a time gap: the sample must answer faster than any simulation,
and the adversary may spread the simulation over many computers (Rührmair 2022). If predicting
the final state of a spin ice under a field sequence is **P-complete**, then no algorithm with
polylogarithmic parallel time exists unless NC = P (which almost everyone believes to be false).
The avalanche would then be *inherently sequential* in the worst case.

What such a result would and would not say:

- It is a worst-case statement about **designed** arrays (positions, orientations, thresholds and
  initial state chosen by us), not about a random disordered sample.
- It is asymptotic. It gives no concrete time gap in seconds.
- It does not prove NC ≠ P or P ≠ NP. It reduces our question to the NC ≠ P conjecture.

## Literature (search of 7 December 2026, mostly abstracts)

No paper was found that proves P-hardness (or NP- or PSPACE-hardness) for predicting artificial
spin ice, nanomagnetic logic or magnetic QCA. Nearby results:

Read levels and full references: [literature/06](../literature/06-complexity-of-asi-prediction.md).

- Planar circuit value problem (with negation) is P-complete; monotone CVP is P-complete
  (Goldschlager 1977, cited, not read); planar *monotone* CVP is in NC (Delcher & Kosaraju
  1995, cited; Yang 1991, cited; Ramachandran & Yang, abstract). So hardness in the plane needs
  negation or a crossing.
- Threshold and majority networks: sequential threshold networks are P-complete (Goles &
  Montealegre 2014); majority on planar graphs is P-complete (Goles & Montealegre 2015);
  non-uniform symmetric signed majority on the 2D grid is P-complete (Goles, Montealegre,
  Perrot, Theyssier 2018, abstract); the 2D majority rule is P-complete (Montealegre &
  Ríos-Wilson, arXiv:2610.04311, 2026, abstract and summary only).
- Sandpiles: P-complete for d ≥ 3, open for d = 2 (Moore & Nilsson 1999; Formenti & Perrot
  2020); information cannot cross in the von Neumann 2D sandpile (Gajardo & Goles 2006).
- Zero-temperature Ising dynamics is P-complete in d ≥ 3 (Moore 1997).
- Nanomagnet logic gates (NAND/NOR, crossings, chains) exist in simulation and experiment
  (Imre et al. 2006, cited only; Pulecio & Bhanja 2010; Gypens et al. 2018; Arava et al. 2018; Caravelli
  & Nisoli 2020). Field clocking of spin ice: Jensen et al., Nat. Commun. 15, 964 (2024).
  None of these is a complexity result.

The search was targeted, not exhaustive: "not found" is not "does not exist".

## The model

Point dipoles as in flatspin, switching rule `budrikis` (a spin flips when the field component
opposing it exceeds its threshold; the perpendicular component is ignored), all pairs coupled
(no cut-off), 0 K. Update rule, fixed so that the problem has one answer: flatspin's `max`
(flip the spin with the largest excess; ties broken by the lower index). The hardness gadgets are
certified for **every** sequential order, so hardness would hold for any such rule; membership in
P uses the fixed rule.

- Island i: position p_i, axis u_i, spin s_i ∈ {−1, +1}, threshold hc_i > 0.
- Field along the axis: F_i = h·u_i + Σ_j J_ij s_j with
  J_ij = α [3 (u_i·r̂)(u_j·r̂) − u_i·u_j] / r³, r = p_i − p_j. **J is symmetric.**
- Under a field h, spin i may flip when −s_i F_i > hc_i. Flip until no spin may flip, then
  apply the next field of the sequence.

**Problem ASI-PRED.** Input: positions, orientations, thresholds, initial state, a field
sequence, an island j. Question: is s_j = +1 at the end? The couplings J_ij involve r³ = (r²)^{3/2}
and are irrational in general, so the input gives the matrix J itself, rounded to b bits. For the
reduction: coordinates have O(log n) bits, and O(log n) bits per entry suffice, because N²
rounding errors of size ε/N² stay below the gadget margin ε; so the reduction stays logspace.

## Claim

**Claim (not yet proven): ASI-PRED in the parallel-threshold model is P-complete under logspace
reductions** for arrays with islands in three
orientations (0°, 60°, 120°, the orientations of kagome spin ice) when the ratio of the largest
field or coupling to the smallest threshold is polynomially bounded.

### In P (proof)

Let E(s) = −Σ_i (h·u_i) s_i − ½ Σ_{i≠j} J_ij s_i s_j. Because J is symmetric, flipping spin i
changes E by 2 s_i F_i = −2(−s_i F_i) < −2 hc_i. So every flip lowers E by more than 2·min hc,
and E is bounded by Σ|h| + ½ Σ|J|. Under each field the number of flips is at most
(E_max − E_min) / (2 min hc), which is polynomial under the stated bound. Simulation is
therefore polynomial. (With exponentially large ratios the number of flips can be exponential,
as for Hopfield networks; Haken & Luby. The claim is restricted for that reason.)

### P-hard (proof plan)

Reduce from the planar circuit value problem with NAND gates and fan-out 2 (P-complete;
Goldschlager 1977). Lay the planar circuit out on a grid (logspace) and replace wires, turns,
fan-outs and gates by island gadgets.

**Clock.** Three island classes A (0°), B (60°), C (120°). A field along the axis of one class
reaches the other two with half its amplitude (cos 60°). One clock cycle is six field steps:

    reset B (−R along B), evaluate A (+E along A),
    reset C (−R along C), evaluate B (+E along B),
    reset A (−R along A), evaluate C (+E along C).

With hc ≈ E and E/2, R/2 < hc − (dipolar fields) < R, a reset sets exactly its class to −1, an
evaluation lets exactly its class switch, and the two other classes hold their state.

**Memoryless evaluation (the key property).** When class X evaluates, its successor class was
reset one step before and its own class three steps before (both all −1 since), and its
predecessor class holds. So the new values of X depend only on the current values of the
predecessor class: there is no feedback from the islands that read X, and no memory of earlier
cycles. A gate in class X reads inputs of class X−1; every hop of a wire moves to the next class
(the three-phase designs have no same-class copies). A path of L hops settles after about
L/3 + 1 cycles.

**Why three classes and not two (dead ends, measured).**

1. *One rising field, one step per circuit layer.* Every island that should stay −1 must survive
   all later, stronger steps. The window then shrinks with the depth of the circuit
   (measured 7 December with an earlier version of the same code, not kept: a chain of 2 NOT
   gates works, 4 and 8 fail for every field step tried).
2. *Square ice, two classes (H, V), reset and evaluate per class.* The island that reads a gate
   holds a value computed from the gate's previous value, and because J is symmetric it acts
   back on the gate with the same strength as an input: the gate latches. A NAND with one
   reader works (window 0.124 at α = 0.05), a NAND with two readers (fan-out) does not
   (window −0.101). Selective reset by thresholds cannot fix this with two orientations: a
   four-phase cycle would need each of two classes to have the lower threshold of the other.
   Whether square ice alone is P-hard stays open.

**Correctness of a layout.** Each island's field splits into a near part (its gadget within
radius r0) and a far part. The near part is checked by a finite certificate: for every
assignment of the predecessor-class islands near it, interval bounds over every possible
intermediate state show that it switches exactly when its rule says so, with slack η. The far
part is bounded analytically: with pairwise distances ≥ d0 and wire pitch P, the sum of
|J| over islands beyond r0 is O(α / (P·r0)) because Σ 1/r³ converges in two dimensions. Choosing
P and r0 as constants with that bound below η makes every gadget behave as certified, whatever
the size of the circuit. Induction over the layers then shows that after (longest path in hops)/3 + 1
cycles every gate island carries the value of its gate. The reduction uses polynomially many islands, cycles
and bits.

## What is checked so far

`asi_clock.py` builds a design, chooses every threshold in the middle of its window and
certifies it with interval bounds that hold for **any** order of flips (the window is the margin
between the smallest field when the island must switch and the largest field when it must not;
the other columns are the slack of the hold, reset and frozen-input conditions). The bounds are
computed in floating point over irrational couplings: evidence, not yet a rigorous certificate
(open step 1). It also
simulates the design and runs the same design in **flatspin itself** (`CustomSpinIce`,
`switching='budrikis'`, `flip_mode='max'`, all pairs) as an independent check of the field code.

`certify_gates.py`, α = 0.03, E = 1, R = 1.4 (output in `gates-2026-12-07.txt`):

| design | window | idle classes | reset | wrong (own / flatspin) |
| --- | ---: | ---: | ---: | --- |
| NOT chain, 6 | +0.051 | +0.234 | +0.236 | 0/2, 0/2 |
| NOT chain, 12 | +0.051 | +0.232 | +0.232 | 0/2, 0/2 |
| NOT chain, 24 | +0.050 | +0.231 | +0.230 | 0/2, 0/2 |
| NAND, fan-out 2, two chains | +0.040 | +0.144 | +0.188 | 0/4, 0/4 |
| NOR, fan-out 2, two chains | +0.040 | +0.101 | +0.147 | 0/4, 0/4 |

Composition (`compose_nand.py`, `compose_core.py`; output in `compose-nand-2026-12-07.txt` and
`compose-core-2026-12-07.txt`; the router attempt is `compose_xor.py`):

| design | window | wrong (own / flatspin) |
| --- | ---: | --- |
| NAND, both inputs computed (chains of 3 from distant sources), fan-out 2 into chains of 3 | +0.021 | 0/4, 0/4 |
| the same with chains of 5 | +0.019 | 0/4, 0/4 |
| dense XOR core (n between p and q at distance 1, inputs and outputs by chains) | −0.004 | 2/4, 2/4 |

- A gate that reads **computed** islands works when it stands alone, but its window halves
  (0.040 with frozen inputs, about 0.020 with computed ones).
- The dense XOR core fails: islands of the same class at distance 1.4 couple with half the
  strength of an input, and because they switch in the same step they act as noise. Gates in a
  layout therefore need a pitch of more than 1.4 lattice units between unrelated islands of the
  same class. A spaced-out, reconvergent XOR (and the crossover) is not yet built; the first
  router attempts did not find layouts.
- A wire must not pass close to itself: island k+2 of a wire is in the predecessor class of
  island k and would act on it as an extra input.

The window does not shrink with the length of the chain. The certificate can fail: at α = 0.05
it reports negative slack for the NOR design and the simulation then gives wrong outputs.

## Open steps

1. **Rigorous local certificate** (exact rational interval arithmetic, not floats) in the memoryless form above (enumerate predecessor-class assignments
   per island instead of following traces from one initial state), with the noise budget η, for a
   finite catalogue of tiles: straight wires in each direction, turns, fan-out, NAND, class
   padding.
2. **Far-field bound** with explicit constants (d0, P, r0) and a check that the tiles satisfy it.
3. **End-to-end example**: a spaced-out XOR, then a planar crossover from three XOR gates
   (twelve NANDs), certified. Needs a router that keeps a same-class pitch above 1.4.
4. **Write-up** of the reduction (layout, class alignment by wire length mod 3, induction).
5. **Lean**: the certificate is finite rational interval arithmetic. Lean can check it, and the
   induction can be formalised; then nobody has to trust the Python.
6. Extensions: the Stoner–Wohlfarth astroid (perpendicular field lowers the threshold), square
   ice with two classes, and what the result says about random rather than designed samples.

# Theory track: is predicting a spin-ice response P-complete?

**Status, 8 December 2026: work in progress.** Proven: the problem is in P. Not proven: that
it is P-hard. What exists for hardness is a proof plan, single gadgets certified in floating point
and re-checked in exact rational arithmetic (NOT chain, NAND, NOR, NAND with computed inputs), a
native wire crossing, a readable XOR and a readable two-level NAND tree (under a timing rule
checked per layout), and a proved
far-field bound that is too weak for local certificates at today's island density.
All of it is for the parallel-threshold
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

### Second round (7 December 2026, evening; four parallel agents, every result re-run by the main loop)

**Exact re-check** (`certify_exact.py`, output `certify-exact-2026-12-07.txt`). The bounds of
`certify()` are recomputed with Python `Fraction`: axes exact in Q(√3), √3 and r enclosed to
2⁻²⁰⁰, couplings rounded outward to 10⁻³⁰, thresholds hc chosen as rationals inside each window.
A noise budget η lets every coupling move by a relative η and the field vector by η|h|.

| design | float window | exact window | max η |
| --- | ---: | ---: | ---: |
| NOT chain, 12 | +0.0505 | +0.050519 | 0.0227 |
| NAND, fan-out 2, chains | +0.0395 | +0.039513 | 0.0174 |
| NOR, fan-out 2, chains | +0.0395 | +0.039513 | 0.0174 |
| NAND with computed inputs (3/3, 1.7) | +0.0210 | +0.021012 | 0.0090 |

Float rounding made none of these unsound. The re-check found three logic gaps in `certify()`,
none triggered by these designs: an island with the same value for every input is never
compared with its threshold; the evaluate step assumes the island starts at −1 without checking
it; and in the two-class mode a same-class NOT copy is fixed at −1 in the on/off and causality
bounds. The reported window is on_lo − off_hi; the margin of each side against hc is about half
of it.

**Native wire crossing** (`crossover.py`, output `crossover-2026-12-07.txt`). Two wires cross
once in the plane; each output copies or inverts its own input only. 22 islands (a core of 5
per wire, leads of 3, two frozen sources), window +0.0214, 0/4 wrong in the own simulator and
in flatspin; the exact re-check gives +0.021437 and η = 0.0096. The clock gives no
time-multiplexing for free (when class X evaluates, class X−1 is read and class X switches in
the same step); the crossing comes from geometry: a differential-evolution search places the
close cross pairs of the two wires near the zero lines of the angular factor
½cos(θi−θj) + 3/2cos(θi+θj−2ψ). Controls: a naive crossing gives −0.26 (4/4 wrong); moving one
core island by 0.2 gives −0.11 and −0.08. The crossing holds only for α ≤ 0.03 at E = 1,
R = 1.4 (hold slack +0.066; negative from α = 0.04). Rotations, mirror images and the crossing
inside a larger layout are not checked.

**Spaced-out XOR** (`compose_macro.py`, output `compose-macro-2026-12-07.txt`). Wires are made
of straight three-hop macros; gates sit where the wires land. Best layout: 65 islands, window
+0.0144, x = a XOR b for all four inputs, 0/4 wrong (own and flatspin). The limiting gate is n:
both of its output wires put their second island at 1.73 from n (J = +0.0101), forced by the
lattice. Found on the way:

- `compose_core.chain_in` ignores the NOT parity of its chain, so the input island can be the
  inverse of its source. The certificates stay valid (they check the gate against the values its
  input islands really take), but a label "input a" means "input island a", not "source a".
  `compose_macro.chain_in_par` fixes it.
- A gate's reader always sits at distance 1 from one of the gate's input islands and acts on it
  like a second input carrying the gate's previous value. If that input is itself a NAND output
  with a transient, the stale reader cancels the true input. Layouts must put the reader next to
  an input that has no transient.
- **x cannot be read out yet.** Both inputs of x are NAND outputs, so the reader conflict above
  cannot be avoided: with a 3-hop output chain the best layout gives −0.024 (4/4 wrong). This is
  the main gap of the composition.

**Far-field bound** (`farfield.md`, `farfield.py`, output `farfield-2026-12-07.txt`). Proved: for
islands with minimum distance d, the sum of |J| over islands farther than R is at most
16α/(d²R) + 20α/(dR²) (R ≥ d/2), within about 10 % of the best bound that uses d alone; a grid
density version is also proved. The check script finds the bound above the actual sum in every
case, and fails when the constant is halved. The tail falls only like 1/R: to stay below a
quarter of a 0.02 window it needs R ≈ 97 at d = 1, far beyond a gadget's radius of 3 to 6. A
signed (cancelling) bound does not hold under this clock, because a reset sets a whole class to
−1. Not proved yet, but plausible: wires are curves, not areas, so a wire at distance D acts like
1/D² and a pitch of about ten lattice units between unrelated wires would make the far field
small enough. That would enlarge a layout by a constant factor only.

### Third round (8 December 2026): the reader race and readable gates

`compose_buffer.py`, output `compose-buffer-2026-12-07.txt` (re-run by the main loop, identical).

**Cause of the failed XOR readout.** The clock evaluates A, B, C in this order inside one cycle,
so in the first cycle every A island reads the initial 0 of its C predecessor, and these zeros
travel ahead of the real signal (a NOT hop turns them into 1, a NAND that still sees a 0 outputs
1). The front alone is harmless. The failure is a race at the gate: the reader r of gate g sits
at distance 1 from an input s, and while s evaluates r still holds a function of g's previous
value. When s falls 1→0 while g was 0 one step earlier, r pushes s up just when it must stay 0;
with equal couplings (0.0375 each) the window of s is 2|J_true| − 2|J_r| = 0. A gate in class A
is worse (its copy reader couples with +0.0525). The two islands flagged by this analysis are
exactly the two tightest islands of the failed layout (−0.0244 and −0.004).

**Composition rule (found, checked on these designs, not proven in general).**
(G) gates only in classes B or C, with the reader on the side whose push is down when g = 1 (B:
a NOT reader, C: a copy reader). (E) the input next to a gate's reader never falls to 0 while the
other input was 1 one cycle earlier. (E) is a timing property of a whole layout, controlled by
wire length (one three-hop macro is one cycle); `race_events()` counts its violations.

| design | islands | float window | wrong (own / flatspin) | exact window | max η |
| --- | ---: | ---: | --- | ---: | ---: |
| XOR = NAND(NAND(a,¬b), NAND(¬a,b)), x in B, read by 6 hops | 47 | +0.0360 | 0/4, 0/4 | +0.036046 | 0.0152 |
| the same, x in C | 49 | +0.0246 | 0/4, 0/4 | +0.024564 | 0.0100 |
| two-level tree NAND(NAND(a,b), NAND(c,d)), x in B, read out | 47 | +0.0354 | 0/16, 0/16 | +0.035376 | 0.0153 |
| the same, x in C | 49 | +0.0235 | 0/16, 0/16 | +0.023465 | 0.0099 |
| control: same gates, wires 8/8 instead of 8/14 (one race event) | 41 | −0.0108 | 4/4, 3/4 | | |
| control: x in class A | 43 | −0.0298 | 4/4, 4/4 | | |

Every gate output in these designs is read and passed on; the race counter is 0 for the four
positive designs and 1 for both controls. Limits: the XOR takes its literals from frozen sources
(no shared n, so no fan-out inside it); (E) is checked on ideal traces from one start state, not
guaranteed by a local rule; a delay-insensitive (monotone) discipline guarantees (E) but makes
every gate monotone and so cannot carry hardness on its own. `compose_macro.chain_in_par` always
demanded even parity; `compose_buffer.chain_in` fixes it.

The window does not shrink with the length of the chain. The certificate can fail: at α = 0.05
it reports negative slack for the NOR design and the simulation then gives wrong outputs.

## Open steps

1. **Rigorous local certificate** in the memoryless form above (enumerate predecessor-class
   assignments per island instead of following traces from one initial state), for a finite
   catalogue of tiles: straight wires in each direction, turns, fan-out, NAND, crossing, class
   padding. Exact arithmetic and η exist (`certify_exact.py`) for trace-based certificates; the
   three logic gaps of `certify()` must be closed first.
2. **Far-field bound**: proved for areas (`farfield.md`), too weak at today's density. Missing:
   a lemma for islands on wires (curves) with a pitch P between unrelated wires, and a router
   that keeps that pitch.
3. **Composition**: gates can now be read and chained (third round) under the race rule (E),
   checked per layout on traces. Missing: a delay schedule that guarantees (E) in deep circuits
   (wire lengths per level), fan-out inside such layouts, the crossing inside a layout, and (E)
   in the memoryless tile certificate of step 1.
4. **Write-up** of the reduction (layout, class alignment by wire length mod 3, induction).
5. **Lean**: the certificate is finite rational interval arithmetic. Lean can check it, and the
   induction can be formalised; then nobody has to trust the Python.
6. Extensions: the Stoner–Wohlfarth astroid (perpendicular field lowers the threshold), square
   ice with two classes, and what the result says about random rather than designed samples.

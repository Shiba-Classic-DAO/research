# Theory track: is predicting a spin-ice response P-complete?

**Status, 9 December 2026: work in progress.** Proven: the problem is in P. Not proven: that
it is P-hard. What exists for hardness is a proof plan, single gadgets certified in floating point
and re-checked in exact rational arithmetic (NOT chain, NAND, NOR, NAND with computed inputs), a
native wire crossing, a readable XOR and a readable two-level NAND tree, a delay schedule with a
proof sketch that keeps the timing rule at any depth (tested to depth 4), a strict certifier that
closes three logic gaps of the first one, and a proved far-field bound for wires at a pitch of
about 8 to 12 lattice units (assumptions on window depth and routing not yet met by a layout),
a circuit with internal fan-out whose two wires cross in the native crossing (+0.0105), an
inverter that completes the gate library under (R) (full NAND and 4-NAND XOR certify), a
memoryless local certificate with its proofs written out (not machine-checked), snap-together
wire, turn, delay, fan-out, parity, NAND and inverter tiles (a full NAND assembled only from tiles
certifies), a 2×2 crossing tile (+0.0096), one fixed threshold per tile island with adjacency
rules and a far-field sum (float) that holds on the tile grid for the catalogue, a logspace layout
with real crossing blocks whose XOR certifies at island level with per-instance thresholds, and a
proof draft with an explicit gap table (`PROOF.md`), the crossing block certified as two tiles
under a spacer contract, and an XOR with crossings certified at island level with one fixed
threshold per tile island, an exact far-field bound for every legal layout, and a written
layout theorem (`PROOF2.md`), the offset plateau proved and computed, and patch coverage
computed, rounding handled, a consolidated proof text (`PROOF3.md`), and the last offset gap and
argued steps computed (thirteenth round). What remains is outside review and a machine check: the
proofs are written by hand and the computations are Python.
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

### Fourth round (8 December 2026): strict certifier, wire-pitch lemma, delay schedule, fan-out

Four parallel strands, each re-run by the main loop with identical output (apart from timings).

**Strict certifier** (`certify_strict.md`, `certify_strict.py`, output `certify-strict-2026-12-08.txt`).
It closes the three logic gaps of `certify()`. (1) Every bound of a constant island is now
compared with its own threshold. (2) The start value of an evaluated island comes from the
trace; an island that must fall from +1 gets its own condition. (3) In two-class mode, only
monotone same-class ID copies are fixed at −1, and non-monotone islands are seen over the full
range. Each check fails on a crafted layout that the old `certify()` passes and that a
simulation over every flip order gets wrong. Re-run on all nine designs reported so far (four
gadgets, the crossing, the four readable compositions): windows and max η are identical in
float and exact arithmetic, because none of the gaps applies to them.

**Wire-pitch lemma** (`farfield_wires.md`, `farfield_wires.py`, output
`farfield-wires-2026-12-08.txt`). If far islands lie on wires with chord-arc constant κ and every
open disk of radius P/2 meets at most b unrelated wires, their total coupling is at most
32αb⌈P/κ⌉/P³, about 32αb/(κP²); related wire ends add q·(2α/κ₀³)·Σ_{n≥n0} n⁻³. Proof by a disk
count plus the mean-value inequality for the subharmonic |x|⁻³. κ = √3/2 is proved exactly for
the straight NOT chain. With max η as the budget, pure wires (b = 1) need a pitch of 7.4 to 11.6
lattice units across the designs; with b = 4 about 14 to 23. Brute-force sums on nine layout
families stay below the bound (ratio 1.6 to about 100) and four mutations of the constants are
caught. Open: every island must sit deep (n0 ≈ 8 to 12) inside some certified window, b, κ and
κ₀ are not measured on routed layouts, and using max η leaves nothing for fabrication noise.

**Delay schedule** (`compose_sched.md`, `compose_sched.py`, output `compose-sched-2026-12-08.txt`).
Rule (R): start every C island in its *spacer* value (computed from structure alone: NAND of the
input spacers, inverted by NOT hops), and at every NAND the input that arrives last must carry
spacer 0 (on a tie, at least one input). As a wire rule: a late input that comes from a gate
arrives through an odd wire. Proof sketch: by induction over arrival time every island shows its
spacer, then its final value, and changes at most once (L1); a race needs both inputs at 1 just
before the fall, which (R) excludes (L2). Equal path lengths alone are not enough (the round-3
8/8 control is a tie of two spacer-1 inputs).

| design | islands | float window | wrong own / flatspin | exact window | max η | race events |
| --- | ---: | ---: | --- | ---: | ---: | --- |
| tree NAND(NAND(a,b), ¬NAND(c,d)), x in B | 50 | +0.036 | 0/16, 0/16 | +0.035742 | 0.0153 | 0 |
| the same, x in C | 52 | +0.025 | 0/16, 0/16 | +0.024885 | 0.0106 | 0 |
| ripple, depth 3 | 32 | +0.035 | 0/16, 0/16 | +0.034809 | 0.0147 | 0 |
| ripple, depth 4 | 40 | +0.035 | 0/32, 0/32 | +0.035491 | 0.0152 | 0 |
| controls breaking (R) (timing or spacer) | 32–52 | −0.007 to −0.010 | fail | | | 1 to 62 |

The window does not shrink with depth. Limits: the ripple tests depth, not full logic (its
function is an OR of literals); a full NAND under (R) needs an inverter with a late constant-1
input, argued but not built; fan-out, reconvergence and the crossing are not yet in a scheduled
layout; the start state is part of the design (an arbitrary start is not covered); the flatspin
column checks only the final state.

**Fan-out and the crossing inside a circuit** (`compose_fanout.md`/`.py`, `compose_fanout2.md`/`.py`,
outputs `compose-fanout-2026-12-08.txt`, `compose-fanout2-2026-12-08.txt`, pictures `fanout-xor.png`,
`fanout2-xor.png`). n = NAND(a,b) in class B fans out through two readers to p = NAND(a',n) and
q = NAND(b',n) in class C; the wires of p and q cross once in `crossover.BEST` and both outputs are
read out. The crossing's ports are off-lattice and are joined to lattice wires by one free adapter
island each. With the clearance rule of 1.7, no variant certifies: the literal input next to a
gate's reader ties with it (0.0375 against 0.0375) and the far field makes the window negative
(−0.011). The crossing islands stay positive in every layout. Waiving the clearance for exactly
two pairs (the strong 0.0525 hop into the literal, its source 1.414 from the reader) certifies:

| design | islands | float window | wrong own / flatspin | exact window | max η | race falls |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| fan-out + crossing, read out (strong literal hop at 1.414) | 89 | +0.0105 | 0/4, 0/4 | +0.010495 | 0.00433 | 0 |
| control: one crossing island moved by 0.2 | 89 | −0.1247 | 4/4, 3/4 | | | 0 |
| reader at the n input instead of the literal | no layout | | | | | |
| 4-NAND XOR (x = NAND(p,q) after the crossing) | no layout passes (E) | | | | | |

The 4-NAND XOR with a shared n cannot be scheduled by rule (R) as it stands: of all 256 choices
of literal signs and wire parities only the all-even one computes XOR, and (R) forces an odd late
input at x. It needs the inverter NAND(g, 1) with a delayed constant input, which is not built.
Limits: two free adapter islands with non-standard couplings, the clearance waived for two
pairs, four inputs from one start state, searches capped in time (their candidate counts vary
between runs; the certified layout and its numbers were reproduced exactly).

### Fifth round (8 December 2026): inverter, memoryless certificate, tiles

Three parallel strands, each re-run by the main loop with identical output (apart from timings).

**Inverter under rule (R)** (`compose_inv.md`/`.py`, output `compose-inv-2026-12-08.txt`, picture
`inv-xor.png`). Under (R) a wire of parity π from a gate carries g⊕π with spacer 1⊕π, so the
late input of a gate must come through an odd wire and every gate computes ¬s ∨ y: the library
is not complete. The fix is inv = NAND(g', k): g' an even wire (spacer 1) and k a constant-1
chain with spacer 0 that arrives no earlier than g'. Then (R) holds at inv, inv has spacer 1
and value ¬g, and an odd wire from inv carries g with spacer 0, usable as a late input. Both
conditions are needed: with spacer 1 on k, (R) breaks downstream; with k early, g' falls against
inv's reader.

| design | islands | float window | wrong own / flatspin | exact window (StrictExact) | max η | race events |
| --- | ---: | ---: | --- | ---: | ---: | --- |
| inv = NAND(g, 1), g = NAND(a, b) | 38 | +0.0392 | 0/4, 0/4 | +0.039162 | 0.0166 | 0 |
| full NAND x = NAND(NAND(a,b), NAND(c,d)) | 69 | +0.0348 | 0/16, 0/16 | +0.034829 | 0.0150 | 0 |
| 4-NAND XOR with shared n, x = NAND(p, odd wire from inv(q)) | 90 | +0.0177 | 0/4, 0/4 | +0.017678 | 0.00718 | 0 |
| controls: constant chain cut, or chain with spacer 1 | 27–90 | −0.006 to −0.012 | fail | | | 1 to 8 |

One control (spacer 1 at the lone inverter) still certifies: a race event is necessary for
failure, not sufficient; it fails downstream at x in the full NAND and the XOR. The XOR is planar
(no crossing); its literals at p and q are spacer-0 chains that tie with the n wires, and q's
reader sits next to the n wire and certifies (+0.0401), which corrects the statement in
`compose_fanout2.md` that this placement is structurally impossible under (R). The constant
chain grows with the arrival time of g' (area O(size × depth), still polynomial).

**Memoryless local certificate** (`certify_local.md`/`.py`, output `certify-local-2026-12-08.txt`).
Hypothesis H1 (lemma L1 of rule (R) in evaluation steps): an island shows its spacer before its
arrival P and one final bit from P on. Check LC(k, r) for island k: take every island within
distance r, enumerate all bit vectors of the boundary inputs (each following H1), run the ideal
semantics inside the patch only, and require (1) k's local history satisfies H1, (2) every field
condition of `ExactCert` holds with the far field bounded by Φ_k = Σ max|J_kj| over islands
outside the patch, (3) a threshold exists. Claim (sketch): if every island passes LC, the ideal
trace satisfies H1 and the physical state equals it after every field step, for any inputs and
any flip order (two inductions, argued). Exact integer bounds.

| design | trace window | local r = 3 | local r = ∞ | pass |
| --- | ---: | ---: | ---: | --- |
| NOT chain 12 (spacer start) | +0.050979 | +0.047804 | +0.050979 | yes |
| NAND fan-out + chains (spacer start) | +0.039513 | +0.038434 | +0.039513 | yes |
| tree, x in B / x in C | +0.035742 / +0.024885 | +0.027990 / +0.017788 | equal to trace | yes |
| ripple depth 3 / 4 | +0.034809 / +0.035491 | +0.031149 / +0.027517 | equal to trace | yes |
| crafted example (correlation nine hops away) | +0.044377 | −0.023977 | +0.044377 | no |

The crafted example passes the trace certificate only because a neighbour always equals the
true input through a correlation outside every patch below r = 12; fed by an independent source,
the same geometry computes wrong (3/4). At r = ∞ the local window equals the trace window as the
same integer on all designs (asserted). Gaps: absolute arrival labels (a tile catalogue needs
them relative and shift-invariant), spacers measured from traces rather than recomputed,
independent boundary bits (sound, conservative), thresholds per island, the inductions argued,
no fan-out-with-crossing or inverter designs run yet.

**Tile catalogue** (`tiles.md`/`.py`, output `tiles-2026-12-08.txt`). Cells of side 5L ≈ 13.66
(L = 1+√3, one straight three-hop macro), tracks at 2L, all ports class A (arrival offset 0 mod 3).
Nine wire-type tiles certify in a harness (tile with wires on its input and output sides and live
wires on the others), float and exact: straight W→E/E→W (+0.0738, copy), S→N/N→S (+0.0658, NOT),
three turns (+0.048 to +0.065), a delay (+0.0487) and a fan-out W→E,N (+0.0478). A 3×3 grid
assembled only by snapping tiles (151 islands, 3 inputs) certifies at +0.0471, exact +0.047118,
0/8 wrong: embedding costs less than 0.001. Not done: the NAND tile (inside the cell the literal
next to the reader ties again, 0.0375 against 0.0375), a parity tile (the search excluded the
needed macros), the crossing tile and rotations. flatspin, fixed per-tile thresholds and the
memoryless form are not applied to the tiles yet.

### Sixth round (8 December 2026): proofs written out, gate and parity tiles, layout procedure

Four parallel strands, each re-run by the main loop with identical output (apart from timings).

**Tile-relative local certificate and proofs** (`certify_local2.md`/`.py`, output
`certify-local2-2026-12-08.txt`). Written out: Lemma A (arrival P ≡ class mod 3, so a tile label
is the spacer plus P relative to the first input port); a structural spacer rule (S) recomputed
inside the certificate (0 disagreements with measured spacers on 13 designs); Theorem 1 (H1 for
the ideal trace by induction over evaluation steps); Theorem 2 (shift: on source-free patches the
enumerated configurations satisfy Conf_0 ⊆ Conf_3 = Conf_6, so a tile certified with one pre-roll
cycle passes at every position); Theorem 3 (physical state = ideal state after every field step,
any flip order, by a box invariant); Theorem 4 (composition: if every tile meets port conditions
P1–P5 — class-A ports with defined spacer, matching port types, a standard collar, LC at r = 3 with
margin above twice the far budget, one threshold per tile island — any snap-together layout
computes the circuit). At r = 3 every rule design passes (inverter +0.0343, full NAND +0.0244, XOR
+0.0073, all wire tiles +0.042 to +0.067, the 3×3 composition +0.0421); all nine physical controls
fail at r = 2, 3 and 6, two of them passing the trace certificate. The fan-out + crossing design of
round 4 is rejected: it was not built under (R) (p and q change twice). Open: P3 fails at 27
junction islands, offsets of two-input tiles argued, patches touching frozen sources keep absolute
labels, (H_far) holds only for b ≤ 2 and only under the wire-pitch lemma's hypotheses, proofs not
machine-checked.

**Gate tiles** (`tiles_gate.md`/`.py`, output `tiles-gate-2026-12-08.txt`). Of 16 variants only one
family routes: a class-C gate, input W early (slot +7, parity 0), input S late (slot +13, parity 0,
its last hop the strong copy hop +0.0525 from 1.414 next to the copy reader), output N (+10, parity
1), condition P(S) ≥ P(W) − 6. NAND tile in harness +0.0221 (exact +0.022096, η 0.0094, 0/8 own and
flatspin); inverter tile (NAND tile plus a constant column of n_k = max(1, ⌈(P(W) − 7)/15⌉) wire
tiles) +0.0223; a full NAND x = NAND(NAND(a,b), NAND(c,d)) assembled only by snapping (279 islands,
45 cycles) certifies at +0.0218 (exact +0.021821, η 0.00924, 0/16). At tile level the strong hop and
rule (R) each protect the tile alone; with a weakened hop and broken (R) it fails (−0.0156, 8/8).

**Parity tiles, crossing tile attempt** (`tiles_cross.md`/`.py`, output `tiles-cross-2026-12-08.txt`).
Four parity tiles certify (W→E NOT 42 hops +0.0495, E→W NOT +0.0455, S→N and N→S copy +0.0438):
even macros sum to Z[ω]·L and odd ones to iZ[ω]·L, which meet only at 0, so a horizontal NOT must
spiral. A snapped composition with parity tiles certifies (+0.0449, 0/8). No crossing tile with
standard lattice adapters certifies (−0.062, −0.017): clearance-respecting adapters do not reach
the off-lattice core ends.

**Layout procedure** (`layout.md`/`.py`, output `layout-2026-12-08.txt`). A NAND circuit maps to a
tile grid: one bus row per signal, five columns per gate (operand taps, parity fixers, the NAND, a
constant column from a bottom margin), an inverter after every gate so that every NAND input carries
spacer 0 and (R) holds regardless of timing; the only timing condition (constant no earlier than g')
is met by a closed-form margin. Every cell is decided from O(log) counters (no search, no gate
evaluation), area O(m(n+m)) non-empty cells. An independent checker propagates (value, spacer,
arrival) through tile semantics: 2000/2000 random circuits (5–50 gates, 54 780 NANDs) and XOR, half
adder and majority pass; four mutation types are caught 200/200. Abstract only: the real NAND tile
outputs N rather than E and needs P(S) ≥ P(W) − 6 (violated by 12 % of gates as laid out), and
CROSS is a placeholder.

### Seventh round (8–9 December 2026): crossing tile, fixed thresholds, layout on real tiles

Three parallel strands, each re-run by the main loop with identical output (apart from timings;
the layout's two-gate certificate, 75 min, was not re-run, its one-gate certificate was).

**Crossing tile** (`tiles_cross2.md`/`.py`, output `tiles-cross2-2026-12-09.txt`, picture
`tiles-cross2.png`). `crossover.build(BEST)` with 3/3 leads, rotated by 180°, in a 2×2-cell block.
Lattice paths aim at the ends of the lead chains (in open space, about three hops from the core)
rather than at the core; at each end one island moves by at most 0.044 onto a reachable lattice site.
No free adapter island. Block: 105 islands, W→E 54 hops (NOT), S→N 51 hops (NOT), harness float
+0.0096, exact +0.009637, strict exact slack +0.004694, max η 0.00438, 0/8 wrong. A snapped
composition with turns and a parity tile (288 islands) certifies at +0.0096 (exact +0.009585).
Moving a core island by 0.2 fails (−0.119, −0.091). One cell is too narrow (8.2 free against 9.7
needed). Thin margin; fixed thresholds, the local form and flatspin not yet applied to it.

**Fixed thresholds, collars, offsets, far field** (`certify_local3.md`/`.py`, output
`certify-local3-2026-12-09.txt`). One threshold per tile island (326 islands) from the intersection
of the exact LC intervals over 112 contexts (none empty). The collar condition P3 is replaced by
collar types and adjacency rules A0–A4 (ports face matching ports; no tile with N/S ports directly
above or below horizontal parity tiles; their corner squares never face each other; no open output
on them; every circuit input enters through a straight wire). The NAND tile is certified for every
offset δ = P(S) − P(W) ≥ −6 (computed to +24, identical from +6 on; beyond, by a plateau argument).
The port contract is exported (`CONTRACT`, `KEEP_CLEAR`, `INVERTER`, `RULES`). (H_far) holds on the
5L grid by a direct ring sum (8 rings exact, then 2α/r³) for every island, Φ_far 0.0070–0.0173;
the NAND reader is thinnest at +0.0006 and needs A0/A1. Two hold-out designs (snapped full NAND,
3×3 composition) pass with the fixed thresholds; all four controls fail. The wire-pitch lemma
does not apply on this grid (its pitch hypotheses fail); the direct sum replaces it. Argued, not
computed: coverage by varying one edge at a time, the offset plateau. `certify_local2.signature`
cannot tell NOT from ID; the 106/148 congruence count in `certify_local2.md` is unreliable.

**Layout on the real tile interface** (`layout2.md`/`.py`, output `layout2-2026-12-09.txt`).
Imports the contract and enforces A0–A4. Instead of an inverter after every gate, a retimer (NAND +
constant column) sits under every NAND's S port, sized from the consumer's own position; W operands
come straight over even paths. Closed-form potentials guarantee P(S) ≥ P(W) − 6 at every retimer and
NAND; area O(m²), clock O(m), every cell from counters (logspace). 2000/2000 random circuits pass
(55 640 NANDs, 51 239 retimers); eight mutation types are caught. 62 crossing-free circuits (up to
1220 islands) were snapped at island level with 0 port mismatches; a single NAND (111 islands,
+0.022265 exact) and a chain of two (499 islands, +0.021979 exact) certify, 0/4 wrong. CROSS is a
placeholder assuming W→E even and latency ≤ 21; the real block is W→E odd, 54 hops and 2×2, so it
needs a parity tile and a revised geometry before XOR, half adder or majority can be built.

### Eighth round (9 December 2026): the crossing block in the certificate, layout with crossings, proof draft

Three parallel strands. The main loop re-ran the layout's island-level part (identical apart from
timings) and the layout's test suite; the 43-minute crossing run was run once, detached, by its
strand and read by the main loop.

**Crossing block through the local certificate** (`certify_cross.md`/`.py`, output
`certify-cross-2026-12-09.txt`). At the common patch radius r = 3 the block fails the far-field
condition: its tightest core island Xu3 has a tolerance of at most 0.0108 but a far field of 0.0123,
most of it from the block's own dense core, so a keep-clear ring does not help (both are controls
that fail). The fix is a patch radius per island inside the block, r_k = min(8, max(3, ⌊d_k⌋ − 1)),
with d_k the distance to the outside of the block; such patches never leave the block (asserted in
every context), so patch congruence is trivial for them, and Theorem 3 is per island (argued).
130 contexts certify (all four input spacer pairs, offsets −36 … +48 with the plateau reached on both
sides, open outputs, downstream NAND, turn and parity), fixed thresholds exist for all 105 islands,
new rule A5 (every block input is fed by a straight wire). Every catalogue tile still meets the
far-field condition with the block present; the NAND reader is thinnest at +0.000278. **Verdict:
NOT CERTIFIED**, because Xu3's tolerance over all contexts is 0.004430 against a far field of
0.005613 (−0.001183). From the run's own checkpoint the main loop split Xu3's contexts by input
spacer: fixing σ(W) changes nothing, fixing σ(S) raises the tolerance to 0.0078 for either value,
which would hold with about +0.0021. A contract σ(S) = const is the next step.

**Layout with the real crossing block** (`layout3.md`/`.py`, output `layout3-2026-12-09.txt`,
picture `layout3-xor.png`). Layout2's abstract layout is kept; every abstract column becomes three
physical columns and every bus row two, so each 2×2 block gets a ring of empty cells and straight
feeders (A5 holds by construction). Every crossing flips the bus; a counter of crossings decides
the padding tile at each tap and the read-out polarity. Closed-form potentials, 513 hops per gate,
every cell from counters (logspace). XOR 4/4, half adder 4/4, majority 8/8; 2000/2000 random
circuits (258 886 blocks); eleven mutation types caught. XOR at island level from real tiles only:
4977 islands, 4 blocks, 7 NANDs, 0 port mismatches over 1228 comparisons, read-out equals XOR.
Local certificate at r = 3 on all 4970 computed islands: every island passes with its own
threshold (smallest +0.0041), and all 4550 catalogue islands pass with the fixed thresholds of
`certify_local3` (smallest slack +0.0064). The block islands do not share one threshold at r = 3:
Xv3's windows at the block with σ(W) = 1 and the others are disjoint. The crossing strand's larger
radius removes that conflict for Xv3, but its Xu3 problem remains; the layout must also fix σ(S)
at every block, and its certificate must use r_k and the block's fixed thresholds.

**Proof draft** (`PROOF.md`). A paper-style draft: model and decision problem, membership in P,
the reduction, correctness, the computer-assisted part with a reproduction table, and a gap
section. P-hardness is stated only as a conditional theorem under hypotheses H1–H11, each marked
PROVED, COMPUTED, ARGUED, CITING or OPEN; two of them are the open crossing strands. It lists 14
inconsistencies between the documents (several are fixed in this round's THEORY.md edits; the
rest stay listed there).

### Ninth round (9 December 2026): the crossing block certified under a spacer contract, XOR with fixed thresholds

Two strands, both re-run by the main loop with identical results (apart from timings).

**Crossing block as two tiles** (`certify_cross2.md`/`.py`, output `certify-cross2-2026-12-09.txt`).
The contract fixes the spacer at the block's S input, which gives two tile variants, CROSS_S0 and
CROSS_S1 (σ(W) free). Fixed thresholds are the intersections over each variant's own contexts
(66 resp. 68). Both are **CERTIFIED**: tightest island Xv3 at +0.001671 (S0) and +0.001704 (S1),
Xu3 at +0.00215; every other island at least +0.0052. Controls fail, among them the all-contexts
version of the eighth round. Exports `CONTRACT_CROSS_S0/S1`, `HX_S0/S1`, `RADIUS`.

**Layout with the contract** (`layout4.md`/`.py`, output `layout4-2026-12-09.txt`, picture
`layout4-xor.png`). No geometry change: the S spacer at a block is a fixed function of the kind of
vertical that crosses there (operand branches 1, constant columns 0), proved by a parity count of
the rows between block and consumer and measured over 128 115 blocks with 0 violations. The checker
asserts the contract and a straight S feeder; four new mutations are caught only by the new checks.
1000/1000 random circuits pass. The XOR from real tiles (4977 islands) passes the local
certificate with **one fixed threshold per tile island**: block islands at their radius r_k with
the variant thresholds, catalogue islands with `certify_local3`'s thresholds, the design's own far
sum (float). 0 failures; smallest slack +0.0052 (crossing), NAND reader +0.0064. The eighth
round's Xv3 split was an artefact of using r = 3 for block islands. Not run: the half adder at
island level.

### Tenth round (9 December 2026): exact far field, layout theorem, second proof draft

Two strands; the far-field run was re-run by the main loop with identical output (apart from timings).

**Exact far field** (`farfield_exact.md`/`.py`, output `farfield-exact-2026-12-09.txt`). A written
lemma bounds the far field of every island by its own tile outside the patch, a per-cell worst case
over the options rules A0–A5 and KEEP_CLEAR allow in 8 rings, the frozen sources, and a closed-form
tail. Everything is computed in outward-rounded interval arithmetic and compared in exact fractions.
(H_far) holds for all 326 catalogue islands and all 105 block islands of both variants; the thinnest
is the NAND reader at +0.0002783 (equal to the float value to 7 digits), then Xv3 at +0.00167. Four
controls fail: dropping A0/A1/A5, patch radius 3 in the block, no σ(S) contract, a 4.5L cell pitch.
Imported, not proved: that the allowed-option masks are complete for every legal layout.

**Second proof draft** (`PROOF2.md`). Fills the crossing and layout placeholders of `PROOF.md`,
proves the layout theorem for `layout4` (lemmas L0–L10, each checker assertion mapped to a lemma),
proves the per-island radius (Theorems 3′, 4′), and resolves the 14 listed inconsistencies, adding
nine new ones. It found a real error: with crossings the read-out polarity depends on the circuit;
appending NAND(o, o) as the last gate fixes it. Status of the twelve hypotheses: four proved, one
computed, five argued (coverage of patches, offset plateau up to the offsets of several hundred the
layout produces, dyadic geometry and rounding of J, constant as late input, a start-state detail),
one cited (NAND-CVP), and the far field, now closed by the strand above up to the mask completeness.

### Eleventh round (9 December 2026): offset plateau proved, patch coverage computed

**Offset plateau** (`plateau.md`/`.py`, output `plateau-2026-12-09.txt`; run once by its strand,
55 min, after a script bug in the negative-side aggregation was caught by its own check and fixed).
Lemma 1: the local certificate of an island depends only on a finite window signature. Lemma 2: past
explicit thresholds an offset step leaves that signature unchanged, so the configuration sets are
identical as sets. Thresholds: NAND δ ≥ +18; crossing block δ ≥ +69 and δ ≤ −48, all four spacer
pairs. Exact LC is identical at the thresholds and at the layout's extreme offsets (±273, ±291, and
+285, +300 for the NAND); every too-small threshold shows differing sets. This proves H5 and, by the
same lemma, H8 (a constant as a late input). Coupling differences of about 1e-13 between offsets
come from binary64 coordinates and belong to H6.

**Patch coverage** (`coverage.md`/`.py`, output `coverage-2026-12-09.txt`; re-run by the main loop,
identical counts). An r = 3 patch stays inside a 3×3 cell window. An enumeration driven by layout4's
own cell code gives 219 window types (81 with a non-empty centre) and 479 island neighbourhood keys;
all 479 match certified contexts, none needed new certification. 800 random circuits found no
window outside the enumeration. The shared padding wire between two blocks is covered. The far-field
masks contain every enumerated option except a constant tile directly under a block, which Lemma L0
of `PROOF2.md` excludes. Four controls are detected. H4 is computed, up to the claim that the
enumeration represents every circuit (read off the code), and (L) holds with Lemma L0.

### Twelfth round (9 December 2026): rounding, consolidated proof text

**Rounding** (`rounding.md`/`.py`, output `rounding-2026-12-09.txt`; re-run by the main loop,
identical). Island positions lie on the lattice (Z/1000 + Z/2·√3)², the cell pitch is 5 + 5√3, so a
tile translates exactly and every position is a pair of O(log m)-bit numbers. Couplings are rounded
symmetrically to the grid 2^-b with b = ⌈log₂ N⌉ + 13; every certified quantity moves by less than
1.23e-4, below the thinnest slack (+0.000278) for every m. Checked in exact Q(√3) arithmetic at cell
(10^6, 10^6); too small a b breaks the margins. The geometry term over all contexts is argued
(computed on four patches, headroom about 10^5).

**Third proof text** (`PROOF3.md`). Integrates rounds 10–12, adds a one-page proof map (step, lemma
or computation, file, command, runtime), a section on how to check the proof from outside, and a
written proof that the coverage enumeration represents every circuit (Lemma C). Theorem 0 is now
conditional on: NAND-CVP being P-complete (cited); a newly found gap, the crossing-block offsets
+51 … +66 and −39 … −45, which lie between the certified range (−36 … +48) and the proved plateau
(+69 / −48) and are covered by nothing yet; the plateau on junction contexts (argued); the geometry
term of the rounding (argued); and the finite computations being correct as run.

### Thirteenth round (9 December 2026): the offset gap closed, junctions and geometry computed

**Offset gap and junctions** (`gapclose.md`/`.py`, output `gapclose-2026-12-09.txt`; full run by the
main loop, 1 h 55 min). The 52 block contexts between the certified range and the plateau (δ = −48 …
−36 and +48 … +69, all four spacer pairs) hold on every island against the fixed variant thresholds
and the exact far field (smallest slack +0.00167). The plateau lemma holds on all 36 junction sides.
Controls fail; one control first looked only at islands already on their plateau and could not
fire, and was extended before the full run. H5-gap closed, H5-J computed.

**Geometry term** (`geo.md`/`.py`, output `geo-2026-12-09.txt`; run once by its strand, 161 s). Over
all 246 certified context builds and 536 islands: largest coordinate deviation 5.4e-14, largest
geometry bound 3.7e-12, each island checked against its own slack, 0 failures. Inflating the
deviation breaks the check from about 1e-4 on. H6-geo computed.

With this round, Theorem 0 of `PROOF3.md` depends only on NAND-CVP being P-complete (cited, standard)
and on the finite computations being correct as run (not machine-checked). The written proofs are
not machine-checked either.

### Fourteenth round (9 December 2026): review findings addressed

An independent skeptical review (`REVIEW-2026-12-09.md`) found no fatal error, three serious and four
minor issues. This round addresses them.

- **Problem statement** (`PROOF4.md`): the decision problem is now geometric. Positions on the
  lattice are the input, and couplings follow by a fixed floor rule with b = ceil(log2 N) + 13 bits,
  computable exactly in logspace. The rounding margin stays below 2^-13 + 3.7e-12, under the thinnest
  slack of 2.78e-4. The old arbitrary-coupling problem is kept only as a remark.
- **Proof text** (`PROOF4.md`): updated with round 13.
- **Offset coverage, exact keys, Lemma L0 as output** (`coverage2.md`): all 38 keys that see the
  other input cone come from offset-swept families, which closes the NAND-side junctions; exact
  lattice keys give the same 479/479 coverage; (L) closes as a machine output under L0. Controls
  fail.
- **Read-out polarity** (`polarity.md`): 60 circuits, 404 runs, all correct; the controls fail.
- **Exact far-field slacks** (`farfield_exact2.md`): all 536 slacks are positive from exact
  tolerances, and the thinnest is unchanged at +0.000278. Finding: at 5 islands the old script's
  6-decimal comparison overstated a tolerance by at most 5e-7; this is harmless and superseded.

## Open steps

1. **Rigorous local certificate** in the memoryless form above (enumerate predecessor-class
   assignments per island instead of following traces from one initial state), for a finite
   catalogue of tiles: straight wires in each direction, turns, fan-out, NAND, crossing, class
   padding. Exact arithmetic and η exist (`certify_exact.py`) for trace-based certificates; the
   three logic gaps of `certify()` are closed in `certify_strict.py` (fourth round). The local
   check exists (`certify_local.py`), tile-relative with theorems 1–4 written out
   (`certify_local2.md`, sixth round); fixed thresholds, adjacency rules A0–A4 and offset coverage
   for the catalogue (`certify_local3.md`, seventh round); the crossing block run through it with a
   per-island radius, not certified by 0.0012 at one island (`certify_cross.md`, eighth round).
   Missing: the block certified (contract σ(S) = const), the two coverage arguments computed rather
   than argued, the per-island radius argued in writing, and a machine check of the proofs.
2. **Far-field bound**: proved for wires at pitch P (`farfield_wires.md`, fourth round). Missing:
   overlapping certified windows in which every island sits deep enough (n0 ≈ 8 to 12), and a
   router that keeps the pitch and the measured κ, κ₀ and b.
3. **Composition**: rule (R) (fourth round) keeps the race rule (E) at any depth, with a proof
   sketch and tests to depth 4; fan-out and the crossing work together in one circuit (fourth
   round); the inverter completes the library (fifth round); NAND, inverter and parity tiles and an
   abstract logspace layout exist (sixth round); a 2×2 crossing block and a layout on the real
   interface exist (seventh round); a layout with the real crossing block and an XOR built from
   real tiles that certifies locally with per-instance thresholds (`layout3.md`, eighth round).
   Missing: σ(S) fixed at every block, and the XOR certified with one fixed threshold per tile
   island and the block's radii.
4. **Write-up** of the reduction: a draft with a gap table exists (`PROOF.md`, eighth round).
   Missing: closing its hypotheses, and the inconsistencies it lists.
5. **Lean**: the certificate is finite rational interval arithmetic. Lean can check it, and the
   induction can be formalised; then nobody has to trust the Python.
6. Extensions: the Stoner–Wohlfarth astroid (perpendicular field lowers the threshold), square
   ice with two classes, and what the result says about random rather than designed samples.

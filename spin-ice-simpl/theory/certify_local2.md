# The local certificate, tile-relative: labels, invariance, the two inductions, composition

Code: `certify_local2.py`. Output: `certify-local2-2026-12-08.txt`. This continues
`certify_local.md` (the check LC(k, r) and hypothesis H1), `compose_sched.md` (rule (R), lemmas
L1 and L2), `compose_inv.md` (the inverter), `compose_fanout2.md` (fan-out and crossing),
`tiles.md` (the wire tiles) and `farfield_wires.md` (the wire-pitch lemma). Those files are
imported, not changed.

Reproduce, from `theory/` (about 15 min; it rebuilds every layout by its original search; the
fan-out + crossing search of `compose_fanout2.py` is capped at 300 s and depends on the clock, so
on a loaded machine it can return a different layout):

    python certify_local2.py          # all designs, writes certify-local2-2026-12-08.txt
    python certify_local2.py quick    # inverter and one tile, no file (about 20 s)

Setting as before: point dipoles, classes A, B, C at 0, 60, 120 degrees, the six-step clock
(reset B, evaluate A, reset C, evaluate B, reset A, evaluate C), parallel-threshold rule, any
sequential flip order, α = 0.03, E = 1, R = 1.4. Every computed island reads only islands of its
predecessor class (C → A → B → C) or frozen sources.

## 1. Labels, relative to a tile

**Evaluation index τ** (as in `certify_local.md`): A of cycle m is 3m − 2, B is 3m − 1, C is
3m; the C start values have index 0. TAU0(A, B, C) = 1, 2, 3 is the first evaluation.

**Arrival P.** A frozen source of class C, A, B has P = 0, 1, 2. A computed island has
P = 1 + max P(inputs).

*Lemma A (arrival mod 3 is the class).* P(j) ≡ O(class j) (mod 3), with O(C, A, B) = 0, 1, 2.
*Proof.* True for sources. Every input of j lies in the predecessor class, whose O is one less
mod 3, and P(j) = 1 + P(some input). ∎

So "P mod 3" carries no information beyond the class. What a label must carry is the cycle
offset. Inside a tile T with input ports p_1, …, p_m,

    P(j) = max_i ( P(p_i) + d_i(j) ),      d_i(j) = longest hop path from p_i to j inside T

(−∞ if there is none; a frozen source inside T counts as a port with absolute arrival). The
**tile-relative label** of j is (σ_j, P(j) − P(p_1)), and the **port offsets**
δ_i = P(p_i) − P(p_1) are part of the tile's type. Every quantity the certificate reads is a
difference of arrivals (section 3), so a tile is certified once per type, not per position.

**Structural spacer σ (recomputed inside the certificate, `structural_sigma`).** Three-valued,
by induction over P. For a computed island j and an input i:

- i is *late* if P(i) = P(j) − 1; at every pre-arrival index τ < P(j) it was evaluated at
  τ − 1 < P(i) and shows σ_i;
- otherwise (i earlier, or frozen) i is *unknown*: it may already show its final bit;
- a frozen **constant** input (the inverter's constant chain) shows its constant.

Then v_j = f_j(inputs) if that value is the same for every completion of the unknown inputs,
else v_j = ⊥. Finally:

- a C island: σ_j = its start value; if j also has a pre-arrival evaluation (TAU0 = 3 < P(j)),
  v_j must equal the start (otherwise j is **inconsistent**);
- an A or B island: σ_j = v_j if j has a pre-arrival evaluation (TAU0 < P(j)), else σ_j is
  undefined and never shown (j arrives at its first evaluation).

Under (R) this gives σ = 1 at every NAND (the late input shows 0), σ of a wire island = σ of its
predecessor, inverted by a NOT hop, and σ of a source chain = its start values: the rule of
`compose_sched.md`, now with the timing made explicit. It needs no gate evaluation on data and
is logspace. A tie of two spacer-1 inputs gives σ = NAND(1, 1) = 0, which is defined and
consistent; a late input with spacer 1 gives ⊥ (the value depends on the early input's bit).

**Condition (S), "the labels are sound":** every computed island with a pre-arrival evaluation
has a defined σ, and no C island is inconsistent.

The script asserts, for every rule design, that the structural σ equals the spacer measured on
the global traces wherever the latter is defined (0 disagreements on all 13 rule designs; see
the output file, lines "structural sigma").

## 2. Induction (i): H1 for the ideal trace

**H1(j)** (as in `certify_local.md`): a frozen source always shows its bit; a computed island
shows its start value before its first evaluation, σ_j at every evaluation index τ < P(j), and
one final bit f_j at every τ ≥ P(j).

**Theorem 1.** Let a design satisfy (S) and start in the spacer state (every C island at its σ,
A and B at −1). Then for every input assignment the ideal trace satisfies H1 for every island,
and f_j is the value of j's Boolean formula on the inputs.

*Proof.* Induction over the evaluation index τ. Index 0: only the C start values exist, and they
are σ by the choice of the start state; no C island has P = 0. Step: let j evaluate at τ ≥ 1, so
it reads each input i at τ − 1 (a frozen input: its bit; a C input at τ − 1 = 0: its start
value, which by Lemma A belongs to an island with P ≥ 3 > 0 and is its σ).

- *τ < P(j).* A late input i has τ − 1 < P(j) − 1 = P(i), so by the induction hypothesis it shows
  σ_i. Every other input shows some bit. By the definition of v_j, f_j of these values is v_j
  whatever the other bits are, and by (S) v_j = σ_j (for C also equal to the start). So j shows
  σ_j.
- *τ ≥ P(j).* Every input has P(i) ≤ P(j) − 1 ≤ τ − 1, so by the induction hypothesis it shows its
  final bit f_i. Hence j shows f_j(f_inputs), the same at every τ ≥ P(j). By induction this is the
  formula value. ∎

Remarks.

- Theorem 1 needs no geometry and no enumeration: check 1 of LC ("local L1") is implied by (S)
  and could be dropped. The script keeps it as an independent check. On the rule designs both
  are clean (no inconsistency, no local L1 failure at any r and D). On the controls (S) names
  the gate where (R) breaks: `inv` in the truncated inverter and full NAND, `wix_0` (the first
  island after inv) in the truncated XOR, `wxo_0` and `x` in the spacer-1 full NAND and XOR, and
  `p`, `q` in the fan-out + crossing layout (section 6).
- Rule (R) enters only through the tie clause. Its late-input clause is (S). A tie of two
  spacer-1 inputs satisfies (S) and Theorem 1 (the gate moves 0 → final once) and is excluded
  only by the field conditions of section 4 (the race of L2). The spacer-1 control of the lone
  inverter shows it: (S) holds, the trace certificate passes (+0.039162), and LC fails at r = 2,
  3 and 6 (−0.0163, −0.0098, −0.0063 at `wgi_8`, the input next to inv's reader). At r = ∞ the
  patch holds the whole design and the race is not enumerated, so it passes again. LC rejects
  this layout; a context in which it actually fails is not shown. `compose_inv.md` found the race
  one-sided there, so this may be a false rejection. The same control in the full NAND and the
  XOR fails downstream at x in the simulation, and LC rejects those too.

## 3. Shift and placement invariance

**The check LC(k, r)** is that of `certify_local.md`: the patch N(k, r), its boundary B (islands
outside N that feed a patch island, plus frozen sources), every bit vector β on B, the ideal
semantics inside the patch with the boundary following H1, the set Conf(k) of configurations
(step pattern, condition kind, value of k, value code of every patch island: ±1 if fixed, 0 for
the hull of an acting island), and the interval conditions on Conf(k) with the far part bounded
by ±Φ. The only change: σ is structural, and constants are fixed bits.

**Shift.** LC at shift D (a multiple of 3) adds D to the arrival of every computed island and
runs D/3 more cycles. A patch is **source-free** if it holds no frozen island, no patch island
reads a frozen island, and every patch and boundary island has a σ.

**Theorem 2 (shift).** For a source-free patch, Conf_D ⊆ Conf_{D+3} and
Conf_{D+3} = Conf_D ∪ Σ_k, where Σ_k is the set of configurations of the steps 2 to 7 of a run in
which nothing has arrived. Hence Conf_0 ⊆ Conf_3 = Conf_6 = Conf_9 = …

*Proof.* Write V_D(j, τ) for the local trace at shift D.

- *Boundary.* H1 at shift D + 3 and index τ + 3 equals H1 at shift D and index τ, for every index
  at which a patch island reads it (τ ≥ TAU0, or τ = 0 for C).
- *Patch.* By induction over τ, V_{D+3}(j, τ + 3) = V_D(j, τ):
  - for a C island at τ = 0, V_D(j, 0) is its start, σ_j; and V_{D+3}(j, 3) is pre-arrival
    (3 < P(j) + D + 3), so it is σ_j by the argument of Theorem 1 run inside the patch (all patch
    and boundary islands have a σ, and the patch is source-free);
  - for τ ≥ 1 both sides are f_j of the inputs at τ + 2 and τ − 1, equal by the induction
    hypothesis.
- *Steps.* Step 1 of both runs (reset B, everything at its start) is the same configuration.
  Steps 8, 9, … of the run D + 3 have the same class pattern as steps 2, 3, … of the run D, and by
  the identity above the same values. The remaining steps 2 to 7 of the run D + 3 only read
  indices ≤ 3 < P + D + 3, so every island shows σ: these are the configurations Σ_k. Σ_k depends
  on the σ labels only, not on D.

So Conf_{D+3} = Conf_D ∪ Σ_k, and Conf_{D+6} = Conf_{D+3}. ∎

*Consequence.* Every condition of LC is a min or a max over Conf, and the threshold interval is
an intersection. A subset of configurations can only widen the interval. So **a source-free
patch certified at D = 3 (one pre-roll cycle) passes at every shift D ≥ 0**, i.e. at every
absolute position with the same relative labels. A patch that touches a frozen source (a
circuit input or a constant source) keeps absolute labels; such patches occur only in the
source tiles, which sit at the start of every circuit and are certified there.

Measured at r = 3 (exact sets): Conf_0 ⊆ Conf_3 and Conf_3 = Conf_6 on every source-free patch of
every design whose labels are sound. In all of them Σ_k ⊆ Conf_0 already, so the D = 0 and D = 3
windows coincide. The check can fail, and does where the hypothesis fails:

- In the label control (wire S→N harness from the all-zero start, (S) violated at 22 C islands),
  Conf_0 ⊄ Conf_3 at 9 patches.
- Before patches with an undefined boundary σ were excluded (an island next to a source, which
  cannot be delayed), the test failed on the W→E harness at three islands.

**Placement.** J_kj depends only on p_k − p_j and the two classes. Translations therefore leave
every near term unchanged, and the far term is replaced by a budget Φ̄ that does not depend on the
position. Rotations by ±60/±120 permute the classes and are not symmetries (`tiles.md`, gap list);
the 180° rotation keeps the couplings but moves the tiles' tracks, so it is not used either. The
script checks translation numerically: the fan-out harness moved by (3S, −2S) and (−5S, 7S), with
the exact couplings recomputed from the moved binary64 coordinates. The near bounds then differ by
at most rounding (≤ 1e-12, asserted).

**Patch congruence.** Two islands have **congruent patches** if their patches agree in relative
geometry, classes, functions, input structure, start values and relative labels (σ, P − P(k)),
including the boundary labels. By Theorems 2 and the placement argument, congruent source-free
patches have identical near bounds. The script compares every island of the 3 × 3 composition
with the same island of the same tile in its harness (section 6).

## 4. Induction (ii): physical state = ideal state

**Theorem 3 (local certificate).** Let a design satisfy (S) and start in the spacer state. Let
every island k pass LC(k, r) with a threshold hc_k and a far budget Φ_k, where

    Φ_k ≥ Σ_{j ∉ N(k, r)} max |J_kj|          (H_far)

Then for every input assignment and every sequential flip order, the physical state after every
field step equals the ideal state (and by Theorem 1 every island carries its formula value from
its arrival on).

*Proof.* Induction over field steps t. Before step 1 both states are the start state. Assume
they agree before step t, and let X be the acting class.

*(a) The ideal patch is enumerated.* For an island k, the ideal values of the islands in N(k, r)
at the indices that step t reads (the class states before and after t) are the local trace
values for one boundary vector β:

- take β_b = f_b for every boundary island b;
- by Theorem 1 every boundary island follows H1 with that bit (before its arrival, its value
  does not depend on β_b);
- inside the patch, the local semantics and the global ideal semantics apply the same functions
  to the same inputs, so by induction over τ the local trace equals the global one.

So the ideal before/after configuration of the patch at step t is an element of Conf(k).

*(b) Box invariant.* Consider the sequence of single flips in step t. Invariant I: every island
of X sits at its ideal before value or its ideal after value, and every other island at its ideal
(unchanged) value. I holds before the first flip. Suppose I holds and island i flips.

- The near part of i's field lies in the interval [lo, hi] that LC computed for the configuration
  of (a): fixed islands enter exactly, acting islands over their hull.
- The far part lies in [−Φ_i, Φ_i] by (H_far), whatever the far islands show.

Now take the cases:

- *i not in X, or frozen.* The idle or frozen condition says −s_i F_i < hc_i, so i cannot flip.
- *i in X, evaluate step, ideal after value −1 ("off").* i starts at −1: the class was reset
  three steps earlier, and LC asserts that no evaluate step starts at +1. The off condition says
  F_i ≤ hi < hc_i, so i cannot rise.
- *i in X, evaluate step, ideal after value +1 ("on").* i may rise, which keeps I. At +1 the hold
  condition says −F_i ≤ −lo < hc_i, so it cannot fall back.
- *i in X, reset step.* The reset condition says hc_i < −hi, so an island at −1 has
  F_i ≤ hi < −hc_i < hc_i and cannot rise. An island at +1 may fall, which keeps I.

So every flip moves an island of X from its before value to its after value. Each island flips at
most once, and the step ends after at most n flips.

*(c) Termination at the ideal state.* When no island can flip, consider each acting island.

- An "on" island still at −1 would have F_i ≥ lo > hc_i (the on condition), so it could flip: a
  contradiction.
- A reset island still at +1 would have −F_i ≥ −hi > hc_i, so it could flip: a contradiction.

So every acting island sits at its after value, and the state equals the ideal state after step
t. ∎

What the proof uses from the code: (a) is the determinism of the patch semantics and the H1
boundary sequences; (b) and (c) use exactly the six condition kinds that `certify_island`
collects (on, off, hold, reset, idle, frozen) plus the threshold interval. Nothing depends on the
flip order. Fabrication noise η is not included; it adds η·M_k to the far term as in
`certify_exact.py`.

## 5. Composition theorem

**A tile type** T consists of:

- a cell with islands at fixed local positions, classes, functions and start values;
- input ports, each with a side, an expected port label (σ_in, offset δ_in), and class A;
- output ports, each with a side, a label (σ_out, latency δ_out) given by the structural rule,
  and class A;
- for every island, the certificate LC(k, r) computed in the tile's **harness** (the tile
  surrounded by standard neighbours) at shift D = 3, with near bounds only, and its tolerated far
  budget Φ*_T(k) = half its near margin.

**What a tile must guarantee at its ports.**

- **(P1) Port label.** Every output port island is class A, has a defined structural σ_out, and
  has relative arrival = max over input ports (offset + longest path). Its final value is the
  tile's Boolean function of the input-port bits (Theorem 1 inside the tile).
- **(P2) Port typing.** An output port's (σ_out) equals the σ_in the downstream tile was certified
  with, and the arrival offsets between the input ports of a gate tile lie in the set that tile
  was certified for. For one-input tiles the offset is trivially 0.
- **(P3) Collar.** Every island of the tile within distance r of an edge belongs to that edge's
  standard collar: the standard track macro for a port edge, nothing for a non-port edge. The
  harness neighbours carry the same collars. With patches of radius r, an island's patch then
  meets a neighbour only inside that neighbour's collar, which is standard. So the patch in any
  layout is congruent to the patch in the harness. Corners: no island within r of a cell corner.
- **(P4) Local certificate.** Every island of the tile passes LC(k, r) in the harness at D = 3
  with far budget Φ̄: its near window and near margin exceed 2Φ̄, and (S) holds.
- **(P5) Hygiene.** No same-class inputs; minimum distance ≥ 0.7; one threshold hc per tile
  island, taken from its certified interval (congruent patches have identical intervals, so one
  hc works in every placement).

**Theorem 4 (composition).** Let a layout be assembled by snapping tile instances on the grid,
with source tiles (frozen inputs and constants) at the circuit's inputs. Suppose:

- every tile type satisfies (P1)–(P5) with radius r and budget Φ̄;
- (P2) holds on every connection, i.e. the layout pads with delay tiles where needed;
- the start state is the spacer state;
- (H_far) holds with Φ_k = Φ̄ for every island of the layout.

Then for every input assignment and every flip order, the physical state after every field step
equals the ideal state, and every output port carries the value of the circuit from its arrival
on.

*Proof.*

- *(S) for the layout.* σ is computed tile by tile. By (P1) and (P2) the label entering a tile
  is the one it was certified with, so (S) holds globally.
- *LC for every island.* Let k be an island of a tile instance. By (P3) its patch is congruent to
  its harness patch, and by Theorem 2 (shift) and translation the near bounds are the harness
  bounds. The far part is at most Φ̄ by (H_far), so by (P4) every condition holds with the
  threshold of (P5). Patches that touch a frozen source belong to source tiles, which are
  certified at their absolute position.
- *Conclusion.* Theorem 3 applies to the layout. The ideal semantics of the snapped layout is the
  circuit, by Theorem 1 and (P1). ∎

**Where Φ̄ comes from.** (H_far) is exactly what `farfield_wires.md` bounds: unrelated wires at
pitch P_w contribute at most 32αb⌈P_w/κ⌉/P_w³, and related wire ends add q·(2α/κ₀³)·Σ_{n ≥ n0} n⁻³.
Its open hypotheses (window depth n0, measured κ, κ₀ and b on routed layouts) are open here too.
The certificate supplies the other side: the largest Φ̄ each tile tolerates (column Φ* below).

## 6. Results (α = 0.03, E = 1, R = 1.4; exact integer bounds, shown as floats)

Every number below is from `certify-local2-2026-12-08.txt` (run time 487 s with the layouts
cached, about 15 min with the searches).

How to read the table:

- **Trace window**: `ExactCert` over the global traces of this start state. The gate designs, the
  tiles and the composition run from the spacer state, so the tile numbers differ from `tiles.md`,
  which used the all-zero start. Example: delay +0.0645 here against +0.0487 there; the all-zero
  start has glitches that the spacer state removes.
- **Local r = 2, 3, 6**: the tile-relative certificate (D = 3), the minimum over gates of
  on_lo − off_hi, with each island's own far sum Φ_k(r). D = 0 gives the same value in every row.
- **Φ\***: the largest uniform far budget that every condition of every island tolerates at r = 3
  (near only, half the near margin). It is the number a catalogue entry carries.
- **Pass** means: every window and margin is positive and (S) and local L1 hold, at r = 3.

| design | islands | trace window | local r = 2 | local r = 3 | local r = 6 | Φ* (r = 3) | max far (r = 3) | pass (r = 3) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| inverter NAND(g, 1), g = NAND(a, b) | 38 | +0.039162 | +0.032766 | +0.034319 | +0.036955 | 0.0219 | 0.0075 | yes |
| control: constant chain cut (k early) | 27 | −0.006331 | −0.015675 | −0.009217 | −0.006978 | < 0 | 0.0048 | no (wgi_8) |
| control: constant chain with spacer 1 | 38 | **+0.039162** | −0.016294 | −0.009836 | −0.006345 | 0 | 0.0075 | no (wgi_8) |
| full NAND x = NAND(NAND(a,b), NAND(c,d)) | 69 | +0.034829 | +0.021089 | +0.024366 | +0.031664 | 0.0205 | 0.0125 | yes |
| control: chain cut | 61 | −0.012056 | −0.020644 | −0.014186 | −0.007901 | < 0 | 0.0122 | no (wvi_5) |
| control: chain spacer 1 | 69 | −0.006302 | −0.029029 | −0.022686 | −0.014025 | < 0 | 0.0125 | no (wux_13) |
| 4-NAND XOR with shared n | 90 | +0.017678 | +0.007303 | +0.007303 | +0.013044 | 0.0099 | 0.0142 | yes |
| control: chain cut | 74 | −0.010098 | −0.024078 | −0.020562 | −0.011010 | < 0 | 0.0139 | no (wqi_6) |
| control: chain spacer 1 | 90 | −0.009712 | −0.025005 | −0.021489 | −0.012832 | < 0 | 0.0142 | no (wqi_6) |
| fan-out + crossing (fanout2 fix 2; not an (R) layout; spacer-fixpoint start) | 89 | +0.014816 | −0.004141 | +0.005699 | +0.010861 | 0.0090 | 0.0147 | **no: (S) fails at p, q** |
| control: crossing island Xv2 moved by 0.2 | 89 | −0.025784 | −0.142036 | −0.126655 | −0.121188 | < 0 | 0.0147 | no (Xv2) |
| tile wire W→E | 78 | +0.073791 | +0.066633 | +0.067369 | +0.071832 | 0.0371 | 0.0041 | yes |
| tile wire E→W | 78 | +0.073774 | +0.066613 | +0.067348 | +0.071812 | 0.0371 | 0.0041 | yes |
| tile wire S→N | 78 | +0.065816 | +0.059796 | +0.059807 | +0.063590 | 0.0338 | 0.0039 | yes |
| tile wire N→S | 78 | +0.065816 | +0.059788 | +0.059809 | +0.063593 | 0.0338 | 0.0039 | yes |
| tile turn W→N | 81 | +0.048182 | +0.041473 | +0.042977 | +0.045970 | 0.0252 | 0.0049 | yes |
| tile turn W→S | 75 | +0.065933 | +0.059896 | +0.059896 | +0.063679 | 0.0338 | 0.0045 | yes |
| tile turn S→E | 78 | +0.065972 | +0.056915 | +0.059655 | +0.063438 | 0.0338 | 0.0045 | yes |
| tile delay W→E, +1 macro | 81 | +0.064470 | +0.055773 | +0.057369 | +0.062534 | 0.0331 | 0.0053 | yes |
| tile fan-out W→E,N | 87 | +0.047757 | +0.040704 | +0.043647 | +0.045202 | 0.0256 | 0.0071 | yes |
| control: fan-out tile, branch island f0 moved 0.62 towards w8 | 87 | −0.003455 | −0.010509 | −0.008703 | −0.004607 | 0.0028 | 0.0071 | no (t11_f0) |
| label control: wire S→N from the all-zero start | 78 | +0.065752 | +0.057716 | +0.059796 | +0.063580 | 0.0338 | 0.0039 | no: (S) fails |
| control: correlated example of `certify_local.md` | 25 | +0.044377 | −0.026919 | −0.023977 | −0.020185 | < 0 | 0.0056 | no (g9) |
| 3 × 3 tile composition (snapped) | 151 | +0.047119 | +0.039201 | +0.042143 | +0.043698 | 0.0256 | 0.0075 | yes |

**What the rows show.**

- **All 13 rule designs pass at r = 2, 3 and 6.** These are the three gate designs, the nine
  tiles and the composition. No rule design has a local L1 failure at any r or D. The tightest
  is the XOR, at its fan-out gate n (+0.0073 at r = 3, 0.41 of its trace window). The tiles keep
  89 to 91 % of their trace window at r = 3.
- **Every physical control fails at r = 2, 3 and 6.** That is the six inverter controls, the moved
  crossing island, the moved fan-out-tile island (trace −0.0035, 2/4 wrong in the own simulation
  when it was chosen) and the correlated example. Two of them pass the trace certificate: the
  correlated example (+0.0444) and the inverter's spacer-1 control (+0.0392). LC rejects both at
  r ≤ 6. At r = ∞ the patch is the whole design and both pass, by construction.
- **The label control** (S→N from the all-zero start) is physically fine (trace +0.0658). LC
  rejects it only because its labels are unsound: (S) fails at 22 C islands, and Theorem 2 fails
  at 9 patches (Conf_0 ⊄ Conf_3). This is a false rejection of a start state, not of the
  geometry. The spacer start of the same tile passes.
- **Fan-out + crossing (fanout2 fix 2) is not an (R) layout.** Even from the spacer-fixpoint
  start, p and q change twice on the global traces, and (S) fails at p and q. LC therefore
  rejects it, although its field windows are positive at r = 3 and 6. Its trace window from this
  start is +0.0148 (the all-zero start of `compose_fanout2.md` gives +0.0105). Making it an (R)
  layout (an inverter on the n path, or a late spacer-0 literal as in the XOR) is not done here.
- **Absolute patches in the gate designs.** Their literal chains are three hops long, so the
  frozen sources lie within r = 3 of the first gates, and those patches keep absolute labels.
  That is 20 of 38 patches in the inverter, 40 of 69 in the full NAND and 30 of 90 in the XOR.
  The tightest islands are partly among them:
  - XOR: n (+0.0073) is absolute. The tightest source-free island is p (+0.0304).
  - Full NAND: v (+0.0244) and x (+0.0267) are absolute. The tightest source-free island is inv
    (+0.0317).
  - Inverter: the tightest island, inv (+0.0343), is source-free.

  So the gate designs' minimum windows are certificates at their position next to the sources.
  Only the source-free part (from the inverter on) is tile-relative. Measured with a separate
  one-off script over the same LocalCert2 objects; not in the output file.
- **r = ∞ regression.** On every design with at most 100 islands, the local window at r = ∞ equals
  the exact trace window as the same integer, controls included (asserted for rule designs). That
  is 23 designs; the 151-island composition is skipped.
- **Local ≤ trace.** For every rule design, at every r and D, the local window is at most the
  trace window (asserted).

**Placement (section 3).**

- The fan-out harness, translated by (3S, −2S) and (−5S, 7S) with the exact couplings recomputed,
  gives near bounds equal up to 3.6e-15 (rounding of the moved binary64 coordinates).
- In the 3 × 3 composition, 106 islands have a patch congruent to the same island's patch in its
  tile harness. All 106 have the same near bounds (0 unequal, asserted). 27 islands sit at
  junctions where the neighbour differs from the one in the harness: their patches are not
  congruent, so they are certified directly (smallest near window among them +0.0654). 15 islands touch the frozen sources.
- So (P3) holds for 106 of the composition's 148 computed islands (72 %). The rest are covered only
  because this composition was certified as a whole.

**Far budget against the wire-pitch lemma.**

- The smallest Φ* over the tiles is 0.0252 (turn W→N), and 0.0256 for the composition.
- The unrelated-wire term of `farfield_wires.md` at pitch P_w = S = 13.66 and κ = √3/2 is
  32αb⌈P_w/κ⌉/P_w³ = 0.0060·b.
- Add the far sum that the harness itself already has beyond r = 3 (at most 0.0075: own wire,
  neighbours, spectators). The total is 0.0136 for b = 1 and 0.0196 for b = 2, both below 0.0252.
  For b = 4 it is 0.0316, above it.
- So (H_far) would hold for the wire tiles at b ≤ 2, **if** the lemma's hypotheses (n0, κ, κ₀
  measured on the layout; the related-ends term) hold. Those hypotheses are not established.
- The gate designs tolerate less: Φ* = 0.0099 for the XOR, 0.0205 for the full NAND, 0.0219 for
  the inverter.

## 7. What is proved, what is computed, what is still argued

**Proved (on paper, sections 2 to 5):** Lemma A; Theorem 1 (H1 from (S)); Theorem 2 (shift
invariance of LC for source-free patches); translation invariance of the near part; Theorem 3
(physical = ideal under LC and H_far, any flip order); Theorem 4 (composition), conditional on its
hypotheses.

**Computed and asserted by the script:** structural σ = measured spacer; Conf_0 ⊆ Conf_3 =
Conf_6 on every source-free patch (r = 3); the r = ∞ local window equals the exact trace window as
integers (every rule design with at most 100 islands and 4 inputs, i.e. all except the 3 × 3
composition); translation invariance on one harness; and near-bound equality of congruent patches
between the composition and the harnesses.

**Still open or only argued:**

- **No gate tile and no crossing tile exist.** The gate-level designs (inverter, full NAND, XOR,
  fan-out + crossing) are certified as whole layouts with relative labels, not as tiles. So (P2)
  for two-input tiles is untested. In particular, whether a gate tile certified at offsets δ and
  δ + 3 covers all larger offsets: the argument of Theorem 2, applied to the early input alone,
  suggests that the configurations again stabilise after one cycle, but it is not checked.
- **(P3) is not met by the catalogue as it stands.** `tiles.md` notes that tiles do not all enter
  their output port with the standard macro (turn W→N enters N with a 150° macro). The congruence
  count in the output file measures how much of the 3 × 3 composition is covered by the harness
  certificates; the islands not covered were certified directly in the composition.
- **(H_far) is not established for a routed layout.** The hypotheses of the wire-pitch lemma
  (n0, κ, κ₀, b) are not measured on a layout. The far sums of these finite designs are all below
  their Φ*, but that is not a bound for a growing circuit.
- **Boundary bits are independent.** That is sound and conservative. A tile that needs a
  correlation from beyond r (reconvergence) fails, as the correlated example shows.
- **Where the start state comes from.** σ is structural *given* the start values. For the
  compose_inv designs the start comes from `compose_sched.spacers` (structure). For the tiles,
  the composition and the fan-out layout it comes from `certify_local.spacer_start`, a fixpoint on
  the global traces, which (S) then checks structurally. The congruence signature includes the
  start values. So the 106 congruent composition islands also show that the composition's start
  state equals the harness start, tile by tile. That partly justifies assembling the start state
  per tile in Theorem 4. A structural start rule per tile type is not written.
- **Noise η** is not added. **Thresholds**: one hc per tile island is justified only for
  congruent patches.
- **The proofs are written, not machine-checked.** Lean (open step 5) would remove the trust in
  this text and in the Python.

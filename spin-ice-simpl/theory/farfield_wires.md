# Far-field bound for islands on wires with a pitch (open step 2, second part)

Status, 8 December 2026. The lemma below is proved for the stated assumptions. The required
pitch per design is computed in exact rational arithmetic, and the brute-force comparisons are
measured with `farfield_wires.py` (output in `farfield-wires-2026-12-08.txt`). Three of the
assumptions are not yet measured on a routed circuit: the junction multiplicity b, the depth
n0 of an island inside its certified window, and the chord-arc constant of routed wires. See
"Gaps".

`farfield.md` bounds the tail of a filled *area*. That bound falls like 1/R and needs R of about
100. Here the islands lie on *curves* with a pitch P between them. The far field then falls like
1/P^2 and no longer depends on a large certificate radius.

## Setting and assumptions

The coupling is the one in `farfield.md`:
J_ij = alpha [3 (u_i . rh)(u_j . rh) - u_i . u_j] / r^3.
By Lemma 0 of `farfield.md`, |J_ij| <= 2 alpha / r^3, with equality for collinear head-to-tail
dipoles. Fix an island i and write r_j = |p_j - p_i|.

- **(A1) Certified window.** The local certificate of i enumerates or bounds the states of a
  finite set C of islands, i in C. Every other island is *far*; call that set F. We want a bound
  on sum over j in F of |J_ij|, valid for every spin sign of every far island. That is the
  worst-case far field in every state and every flip order.
- **(A2) Wires, chord-arc constant kappa, self-pitch.** The islands of F with r_j >= P are
  partitioned into wires. A wire carries integer indices, at most one island per index. A wire
  may have gaps; indices are those of the full wire, not renumbered. The hop distance
  delta(a, b) is |a - b| for an open wire, and the cyclic distance for a closed wire of N
  islands, where then N >= 3P/kappa. For any two islands a, b of the same wire:

      |p_a - p_b| >= min( kappa * delta(a, b), P ).

  With unit hops kappa <= 1. For a straight unit wire kappa = 1, and kappa = sqrt(3)/2 for the
  NOT chain (proved exactly below). The `min` with P is the self-pitch: a wire may come back
  near itself only through a short arc of ratio kappa.
- **(A3) Pitch, junction multiplicity b.** Every open disk of radius P/2 contains far islands
  (r >= P) of at most b different wires. *Pure wire layouts:* if islands of different wires
  are always at least P apart, then b = 1, because two islands in an open P/2-disk are less than
  P apart. Near a foreign gadget several branches meet; if each branch satisfies (A2) and at most
  b branches meet any P/2-disk, (A3) holds with that b.
- **(A4) Related tails, depth n0, chord-arc from i.** Every far island with r_j < P lies on one
  of q *related wire ends* E_1 ... E_q. These are the wires of i's own gadget, continuing past
  the certified window. On each end there is at most one island per hop number n from i, and
  only for n >= n0:

      |p_{e,n} - p_i| >= min( kappa_0 * n, P ).

  Every *unrelated* island is therefore at distance >= P from i. n0 is the depth of i inside
  its window. The gadget radius in lattice units is about kappa_0 * n0.

## Lemma A (islands in a small disk)

Let 0 < rho <= P/2. An open disk of radius rho contains at most m(rho) = b * ceil(2 rho / kappa)
far islands with r >= P.

Proof. Two islands in the disk are less than 2 rho <= P apart. By (A3) they belong to at most
b wires. Fix one wire and two of its islands a, b in the disk. Since |p_a - p_b| < P, the
minimum in (A2) is kappa delta(a, b), so delta(a, b) < 2 rho / kappa =: L.

- *Open wire.* All indices lie in a set of integers with max - min < L. An integer set
  {a_min, ..., a_max} with a_max - a_min < L has fewer than L + 1 elements, so at most ceil(L).
- *Closed wire, N >= 3L.* Fix one island a of the disk and write every other island as an
  offset o in (-L, L) from a. The offset is unique because N >= 2L. Two offsets differ by
  |o_b - o_c| < 2L. Then N - |o_b - o_c| > N - 2L >= L, so the cyclic distance < L must be
  |o_b - o_c|. All offsets pairwise differ by less than L, so there are at most ceil(L) of them.
  N >= 3L for every rho <= P/2 is exactly N >= 3P/kappa in (A2).

QED.

## Lemma B (mean value)

f(x) = |x|^-3 is subharmonic on the punctured plane: in polar form
Delta f = f'' + f'/r = 12 r^-5 - 3 r^-5 = 9 r^-5 > 0. For a closed disk B(c, rho) not containing
0, the mean value inequality for C^2 subharmonic functions gives

    f(c) <= (1 / (pi rho^2)) * integral over B(c, rho) of f.

## Theorem (wire-pitch far field)

Under (A1) to (A4), for every island i and every spin state:

    sum over j in F of |J_ij|  <=  T_rel + T_far,

    T_rel = q * (2 alpha / kappa_0^3) * Z(n0),     Z(n0) = sum_{n >= n0} n^-3 <= 1 / (2 (n0 - 1/2)^2),
    T_far = 4 alpha m(rho) / (rho^2 (P - rho))     for any 0 < rho <= P/2;
          = 32 alpha m / P^3,   m = b * ceil(P / kappa)          at rho = P/2,
         <= 32 alpha b * ( 1/(kappa P^2) + 1/P^3 )              (monotone envelope).

Proof. Split F into F_< = {r_j < P} and F_> = {r_j >= P}.

*F_< (related tails).* By (A4), every island of F_< is the n-th island of some end e with
n >= n0. Because r < P, the minimum in (A4) is kappa_0 n, so r >= kappa_0 n. With Lemma 0,
its |J| is at most 2 alpha / (kappa_0 n)^3, and each (e, n) carries at most one island. Summing
over q ends and n >= n0 gives T_rel. For Z: n^-3 is convex, so
n^-3 <= integral from n - 1/2 to n + 1/2 of x^-3 dx (Hermite-Hadamard). Summing gives
Z(n0) <= integral from n0 - 1/2 to inf of x^-3 dx = 1/(2 (n0 - 1/2)^2). The code uses the exact
partial sum up to n0 + 63 plus this tail. That bound is within 1e-6 of the true Z.

*F_> (everything at distance >= P).* Take 0 < rho <= P/2. For j in F_>, r_j >= P > rho, so the
disk B_j = B(p_j, rho) avoids 0 and lies in {|x| >= P - rho}. By Lemma B,

    sum_{F_>} r_j^-3  <=  (1/(pi rho^2)) sum_j integral over B_j of |x|^-3
                       =  (1/(pi rho^2)) integral of n(x) |x|^-3 dx,

where n(x) = #{j in F_> : |x - p_j| < rho}. Sum and integral exchange by Tonelli: the terms are
non-negative and the island set is countable. n(x) is the number of far islands with r >= P in
the open disk B(x, rho), so n(x) <= m(rho) by Lemma A, and n(x) = 0 for |x| < P - rho. So

    sum_{F_>} r_j^-3  <=  (m / (pi rho^2)) * integral over |x| >= P - rho of |x|^-3 dx
                       =  (m / (pi rho^2)) * 2 pi / (P - rho)  =  2 m / (rho^2 (P - rho)).

Multiply by 2 alpha (Lemma 0). With m(rho) = b ceil(2 rho / kappa), which is about
2 b rho / kappa, the product 1/(rho (P - rho)) is smallest at rho = P/2. That gives
32 alpha m / P^3. The envelope uses ceil(x) <= x + 1. QED.

**What the two terms mean.**

- T_far does not depend on the window: anything that is P away is paid for at
  32 alpha b / (kappa P^2) to leading order.
- T_rel is the price of the window's edge. The gadget's own wires continue, carry unenumerated
  bits, and are the nearest far islands.
- With kappa_0 = sqrt(3)/2 and alpha = 0.03, the bound values of T_rel (not measurements) are:

  | depth n0 | T_rel per related end | the same for q = 4 ends |
  | ---: | ---: | ---: |
  | 6 | 0.00152 | 0.00606 |
  | 8 | 0.00082 | 0.00327 |
  | 12 | 0.00035 | 0.00139 |

**Comparison with `farfield.md`.** The packing bound at d = 1 needs R ≈ 97 to reach 0.005. Here
the whole far field of a pure wire layout fits under 0.009 at a pitch of 11.6. The certificate
radius enters only through T_rel. The wires make the difference: the density is about 1/P, not
1/d^2, and the inner edge sits at P, not at a large R.

## The chord-arc constant of the NOT chain

`certify_gates.chain(..., dir 0)` produces unit hops at -60, 0, -30 degrees, repeating. The
script reads this from the built chain and asserts it. Coordinates lie in Q(sqrt 3). For every
start phase and every n <= 120 hops, |sum of n hops|^2 - (3/4) n^2 is an element A + B sqrt 3,
and its sign is decided exactly. The result is >= 0 throughout, with equality only at n = 2:
hops -60 then 0 give |(3/2, -sqrt3/2)| = sqrt 3. Beyond n = 120 the chain advances
sqrt(3) + 1 per 3 hops, a ratio of 0.91 > sqrt(3)/2, and pairs that far apart are more than P
apart anyway. So kappa = sqrt(3)/2 for the straight NOT chain. The pitch table uses the rational
433/500 < sqrt(3)/2.

## Budget: max eta is an absolute budget here

`certify_exact.py` defines eta as *relative* noise. Every condition keeps slack s - eta M,
where M = |h| + sum_k |J_kj|. A far field F is an additive shift of every island's field, so the
certificate covers it if F <= eta * M for every condition, i.e. F <= eta * min M.

- certify-exact designs (re-computed): min M = 1.04 to 1.06.
- compose-buffer designs: every field step is E = 1.0 or -R = -1.4 (the builder defaults, read
  by the script), so |h| >= 1 and M >= 1.

So max eta is a valid absolute far-field budget, and then the far field uses the whole noise
budget. The "no noise" rows use the absolute minimum slack at eta = 0. That is the largest far
field the certificate tolerates with zero fabrication noise.

## Required pitch per design

P is the smallest value on a 0.1 grid with T_rel + T_far(envelope) <= budget. It is exact
(Fractions), with alpha = 3/100 and kappa = kappa_0 = 433/500. The script asserts that the bound
holds at P and fails at P - 0.1. Columns:

- n0 = inf: every related island closer than P is inside the certified window, so T_rel = 0.
- b = 1: pure wires. b = 4: every P/2-disk meets up to 4 branches, e.g. a NAND with fan-out 2.
- q = 4: four related wire ends (2 inputs + 2 outputs).

q and n0 are per-window parameters and were not measured per design. The NOT chain has only 2
ends, so its q = 4 columns are pessimistic. The composed XOR3 and tree windows probably have
more than 4 ends.

| design | source | budget (max eta) | n0=inf b=1 | n0=inf b=4 | q=4 n0=12 b=1 | q=4 n0=12 b=4 | q=4 n0=8 b=1 | q=4 n0=6 b=1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NOT chain 12 | certify-exact | 0.0227 | 7.4 | 14.4 | 7.7 | 14.9 | 8.0 | 8.6 |
| NAND + fan-out 2 + chains | certify-exact | 0.0174 | 8.4 | 16.4 | 8.8 | 17.1 | 9.3 | 10.3 |
| NOR + fan-out 2 + chains | certify-exact | 0.0174 | 8.4 | 16.4 | 8.8 | 17.1 | 9.3 | 10.3 |
| NAND computed inputs 3/3/1.7 | certify-exact | 0.00898 | **11.6** | 22.7 | 12.6 | 24.6 | 14.4 | 19.9 |
| XOR3 + readout, x in C | compose-buffer | 0.0100 | 11.0 | 21.5 | 11.8 | 23.2 | 13.3 | 17.2 |
| XOR3 + readout, x in B | compose-buffer | 0.0152 | 9.0 | 17.5 | 9.4 | 18.4 | 10.1 | 11.5 |
| NAND tree + readout, x in B | compose-buffer | 0.0153 | 9.0 | 17.5 | 9.4 | 18.3 | 10.1 | 11.4 |
| NAND tree + readout, x in C | compose-buffer | 0.00986 | 11.1 | 21.7 | 11.9 | 23.4 | 13.4 | 17.5 |

The same with the absolute η=0 slack as budget (certify-exact designs only):

| design | min slack at η=0 | n0=inf b=1 | n0=inf b=4 | q=4 n0=12 b=1 | q=4 n0=6 b=1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| NOT chain 12 | 0.02508 | 7.1 | 13.8 | 7.3 | 8.1 |
| NAND/NOR + fan-out 2 + chains | 0.01968 | 8.0 | 15.5 | 8.2 | 9.5 |
| NAND computed inputs 3/3/1.7 | 0.01034 | 10.8 | 21.2 | 11.6 | 16.5 |

Sensitivity to kappa, for the tightest budget (0.00898, n0 = inf, b = 1):

| kappa | 1 | sqrt3/2 | 1/sqrt2 | 2/pi | 1/2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| P | 10.9 | 11.6 | 12.7 | 13.3 | 14.9 |

The depth n0 matters only when it is small:

- At q = 4 and n0 = 6, T_rel alone is 0.0061, which is 2/3 of the tightest budget.
- At n0 = 4 it is 0.0148. That is above the three budgets below 0.0148 (computed-inputs NAND,
  XOR3 x in C, tree x in C): no pitch helps there.

So a pitch of about 12 lattice units between unrelated wires holds for every design, but only
under two conditions:

- the certified windows reach about 12 hops along every wire end, and
- the layout is pure wires (b = 1).

About 25 units are needed if every P/2-disk may meet a 4-branch junction.

## Brute-force check

`farfield_wires.py` builds finite layouts that satisfy (A2) to (A4). It measures kappa, the
pitch, and the disk count m on each layout. It then compares the exact sums over far islands with
the bound, using that layout's own measured kappa and kappa_0, rounded down. Because a finite
layout that satisfies the assumptions is itself a valid layout, the comparison is one-sided and
needs no truncation tail.

| layout | P | ratio bound / Σ\|J\| | ratio bound / Σ 2α/r³ |
| --- | ---: | ---: | ---: |
| parallel straight wires, axes along the wire | 6 / 10 / 16 | 3.58 / 2.31 / **1.60** | 2.06 / 1.68 / 1.36 |
| parallel straight wires, axes across | 6 / 10 / 16 | 3.65 / 3.11 / 2.61 | 2.06 / 1.68 / 1.36 |
| parallel NOT chains (real hops and class axes) | 6 / 10 / 16 | 5.63 / 4.47 / 3.35 | 2.76 / 2.31 / 1.83 |
| serpentine, square turns, reference mid-arm / at the turn | 10 | 3.09 / 4.52 | 2.24 / 2.86 |
| serpentine, round turns (kappa 0.66), mid-arm / at the turn | 10 | 3.24 / 4.41 | 2.36 / 3.43 |
| grid of wires (basket weave), mid-wire / wire end | 10 | 3.08 / 3.58 | 2.45 / 2.74 |
| concentric square rings, reference at the centre / on a ring | 10 | 7.14 / 3.10 | 2.66 / 2.24 |
| NAND tiles at gap P (m <= tile size 15, b-type) | 10 | 13.3 to 14.1 | 6.8 |
| 4-arm straight stars at gap P, each arm its own wire, **b = 4** | 10 | 58 to 100 | 35 to 46 |

Full numbers for P = 6, 10 and 16 are in the output file. Every measured sum lies below its
bound. The star layout is the only b > 1 test, and it is sparse (arms of length P, spacing 3P),
so its ratios say little about tightness. It does show one thing: the disk count measured at a
4-arm junction is 18 of the allowed 40 at P = 10. Radial branches fill a P/2-disk only about
half as much as b parallel wires would, so the b = 4 column rests on the lemma alone and is
pessimistic. How tight the parts are:

- The T_rel part is exact. On a straight wire end with axes along the wire the measured sum
  equals the bound to 6 digits, because collinear dipoles reach the kernel bound 2 and
  kappa_0 = 1.
- The disk count m is reached with equality on straight wires (6, 10, 16 islands at P = 6, 10,
  16).
- The T_far part is about 2.1 times the true Σ 2α/r³ on parallel straight wires. Lemma A's
  count m is used at every point, while n(x) reaches m only on the wires.
- Σ|J| is up to a further factor of 2 below Σ 2α/r³, depending on the axes.

So the true required pitch is probably about 1.3 to 1.5 times smaller than the table, but that
is not proved.

**Checks that can fail** (mutations, each detected by the script):

- kernel bound 2 -> 1.9: the angle grid reaches 2.000.
- disk count ceil(P/kappa) -> ceil(P/kappa) - 1: straight wires reach equality.
- T_rel x 0.95: the straight-wire end is tight to 1e-6.
- T_far x 0.4: parallel straight wires violate it at P = 6, 10, 16.

The far-part check is only as sharp as the bound. A factor of 0.5 on T_far is *not* caught,
because the tightest far-part ratio is 0.47. The exact chain-kappa check would fail for any kappa
above sqrt(3)/2: the n = 2 case is an equality.

## Gaps

1. **Junctions (b).** b = 1 holds only for pure wire layouts. Next to every foreign gate a
   P/2-disk meets several branches, which are about 1.7 apart, not P. The b = 4 column assumes
   at most 4 branches per disk, each satisfying (A2) on its own (the gate island assigned to one
   branch). This is not measured on a routed layout. The same holds for i's own gadget: its
   branches leave a junction 30 to 60 degrees apart and are not P apart at r ≈ P. So b = 1 also
   needs i's own wire ends fanned out to pitch P by radius P. Using b = 4 everywhere is pessimistic: only
   disks near junctions need it.
2. **Window depth (n0) and composition.** The existing certificates cover a gadget plus short
   chains. An island near the edge of its window has small n0, and T_rel then exceeds the
   budget. Composition therefore needs overlapping windows in which every island is at depth
   n0 >= 8 to 12 in *some* certified window. The certificates of overlapping windows must also
   agree. Neither is built.
3. **kappa of routed wires and kappa_0 through a gadget.**
   - Measured only on the straight NOT chain (sqrt(3)/2) and on synthetic test layouts
     (square turns 1/sqrt 2, round U-turns 0.66 to 0.74).
   - A router must enforce (A2) including the self-pitch.
   - kappa_0 along a path from i through a junction into another branch is assumed, not
     measured.
4. **Budget split.** Using max eta as the far-field budget leaves nothing for fabrication noise.
   Any split F + eta' * M <= slack is admissible: halve the budget and P grows by about sqrt 2.
5. **Looseness.** T_far is about 2 times the measured Σ 2α/r³ and 2 to 4 times Σ|J| on
   realistic layouts. A sharper lemma could use n(x) <= m only within P/2 of a wire. That would
   need a lower bound on how much area each wire leaves empty, and it is not done.
6. **Model.** Point dipoles and the parallel-threshold rule only, as everywhere in this folder.
   The brute-force sums are floating point. The bounds, the chain kappa and the pitch table are
   exact.

Reproduce, from `theory/`: `python farfield_wires.py` (about 30 s). It writes
`farfield-wires-2026-12-08.txt`.

# Far-field bound (open step 2)

Status, 7 December 2026. The bound below is proved. The conclusion about practicality is
measured with `farfield.py` (output in `farfield-2026-12-07.txt`). The signed (cancellation)
question at the end is answered only negatively: no improved bound is claimed.

## Setting

Islands sit at points p_j in the plane. Every pair is at distance at least d (= d_min; the code
asserts d >= 0.7, and both real layouts measured below have d = 1.0). For a fixed island i write
r_j = |p_i - p_j|. The coupling is

    J_ij = alpha * [3 (u_i . rh)(u_j . rh) - u_i . u_j] / r^3,   rh = (p_i - p_j)/r,

with unit in-plane axes u_i, u_j. We want an explicit T(R) with

    sum over j with r_j > R of |J_ij|  <=  T(R),

for every island i and every layout of any size, finite or infinite. Since |s_j| = 1, T(R) then
also bounds the field that the far islands put on i, in every state and for every order of flips.

## Lemma 0 (kernel). |J_ij| <= 2 alpha / r^3.

Let u_i, u_j and rh make angles a, b and t with the x axis. Then u_i . rh = cos(a-t),
u_j . rh = cos(b-t), u_i . u_j = cos(a-b) = cos(a-t)cos(b-t) + sin(a-t)sin(b-t). So the bracket
is

    3 cos(a-t)cos(b-t) - cos(a-b) = 2 cos(a-t)cos(b-t) - sin(a-t)sin(b-t)
                                  = 1/2 cos(a-b) + 3/2 cos(a+b-2t),

using cos x cos y = [cos(x-y)+cos(x+y)]/2 and sin x sin y = [cos(x-y)-cos(x+y)]/2. Its absolute
value is at most 1/2 + 3/2 = 2. (Equality for a = b = t: two collinear head-to-tail dipoles.)
For later use: the mean of the bracket over t in [0, 2 pi) is 1/2 cos(a-b), because the second
term averages to 0.

So it suffices to bound S(R) = sum over r_j > R of 1/r_j^3, and T(R) = 2 alpha S(R).

## Lemma 1 (summation by parts, exact).

Let f be continuously differentiable and decreasing on [R, inf) with f(t) -> 0, and
M(t) = #{j : R < r_j <= t}. Then

    sum over r_j > R of f(r_j) = integral from R to inf of (-f'(t)) M(t) dt.

Proof. For each j with r_j > R, f(r_j) = integral from r_j to inf of (-f'(t)) dt = integral
from R to inf of (-f'(t)) 1[r_j <= t] dt. Sum over j. Every term is >= 0, so sum and integral may
be exchanged (Tonelli; this holds for a countable set of islands, and a set with minimum distance
d > 0 is countable). The sum of the indicators is M(t). QED.

For f(t) = t^-3, -f'(t) = 3 t^-4.

## Lemma 2 (counting islands in an annulus by cells).

Assume each island j is assigned to a cell Q (a measurable set) such that

1. distinct cells have disjoint interiors,
2. every cell has area at least a and is assigned at most m islands,
3. every point of a cell is within distance D of each island assigned to it.

Put K = pi m / a. Then for R >= D and t >= R:

    M(t) = #{j : R < r_j <= t}  <=  K [ (t+D)^2 - (R-D)^2 ].

Proof. Take an island j with R < r_j <= t and a point y of its cell. By (3) and the triangle
inequality, R - D < |y - p_i| <= t + D. So every cell that holds such an island lies in the
annulus R - D <= |y - p_i| <= t + D, whose area is pi [(t+D)^2 - (R-D)^2] (this uses R >= D).
By (1) and (2) at most pi [(t+D)^2 - (R-D)^2] / a such cells fit, and each holds at most m of
the islands counted. QED.

Two instances:

- **Packing (worst case, only d is known).** The cell of island j is the open disk of radius
  rho = d/2 around p_j. Disks around points at distance >= d are disjoint, a = pi rho^2, m = 1,
  D = rho. So K = 1/rho^2 = 4/d^2.
- **Grid density.** Fix a square grid of side s (cells half-open, so every point lies in exactly
  one cell) and assume no cell holds more than k islands. Then a = s^2, m = k, and an island in
  a (closed) square is within its diagonal of every point of it: D = s sqrt(2). K = pi k / s^2.
  This assumption is about the layout, not about d, and it holds for a circuit of any size if the
  layout generator enforces it tile by tile.

## Theorem. For R >= D,

    sum over r_j > R of |J_ij|  <=  T(R) = 2 alpha K (2/R + 5D/R^2).

Proof. By Lemma 0, the sum is at most 2 alpha S(R). By Lemma 1 with f = t^-3 and Lemma 2,

    S(R) <= integral from R to inf of 3 t^-4 K [ (t+D)^2 - (R-D)^2 ] dt.

Expand (t+D)^2 = t^2 + 2Dt + D^2 and integrate term by term (each converges):

    3 int t^-2 = 3/R,   3 * 2D int t^-3 = 3D/R^2,   3 D^2 int t^-4 = D^2/R^3,
    3 (R-D)^2 int t^-4 = (R-D)^2/R^3 = 1/R - 2D/R^2 + D^2/R^3.

The sum is 3/R + 3D/R^2 + D^2/R^3 - 1/R + 2D/R^2 - D^2/R^3 = 2/R + 5D/R^2, exactly (no
expansion or approximation was used). QED.

**Corollary (packing).** With only the minimum distance d:

    T(R) = 16 alpha / (d^2 R) + 20 alpha / (d R^2),     for R >= d/2.

In the form alpha C(d)/R: for R >= R0 >= d/2, T(R) <= alpha (16 + 20 d/R0) / (d^2 R), since
1/R^2 <= 1/(R0 R). For example C(d) = (16 + 20 d)/d^2 for R >= 1.

**Corollary (grid).** With at most k islands per s x s grid cell:

    T(R) = 2 pi alpha (k/s^2) (2/R + 5 sqrt(2) s / R^2),     for R >= s sqrt(2).

**Wires at least g apart.** A gap g between islands of different wires does not change the
packing corollary: inside a wire the islands are still d = 1 apart, and d is what the packing
argument sees. The gap helps only by lowering the density, and the grid corollary is the way to
use it. Example conversion (straight parallel wires at pitch >= g, islands of one wire at least
1/lambda apart along the wire direction): an s x s square has width at most s sqrt(2) in every
direction, so it meets at most floor(s sqrt(2)/g) + 1 wires, each in a piece of length at most
s sqrt(2) holding at most floor(lambda s sqrt(2)) + 1 islands. So
k <= (floor(s sqrt(2)/g) + 1)(floor(lambda s sqrt(2)) + 1). For large s this is about 2 lambda s^2/g,
twice the true density lambda/g, because the square may be turned against the wires. A direct
lemma for islands on curves (count in an annulus <= wire length in the widened annulus times
lambda) would avoid both this factor and the cell-size term, but it is not proved here.

Sharpness. For large R the packing constant is 16 alpha/d^2. The densest packing (triangular,
density 2/(sqrt(3) d^2)) has S(R) ~ 2 pi * density / R, i.e. the sum is about
14.5 alpha/(d^2 R). So the constant is within about 10 % of the best possible one that uses d
alone. `farfield.py` measures the ratio bound / actual sum on the triangular packing at d = 0.7:
1.15 to 1.23 for R between 10 and 197, and 1.3 to 2.8 for R between 5 and 0.5 (the 5D/R^2 term).

## Required radius for T(R) <= window/4 = 0.005 (alpha = 0.03)

| assumption | T(R) | needed R | islands within R |
| --- | --- | ---: | ---: |
| packing, d = 0.7 (the asserted minimum) | 0.980/R + 0.857/R^2 | **196.8** | up to 317 000 |
| packing, d = 1.0 (measured in both layouts) | 0.480/R + 0.600/R^2 | **97.2** | up to 38 000 |

The triangular packing at d = 0.7 itself needs R of about 170 to 180, so no argument that uses
only the minimum distance can do much better.

Density version, measured on our layouts repeated periodically (k is the exact maximum over all
positions of a closed s x s square, s chosen from 1, 2, 3, 4, 6 to minimise R):

| layout | islands per unit area | k per s x s | needed R | islands within R (approx.) |
| --- | ---: | ---: | ---: | ---: |
| `compose_nand.build(3,3,1.7)` tiled, empty gap 1.7 between bounding boxes (assumed) | 0.286 | 14 per 6 x 6 | 43.6 | 1 700 |
| NOT chains (1.10 islands per unit length), parallel, pitch 1.7 | 0.646 | 12 per 4 x 4 | 68.3 | 9 500 |
| the same, pitch 3 | 0.366 | 15 per 6 x 6 | 45.9 | 2 400 |
| the same, pitch 6 | 0.183 | 8 per 6 x 6 | 29.0 | 480 |

In every case the bound lies above the actual sums (Sigma |J| and Sigma 2 alpha/r^3, every island
of the period as reference point, truncated at r = 400 or 2000, with and without the analytic
tail beyond the truncation added). Halving the constant makes the triangular-packing check fail
(7 violations), so that check can fail. The layout checks are loose (bound about 2 to 8 times the
actual sum Sigma 2 alpha/r^3) and would not catch a halved constant.

## What the numbers mean

**R is not the radius the certificate can handle.** A local certificate fixes or enumerates the
states of the islands of its own gadget. An island within R that belongs to a different wire
carries an unrelated bit; the certificate can only bound it by |J_ij| as well. So the radius that
matters is the radius of the region whose states the certificate actually enumerates, today the
gadget, about 3 to 6 lattice units. Two ways out, neither done:

1. **Enumerate signals, not islands.** Inside R, every island carries the bit of one wire (and a
   clock phase). A certificate over all wires within R enumerates 2^(number of wires within R)
   assignments; with R = 30 to 70 that is hopeless unless the wire pitch is large.
2. **Sparse layout.** Keep unrelated islands so far apart that the total |J| from everything
   outside the gadget fits the budget. To leading order (large R) T is about
   4 pi alpha sigma / R for density sigma, so R = 5 needs sigma <= about 0.066 islands per unit
   area, i.e. about one wire (1.1 islands per unit length) per 17 lattice units. The measured
   densities are 3 to 10 times higher. With the rigorous grid corollary it is worse: the
   5D/R^2 term (D = s sqrt(2) >= the cell size) means no grid density at all is certified for
   R <= 8; at R = 10 the corollary allows 1 island per 4.5 x 4.5 cell. Since the reduction only
   needs constants, a large constant pitch is admissible in principle, but it is not what the
   present gadgets (gate inputs at distance 1, clearance 1.7) are built for.

Changing alpha does not help by itself: T is proportional to alpha, and the window of a coupling
gadget presumably scales with alpha as well (not measured here). Pitch, not alpha, is the lever:
T falls like the density, and the number of islands within R like density^3.

## Signs: is a cancellation bound plausible?

Proved: the angular mean of the bracket is 1/2 cos(a-b) (Lemma 0), not 0. So a far region that is
uniformly magnetised in the plane does not cancel. Heuristically (not proved), a uniformly
magnetised region of density sigma beyond R gives a signed field of about
pi alpha sigma cos(a-b) / R, with one sign: the same 1/R decay as the bound, smaller by a constant
factor (about 4 at best).

The clock makes coherence the normal case, not the exception: during an evaluation step the class
reset one step earlier is -1 everywhere, and the evaluating class starts at -1 everywhere. With
all spins -1 the measured signed field at R = 20 is 1/3 to 1/10 of Sigma |J| (`farfield.py`), and
always of the same sign. It matches the heuristic: for parallel NOT chains at pitch 3
(sigma = 0.366, one third per class), pi alpha (sigma/3) sum_c cos(a - b_c) / R predicts 0.00058
(reference class A) and 0.00115 (class B); measured 0.00055 and 0.00109.

A signed bound with a better decay (1/R^2) would need zero coarse-grained magnetisation at scales
well below R in every field step. One premise that suffices is proved below; the present clock
does not satisfy it.

**Proposition (anti-aligned pairs).** Suppose the far islands come in pairs (j, j'): same axis,
|p_j - p_j'| <= delta, s_j' = -s_j at all times, and the first members j are pairwise at least d
apart. Then for R > delta and R >= d/2, the pairs whose first member has r_j > R contribute at most

    6 alpha delta K [ 2/R'^2 + 8e/(3 R'^3) + e^2/R'^4 ],   R' = R - delta, e = delta + d/2, K = 4/d^2

to the field on i, in absolute value.

Proof. Fix the axes and write the coupling as alpha f(x), f(x) = g(t)/|x|^3, where x = p_i - (source
position) has polar angle t and g is the bracket of Lemma 0. In polar coordinates
grad f = (-3g/r^4) e_r + (g'/r^4) e_t, so |grad f| = sqrt(9 g^2 + g'^2)/r^4. With
g = 1/2 cos(a-b) + 3/2 cos(phi), phi = a+b-2t, and g' = 3 sin(phi):
9g^2 + g'^2 <= 9[(1/2 + 3/2 x)^2 + 1 - x^2] with x = |cos phi|, which is 9(1.25 + 1.5x + 1.25x^2) <= 36.
So |grad f| <= 6/r^4. Every point of the segment from p_j to p_j' is within delta of p_j, hence at
distance >= r_j - delta > 0 from p_i. The pair contributes alpha s_j (f(p_i - p_j) - f(p_i - p_j')),
and by the mean value inequality along the segment its absolute value is at most
6 alpha delta / (r_j - delta)^4. Sum over first members with r_j > R using Lemma 1 with
f(t) = (t - delta)^-4 (decreasing on [R, inf) since R > delta; -f' = 4 (t-delta)^-5), and bound
M(t) <= K (t + d/2)^2 (Lemma 2 with the packing cells, counting every first member within t; this
needs no lower edge). Substituting u = t - delta, so t + d/2 = u + e:
4K int from R' to inf of u^-5 (u+e)^2 du = K [2/R'^2 + 8e/(3R'^3) + e^2/R'^4]. QED.

With delta = 1, d = 1 and alpha = 0.03 this is <= 0.005 from R = 18.9 on, against 97.2 for the
plain packing bound. The present clock violates the premise (a reset sets both members of such a
pair to -1), so this does not apply to the current designs. Another route, not proved: in a layout
made of a periodic grid of tiles, the coherent part is a known per-class offset that could be
absorbed into the thresholds, leaving only the data-dependent part to be bounded.

## Gaps

- The bound is rigorous. Its use is not closed: the needed R (29 to 197) is far above the radius
  of the gadget certificates, and neither "enumerate the wires within R" nor "enforce a pitch of
  about 17" is built.
- The grid density k is measured on periodic surrogates (a tiled NAND with an assumed gap,
  parallel NOT chains), not on a routed circuit. A routed layout must enforce its own k per cell,
  for example in the router.
- The rigorous grid corollary is weak at small R because of the cell size D. A counting lemma
  for islands on wires (count in an annulus <= wire length in the widened annulus / spacing)
  would remove that, but is not proved here.
- No signed bound is claimed.
- The split "far field <= window/4" assumes the threshold sits in the middle of the window, so
  each side keeps window/2 and the far field uses half of that.

# Parity tiles, a crossing tile attempt and a snapped composition (8 December 2026)

Script: `tiles_cross.py`, output `tiles-cross-2026-12-08.txt`. Model, grid, ports, harness and
certificates as in `tiles.md`: point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock,
alpha 0.03, E 1, R 1.4. Cell 5L, tracks at 2L, every port island class A. The tiles are certified
in the harness of `tiles.py`, with live wires on all four sides. Float: `Clocked.run_certified`
plus the own simulation for all inputs. Exact: `certify_exact.ExactCert` on the dyadic (binary64)
coordinates, max eta re-verified. Budget about 90 minutes; it ran over, and scope was cut (see
"Not done").

## 1. Parity tiles: found, all four directions

**Why the old search could not find them (a lattice fact).**
- Macros at even multiples of 30 degrees are copies and sum to points of the triangular lattice
  Z[w] (times L). Macros at odd multiples are NOT macros and sum to points of i Z[w].
- The two lattices meet only in 0: the x coordinates of the first lie in Z/2, those of the second
  in (sqrt 3 / 2) Z.
- W->E needs the net vector (5L, 0), which lies in Z[w]. So the odd macros must sum to zero.
- An odd number of odd macros summing to zero needs a westward odd macro (150 or 210 degrees).
  Count the x components: the eastward ones (30, 330) must balance the westward ones (150, 210),
  which makes their total even, so the number of 90/270 macros must be odd, and then 90 and 270
  cannot balance unless a westward one is present.
- So a W->E NOT wire must turn back on itself. Because it may not cross itself, it is a spiral.
  `macro_route` (75 degree filter) could not find it, and neither could `search_extra`: a
  contiguous 30/150/270 group is a closed triangle.
- S->N is the mirror case: the even macros must sum to zero, and a copy needs an even number of
  odd macros. One 90 macro is replaced by 30 + 150.

**Search** (`par_routes`): macro sequences, turns of at most 60 degrees, the first macro the
standard track macro (interface rule of `tiles.md`), own islands at least 1.7 apart, inside the
cell. Shortest length first. Every candidate is judged in the harness.

| tile | macros | hops | parity | islands | float window | exact window | max eta | wrong own |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| parity W->E | 0,60,90,60,0,300,270,210,240,300,330,0,60,90 | 42 | NOT | 42 | +0.0495 | +0.049466 | 0.0218 | 0/4 |
| parity E->W | 180,240,180,150,90,30,60,120,180,180,240,270,270 | 39 | NOT | 39 | +0.0455 | +0.045502 | 0.0202 | 0/4 |
| parity S->N | 90,30,90,90,150,90 | 18 | copy | 18 | +0.0438 | +0.043788 | 0.0195 | 0/4 |
| parity N->S | 270,210,270,270,330,270 | 18 | copy | 18 | +0.0438 | +0.043800 | 0.0195 | 0/4 |

- Every island of the four tiles is a standard lattice island. Self-clearance is 1.732, and the
  cross-tile clearance in the harness is 1.732.
- The W->E NOT is 42 hops long (14 cycles), against 15 hops for the plain wire. A layout that
  needs a NOT on a horizontal wire pays 9 extra cycles there, so latency remains a tile attribute
  the layout must track (as in `tiles.md`).
- The W->E and E->W NOT tiles end with a 90 or 270 degree macro into the output port, not with
  the standard track macro. The harness's straight output neighbour certifies against that ending.
- With these four tiles, parity can be set freely in every direction. The catalogue now has
  W->E and E->W in both parities (plain = copy, spiral = NOT), and S->N and N->S in both parities
  (plain = NOT, bump = copy).

## 2. Crossing tile with standard lattice adapters: not found

Goal: `crossover.BEST` inside one cell, with every hop outside its two 5-island cores a standard
lattice hop, so that no free adapter island is needed.

What holds:
- Rotating BEST by 180 degrees is exact: J(r) = J(-r). The rotated core carries wire v at
  about 1 degree (W->E) and wire u at about 68 degrees (S->N). Both cores have classes A B C A B,
  and the screen is unchanged at +0.435 alpha.
- A standard hop into a core end means the end itself must be a lattice site, so all four ends
  (v0, u0 class A; v4, u4 class B) must move onto sites. A rigid motion gives 2 degrees of freedom
  against 8 constraints.

**Attempt 1: plain reachability.**
- All lattice sites within 12 hops of the interface points, with no clearance, contain sites
  within 0.036 of every end for suitable translations.
- After snapping, the screen is still +0.433.
- But no clearance-respecting adapter reaches these sites. A depth-first search with the other
  core at 1.8, the interface macros at 1.7 and the own core at 1.0 near the end finds no path
  within 18 hops for any of the 4 best translations.
- Without the obstacles, the paths it finds wind through the core: they reach v0 from the core
  side, within 1.0 of v1 to v4.
- The reachable set is dense only along paths that fold. A path that keeps its own islands 1.7
  apart has turns of at most about 60 degrees, and its endpoints are sparse: about 300 to 400
  sites per end within 18 hops.

**Attempt 2: clearance-aware sites** (`nice_sites`, `choose_core`).
- Sites are kept only if they are reached by a self-clear path that avoids the interface macros.
  Each site's paths are stored.
- The translation is scanned on a 0.05 grid over +-3. Every end must snap to a site within 0.5
  whose stored path keeps 1.0 from both cores, and the four paths must keep 1.4 from each other.
  With 1.7 between paths there is no solution (measured in a separate run of `choose_core`
  with `path_cl=1.7`; the output file only restates it).
- With 1.4 there are 4 snapped cores. The best screen is +0.09 alpha (BEST: +0.435).
- Both tried in the harness fail (copied from the output file):

| solution | adapter hops (in, out) v / u | float window | wrong own | tightest |
| --- | --- | ---: | --- | --- |
| offset (0.70, 0.20) | 3, 5 / 3, 8 | -0.0620 | 4/4 | v3 -0.0620, u4 -0.0158 |
| offset (1.00, 0.20) | 3, 2 / 18, 8 | -0.0171 | 4/4 | v1 -0.0171, v3 -0.0151 |

- A screen over every tile island (`tile_scores`, which counts the adapters) gives -1.22 alpha for
  the first solution. The adapters sit next to the core islands they disturb.
- Re-optimising the six interior core islands with the adapters fixed (`reopt`, differential
  evolution on the tile screen) was started but did not finish in about 20 minutes on a shared
  machine. It is behind the `reopt` flag and has no result.

**Conclusion of this round.** With standard lattice adapters, the crossing does not fit as a
rigid BEST plus snapped ends.
- The lattice-reachable set near the core is sparse once clearance is required.
- Snapping the ends by up to 0.5 costs most of the core margin.
- The adapters that remain come too close to the other wire.

Options not tried:
- Re-optimise the whole crossing (core and first adapter hops) on lattice-reachable end sites
  from the start, as a new differential-evolution search with the adapters in the objective.
- Use a 2x2 block, so that the adapters can approach from outside, along straight lines.
- Fall back to the free adapter islands of `compose_fanout2.md` (couplings 1.07 to 1.45 alpha),
  certified in this harness.

None of these is done here.

## 3. Composition, snapped only (no crossing)

Because the crossing tile is missing, the composition tests the parity tiles together with a
delay, a turn and spectators. It is 3 x 3 cells, assembled only by `snap()`:

- (1,1) delay W->E from a -> (2,1) parity NOT W->E -> out_a. Expected: NOT a.
- (0,0) parity copy S->N from b -> (0,1) wire S->N -> (0,2) turn S->E -> (1,2), (2,2) wires
  W->E -> out_b. Expected: NOT b, because the vertical wire is a NOT and the parity tile a copy.
- (1,0), (2,0) are spectator wires W->E with label s.

| design | islands | inputs | function (ideal) | float window | exact window | max eta | wrong own |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| composition | 171 | 3 (a, b, s) | out_a = NOT a, out_b = NOT b (as intended) | +0.0449 | +0.044923 | 0.0198 | 0/8 |
| control: parity NOT W->E replaced by a plain wire | 144 | 3 | out_a = a (intended: NOT a) | +0.0449 | | | 0/8 |
| control: parity copy S->N replaced by a plain S->N wire | 168 | 3 | out_b = b (intended: NOT b) | +0.0475 | | | 0/8 |

- Strict certifiers on the composition: `strict_float` ok, window +0.0449, min slack +0.0225 (on/off
  at t00_w13, the S->N parity tile's island; idle +0.127, reset +0.225). `strict_exact` (dyadic) ok,
  window +0.044923, min slack +0.022202, max eta 99/5000 = 0.0198.
- The tightest island is t00_w13 in the S->N copy tile (+0.0449, against +0.0438 in its harness):
  snapping into the larger grid costs nothing measurable.
- Cross-tile clearance 1.732 everywhere. Run times: float 151 s, exact 66 s, strict exact 66 s on
  a shared machine.
- **What the controls show and what they do not.** Replacing a parity tile by the plain wire of
  the same direction still certifies (it is a valid circuit), but computes the other function; the
  semantic check (`equals the intended function`) turns False. So the parity tiles are what sets
  the parity, and the semantic assertion can fail. No physical control (a moved island) was run on
  the composition; the parity tiles themselves are standard lattice wires with no tuned geometry.

## Not done

- A crossing tile, so there is no composition with a crossing. Section 2 records why, and what
  to try.
- Timing variants of the crossing harness, and strict and exact checks on it, because no
  candidate was positive in float.
- `strict_exact` on the parity tiles: only `ExactCert`. The strict float and strict exact
  certifiers run on the composition.
- flatspin, the memoryless form, and one fixed threshold per tile (as in `tiles.md`).
- 180-degree rotations of the parity tiles were not used. Each direction is its own search, because
  a rotation moves the track from 2L to 3L.

## Reproduce

```
cd theory
python tiles_cross.py            # parity tiles, crossing attempt, composition (float + exact; 830 s on a shared machine)
python tiles_cross.py noexact    # float only
python tiles_cross.py reopt      # also the interior re-optimisation of the crossing (slow)
```

# H6-geo by computation (9 December 2026)

Script: `geo.py`. Output: `geo-2026-12-09.txt` (about 161 s). It imports `coverage`, `certify_local3`,
`certify_cross` and `rounding`. It writes no other file (`git status` checked before and after).

## What is computed

δ_geo(k) is the change of island k's near couplings between the certificate's binary64 harness
coordinates and the lattice points of the instance (`rounding.md` §3). The bound is

    δ_geo(k) ≤ n · 7α · 2√2 δ_c / (r_min − 2√2 δ_c)⁴

`rounding.md` measured n, r_min and δ_c on only four patches. Here they are computed for every filed
island of every certified context.

- **Contexts.** These are the builds of `coverage.certified_keys()`: 112 from `certify_local3` and 134
  from `certify_cross`/`certify_cross2` (the count is asserted).
  - **Completeness.** This is the set whose keys cover all 479 layout keys (`coverage.md` (C)), so
    every layout patch is congruent to a patch measured here.
  - Open outputs that `certify_local3` does not certify are not filed, as in coverage.
  - Block islands are taken at their own r_k (up to 8). Every catalogue island of a block context is
    taken at r = 3, which is a superset of what coverage keys.
- **The three quantities, per (context, island):**
  - n: patch size − 1;
  - r_min: the distance to k's nearest partner ("row") and the smallest pair distance in the whole
    patch ("patch");
  - δ_c: the largest exact deviation in the patch between a binary64 coordinate and its unique
    lattice point a + b√3 (a ∈ Z/1000, b ∈ Z/2). The point lies within 10⁻¹¹ and is asserted unique.
    The deviation is taken from Q(√3) enclosures.
- **Two bounds, both in exact fractions.**
  - The row bound covers k's own couplings, which is the term of ε_k.
  - The patch bound covers every pair inside the patch, so it also covers the internal couplings that
    drive the configuration set.
- **The check, per island.** The largest bound over the island's contexts, plus 2⁻¹³, must lie below
  that island's own slack. The slack is Φ_tol LB − Φ_far UB, from the per-island table of
  `farfield-exact-2026-12-09.txt`: 326 catalogue rows and 210 block rows.

## Result

| quantity | value |
| --- | --- |
| (context, island) records / distinct islands | 26248 / 536 (0 without a slack row) |
| coordinates snapped (each to a unique point) | 86252 |
| max δ_c | 5.43·10⁻¹⁴ |
| max n | 47 |
| min r_min (row = patch) | 0.7998 |
| max δ_geo bound, row / patch | 3.45·10⁻¹² / 3.70·10⁻¹² (block, cross harness (0, 0)) |
| per-island check fails (row / patch) | **0 / 0 of 536** |
| thinnest island | NAND r: slack +0.0002783, left after 2⁻¹³ and δ_geo: +0.0001562 |

**Cross-check.** For five islands the row change was computed directly, as exact J from the dyadic
coordinates against exact J from the lattice points. Each is asserted ≤ its bound. The measured sums
are 3.8·10⁻¹⁶ … 1.2·10⁻¹⁵, matching `rounding.md`. The bounds are 10⁻¹⁴ … 3·10⁻¹².

**Control.** δ_c was forced to fixed values. Up to δ_c = 10⁻⁵ no island fails. At 10⁻⁴, 5 islands
fail; at 10⁻³, 51; at 10⁻², 527; at 10⁻¹, all 536. So the check can fail. The measured δ_c is
about 10⁹ below the first failing value.

## Status

**H6-geo: COMPUTED** over every certified context, island by island against that island's own slack.
Remaining premise: the certified context set is the one of `coverage.py`, and its completeness for
the procedure-4 layouts is H4 (`coverage.md`).

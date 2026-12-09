# (H_far) with outward-rounded arithmetic, for every legal layout (9 December 2026)

Code: `farfield_exact.py`. Output: `farfield-exact-2026-12-09.txt`. This replaces the float far sums of
`certify_local3.md` section 7 and `certify_cross.md` / `certify_cross2.md` (binary64 values times
1 + 1e-6, and a tail truncated at m = 200000) with a bound that is rigorous. It imports
`certify_local3`, `certify_cross` and `certify_cross2` and changes none of them.

Reproduce, from `theory/`:

    python farfield_exact.py          # everything, writes farfield-exact-2026-12-09.txt (about 3 min)
    python farfield_exact.py quick    # NAND reader, Xu3, Xv3 only; no file (about 20 s)

## 0. Result

**(H_far) holds for every island of every legal layout. The bound is an exact rational upper bound.**
It covers the 16 catalogue types, the crossing block in both variants CROSS_S0 and CROSS_S1,
rules A0 to A5 and KEEP_CLEAR, and the 5L grid.

- 326/326 catalogue islands hold.
- 105/105 block islands hold in S0, and 105/105 in S1.
- The thinnest island is the **NAND reader `r`**, with an exact slack of **+0.00027829**:
  Φ_far ≤ 0.012628822415 and Φ_tol ≥ 0.012907118632. This is the float value of `certify_cross2`
  to 7 digits. The 1e-6 inflation was never what kept the margin. No new rule is needed.
- All 4 controls fail.

| tile | tightest | Φ_far (exact UB) | Φ_tol (LB) | slack |
| --- | --- | --- | --- | --- |
| NAND | r | 0.012628822415 | 0.012907118632 | +0.0002783 |
| parity S→N | w17 | 0.010885170631 | 0.016023157589 | +0.0051380 |
| wire S→N | w14 | 0.010456014508 | 0.016023157589 | +0.0055671 |
| const one / zero | w14 | 0.010426643545 | 0.016023157589 | +0.0055965 |
| turn W→S | w11 | 0.009557569137 | 0.016023157589 | +0.0064656 |
| parity N→S | w17 | 0.008873334440 | 0.016023157589 | +0.0071498 |
| wire N→S | w14 | 0.008444178318 | 0.016023157589 | +0.0075790 |
| wire W→E | w14 | 0.013215070444 | 0.021316442833 | +0.0081014 |
| fan-out W→E,N | w14 | 0.012424532962 | 0.021316442833 | +0.0088919 |
| delay W→E +1 macro | w17 | 0.012032885593 | 0.021316442833 | +0.0092836 |
| parity E→W | w28 | 0.016552086449 | 0.026165335843 | +0.0096132 |
| turn S→E | w14 | 0.011696137454 | 0.021316442833 | +0.0096203 |
| wire E→W | w14 | 0.011135779811 | 0.021316442833 | +0.0101807 |
| parity W→E | w34 | 0.014991543277 | 0.026165335843 | +0.0111738 |
| turn W→N | w14 | 0.010226678627 | 0.024086298156 | +0.0138596 |
| block S0 | Xv3 (r_k 8) | 0.005599436872 | 0.007270563150 | +0.0016711 |
| block S1 | Xv3 (r_k 8) | 0.005599436872 | 0.007302895906 | +0.0017035 |

The full per-island table (431 rows) is at the end of the output file.

**NAND reader, broken down:**

- own tile 0.005475459;
- 288 neighbour cells 0.004773763;
- port sources 0.001042749;
- tail beyond 8 rings 0.001336851.

The largest cells are the W neighbour (parity W→E, 0.000739) and the E neighbour (parity N→S,
0.000562).

**Optional ring.** This is layout3's ring intersected with A5. It is not used by the verdict.

- NAND r: slack +0.0003299.
- Xu3: slack +0.0030 in both variants.
- Xv3: slack +0.0026 in both variants.

## 1. The lemma

**Setting.**

- Point dipoles, |J_kj| = α |3 (u_k·r̂)(u_j·r̂) − u_k·u_j| / r³, with α = 3/100.
- A layout puts every grid cell c ∈ Z² (pitch S = 5L) into exactly one of two states:
  - empty;
  - holding one **option**: a catalogue tile, or one quarter of a 2 × 2 crossing block.
- The option's islands sit at cell coordinates inside [0, S]². This is measured: the overhang is
  δ = 5.3e-15.
- Frozen sources of any class sit only at port positions. Every port position is the W or S port of
  some cell.
- Island k lies in target T, a tile at cell 0 or a block at cells {0,1}².
- N(k, r_k) = {j : |p_j − p_k| ≤ r_k + 1e-9}, the patch of `certify_local.patch`. Here r_k = 3 for
  tile islands and `certify_cross.RADIUS` for block islands.

**Hypothesis (L).**

- For each offset c within M = 8 rings of T, the set Allowed_T(c) contains every option that some
  legal layout (A0 to A5, KEEP_CLEAR, the block facing rules, no overlap) can put at c.
- Allowed_T(c) is the mask that `certify_cross.far_x(cat, block, Rules(A5), RADIUS)` builds
  (`info["allowed"]`).

**Lemma (far-field cell bound).** Under (L), for every legal layout and every island k of T:

    Σ_{j ∉ N(k,r_k)} |J_kj|  ≤  Φ_far(k) := Own(k) + Σ_{c ∈ R_M(T)} max_{o ∈ Allowed_T(c) ∪ {∅}} W_k(o, c)
                                            + Src(k) + Tail_T

The four terms:

- **Own(k)** = Σ over islands j ≠ k of T with |p_j − p_k| > r_k of |J_kj|. This term is
  layout-independent.
- **W_k(o, c)** = Σ over islands j of option o placed at cell c with |p_j − p_k| > r_k of |J_kj|.
  W_k(∅, c) = 0.
- **Src(k)** = Σ over the W and S port positions q of every cell within M rings with |q − p_k| > r_k
  of 2α / max(|q − p_k|, r_k)³.
- **Tail_T** = 2α N_max Σ_{m ≥ M+1} c_T(m) / ((m − 1) S')³, where:
  - c_tile(m) = 8m;
  - c_block(m) = 8m + 4;
  - N_max = 50 (48 islands in the fullest option, plus 2 port sources);
  - S' = S − (2δ + 2ε + 1e-6)/M.

**Proof.**

1. **Partition.** Every j ∉ N(k, r_k) belongs to exactly one of these:
   - T itself;
   - one cell c within M rings of T;
   - a frozen source;
   - a cell beyond M rings.

   (Sources are counted separately from the cell contents, so nothing is counted twice in a way
   that lowers the bound.)
2. **Cells within M rings.** Cell c holds one option o or nothing. By (L), o ∈ Allowed_T(c), so
   o's contribution is at most the maximum over Allowed_T(c). For a block, each quarter is
   maximised independently over its own cell. This can only over-count, because a real block
   fills four cells with four quarters, each of which is one of the options considered.
3. **Lemma 0, used for sources and the tail.** For unit vectors u, v and r̂, write x = u·r̂ and
   y = v·r̂. Then u·v = xy + √(1−x²)√(1−y²) cos φ, so

       |3xy − u·v| ≤ 2|x||y| + √(1−x²)√(1−y²) ≤ √(4x² + 1 − x²) · √(y² + 1 − y²) = √(1 + 3x²) ≤ 2

   by Cauchy–Schwarz. So |J| ≤ 2α/r³ whatever the class. A source with |q − p_k| > r_k contributes
   at most 2α/|q − p_k|³ ≤ 2α / max(|q − p_k|, r_k)³.
4. **Tail.**
   - Around a tile, ring m (Chebyshev distance m from cell 0) has 8m cells. Around the 2 × 2 block
     it has (2m+2)² − (2m)² = 8m + 4.
   - A point of the target and a point of a ring-m cell differ by at least (m − 1)S in one
     coordinate. With the overhang δ and the position uncertainty ε, the distance is at least
     (m − 1)S − 2δ − 2ε ≥ (m − 1)S' for m − 1 ≥ M.
   - Each cell carries at most N_max islands and sources, each bounded by Lemma 0.
   - With n = m − 1 ≥ M, c_tile(m)/n³ = 8/n² + 8/n³, and c_block(m)/n³ = 8/n² + 12/n³.
   - Telescoping gives
     - 1/n² < 1/(n − ½) − 1/(n + ½);
     - 2/n³ < 1/(n − ½)² − 1/(n + ½)², because the right side is 2n/(n² − ¼)² > 2/n³.
   - Hence Σ_{n ≥ K} 1/n² < 1/(K − ½) and Σ_{n ≥ K} 1/n³ < 1/(2(K − ½)²).
   - The script adds n = 8 … 199 exactly in rationals and these closed forms for n ≥ K = 200. There
     is no truncation.

   Result:
   - tile tail ≤ 0.001336851;
   - block tail ≤ 0.001378513.

   (The float far_x used 0.001336804 and 0.001378465. The float tail was not an upper bound to the
   5e-8 level: it was truncated at 200000 and used S rather than S'.) ∎

**Constants.**

| constant | value |
| --- | --- |
| α_hi | 8646911284551353 / 2⁵⁸ (the binary64 successor of 0.03, ≥ 3/100) |
| ε (position box) | 1e-9 per coordinate |
| axis boxes | ±1e-12, contain the binary64 axes and the true (1, 0), (±½, √3/2) |
| M | 8 |
| K | 200 |
| N_max | 50 |
| S | 13.660254037844386 |
| S' | 13.660253912594 (rational) |

## 2. Arithmetic, and why the rounding is outward

**The rounding argument.**

- Every W_k(o, c), Own and Src term is computed in numpy binary64 interval arithmetic.
- After each +, −, ×, ÷ or √, the lower end is moved one ulp down and the upper end one ulp up
  (`numpy.nextafter`).
- IEEE 754 rounds these five operations correctly. The exact result of one operation on binary64
  inputs therefore lies within one ulp of the returned value, so the widened interval contains it.
- numpy's elementwise ufuncs on x86-64 are single SSE2/AVX operations, with no x87 extended
  precision and no FMA contraction.

**What the boxes contain.**

- Positions: boxes of half-width ε around the binary64 coordinates. Offsets a·S are enclosed, then
  added outward. The boxes contain both the dyadic geometry and the ideal Z/2 + Z/2·√3 lattice.
- The numerator 3ab − (u·v) r² is an interval. |J|_up = α_hi · max|N| / lower(r²)^{5/2}, with
  r⁵ bounded below by outward-down products.
- The patch test is outward: an island counts as far whenever upper(r²) > r_k². This is a superset
  of the true far set.
- No pair within 1e-6 of the radius occurs. The script counts them, and the count is 0.

**The final sum.**

- Per-cell sums over islands are added one rounded-up add at a time, never with `np.sum`.
- The per-cell maxima, Own, Src and the tail are added in `fractions.Fraction`, exactly.
- The comparison Φ_far < Φ_tol is a comparison of rationals.

**Cross-check, not part of the proof.** The exact inner sum exceeds `far_x`'s float inner sum by at
most 7.2e-11 for every island. Both directions are asserted, so the legality masks used here are
exactly the upstream ones.

## 3. Tolerances (imported, rounded down)

**Imported, not re-verified here.** Φ_tol was computed exactly upstream: integer thresholds with
scale 1e30.

**How each source is rounded down:**

| source | value used here |
| --- | --- |
| catalogue, `certify-local3-2026-12-09.txt` (full binary64 repr) | printed value minus 2 ulp |
| block per variant, `certify-cross2-2026-12-09.txt` (full repr) | printed value minus 2 ulp |
| the 21 catalogue islands whose patch contains block islands, `certify-cross-2026-12-09.txt` section 5 | min(old, new); when the new value is smaller it is printed to 6 decimals and is used minus 5e-7. On the catalogue no binding case occurs: the minimum stays the old value |

## 4. Controls (all fail)

| control | result |
| --- | --- |
| C1: A0, A1 and A5 dropped (any option, block quarters included, in every neighbour cell) | NAND r **−0.0016840**. Other islands stay positive (parity S→N w17 +0.0026), so the edge rules carry exactly the NAND reader |
| C2: Xu3 with patch radius 3 instead of r_k = 8 | Φ_far 0.012255, slack **−0.0045110** |
| C3: Xu3 with the all-contexts tolerance (no σ(S) contract) | **−0.0011840** |
| C4: tighter packing, pitch 4.5L (masks unchanged) | NAND r Φ_far 0.015893, **−0.0029857** |

## 5. Rules

**No rule is added.** The verdict uses A0 to A5, KEEP_CLEAR and the block facing rules, as encoded
in `certify_cross.far_x`. C1 shows that the edge rules are load-bearing for the NAND reader. The
ring would add 5e-5 of margin, but it is not needed.

Layout4's conformance to A0 to A5 is as recorded in `layout4.md` (`s_feed` = A5). It was not
re-measured here.

## 6. What is proved, computed, argued

**Proved (written above):**

- the lemma;
- Lemma 0;
- the tail bound with explicit rational constants;
- outwardness of the interval arithmetic under IEEE 754 round-to-nearest.

**Computed (outward / exact):**

- every per-cell worst case and every ring sum;
- Own, Src and the tail;
- every slack, as a rational.

**Taken from upstream (argued or computed there, not here):**

- Hypothesis (L): the legality masks of `certify_cross.far_x` contain every option a legal layout
  can place. Matching the float values confirms only that the same masks are used, not that the
  masks are complete.
- The exact tolerances Φ_tol, and the per-island radius argument of `certify_cross.md`.
- That frozen sources occur only at port positions.
- The model's point-dipole coupling.
- The assumption that the numpy build has no FMA contraction in elementwise ufuncs. This is
  standard on x86-64, but it is a platform assumption.

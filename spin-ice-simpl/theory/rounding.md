# H6: exact geometry and couplings rounded to b bits (9 December 2026)

Script: `rounding.py`. Output: `rounding-2026-12-09.txt` (about 80 s). It imports `certify_exact`,
`certify_local2`, `certify_local3`, `certify_cross` and `certify_cross2` and changes no file.

## 0. Result

- **Representation.** The reduction places every island on the lattice
  Λ = (Z/1000 + Z/2·√3)², one coordinate being a + b√3 with a ∈ Z/1000, b ∈ Z/2. The cell pitch is
  S = 5 + 5√3, so a cell offset is exact integer arithmetic. Positions stay internal to the
  reduction; the instance carries J (Definition 1.8).
- **Couplings.** J̃_ij ∈ 2^−b·Z with |J̃_ij − J_ij| ≤ 2^−b, computed once per unordered pair, so
  J̃_ij = J̃_ji.
- **Error.** For every island k and every certified quantity (near bounds, threshold slacks, far
  sum): ε_k(b, N) ≤ (N − 1)·2^−b + δ_geo, with δ_geo ≤ 1.2·10⁻¹⁵ measured and ≤ 6·10⁻¹² by the
  gradient bound of §3.
- **Choice.** b = ⌈log₂ N⌉ + 13 = O(log m). Then ε ≤ 2^−13 + δ_geo < 1.23·10⁻⁴ < +0.000278, the
  thinnest margin (NAND reader). Xv3 (+0.001671) and every other island follow.
- **Measured.** At cell (10⁶, 10⁶) the exact couplings equal the harness-cell lattice couplings
  exactly (translation is exact) and differ from the certificate's couplings by at most 6.4·10⁻¹⁶ per
  coupling. LC on the far-away couplings gives the same 43 / 23 / 165 / 145 configurations and
  near bounds within 1.1·10⁻¹⁵.
- **Controls.** Small b breaks the harness slack: NAND reader at b = 3, 4, 5, 6 and 10; Xv3 at
  b = 3, 4, 5; Xu3 at b = 3, 4; wire w14 at b = 3. At b = ⌈log₂ N⌉ + 9 the bound exceeds the margin
  (1.3·10⁻³ to 1.7·10⁻³) for every m tested.
- **H6 status:** PROVED for the rounding and the translation. The geometry term δ_geo is COMPUTED on
  four patches and ARGUED in general (§3).

## 1. The instance (Definition R1)

The reduction of Lemma L10 outputs, for a circuit of size m:

1. **Positions (internal).** Island t of a tile type, or block quarter, at cell (i, j) sits at

       p = (a_x + 5i + (b_x + 5i)√3,  a_y + 5j + (b_y + 5j)√3)

   (a_x, b_x, a_y, b_y) comes from a constant per-type table with a ∈ Z/1000 and b ∈ Z/2. Port
   sources use the same rule with the port table.
2. **Couplings (in the instance).** J̃_ij = the grid point of 2^−b·Z nearest to the midpoint of
   an enclosure of J_ij = α[3(u_i·r)(u_j·r) − (u_i·u_j)r²]/r⁵ (r = p_i − p_j) of width ≤ 2^−(b+1).
   It is computed for i < j and mirrored. So |J̃_ij − J_ij| ≤ 2^−(b+1) + 2^−(b+1) = 2^−b, and
   J̃ is symmetric (section 2's energy argument needs this).
3. **Unchanged.** Thresholds (rational tables), start spins, field steps (rational amplitudes,
   h·u ∈ {a, ±a/2}) are as in Lemma L10.
4. **Parameters.** α = 3/100. N ≤ 50(9m + 3)(34m + 40) (Lemma L10: width, height, and ≤ 48
   islands + 2 sources per cell). b = ⌈log₂ N⌉ + 13.

Why Z/1000 and not Z/2: the catalogue tiles lie on (Z/2 + Z/2√3)², but the crossing block was
placed with three-decimal constants (`certify_cross.BLOCK_T` contains 1.732 as a decimal). 36 block
coordinates have denominator 100 or 1000 (measured). They still lie in Q(√3) with denominator ≤ 1000.

## 2. Proofs

**(a) Exact representability and logspace.**

- *Membership.* All 874 coordinates (16 tiles, the block, 4 port positions) have a lattice point
  within 10⁻¹¹ of their binary64 value. The largest deviation is 5.39·10⁻¹⁴. S snaps to 5 + 5√3.
- *Uniqueness.* Two representations of the same number within 10⁻¹¹ would need |k√3/2 − n/1000|
  < 2·10⁻¹¹ for some 0 < |k| ≤ 1600. The minimum over that range is 1.61·10⁻⁷ (measured), so the
  lattice point is unique and the table is well defined.
- *Translation.* Cell (i, j) adds (5i, 5i) and (5j, 5j) to the two coefficient pairs, with no
  rounding. At (10⁶, 10⁶) the NAND reader is x = 10000007/2 + 10000005/2·√3: 24-bit integers, so
  O(log m) bits in general.
- *Logspace.* The table is constant. i and j have O(log m) bits. The addition runs in O(log m) space.

**Computing J̃ in logspace.**

- With the coefficients scaled by 2000, r² and the numerator are A + B√3 with integer A, B of
  O(log m) bits.
- An enclosure of width 2^−(b+1) needs √3 and √(r²) to O(b + log m) = O(log m) bits. An integer
  square root of an O(log m)-bit integer is a binary search with O(log m)-bit counters.
- Products and quotients of O(log m)-bit numbers run in O(log m) space.
- The grid point is the rounded quotient, deterministic in the unordered pair.

**(b) Error of every certified quantity.**

All certificates (LC near bounds, the fixed thresholds' tolerances Φ_tol, the far bound Φ_far) use
J only through the field on island k:

    h·u_k + Σ_j J_kj s_j

Here the s_j ∈ {±1} are the enumerated or worst-case spins. Φ_tol(k) is the largest uniform
perturbation of that field, any sign and any state dependence, that the fixed threshold tolerates in
every context. Φ_far(k) bounds Σ_{j ∉ N(k)} |J_kj|. The verdict is Φ_far(k) < Φ_tol(k).

Write J_cert for the couplings the certificates used (binary64 harness coordinates read exactly),
J for the lattice couplings and J̃ for the instance couplings. The instance field on k differs from
the certified near field plus the true far field by

    Σ_{j∈N(k)} (J̃_kj − J_cert,kj) s_j + Σ_{j∉N(k)} (J̃_kj − J_kj) s_j

Its absolute value is at most

    ε_k = Σ_{j≠k} |J̃_kj − J_kj| + Σ_{j∈N(k)} |J_kj − J_cert,kj|  ≤  (N − 1)·2^−b + δ_geo(k)

- *Far field.* Φ_far was computed with position boxes of ±10⁻⁹ that contain the lattice points,
  relative to the target cell. On the lattice every translate has identical relative vectors, so
  Φ_far(k) holds at every absolute cell. No geometry term enters the far part.
- *Rounded far couplings.* They add at most Σ_{j∉N(k)} |J̃ − J|, which is already in the first
  sum. The far bound is used on the true J. The rounding error is a perturbation of the same
  (state-dependent, any-sign) kind as the far field, so it adds to it.
- *The condition becomes* Φ_far(k) + ε_k < Φ_tol(k), i.e. ε_k < slack(k).
- *Thresholds.* The instance's thresholds are the certified rationals, so the LC windows (on/off
  intervals around hc) need nothing beyond this.

**(c) The choice of b.**

- With b = ⌈log₂ N⌉ + 13: (N − 1)·2^−b < 2^−13 = 1.221·10⁻⁴.
- Hence ε_k < 1.221·10⁻⁴ + 6·10⁻¹² < 2.7829·10⁻⁴ = min_k slack(k) (NAND reader, the exact bound
  of `farfield_exact.md`). This holds for every m.
- b = O(log m) bits per entry. A constant b is impossible with absolute rounding, because the error
  bound grows with N.

**Remark (floating rounding, constant b).** With a b-bit mantissa (relative error 2^−b) instead,
ε_k ≤ 2^−b·Σ_j |J_kj| ≤ 2^−b·(NearAbs(k) + Φ_far(k)). In the four patches measured, NearAbs ≤ 0.151,
so ε ≤ 2^−b·0.164, and b = 10 suffices there. The exponent takes O(log log m) bits. This needs
NearAbs bounded over all contexts, which is not measured here. The absolute scheme above is the one
used.

## 3. The geometry term δ_geo

The certificates ran on binary64 harness coordinates (cells ≤ 4 from the origin). Those differ from
the lattice points by δ_c:

    δ_c ≤ 5.39·10⁻¹⁴ (tile table) + 4·|fl(S) − S| + 2 ulp(70) < 10⁻¹³

**Gradient bound.** J = α g(θ)/r³ with |g| ≤ 2 (Lemma 0 of `farfield_exact.md`) and
|g′| = |3 sin(2θ − a − b)| ≤ 3, so |∇J| ≤ √45·α/r⁴ < 7α/r⁴. A pair moves by ≤ 2√2·δ_c, so

    δ_geo(k) ≤ n_k · 7α · 2√2 δ_c / (r_min − 2√2 δ_c)⁴

With n_k ≤ 41 and r_min ≥ 0.8 (the four patches): ≤ 6·10⁻¹². Even n_k = 10⁴ and r_min = 0.1 give
6·10⁻⁵, which stays below the margin left after rounding (1.56·10⁻⁴).

**Measured** (exact Q(√3) arithmetic, enclosures of width 10⁻³⁰):

| island | patch | near couplings | Σ_N \|J\| | δ_geo (measured) | LC bound shift | configurations |
| --- | --- | --- | --- | --- | --- | --- |
| NAND reader r | r = 3 | 10 | 0.1508 | 4.4·10⁻¹⁶ | 2.6·10⁻¹⁶ | 43, identical |
| wire W→E w14 | r = 3 | 6 | 0.1130 | 8.1·10⁻¹⁶ | 8.1·10⁻¹⁶ | 23, identical |
| block Xv3 (S0) | r = 8 | 41 | 0.0964 | 1.2·10⁻¹⁵ | 1.1·10⁻¹⁵ | 165, identical |
| block Xu3 (S0) | r = 8 | 39 | 0.0680 | 8.0·10⁻¹⁶ | 5.9·10⁻¹⁶ | 145, identical |

**Translation.** For all four islands, the couplings recomputed from the lattice points at cell
(10⁶, 10⁶) equal those at the harness cell to 0 (as integers in 10⁻³⁰).

**Control.** With binary64 coordinates at the far cell, the couplings are off by up to 1.2·10⁻¹⁰
(sum 2.9·10⁻¹⁰ at the reader). That is 10⁵ times δ_geo: binary64 positions do not translate
exactly, the lattice does. Even this would stay below the margin, but it grows with the offset and
has no proof. This settles the "1e-13 at longer feeders" residue of `plateau.md` §4, which is of
this kind: with lattice positions it is 0.

## 4. Rounding measured (part d)

The LC was re-run on the far-cell lattice couplings rounded to 2^−b·Z. "Shift" is the move of the
near bounds; it is asserted ≤ Σ_N |J̃ − J|. "Harness slack" is the harness tolerance at the certified
hc minus the exact Φ_far.

| b | reader slack | Xv3 slack | Xu3 slack | w14 slack |
| --- | --- | --- | --- | --- |
| 3 | −0.0811 | −0.0730 | −0.0395 | −0.0425 |
| 4 | −0.0066 | −0.0105 | −0.0395 | +0.0161 |
| 6 | −0.0186 | +0.0051 | +0.0074 | +0.0161 |
| 8 | +0.0009 | +0.0071 | +0.0009 | +0.0083 |
| 10 | **−0.0010** | +0.0032 | +0.0035 | +0.0083 |
| 13 | +0.000293 | +0.00172 | +0.00192 | +0.00801 |
| 16 | +0.000252 | +0.00170 | +0.00213 | +0.00810 |
| 24 | +0.000278 | +0.00174 | +0.00215 | +0.00810 |
| exact | +0.000278 | +0.00174 | +0.00215 | +0.00810 |

- Rounding is not monotone in b: the reader holds at b = 8 and breaks at b = 10. A b that "happens
  to work" on one instance proves nothing. Only the bound does.
- The bound Σ_N |J̃ − J| at b = 13 is 2.3·10⁻⁴ at the reader, below its margin. The instance's b is
  ⌈log₂ N⌉ + 13 ≥ 29, where the whole sum over N − 1 partners is < 1.23·10⁻⁴.
- Table (4) of the output evaluates ε for m = 1 … 10⁹: ε ≤ 1.04·10⁻⁴ at b = ⌈log₂ N⌉ + 13. At
  b − 4 the bound is 1.3·10⁻³ to 1.7·10⁻³, above the margin.

## 5. Scope and what is not covered

- **Proved:** lattice translation is exact and logspace (given the measured table); ε_k bound;
  b = ⌈log₂ N⌉ + 13 keeps ε below the thinnest certified margin for every m; J̃ symmetric and
  logspace computable.
- **Computed:** the table snaps uniquely (874 coordinates); δ_geo and LC invariance on four
  islands; the rounding sweep and its controls.
- **Argued:** δ_geo over all certificate contexts via the gradient bound. It needs r_min and n_k
  over every context. They are measured only on the four patches, but the bound has 10⁵ headroom.
- **Taken from upstream:** Φ_tol, Φ_far, (H_far), the LC soundness (Theorem 2), and that the
  certificates treat the far field as an arbitrary state-dependent perturbation of magnitude
  ≤ Φ_far, which is how the rounding error is absorbed.
- **Not covered:** fabrication noise η, which is outside Theorem 0.

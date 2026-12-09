# H5: the offset plateau of the local certificate, as a lemma (9 December 2026)

Script `plateau.py`, output `plateau-2026-12-09.txt`. It turns H5 of `PROOF2.md` from ARGUED into
a proved lemma (§2–§3) plus a computation of the explicit thresholds and an exact check (§4).

## 1. What LC(k, r) enumerates

`certify_local2.LocalCert2.certify_island(k, r)` (the certificate used by `certify_local3` and
`certify_cross`), for an island k with patch N = N(k, r):

- C = the computed islands of N; B = the computed islands outside N that feed an island of C
  (the boundary); frozen sources are bits (constants fixed, others enumerated).
- For every bit vector b ∈ {0,1}^B it runs the patch. A boundary island j at evaluation index τ
  shows `h1`: 0 before its class starts (τ < 3), its start value at τ = 0 (class C), its spacer
  σ_j for τ < P(j), and b_j for τ ≥ P(j). A patch island is evaluated from its inputs at τ − 1.
  A vector that reads a boundary island without a spacer is dropped and counted (L1).
- At every field step t it records the configuration
  (stepkey(t), kind, value of k, signs of the near islands at their before/after indices).
  Conf_k = the union over b and over every step t of the schedule.
- The L1 check uses the values of k before and after P(k).
- The near bounds on, off, lower, upper are functions of Conf_k and the near couplings J_kj.

Labels enter only through σ and P of B ∪ {k}. The geometry enters only through the couplings.

## 2. Lemma 1 (window signature)

Let D = the longest chain of computed patch islands, W = D + 3 and T = D + 6. Let a_t be the
latest evaluation index at step t. Define

    κ(t) = ( stepkey(t),  a_t if a_t < T else "T",  (clamp(a_t − P(j), 0, W))_{j ∈ B},  [a_t ≥ P(k)] )

with B ordered by position relative to k, and Φ_k = {κ(t)}.

**Claim.** For fixed geometry and fixed σ labels, Conf_k, the L1 count and the near bounds are
functions of Φ_k.

*Proof.*
1. At step t the configuration reads indices in [a_t − 3, a_t]: the acting class at a_t and
   a_t − 3, the others at their last index, which is fixed by a_t mod 3. The schedule is periodic
   (B reset, A eval, C reset, B eval, A reset, C eval), so stepkey(t) fixes a_t mod 3 and the
   reset ("R") pattern. The configuration's step tag is the first step with the same stepkey.
2. Unrolling a patch island at index τ goes back at most D levels. So it reads boundary values
   only at indices in [τ − D, τ − 1]. Over the step it reads [a_t − 3 − D, a_t − 1], an interval
   of length W.
3. Inside that interval, h1(j, ·) is σ_j up to P(j) − 1 and b_j from P(j) on. So its restriction
   is fixed by c_j = clamp(a_t − P(j), 0, W). If c_j = 0, every index is pre-arrival. If c_j = W,
   every index is post-arrival.
4. The start rules (0 before class start, the C start value at 0) are reached only if an index
   < 3 is read, i.e. only if a_t < T. In that case a_t itself is part of κ.
5. Hence the configuration of (b, t) is G(b, κ(t)) for a fixed function G. Then:
   - Conf_k = ∪_b G(b, Φ_k).
   - Whether a vector is dropped depends only on which (j, pre-arrival) reads occur, and these
     are visible in Φ_k.
   - The L1 test of k splits its values by [a_t ≥ P(k)], which is a component of κ.
   - The bounds are functions of Conf_k and the couplings. ∎

## 3. Lemma 2 (plateau) and the thresholds d₊, d₋

An offset step δ → δ ± 3 is realised by one more macro on the late feeder, far outside every
patch. It changes P only, and only uniformly: P(j) moves by exactly 3 for every label in the
moving cone M, and by 0 for the fixed labels F. That is the S cone for δ > 0 and the W cone for
δ < 0 of the block; for the NAND it is the S cone, the gate included, since the gate is
late-driven for δ ≥ −6. σ and the patch geometry are unchanged. The script asserts all of this,
matching islands by absolute position.

Boundary label j is in transition for a_t ∈ [P(j) + 1, P(j) + W − 1]. k's flag flips at P(k).
Write lo(M) for the first transition index of M, and hi(F) for the last transition index of F.

**Lemma 2.** Assume
  - (G) lo(M) ≥ max(hi(F) + 1, T) + 3, and
  - (H) end − max P(B ∪ {k}) − W ≥ 3 (the horizon contains a fully settled stretch).

Then Φ_k(δ ± 3) = Φ_k(δ). So Conf_k, L1 and the near bounds at fixed couplings are equal for every
offset beyond δ. These are set identities, not sample matches.

*Proof.* Split the steps by a_t.

1. **a_t < lo(M).** Every M clamp is 0 and an M flag is false.
   - For a_t < max(hi(F) + 1, T), κ does not depend on δ.
   - On [max(hi(F) + 1, T), lo(M)), κ = (stepkey, "T", F saturated, M zero). This interval has at
     least 3 indices by (G), and 3 consecutive indices run through all six steps, so every
     stepkey occurs.
   - Moving M later only lengthens this interval. It adds no new tuple.
2. **a_t ≥ lo(M).** Every F label is saturated, k's flag (if k ∈ F) is true, and the transient is
   over.
   - κ = (stepkey, "T", F saturated, (clamp(a_t − P(j)))_{j∈M}, flag).
   - Substitute a_t → a_t ∓ 3. Since 3 indices are exactly one period, the stepkey is unchanged,
     and the tuples map one to one.
   - By (H), the last ≥ 3 indices are fully settled in both builds. So a longer or shorter tail
     adds no tuple.

∎

So d(k) is the first offset on its side where (G) holds. d₊ / d₋ is the maximum over the tile's
islands, for the moving cone on that side. An island with an empty M has d = −∞. An island with an
empty F needs only lo(M) ≥ T + 3. (H) does not depend on the offset. The script measures it over
every (island, offset) and asserts it is ≥ 3.

*The old δ\* formula* (max P(early) − min P(late) + 3) is (G) without the window W and without
the transient. It was an argument, not a sufficient condition. The new d is larger: it is the
proved one.

## 4. Computed (`plateau-2026-12-09.txt`)

Final run (exit 0, about 55 min), `plateau-2026-12-09.txt`, summary section:

```
   NAND +                       d   +18 (at ml2); Phi constant from +18; Phi pairs 651, LC comparisons 186, control differs at 3 islands  [118 s]
   block sigma W 0 S 0 +        d   +69 (at Xuin1); Phi constant from +69; Phi pairs 735, LC comparisons 630, control differs at 2 islands  [382 s]
   block sigma W 0 S 0 -        d   -48 (at Xu4); Phi constant from -48; Phi pairs 1470, LC comparisons 630, control differs at 2 islands  [365 s]
   block sigma W 0 S 1 +        d   +69 (at Xuin1); Phi constant from +69; Phi pairs 735, LC comparisons 630, control differs at 2 islands  [388 s]
   block sigma W 0 S 1 -        d   -48 (at Xu4); Phi constant from -48; Phi pairs 1470, LC comparisons 630, control differs at 2 islands  [351 s]
   block sigma W 1 S 0 +        d   +69 (at Xuin1); Phi constant from +69; Phi pairs 735, LC comparisons 630, control differs at 2 islands  [395 s]
   block sigma W 1 S 0 -        d   -48 (at Xu4); Phi constant from -48; Phi pairs 1470, LC comparisons 630, control differs at 2 islands  [341 s]
   block sigma W 1 S 1 +        d   +69 (at Xuin1); Phi constant from +69; Phi pairs 735, LC comparisons 630, control differs at 2 islands  [406 s]
   block sigma W 1 S 1 -        d   -48 (at Xu4); Phi constant from -48; Phi pairs 1470, LC comparisons 630, control differs at 2 islands  [362 s]
```

- NAND: d₊ = +18. Exact LC identical (configuration sets and L1) at +18 … +30, +285 and +300; the
  XOR's retimer offset +285 lies on the plateau.
- Crossing block, all four spacer pairs (so both variants CROSS_S0 and CROSS_S1): d₊ = +69 (at
  Xuin1), d₋ = −48 (at Xu4). Exact LC identical at d … d ± 12 and at ±273, ±291, the extreme offsets
  of the XOR in `layout4`.
- Every wrong-d control (+3 for the NAND, +36 and −24 for the block) finds differing configuration
  sets, so the check can fail. Near bounds and couplings differ by at most about 1e-13 between
  offsets; this comes from binary64 coordinates of longer feeders and belongs to H6, far below every
  margin.
- The first full run stopped with an assertion on the negative block side: the script aggregated
  the per-island thresholds with max instead of the extreme in the side's direction (d = −3). The
  Φ check caught it. Fixed in `run_side`; the run above is after the fix.
- Scope: harness contexts. Junction contexts satisfy the lemma's hypotheses; no separate sweep.

## 5. H8 (constant as a late input)

The same lemma covers it, with one sentence of argument:

- The constant source of a retimer or inverter column sits at least one full tile away from
  every NAND patch (rule A4 / the const tile under a WIRE_SN chain). So in the NAND's patch it
  is not a source but an enumerated boundary bit b_j with its labels (σ, P).
- LC enumerates both values of b_j. The constant is one of them, so the constant's
  configurations are a subset of the enumerated ones (that is H8's content).
- Its arrival P is just the S offset. The retimer lateness ≥ +225 (+285 in the XOR) is
  therefore the NAND at δ ≥ d₊, and that context was checked exactly at +285 and +300.
- A constant whose source lies INSIDE a patch would be a fixed bit with absolute labels. That
  happens only in the const tile's own certified contexts (`certify_local3` §4), which do not
  depend on the offset.

So H8 becomes PROVED (the subset is immediate from the enumeration) for the late-input role.

## 6. Status

- **H5: PROVED (Lemmas 1–2) + COMPUTED (thresholds, Φ sweep, exact LC).** A residual remains
  and is assigned to **H6**, not H5. At larger offsets the near couplings differ by ≤ ~1e-13,
  because the binary64 coordinates of the longer feeder wire round differently. The lemma holds
  at fixed couplings, the configuration sets and L1 are bit-identical, and the bounds move by
  the same order. That is far below every margin (≥ 1e-3).
- **H8: PROVED** for the constant as a late input (§5).
- Scope: the lemma holds per context, for any context family that differs only by a uniform
  shift of one cone. It was checked on the harness contexts: NAND with straight feeders, and the
  block with straight feeders and all four spacer pairs. Junction contexts satisfy the same
  hypothesis (the upstream tile's labels shift uniformly). Their offset sweep is not run here.

# Layout procedure 4: an S-spacer contract at every crossing block (9 December 2026)

Script: `layout4.py`. Output: `layout4-2026-12-09.txt`. Picture: `layout4-xor.png`.

This revises `layout3.md`. `certify_cross.md` found the block NOT CERTIFIED as one tile: the S-path
core island Xu3 has too little tolerance when the threshold must hold for both S input spacers.
`certify_cross2` splits the block into two tiles with sigma(S) fixed by contract:

- CROSS_S0: sigma(S) = 0, sigma(W) free;
- CROSS_S1: sigma(S) = 1, sigma(W) free.

Both are CERTIFIED (S0 66 contexts, S1 68). Layout4 makes the layout deliver that contract, checks
it, and certifies the XOR at island level with the variant thresholds.

`layout4.py` imports `layout3.py` and edits nothing. It silences layout3's `save`/`out`, so
importing it never writes `layout3-2026-12-09.txt` or `layout3-xor.png`.

## 1. Scheme change: none in the geometry, a declared variant per block

The S spacer at a block is already fixed by the layout. It depends only on the kind of the vertical
that crosses there:

| vertical | variant | sigma(S) |
| --- | --- | --- |
| branch `a` or `b` | CROSS_S1 | 1 |
| constant column `k` | CROSS_S0 | 0 |

So layout4 keeps layout3's cells, potential (H 69, V 51, D 0, 513 hops per gate), area bound and
closed forms unchanged.

- **What changes:** the block's role becomes `('cross', s, v, sigma_S)` with
  `sigma_S = 0 if v[0] == 'k' else 1` (`Layout4.svar`). That is O(1) on top of layout2's
  `vertical(i, r)`, so the construction stays logspace.
- **Island level:** the variant picks the threshold table, HX_S0 or HX_S1.
- **Alternative not taken:** one value everywhere (S0 only) would need a parity tile in every branch,
  below its first crossing and above its last. That is not needed, since both variants are certified.

## 2. Why the variant is a closed form (parity count)

Notation:
- σ is the spacer; it flips together with the value on every odd path.
- Gate j has R = R0 + 6j. The bus of gate s sits in row B = R0 + 6s + 2.
- Every abstract row a vertical passes adds exactly one odd hop count. That holds for a WIRE_SN, for
  the plain bus pass WIRE_SN + COPY_SN and for a block S->N (51, NOT).
- Between two bus rows there are 6 rows, an even number. So every block on one vertical sees the same
  sigma(S).

Per kind, from the block's S port to the consumer slot:

- **a-branch → NAND W slot (spacer 1, piW 0).**
  - The path is the block, then rows B+1 .. R-1 (6(j-s) - 3 rows, odd), then TURN_SE and wires
    (even).
  - Its parity is even, so sigma(S) = 1.
- **b-branch → retimer W slot (spacer 1).**
  - The path is the block, then rows B+1 .. R-3 (6(j-s) - 5 rows, odd), then TURN_SE (even).
  - Its parity is even, so sigma(S) = 1.
- **k column → retimer S slot (spacer 0, piS 0).**
  - The path is the block, then rows B+1 .. R-3 (odd).
  - Its parity is even, so sigma(S) = 0.

Measured over 1000 random circuits (128115 blocks), the counts match the derivation with no
exception: a σ1 32488, b σ1 16787, k σ0 78840.

## 3. Checker additions

`check4` is layout3's `check3`, plus two checks:

- **`s_contract`.** At every block, the propagated spacer at the S port must equal the declared
  variant in the block's role. The declaration comes from `svar`, so the checker does not use its
  own propagation for it.
- **`s_feed`.** The cell under every block must be a WIRE_SN. This is rule A5 of `certify_cross` on
  the S side.
  - Layout3's placement rule P also accepted a CONST there. That is not a certified feeder.
  - It never occurs: a constant column would need its minimum length `nmin` to bind, and since
    V >= max(15, block S->N) per row, the timing term always dominates.
  - It is now asserted.

The N reader of every block is a WIRE_SN, which layout3's rule P already asserts. So CROSS_S0 never
feeds a NAND at N, as certify_cross2 requires.

## 4. Results (`layout4-2026-12-09.txt`)

**Hand circuits, every input assignment, ring on.**

| circuit | ok | blocks S0 / S1 | violations |
| --- | --- | --- | --- |
| XOR | 4/4 | 2 / 2 | 0 |
| half adder | 4/4 | 5 / 4 | 0 |
| majority | 8/8 | 2 / 2 | 0 |

- **`pcell`:** computed from the counters with the variant, it equals the expansion on 4408 / 7003 /
  10304 cells, with 0 differences.
- **Random batch:** 1000 circuits (n 2..6, m 5..30, random catalogue and block latencies) all pass:
  layout3's checks, plus `s_contract`, plus `s_feed`.

**Mutations** (200 circuits each). Detection counts only the new checks.

| mutation | detected | also caught by layout3's checks |
| --- | --- | --- |
| two COPY_SN around one branch block (the NAND slots are unchanged, only the block sees sigma(S) flipped) | 197 of 197 | 0 |
| checker with the variant table inverted | 199 of 199 | 0 |
| layout declares S0 for every block | 198 of 198 | 0 |
| CONST directly under a block | 199 of 199 | — |
| control: unmutated layout passes | 200 of 200 | — |

The "also caught" column shows that the new checks are necessary: no existing check saw any of these.

**XOR at island level.**
- **Size:** 34 x 112, 4977 islands.
- **Ports:** 1228 port comparisons, with 0 mismatches in P, spacer and value. The read-out equals XOR.
- **Measured sigma(S):** it equals the declared variant at all 4 blocks.
- **Convention check:** `certify_cross.build_x(sig = (sigma W, sigma S))` assigns the same spacer to
  all 105 islands of every block (0 mismatches). So the variant's σ means the same as in the
  certificate.

**Local certificate.**
- **What was run:** LC(k, r_k) at D = 3. Block islands use r_k = `certify_cross.RADIUS`; all other
  islands use r = 3.
- **Thresholds:** fixed, HX_S0 or HX_S1 (certify_cross2, exact integers) by declared variant, and
  certify_local3's hc for the catalogue.
- **Far sum:** the design's own, float × (1 + 1e-6), outside N(k, r_k).
- **Run:** 4970 islands, 355 s.
  - (S) consistent, 0 σ disagreements.
  - No r_k > 3 patch leaves its block.
  - The RADIUS of the threshold source equals the radius used here.
- **0 failures, 0 islands without a threshold.**

Smallest slack per class:

| class | islands | smallest slack |
| --- | ---: | --- |
| cross S1 | 210 | +0.005181 (Xv3, block (21, 11)) |
| cross S0 | 210 | +0.005287 (Xv3, block (15, 4)) |
| NAND | 217 | +0.006350 (reader r, t24_14_r) |
| wire S->N | 3255 | +0.011211 |
| parity S->N | 234 | +0.012989 |
| wire W->E | 600 | +0.013657 |
| const one / zero | 30 / 15 | +0.013945 / +0.016024 |
| fan-out | 25 | +0.016359 |
| turn S->E | 120 | +0.016951 |
| turn W->N | 54 | +0.020566 |

- **Xu3:** +0.005622 (S0) and +0.005595 (S1). Its own far sum is about 0.0021. That is well below the
  5L-grid budget Φ_far of 0.0056 that certify_cross2 uses.
- **NAND reader:** the in-layout slack is +0.006350, with an own far sum of 0.006557. This is not
  comparable to certify_cross's 5L-grid budget slack of +0.000278, which is a worst case over all
  layouts.

So every island of this XOR layout passes LC with ONE fixed threshold per tile island and variant. By
Theorem 3 of `certify_local2.md` (per-island radius as argued in `certify_cross.md`), that certifies
its dynamics from the spacer start state. Caveat: the far sum is float.

## 5. Inconsistencies found

1. **Feeder rule.** Layout3's rule P allows a CONST as a block's S feeder; certify_cross's A5 allows
   only a wire S->N. It never occurs, and layout4 now asserts it.
2. **Patch radius.** Layout3's `lc_all` used r = 3 for block islands, in the patch and in the far
   sum. That is why its Xv3 windows were disjoint across W spacers (-0.000183). At r_k, one hc per
   block island over all four XOR blocks has half-width +0.005622 (Xu3). The disjointness was an
   artefact of r = 3, not a property of the block.
3. **"Varies."** Layout3.md says the S spacer "varies (0 or 1)". In fact it is a fixed function of
   the vertical's kind (section 2).
4. **Xu3 and the S spacer.** Layout3.md says the S spacer does not matter for Xu3. That came from four
   in-layout instances; certify_cross measures over all contexts, where it does matter (0.0044 vs
   0.0078). The two statements cover different scopes.
5. **Import side effects.**
   - `layout3.save()` writes `layout3-2026-12-09.txt` from almost every function. A caller must
     patch it.
   - `certify_cross` rebinds `certify_local3.p` and builds the block at import.
   - `certify_cross2` exports HX_S0/HX_S1 as printed floats parsed from its output file. The exact
     integers are only in `CONTRACT_CROSS_S*[...]["hc_exact"]`, and the exports are empty if that
     file is missing.
6. **Block names.** The block's type name differs: "cross 2x2 #1" in layout3, "cross" in
   certify_cross. Island names and positions are identical (asserted in `block_tiles`).

## 6. Reproduce

```
cd theory
python layout4.py tests           # hand circuits, pcell, 1000 random circuits (L4_SEEDS), mutations (L4_MUT)
python layout4.py inst lc         # XOR at island level, picture, LC(k, r_k), fixed variant thresholds
python layout4.py thr             # thresholds only, on the JSON dump (L4_LCDIR, default the temp dir)
python layout4.py ha              # half adder at island level (not run, see below)
```

- The committed output file is a `tests` run followed by an `inst lc` run (concatenated).
- Needs `certify-local3-2026-12-09.txt` and `certify-cross2-2026-12-09.txt`, and layout3's block cache
  (or its 1-2 min search).

## 7. What remains

- **Half adder at island level (scope cut).** The `ha` stage exists but was not run: a machine
  reboot cost the first runs.
- **Exact far sum:** the far sums here are float.
- **Far field for growing layouts with blocks:** this needs certify_cross2's Φ_far table applied to
  the layout family, not to one instance.
- **Ring off and wc 4 variants:** not revisited.

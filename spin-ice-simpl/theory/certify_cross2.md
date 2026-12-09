# The crossing block as two certified tiles under a contract on σ(S) (9 December 2026)

Code: `certify_cross2.py`. Output: `certify-cross2-2026-12-09.txt`. This takes the 2 × 2 crossing block of
`certify_cross.md` and adds one contract: the spacer at the block's S input is fixed. That gives two
tile variants, CROSS_S0 (σ(S) = 0) and CROSS_S1 (σ(S) = 1). σ(W) stays free in both. The script imports
`certify_cross.py` and changes nothing in it. It never calls `certify_cross.main`, which is the function
that writes `certify-cross-2026-12-09.txt`. The sha256 of that file, of `tiles-cross2-2026-12-09.txt` and
of `certify-local3-2026-12-09.txt` is asserted equal before and after every run.

Reproduce, from `theory/`:

    python certify_cross2.py         # every context recomputed (about 45 min), writes certify-cross2-2026-12-09.txt
    python certify_cross2.py quick   # offsets -3 and +3 only, no file
    CX_CACHE=<pickle> python certify_cross2.py
                                     # reuses the contexts of a certify_cross.py run (its own CX_CACHE pickle),
                                     # about 4 min; with anchors, see section 1

## Verdict

| variant | contexts | tightest island | Φ_tol | Φ_far | slack | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| CROSS_S0 (σ(S) = 0) | 66 | Xv3 | 0.007271 | 0.005599 | +0.001671 | **CERTIFIED** |
|  |  | Xu3 | 0.007766 | 0.005613 | +0.002153 |  |
| CROSS_S1 (σ(S) = 1) | 68 | Xv3 | 0.007303 | 0.005599 | +0.001704 | **CERTIFIED** |
|  |  | Xu3 | 0.007744 | 0.005613 | +0.002130 |  |
| all four σ pairs (certify_cross) | 130 | Xu3 | 0.004430 | 0.005613 | −0.001183 | not certified (control) |

All 105 islands hold in both variants. Every other island has a slack of at least +0.0052.

⚠️ **The two variants are two different physical tiles.** They have the same islands but different
thresholds: Xu3 has hc 0.966102 in S0 and 0.972752 in S1. Each variant's thresholds FAIL in the other
variant's contexts (section 4). So a layout has to place the variant that matches the σ arriving at the
S port. One threshold set for both does not exist, as the all-contexts control shows.

## 1. Contexts and how they are reused

The contexts are those of `certify_cross` (harness, the full offset sweep −36 … +48, junctions, open
outputs). Each is filed by the σ pair in its label. Four contexts are new: the downstream turn S→E and
parity S→N at N with σ(W) = 1. `certify_cross` ran these two only with σ(W) = 0.

- CROSS_S0, 66 contexts: harness 2, offsets 56, open output E 2, open output N 2, turn S→E at N 2,
  parity S→N at N 2.
- CROSS_S1, 68 contexts: the same plus the NAND at N, 2.
- With σ(S) = 0, a NAND at N (S slot) is contract-illegal: the seed conflict at the NAND's w14, already
  seen in `certify_cross`. **CROSS_S0 must not feed a NAND at N.** The contract says so (`downstream_N`).

In every context: (S) is consistent, there are 0 σ disagreements and 0 L1 failures, and no patch with
r_k > 3 leaves the block. Both variants reach the offset plateau on both sides, for both of their σ
pairs. Thresholds are `certify_cross.fixed_x` on the filtered file: the midpoint of the intersection,
exact integers. No intersection is empty.

**The reuse is anchored by two checks that can fail.** Cache mode reuses the result pickle that
`certify_cross.py` writes itself.

- The four harness contexts are recomputed. For all 105 block islands, their exact integers (lower,
  upper, on, off, L1) equal the cached ones.
- The thresholds over the 130 original contexts reproduce all 105 hc values of
  `certify-cross-2026-12-09.txt`, float for float.

The second check also runs in full mode. There it ties the recomputation to the earlier run.

## 2. Far field

Both variants have the same islands, so the worst case per cell over both variants and the catalogue
is one far sum. Only the tolerances differ.

`certify_cross.far_x` uses rules A0 to A5 and KEEP_CLEAR_CROSS, the block quarters as options, and r_k
per block island. Its values are identical to `certify_cross` section 6:

| tile | tightest island | Φ_far | Φ_tol | slack |
| --- | --- | --- | --- | --- |
| NAND | r | 0.012629 | 0.012907 | +0.000278 |
| parity S→N | w17 | 0.010885 | 0.016023 | +0.005138 |
| wire S→N | w14 | 0.010456 | 0.016023 | +0.005567 |
| const one / zero | w14 | 0.010427 | 0.016023 | +0.005597 |
| turn W→S | w11 | 0.009558 | 0.016023 | +0.006466 |
| parity N→S | w17 | 0.008873 | 0.016023 | +0.007150 |
| wire N→S | w14 | 0.008444 | 0.016023 | +0.007579 |
| wire W→E | w14 | 0.013215 | 0.021316 | +0.008101 |
| fan-out W→E,N | w14 | 0.012424 | 0.021316 | +0.008892 |
| delay W→E +1 macro | w17 | 0.012033 | 0.021316 | +0.009284 |
| parity E→W | w28 | 0.016552 | 0.026165 | +0.009613 |
| turn S→E | w14 | 0.011696 | 0.021316 | +0.009620 |
| wire E→W | w14 | 0.011136 | 0.021316 | +0.010181 |
| parity W→E | w34 | 0.014992 | 0.026165 | +0.011174 |
| turn W→N | w14 | 0.010227 | 0.024086 | +0.013860 |

There are 21 catalogue islands whose r = 3 patch contains a block island. Their Φ_tol is the minimum of
their old value and the slack of their EXISTING hc over the contexts of BOTH variants. A catalogue tile
can sit next to either variant. Smallest: 0.016023.

The block-island table, per variant, is the verdict table above. The full 105-island table with hc,
interval, Φ_tol and Φ_far per variant is at the end of the output file.

## 3. The NAND reader (slack +0.000278)

The NAND reader `r` has Φ_far 0.012629. Without the block, `certify_local3` gives 0.012311. The
difference of 0.000318 has two parts of equal size.

- **+0.000160 is the Lemma 0 tail beyond 8 rings.** It scales with N_max, the most islands one cell can
  hold. A block quarter holds 48 islands, so N_max rises from 44 to 50 (tail 0.001177 → 0.001337).
- **+0.000158 comes from cells within 8 rings.** It is spread over 270 cells where a block quarter beats
  the worst catalogue tile. The largest single cell is the diagonal (1, 1): quarter (0, 0) gives
  +0.000021 over parity W→E. Next are (−2, 0) at +0.000010, (0, −2) at +0.000008, and (−2, −2) and (2, 1)
  at +0.000007 each. No single neighbour cell dominates.
- The reader's own big terms are catalogue tiles, not the block: the W neighbour parity W→E 0.000739,
  the E neighbour parity N→S 0.000562, then fan-out at S and NAND at N.

**The empty ring raises it, but only a little.** The ring is the optional rule of `layout3.py` with the
ring switched on. The four port neighbours are straight wires in the port direction (a CONST counts as
the S→N wire, as in `layout3.straight`), and the other eight ring cells are empty. With it, the NAND
reader has Φ_far 0.012577 and slack **+0.000330** (from +0.000278). The ring keeps every NAND at least
two cells from a block, which removes the near cells. It cannot remove the tail. 265 far cells still have
a block quarter as their worst option, each worth at most +0.000007.

The ring also lowers the block's own far field: Xu3 Φ_far drops from 0.005613 to 0.004705, so Xv3's
slack becomes +0.0026 in both variants. Nothing in the verdict uses the ring.

A layout-independent way to win back up to 0.00016 would be a tail that counts the block's density
properly, instead of charging 50 islands to every far cell. Not done.

## 4. Controls (all fail, as required)

- **All-contexts thresholds:** Xu3 fails at −0.001183, exactly as in `certify_cross`. This is also the
  answer to "one threshold set for both".
- **Cross-variant:** the S0 thresholds fail in 50 σ(S) = 1 contexts, at Xu3 (worst −0.004520). The S1
  thresholds fail in 49 σ(S) = 0 contexts, at Xu3 (−0.004497). The contract is load-bearing.
- **Moved islands, per variant:** Xv2 moved by 0.2, then Xu2 moved by 0.2. In each case the island's
  own LC fails (window −0.118 / −0.088 for S0, −0.119 / −0.083 for S1), and the variant's fixed thresholds
  fail at 4 islands.

## 5. Exports

    from certify_cross2 import CONTRACT_CROSS_S0, CONTRACT_CROSS_S1, HX_S0, HX_S1, RADIUS

These are filled at import from `certify-cross2-2026-12-09.txt`. That file is only read; the import
runs no computation.

- `RADIUS`: {local island name: r_k}. It is `certify_cross.RADIUS`.
- `HX_S0`, `HX_S1`: {local island name: hc}. The hc is in field units as a Python float, the same format
  `certify_local3` writes for its fixed hc (`float(Fraction(hc, 10**30))`).
- `CONTRACT_CROSS_S0 = {"cross_s0": {...}}` and `CONTRACT_CROSS_S1 = {"cross_s1": {...}}`. Each holds the
  fields of `certify_cross.CONTRACT_CROSS["cross"]`, plus:
  - `sigma_S` (0 or 1), `sigma_W` ("free"), `sigma_N` (= σ_S XOR 1);
  - `hc` (the HX dict), `hc_exact` ({local: int}, exact, units 1e-30), `tol` ({local: Φ_tol});
  - `radius`, `n_contexts`, `downstream_N`, `certified` (True, from the verdict line);
  - `rules`: KEEP_CLEAR_CROSS, A5 and RULES_CROSS of `certify_cross`, unchanged.

## 6. What is computed, argued, open

- **Computed:** thresholds per variant, exact, over 66 and 68 contexts. The far field with the block in
  the catalogue, for both variants at once. Controls. The NAND reader's per-cell split, with and without
  the ring.
- **Argued**, as in `certify_cross.md`: Theorems 3 and 4 with r_k per island; the plateau beyond the
  measured offsets; that varying one edge at a time covers the collar combinations.
- **Float:** the far sums, as before.
- **The layout's obligation:** the σ at each block's S port must be the one its variant assumes. A
  certificate of the layout has to show this (for example from the parity of the path into S). This
  script does not check it.
- ⚠️ **`layout3.straight` lets a CONST tile feed the block's S port.** `certify_cross`'s A5 and its
  contexts only cover a straight wire S→N there. A CONST feeder has a frozen source instead of a signal
  chain, and no context certifies it. If layout4 keeps CONST feeders, that is a gap to close (one
  context per variant). The ring computation above allows a CONST there, but only for the far field.

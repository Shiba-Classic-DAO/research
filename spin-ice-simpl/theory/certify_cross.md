# The crossing block through certify_local3: fixed thresholds, offsets, far field (9 December 2026)

Code: `certify_cross.py`. Output: `certify-cross-2026-12-09.txt`. This runs the 2 × 2 crossing block
#1 of `tiles_cross2.md` (105 islands) through the machinery of `certify_local3.md`: tile-relative
LC at D = 3 with exact integer near bounds, one fixed threshold per island, arrival offsets, the
far-field bound Φ_far on the 5L grid, and the port contract. It imports `tiles_cross2.py`,
`certify_local3.py` and their imports and changes none of them.

Reproduce, from `theory/`:

    python certify_cross.py           # everything, writes certify-cross-2026-12-09.txt (about 43 min on a loaded machine)
    python certify_cross.py quick     # harness, offsets -3 and +3, junctions, far field, controls; no file
    python certify_cross.py verify    # re-runs the block search of tiles_cross2 (about 40 s) and asserts
                                      # that the stored block is island-for-island the same

The block is rebuilt from its translation and its four lattice end paths, stored as literals in
the script. The search of `tiles_cross2.py` is not re-run by default: it stops after a wall-clock
budget, and on a loaded machine that could drop block #1. (`tiles_cross2.solutions_option1` also
appends to `tiles-cross2-2026-12-09.txt` through a default argument; `verify` passes a silent
printer so that file is never touched.)

## 1. The worry, measured

The worry was that the block's local window (+0.0096 in the harness, so a tolerance near 0.0048)
lies below the far field the 5L grid delivers. At the patch radius of `certify_local3` (r = 3) it
does:

- Xu3 at r = 3 in the harness: near window +0.0216, threshold half-width 0.0108 (an upper bound:
  more contexts only shrink it).
- Φ_far(Xu3) at r = 3 with the block in the catalogue: 0.0125 (own block 0.0084, neighbour cells
  0.0025, sources 0.0003). So (H_far) FAILS at Xu3, and by a hair at Xv3.
- A keep-clear ring (non-port edge cells and diagonal cells empty) only moves the neighbour share
  of Xu3 from 0.0025 to 0.0017. Most of Xu3's far field at r = 3 is the block's OWN dense core,
  which no layout rule removes. The ring alone does not fix it.

Both are printed in section (6) of the output as controls.

## 2. The fix: a per-island patch radius inside the block

Theorem 3 (`certify_local2.md`) is proved island by island: step (a) needs the patch N(k, r) of
island k, step (b) needs (H_far) for that same patch. Nothing in the proof uses one r for all
islands. So the theorem holds with r replaced by a radius r_k per island. (Argued, not
machine-checked, like Theorems 1 to 4.)

Theorem 4 needs patch congruence across layouts (P3). For r_k > 3 that is trivial when the patch
lies strictly inside the block: every island of another tile is outside the 2 × 2 square, at
least d_k away (d_k = distance to the outside of the block), so N(k, r_k) with r_k < d_k is the same
set of block islands in every layout. Their labels are fixed by hop index, spacer and offset, as
for every tile.

The rule, fixed before any certificate was computed:

    r_k = min(8, max(3, floor(d_k) − 1))

- Islands near the block's edge keep r = 3 and the collar argument of `certify_local3` unchanged.
- The core islands get r_k = 8 (Xu3, Xv3, Xu4, Xv2 and the rest of the gadget core).
- The script asserts in EVERY context that a patch with r_k > 3 contains only block islands
  ("PATCH LEAVES THE BLOCK" is a hard failure of the verdict).

Why it helps: at r = 8 the near part of Xu3 holds 40 islands and its threshold half-width drops
only from 0.0108 to 0.0085, but the far part drops from 0.0125 to about 0.0059 (own block 0.0017).
The near bounds are exact over the enumerated boundary; the dense core is no longer charged at
its worst-case |J| sum.

## 3. Collars and the layout rules for the block

Islands of the block within r = 3 of each neighbour cell (section (P3) of the output):

- W input port, cell (0, 0): non-standard collar, 10 islands (the adapter loop `av` passes 1.2 from
  the W edge).
- S input port and E output port: standard collars.
- N output port: non-standard, but equal to the N output collar of parity S→N and of the NAND tile
  (asserted). `certify_local3` already certified every S-input catalogue tile against that type.
- Non-port W edge of block cell (0, 1): 4 islands within r (av7 to av10, 2.45 from the cell). This is
  `KEEP_CLEAR_CROSS`. No catalogue tile has islands within r of a non-port E edge, so the rule holds
  automatically for the catalogue.
- Every other non-port edge and all four diagonal cells: no island within r.

**Rule A5.** Every block input is fed by a straight wire tile (wire W→E at W, wire S→N at S). Six
islands next to the input ports (mw2, av0 to av2, au0, au1) see both input cones and the feeder's
collar at once; with the feeder fixed, the offset sweep of section 5 covers them. A5 also extends
A4: a circuit input reaches a block through a straight wire.

## 4. Contexts

130 contexts, each LC(k, r_k) at D = 3 with exact integer near bounds:

- the harness for all four input spacer pairs (σ_W, σ_S);
- the offset sweep of section 5 (29 offsets × 4 spacer pairs, two-cone islands only);
- open outputs at E and at N, for all four spacer pairs;
- a downstream NAND (S slot) at N: two of the four spacer pairs are rejected as contract-illegal
  (seed conflict), which is correct; the other two are certified;
- a downstream turn S→E and a downstream parity S→N at N.

In every context: (S) consistent, 0 σ disagreements, 0 L1 failures, and no patch with r_k > 3
leaves the block. Smallest near window +0.0158 (Xu3, σ = (1, 1)). Catalogue islands whose r = 3
patch contains a block island (9 to 12 per context) were certified too and checked against their
existing fixed thresholds from `certify-local3-2026-12-09.txt`. None of them loses tolerance
(section (5) of the output).

## 5. Arrival offsets

The inputs are independent signals, so δ = P(S port) − P(W port) is any multiple of 3. 42 block
islands have a patch that sees both input cones. The cone analysis gives the plateau thresholds
δ*₊ = 43 (at Xuin1) and δ*₋ = 31 (at Xvin1). The run certifies δ = −36 … +48 in steps of 3 for all
four spacer pairs. The configuration sets of the two-cone islands change between neighbouring
offsets up to ±39 (up to 36 islands at a step), so the sweep is not vacuous, and they are equal for
every δ ≥ +39 and every δ ≤ −27. Plateau reached on both sides. Beyond the measured range the
plateau argument of `certify_local3.md` applies (argued). No catalogue island in a new patch sees
both cones.

## 6. Fixed thresholds

One threshold per block island, the midpoint of the intersection of the exact LC intervals over all
filed contexts (18 to 130 per island). No intersection is empty and there are no L1 failures.
Smallest Φ_tol: Xu3 0.004430 (r 8), Xv3 0.007271, Xu4 0.011284, Xv2 0.011627, Xv1 0.013300,
Xu2 0.014177.

## 7. Far field with the block in the catalogue

Ring sum on the 5L grid with the worst catalogue tile or block quarter per cell and the facing
rules A0 to A5 (float, inflated by 1e-6):

- Every catalogue tile still holds. The thinnest is the NAND reader: Φ_far 0.012629 (0.012311
  without the block) against Φ_tol 0.012907, slack +0.000278. Next: parity S→N +0.0051, wire S→N
  and const +0.0056; all others above +0.0064.
- Block islands with r_k: Xu3 FAILS, Φ_far 0.005613 (own block 0.001744, neighbour cells 0.002213,
  sources 0.000278) against Φ_tol 0.004430, slack −0.001183. Xv3 holds at +0.001671; every other
  block island holds by at least +0.0052.

So the per-island radius brings Xu3's far field from 0.0123 down to 0.0056, but intersecting the
threshold over all contexts shrinks its tolerance from 0.0108 (harness only) to 0.0044, and the
block is **not certified**.

## 8. Controls

- Xv2 moved 0.2 towards the other wire: LC fails (window −0.1178), fixed thresholds fail at four
  islands. Xu2 moved 0.2: LC fails (−0.0881), fixed thresholds fail at four islands.
- r = 3 for every block island: Xu3 fails (−0.0014) even with the harness-only tolerance. With a
  keep-clear ring as well: still fails (−0.0007). A ring does not fix the block.
- Offsets: the configuration sets do change, see section 5.

All controls fail, as required.

## 9. Port contract (importable)

    from certify_cross import CONTRACT_CROSS, KEEP_CLEAR_CROSS, A5, RULES_CROSS, RADIUS

- cells 2 × 2; ports W (0, 0), S (0, 0), E (1, 0), N (0, 1), class A.
- E from W: 54 hops, NOT; N from S: 51 hops, NOT; σ(E) = σ(W) ⊕ 1, σ(N) = σ(S) ⊕ 1.
- δ any multiple of 3; open outputs allowed.
- collars: W input non-standard, N output of the parity S→N / NAND type.
- KEEP_CLEAR: the W edge of block cell (0, 1). A5 as in section 3. RADIUS: r_k per island.

## 10. What is computed, argued, open

- **Computed:** the collars, 130 contexts with exact near bounds, the offset plateau on both sides,
  fixed thresholds for all 105 block islands, the far field for every catalogue tile with the block
  present, and the controls.
- **Argued:** Theorems 3 and 4 with a per-island radius r_k; the plateau beyond the measured offsets;
  that varying one edge at a time covers every collar combination.
- **Float:** the far sums (inflated by 1e-6); each block quarter is judged on its own, which
  over-counts.
- **Verdict: NOT CERTIFIED.** One island, Xu3, misses by 0.0012.
- **Remedy found after the run (main loop, not in the script):** splitting Xu3's contexts by input
  spacer, from the script's own checkpoint, gives Φ_tol 0.004430 for σ_W = 0 and for σ_W = 1 (no
  gain), but 0.007766 for σ_S = 0 and 0.007744 for σ_S = 1. With σ(S) fixed by contract, Xu3 would
  hold at about +0.0021 against its Φ_far of 0.005613. Xv3 stays at 0.0073 for either σ_S. This is
  the next step: a contract σ(S) = const, enforced by the layout, and a re-run.
- **Not done:** a hold-out design for the block; upstream or block-to-block junctions (A5 forbids
  them); why Xu3 drops from +0.0226 standalone to +0.0096 in the harness.


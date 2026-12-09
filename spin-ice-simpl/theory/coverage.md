# H4 and hypothesis (L) by computation (9 December 2026)

Script: `coverage.py`. Output: `coverage-2026-12-09.txt` (about 11 min). It imports `layout4` (which
silences `layout3`), `certify_local3` and `certify_cross`, and writes no other file (`git status`
checked before and after).

H4 (PROOF2 §6.1): every r = 3 patch of every legal layout is congruent to a certified one, the shared
padding wire between two blocks included. (L) (`farfield_exact.md` §1): the far-field option masks of
`certify_cross.far_x` contain every option a layout can place. Both were ARGUED. Here they are
computed for the layout family of procedure 4.

## (A) Why a 3 × 3 cell window is enough (computed)

- Every option (16 catalogue tiles, 4 block quarters) has its islands inside its cell up to an
  overhang ov = 5.3e-15.
- The longest hop (island to its input, inside tiles and across ports), measured on every network
  built in this run: 1.5032.
- A patch island lies within r = 3 of k, and its inputs within r + 1.5032 = 4.50. A cell at Chebyshev
  distance 2 is at least S − 2 ov = 13.66 away. So the patch AND the boundary labels of the patch
  lie in the 3 × 3 window around k's cell.
- Block islands: 45 have r_k = 3 (treated as window centres, per quarter). The 60 with r_k > 3 all have
  d_k > r_k, so Lemma 4.6 applies: their patch is the block's own island set in every layout.

## (B) The finite set of windows (derived from layout4's code, cross-checked by scan)

**Derivation.** `Mock` is a `Layout4` subclass. Every geometry method stays layout4's own: `c`, `R`,
`B`, `start`, bus rows, `Wlast`, `vertical`, `_cell`, `macro`, `pcell`, `svar`. The circuit enters
`_cell`/`macro` only through `ops(j)`, `end(s)`, `y0(j)`, `cross_par(s, i)` and the const value. These
become free variables over a finite representative set:

- operands of each gate whose column meets the window: input, or a gate signal whose bus is below,
  in, or above the window (the content depends only on these comparisons and on equality with the
  window's bus). Constraint: operand < n + g (normalised CVP order);
- end of the window's bus: left of, at each column of, right of the window, or Wlast. Constraints from
  `layout2._end`: tap columns ≤ end, and a window column that is the end is a tap column;
- y0: each window row ≤ R0 + 1, or below the window (`N_j ≥ R_j − R0 − 3` gives y0 ≤ R0 + 1);
- the padding bit cross_par and the const value: free.

Positions: columns at the left edge, the interior, and up to Wlast + 1; every row from below the
constant columns to above the top bus. 131,953 assignments, 0 rejected by layout4's own assertions.

| | count |
| --- | ---: |
| distinct 3 × 3 windows (any cell nonempty) | 219 |
| with a nonempty centre | **81** |
| scan, 600 random circuits, real catalogue: windows / not in the enumeration | 193 / **0** |
| scan, 200 random circuits, random latencies: not in the enumeration | **0** |
| enumerated with a nonempty centre but never seen in a scan | 12 |

Without the operand-order constraint the mock produces 13 more windows (e.g. a turn S→E with nothing
below it). They need a gate reading a later signal, so they are not layouts of a normalised CVP.

## (C) H4: patch keys

**Key.** For island k, `pkey` is `certify_local3.sig3`: relative position, class, function and input
structure of every patch island, plus spacer, relative arrival P − P(k) and start value.

- One change: if an island lies in a different input cone from k, its arrival label is 'X'. That
  difference is the offset δ of a NAND or block. The offset sweeps cover it (NAND −6 … +24, block
  −36 … +48), and H5 covers it beyond. This file does not re-prove H5.

**Certified side.** The context builds were regenerated without LC: 112 filed builds of
`certify_local3` (harness, NAND offsets, junction collar types, const, open outputs except A3) and 134
of `certify_cross`/`certify_cross2` (harness, offsets, open outputs, downstream NAND / turn / parity).
Block keys are filed per variant σ(S). 1059 distinct (type, island, key) entries.

**Layout side.** Each window becomes an island network:

- the 3 × 3 cells;
- outside the window, a straight feeder wire for every input whose feeding cell lies outside (so the
  labels are a real chain's);
- seeds: NAND slots (1, 0), block S feeders = variant, and the centre's free input spacer over every
  value the contract allows (16 choices were rejected as contract conflicts, e.g. σ = 1 after a NAND).

**Result.**

- 479 distinct centre keys over 81 windows. **All 479 are covered** by a certified key, so 0 needed
  new LC.
- In the quick run, before the operand-order constraint, 8 keys were uncovered. All came from the 13
  non-producible windows above.
- **Shared padding wire.** 3 window types (WIRE_WE between quarter (1, 0) of one block and quarter
  (0, 0) of the next, both variant mixes). 30 centre keys, 30 covered. No pad island is within r of
  islands of both blocks. Each half is congruent to the certified block reader (W) or feeder (E). So
  the PROOF2 inconsistency (`certify_cross.md:170`, "A5 forbids") is moot: the junction is covered by
  congruence.
- The single-edge claim of `certify_local3.md` §2 is now a by-product: every layout patch equals a
  certified patch.

## (D) Hypothesis (L)

- The masks `info["allowed"]` of `certify_cross.far_x(cat, block, Rules(A5), RADIUS)` were recomputed.
  They have 1305 exclusions (target, offset, option).
- **Locality (computed).** Every catalogue exclusion is at Chebyshev 1. Every block-quarter exclusion
  belongs to a placement that has an excluded quarter adjacent to the target (or to a cell of the
  target block). 4 placements are excluded in some quarters only (the quarter facing the block's
  KEEP_CLEAR / edge cell). Their excluded quarter is adjacent, so the window check sees it.
  **0 exclusions are undecidable inside one window.** So (L) for all M = 8 rings reduces to the window
  check.
- **Window check.** Each centre option was checked against its 8 neighbours. For a block-quarter
  neighbour, all four quarters of its placement were checked.
  - The only windows outside the mask are those with a **CONST directly under a block** (rule A5, S
    side). The mock produces them only through its free y0 with N_j = nmin.
  - They are never seen in any scan. layout4 excludes them by its `s_feed` assertion, backed by the
    timing argument of `layout4.md` §3 (V ≥ 15 per row makes the timing term dominate nmin).
  - That argument, not the cell rules, is what keeps (L). The count is printed in the output.
- **Scan.** 12 real layouts, every pair out to 8 rings: about 2.3 million pairs, **0 outside the
  mask**.
- **Verdict on (L):** it holds for every window layout4 can produce under `s_feed`. The masks are
  complete for the procedure-4 family.
- **Why the script prints "(L) FAILS / NOT CLOSED".** 6 enumerated windows are outside the mask.
  - 4 are classified as CONST-under-block.
  - The other 2 are the same configuration seen from the CONST as centre: the violating neighbour
    label is then the block quarter, not the CONST, so the classifier's filter (every violating
    neighbour is a CONST) misses them.
  - All 6 contain a CONST directly under quarter (0, 0) of an S0 block, and none was seen in a real
    layout. So the printed verdict is strict, and only this one configuration blocks it. Closing it
    takes a proof of N_j > nmin for every k column that crosses a bus (layout4.md §3), or a cell rule.

## (E) Controls

| control | expected | result |
| --- | --- | --- |
| A0/A1: wire S→N under a const tile | excluded | (L) violation 1; not in the enumeration; no key (the network is not contract-legal) |
| A5: CONST under a block | excluded | (L) violations 2. The block's r = 3 keys are still congruent: the const's N collar equals the wire's, so only the mask and `s_feed` catch it |
| (L): wire S→N at the block's E output port | excluded | (L) violation 1 |
| A4: sources directly at NAND ports (`direct_inputs`) | uncovered | 2 NAND windows outside the enumeration, 4 uncovered centre keys |

All 4 controls are detected.
| operand order dropped | extra windows | 13 more windows, their keys uncovered in the quick run |

## What remains

- **Offsets (H5)** beyond the swept δ: deliberately abstracted by the 'X' label.
- **A5 S side:** the "CONST never under a block" fact rests on layout4's timing argument and its runtime
  assertion. The cell rules alone allow it.
- **The mock's representativeness** (that the content depends on the circuit only through the listed
  comparisons) is read off `_cell`/`macro`/`vertical`, not machine-checked. The scan finds no window
  outside the enumeration.

## Addendum (main loop): the (L) exception and Lemma L0

The six enumerated windows outside the far-field mask all put a constant tile directly under a
crossing block. The enumeration treats the start row y0 of a constant column as a free predicate.
`PROOF2.md` Lemma L0 (column-length inequality) proves that every constant column starts below row
R0, i.e. below every bus row, so a constant tile is never adjacent to a block (PROOF2.md §3.5, the
A1 item uses the same lemma). With L0 the six windows cannot occur, and (L) holds for every layout4
output. This rests on L0, a written proof, not on a cell rule; the script's own verdict line ("(L)
FAILS ... NOT CLOSED") is about the cell rules alone and is left unchanged. The main loop re-ran the
script: identical counts; only the order of the printed sample windows differs (set iteration).

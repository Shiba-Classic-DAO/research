# Closing the offset gap of the crossing block, and the plateau on junctions (9 December 2026)

Code: `gapclose.py`. Output: `gapclose-2026-12-09.txt` (full run, about 1 h 55 min). It closes the two
items of `PROOF3.md` §0.2 that concern arrival offsets: H5-gap and H5-J.

    python gapclose.py          # full run, writes gapclose-2026-12-09.txt
    python gapclose.py quick    # offset +57 and one junction only, no file

The script asserts at the end that no file in `theory/` changed during the run (sha256 of 107 files).

## H5-gap: offsets between the certified range and the plateau

The block was certified at δ = −36 … +48 (`certify_cross.md`), and the plateau lemma (`plateau.md`)
holds for δ ≥ +69 and δ ≤ −48. The script recomputes both thresholds with `plateau.side_thresholds`
(asserted +69 and −48 for all four spacer pairs) and certifies every multiple of 3 in [−48, −36] and
[+48, +69]: 13 offsets × 4 spacer pairs = 52 contexts, exact LC(k, r_k) on all 105 block islands.

Each island is checked exactly against the **fixed** threshold of its variant (`certify_cross2`,
chosen by σ(S)) with the exact far-field upper bound of `farfield_exact`: slack = min(hc − lower −
Φ_far, upper − Φ_far − hc, hc) > 0, with (S) consistent and 0 L1 failures.

Result: all 52 contexts hold, every island, no L1 failure, no patch leaves the block. Smallest slack
+0.0016711 (Xv3, variant S0) and +0.0017035 (Xv3, variant S1), the same values as the variant
certificates.

Controls (all fail, as required):
- C1, the wrong variant's thresholds: fail in 42 of 52 contexts;
- C2, Xv2 moved by 0.2 at +57: four islands fail (worst Xv2 −0.097);
- C3, Xv3's Φ_far raised by its own slack: Xv3 fails.

**H5-gap: CLOSED (COMPUTED).**

## H5-J: the plateau on junction contexts

Junctions: open output E, open output N, downstream turn S→E, parity S→N (all four spacer pairs), and
a downstream NAND at N (the two legal spacer pairs); both offset sides: 36 junction sides. In each,
the plateau threshold is recomputed inside the junction (again +69 / −48). Φ equals Φ(d) for every
block island at d … d ± 12 and at ±204, ±273, ±291. Exact LC on the six r = 3 two-cone islands (au0,
au1, av0, av1, av2, mw2) plus every island whose Φ differs from the harness in that junction: the
configuration sets are equal at d, d ± 3 and ±291, with 0 L1 failures and positive fixed-threshold
slack.

Controls: the non-uniform label shift changes Φ; a too-small d (+36 / −24) changes the LC set in
36/36 junction sides. The first version of this control looked only at the six r = 3 islands, which
are already on their plateau at +36 / −24, so it could never fire. The main loop extended it to the
islands whose harness LC set changes there (Xu0, Xuin1 / Xv0, Xvin1) before the full run.

**H5-J: COMPUTED.**

## NAND

Certified −6 … +24 (`certify_local3.md` §4), plateau from +18 (`plateau.md`), and δ ≥ −6 is a layout
invariant (`PROOF3.md`, Lemma L6). There is no gap; nothing new is computed.

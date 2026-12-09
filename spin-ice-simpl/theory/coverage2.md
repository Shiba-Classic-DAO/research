# Coverage follow-ups: exact keys, offset-swept 'X' keys, (L) with Lemma L0 (9 December 2026)

Script: `coverage2.py`. Output: `coverage2-2026-12-09.txt` (about 9 min).

- It imports `coverage.py` and reuses its enumeration, certified context builds, window networks and
  mask checks. `coverage.py` and its output are unchanged.
- Every pre-existing file in `theory/` is hashed with sha256 before and after the run: 0 changed.
- The output file is written only when every item holds and every control fails.

The three sections answer referee items M1, S3 and M2.

## (M1) Keys on exact lattice coordinates

`coverage.pkey` keyed a patch on relative positions rounded to 5 decimals. `coverage2` computes that key
and a second, exact key for every certified patch and every layout patch:

- Every coordinate is snapped to its lattice point a + b√3, with a ∈ Z/1000 and b ∈ Z/2.
  `geo.snap` asserts that the point is unique within 1e-11.
- The exact key uses the integer differences (1000a, 2b) per axis.

| | result |
| --- | --- |
| certified side | 1059 entries; 5-decimal keys 1059, exact keys 1059: a bijection |
| layout side | 479 entries over 81 windows; 5-decimal keys 479, exact keys 479: a bijection |
| covered | 479/479 with either key |
| island-to-centre distances within 1e-6 of r = 3 | 0 (patch membership is not a rounding question) |
| control: 269 coordinates moved by 3·10⁻⁶ (same 5-decimal value) | the exact snap refuses all 269 |

So "congruent" in H4 is exact congruence on Λ. The 479-key result is unchanged.

## (S3) 'X' keys and offset-swept families

A key with an 'X' label stands for every offset δ. The script asserts that every such layout key is also
produced by an **offset-swept** family:

- the NAND offset family, δ = −6 … +24. `certify_local3` measured that its configuration sets are equal
  for every offset ≥ 6, checked to 24;
- the block harness and offset family, δ = −36 … +48. `certify_cross` measured a plateau on both sides
  for 4/4 σ pairs.

Both facts are parsed from the committed outputs and asserted.

| | result |
| --- | --- |
| layout keys with an 'X' label | 38 of 479 |
| produced by a swept family | **38/38** (NAND offset 14, block harness/offset 24) |
| produced only by single-offset junction contexts | 0 |

**Finding on the reviewer's example.** The junction NAND | upstream parity W→E at W was built once (at
δ = −27, moved to 0). It has 14 'X' keys. All 14 are also produced by the NAND offset family. At key
level this junction therefore has no gap: the δ dependence the reviewer measured is carried by keys
that the swept family certifies at every δ.

**Controls (must be flagged):**

- (a) The certified store with every swept context removed. The junction's 14 'X' keys are flagged
  14/14, and the 38 layout 'X' keys 38/38.
- (b) The certified store contains 2 'X' keys that only single-offset junction contexts produce
  (NAND | up turn W→N at S; fan-out W→E,N | down NAND at N; turn W→N | down NAND at N). Injected as
  layout candidates, both are flagged. Neither is a layout key.

This is the step that joins H4 (key coverage) and H5 (offsets) in Lemma C / §4.10.1.

## (M2) Hypothesis (L) with Lemma L0

`coverage.py` lets the start row y0 of a constant column range up to R0 + 1. Lemma L0 proves y0 ≤ R0
for the real constants. The script enumerates the windows under both caps:

| cap | windows (nonempty centre) | windows outside the far-field masks |
| --- | --- | --- |
| y0 ≤ R0 + 1 (the cap of `coverage.py`; this is the control) | 219 (81) | **6**: (L) fails, as required |
| y0 ≤ R0 (Lemma L0) | 201 (71) | **0** |

- **Anchor.** The R0 + 1 enumeration equals `coverage.enumerate_windows()` exactly: 131,953 assignments
  and the same window set.
- **Mask exclusions.** 1305 exclusions, 0 of them undecidable inside one window.
- **The cap is measured too.** 300 random real-catalogue layouts have 4481 constant columns, and 0 of
  them have y0 > R0. Their 193 distinct windows all lie in the L0 enumeration.
- **Pair scan.** 12 layouts, every pair out to 8 rings: 2,289,303 pairs, 0 outside the mask.

**Verdict: (L) CLOSED as a machine output under Lemma L0.**

The closure holds for the real catalogue only. L0 needs 3H + 6V − 51 > 90, which the real constants give
(462 > 90). The random-latency scan of `coverage.py` lies outside L0, so it is not part of this closure.

## Verdict line

`M1 closed (479 exact keys, 479 covered); S3 closed (38/38 'X' keys swept, control flagged 16); M2 closed
(L0 mode 0 windows outside the mask, control 6) -> ALL CLOSED`.

"control flagged 16" counts the 14 junction keys of control (a) plus the 2 keys of control (b).

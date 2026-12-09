# Far-field slacks from exact tolerances (9 December 2026)

Code: `farfield_exact2.py`. Output: `farfield-exact2-2026-12-09.txt`, the complete log of the full run.
The script writes its own output file only on a fully confirmed verdict. This run ended NOT CONFIRMED
for the reason below, so the main loop saved the log instead. The run took about 1 h 45 min.

This handles review item M4 (`REVIEW-2026-12-09.md`). `farfield_exact.py` built lower bounds for Φ_tol
from printed values. This script recomputes every tolerance exactly, by re-running the
certify_local3 and certify_cross/cross2 contexts without a cache, and then forms each island's slack
as exact Φ_tol minus the exact Φ_far upper bound.

## Result

- **All 536 slacks are positive:** 326 catalogue and 210 block slacks, computed from exact
  tolerances.
- **Thinnest island:** NAND r at +0.000278296, unchanged.
- **Agreement with the old table:** the slack table agrees with `farfield-exact-2026-12-09.txt`.
- **Printed tolerances were correctly rounded:** every printed catalogue Φ_tol equals float(exact).
  On the float path, the old bound "printed − 2 ulp" lies below the exact value, by at most 2.49 ulp
  (catalogue and block).
- **Controls:** both fail, as required.
  - C1: "printed + 2 ulp" used as a lower bound lies above the exact value at 326/326 islands.
  - C2: NAND r with cell pitch 4.5 gives slack −0.0029857.

## Why the verdict says NOT CONFIRMED: five w0 islands (a finding about the old script)

The side check "old lower bound ≤ exact" fails at 5 islands. Three of them are wire W->E w0, wire
S->N w0 and turn S->E w0. Each sits in a catalogue tile whose r = 3 patch reaches into a crossing
block (certify_cross §5).

For these islands, `farfield_exact.py` (lines 346–359) compared the new block-context tolerance with
the old one using the **6-decimal** printed value. It adopted the new one only if `Fr(new) <
Fr(old)`. If the exact new tolerance is smaller than the old one by less than the printing
resolution, the printed comparison misses it. The old "lower bound" then exceeds the exact tolerance
by at most 5·10⁻⁷.

- **Is the old proof affected?** Only at these islands, and only by at most 5·10⁻⁷. Their slacks are
  about 0.019–0.035, so no sign changes. The old table was therefore not a rigorous lower bound at
  these 5 islands.
- **What is rigorous now:** the slacks in this run come from the exact tolerances.
- **Not yet done:** the script does not print the exact deviation of each of the five. Its value is
  bounded above by the 6-decimal rule, not measured.

**M4: handled.** The proof should cite the exact slacks of this run instead of the old "printed minus
2 ulp" bounds. The five-island flaw in `farfield_exact.py` is recorded here and was harmless.

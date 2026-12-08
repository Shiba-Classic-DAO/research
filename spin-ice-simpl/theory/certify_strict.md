# Strict certificate: the three logic gaps of `certify()` closed

`certify_strict.py` (output `certify-strict-2026-12-08.txt`, 8 December 2026). It changes no
existing file. It is a wrapper around a finished `Clocked` design, with a float backend
(`StrictFloat`) and an exact backend (`StrictExact`, a subclass of `certify_exact.ExactCert`).
Each fix can be switched off on its own. With all three off, the conditions are exactly those of
`certify()`; the run asserts this on every design.

The certificate is an induction over the field steps. Each step must prove its own end state
from the start state that the previous step proved. Round 2 found three places where
`certify()` does not supply such a proof.

## The gaps and the checks

| gap | what was wrong | strict check |
| --- | --- | --- |
| 1 constant islands | An island with the same value for every input gets `hc = 0.9 E`, and its evaluate field is never compared with it. `ExactCert` does compare it, but only against 0.9 E. | Every on, off and causality bound is a condition against the island's own hc. A one-sided island gets its hc in the middle of the interval that all its conditions allow (below: off, idle, hold; above: on, reset, fall). If that interval is empty, the certificate fails. |
| 2 evaluate start | The on and off bounds ignore the island's own spin, so they silently assume it starts at −1. | The start value is the ideal trace's value, proven by the previous step. If the island starts at +1 and must stay there, it needs hold. If it starts at +1 and must end at −1, it needs **fall**: hi < −hc with its same-class sources at their final values. It is then non-monotone. |
| 3 same-class copies (two-class mode) | Every same-class descendant of k is fixed at −1 while k is −1. That is wrong for NOT copies. The causality condition also fixes **all** transitive sources at −1, which does not prove the lemma the fixing needs. | Only monotone ID-copy descendants are fixed at −1. Causality fixes only the **direct** source. An island is non-monotone if it is a NOT or other copy, if its source is non-monotone, or if it falls from +1. Every other island sees a non-monotone island over the full hull [−1, +1]. Its own conditions are on or fall, with its sources at their final values. For such designs max η is not reported, because the η termination argument assumes each island flips at most once. |

Measured, not derived: a non-constant same-class NOT copy can never pass `certify()`. Its on box
equals its causality box, so its window is ≤ 0; in 1725 random layouts there were 0 passes and
the largest window was 0. The NOT-copy part of gap 3 therefore stays masked. The exploitable
part of gap 3 is the transitive causality fix, and the gap-3 counter-example uses ID copies only.

## Tests: each check fails on a crafted layout and is load-bearing

For each case, four things were checked:

- The old float `certify()` passes.
- An exhaustive simulator over **every** flip order finds a wrong final state.
- The strict certifier fails, in float and in exact arithmetic.
- The strict certifier with only that gap's fix switched off passes.

| case | old window | wrong (every order) | strict fails at |
| --- | ---: | --- | --- |
| gap 1: a B island that claims "always 0" reads a frozen A input at 0.75 (α 0.06); no threshold exists | +0.1092 | 2/4 | reset −0.050 |
| gap 1b: the same at α 0.03 with the old hc 0.9 E | +0.0546 | 4/4 | const-off −0.153 |
| gap 2: an A island starts at +1 and A evaluates before its first reset | +0.0713 | 1/2 | fall −2.03 |
| gap 3: g → m → m2 ID copies; m2 rises while m is still −1 and holds m down | +0.0060 | 1/2 | on −0.029 (m2) |

- In gap 1 the old `ExactCert` already fails, because it compares at 0.9 E. The float
  `certify()` does not.
- In gap 1b the strict certifier picks its own threshold for k (1.2). It then passes, and the
  claim "always 0" becomes true in every flip order.

Positive controls pass strict in float and in exact, with 0 wrong over every flip order:

- two-class ID copies, head to tail
- NOT chain of 6
- NAND with fan-out 2
- NOR with fan-out 2

## Re-run on every design reported so far

Ideal and dyadic coordinates were used for the first four designs; the rest are dyadic only.

| design | islands | old window (float / exact) | strict window | old η | strict η |
| --- | ---: | ---: | ---: | ---: | ---: |
| NOT chain 12 | 13 | +0.050519 | +0.050519 | 0.0227 | 0.0227 |
| NAND, fan-out 2, chains | 12 | +0.039513 | +0.039513 | 0.0174 | 0.0174 |
| NOR, fan-out 2, chains | 12 | +0.039513 | +0.039513 | 0.0174 | 0.0174 |
| NAND with computed inputs 3/3/1.7 | 15 | +0.021012 | +0.021012 | 0.00898 | 0.00898 |
| crossing (crossover BEST) | 22 | +0.021437 | +0.021437 | 0.00955 | 0.00955 |
| XOR, x in B | 47 | +0.036046 | +0.036046 | 0.0152 | 0.0152 |
| XOR, x in C | 49 | +0.024564 | +0.024564 | 0.0100 | 0.0100 |
| NAND tree, x in B | 47 | +0.035376 | +0.035376 | 0.0153 | 0.0153 |
| NAND tree, x in C | 49 | +0.023465 | +0.023465 | 0.00986 | 0.00986 |

Nothing changed, and nothing got worse:

- The exact windows are identical as Fractions.
- η is identical.
- Every two-sided hc is identical.

The reason is visible in the counts: every one of these designs has 0 constant islands, 0
evaluate steps that start at +1, 0 same-class copies and 0 non-monotone islands. None of the
three gaps applies to them. The rebuilt designs match the recorded island counts and windows.

Reproduce, from `theory/`:

    python certify_strict.py          # tests + all designs, writes the output file (about 5 min)
    python certify_strict.py test     # tests only (seconds)

## Still open

- Fall is conservative: it ignores the alternative "never rises".
- η is not certified for designs with non-monotone islands.
- The certificate is still trace-based, from one initial state. The memoryless tile certificate
  (open step 1) remains to be built on top of it.

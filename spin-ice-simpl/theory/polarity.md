# Lemma L9 on record: read-out polarity after normalisation (9 December 2026)

Script: `polarity.py`. Output: `polarity-2026-12-09.txt` (about 11 min). It imports `layout4` and
`layout3` unchanged and writes no other file. Every pre-existing file in `theory/` is hashed with
sha256 before and after the run: 0 changed.

This answers referee item M3. The 60-circuit check of Lemma L9 (PROOF2/PROOF3) was a one-off run and
not in any output file. It is now a recorded run.

## What is checked

- 60 random NAND-CVP circuits: n 2..6 inputs, m 5..30 gates, the output gate o drawn from the circuit's
  outputs.
- Each is normalised as in §3.1: the gates after o are dropped, and NAND(o, o) is appended as the only
  output.
- Each is laid out by procedure 4 (real catalogue) for every input assignment, at most 8 per circuit.
  That gives 404 runs and 38,644 blocks.

| check | result |
| --- | ---: |
| (a) layout4's own verdict (layout3 checks, S-spacer contract, strict S feeder) | 404/404 |
| (b) polarity of the output sink (`psinks`) = 1 | 404/404 |
| (c) raw value on the output bus = original output of o | 404/404 |
| (d) read-out with polarity applied = ¬o (the normalised output) | 404/404 |

There are 1156 other sinks: unused buses that end at the last column. Their polarity is 0 at 584 and 1
at 572. No read-out claim is attached to them. So "polarity 1 at every sink" in the old one-off note is
true only for the output sink. The lemma claims nothing more.

## Controls (must fail)

| control | result |
| --- | --- |
| C1: the appended NAND(o, o) left out | raw bus = original output in 0/404 runs: fails |
| C2: no normalisation (later gates kept, output not last) | polarity ≠ 1 in 88/404 runs (13 of 60 circuits): fails |

C2 reproduces the earlier finding that without normalisation the polarity is 1 ⊕ p and depends on the
circuit.

**Verdict:** Lemma L9 holds on 60 circuits / 404 runs, and both controls fail as required: CONFIRMED.

# Theory: is predicting clocked artificial spin ice P-complete?

**Status (9 December 2026):** a complete proof draft. It has had one independent skeptical review,
and every finding of that review is addressed. It has not been checked by an outside expert, and it
is not machine-checked. **Hardness is not claimed as proven.**

## The question in one paragraph

An artificial spin ice is a grid of nanomagnets ("islands"). Each island points one of two ways.
A rotating field (the "clock") lets the islands flip in turn, and each flip depends on the dipolar
field of the islands around it. Given the layout and a start state, what is the state after t clock
steps? Simulating it step by step is easy, so the problem is in P. The question is whether it can be
done much faster in parallel. We show, conditionally, that it cannot in the worst case: any
Boolean circuit can be built from islands, so predicting the array is as hard as evaluating the
circuit (P-complete, by a logspace reduction from NAND circuit value).

## The building blocks, in pictures

**1. The clock and a gate.** The islands come in three classes, at 0°, 60° and 120°. One clock
period has six field steps. Each class is first reset, then "evaluates" by reading its predecessor.
Because the successor of an evaluating class has just been reset, a signal moves in one direction
only. The figure shows a NAND gate built from 15 islands, with the state of each island in the last
clock period.

![NAND gate from 15 islands, with the six-step clock](nand-gate.png)

**2. The crossing.** A circuit drawn in the plane needs two wires to cross without touching. The
crossing block is 2×2 cells with 105 islands. The W→E signal passes 54 hops and the S→N signal 51.
Each dot is an island; the colour is its class. A black link copies the signal, an orange link
inverts it.

![The crossing block: two signal paths cross in the middle](tiles-cross2.png)

**3. A whole circuit.** Wires, turns, NAND gates and crossing blocks are tiles on a grid. The figure
shows a laid-out XOR. The long green columns carry constants from the edge of the array.

![An XOR circuit laid out from tiles](layout4-xor.png)

**4. Why the pieces still work together.** Every island is checked by an exact computation
(rational arithmetic with √3) in its own neighbourhood, for every input the layout can produce. It
must flip correctly with a positive safety margin, even under the worst field the rest of the array
can add (the "far field"). The thinnest margin is 0.000278. Rounding the couplings to finite
precision costs less than 0.000123 of it.

## Where to read

| what | file |
| --- | --- |
| the proof text (current) | [PROOF4.md](PROOF4.md): section 0 is the proof map, section 1.6 the exact decision problem |
| the independent review | [REVIEW-2026-12-09.md](REVIEW-2026-12-09.md) |
| how the work went, round by round | [THEORY.md](THEORY.md) |

The computations behind the current proof (each `.md` describes its script, and the dated `.txt` is
the output of the run):

| step | files |
| --- | --- |
| gates and local certificates | `certify_local3`, `tiles_gate` |
| crossing block | `certify_cross`, `certify_cross2`, `tiles_cross2` |
| layout of a whole circuit | `layout4` |
| far field, exact | `farfield_exact`, `farfield_exact2` |
| offset plateaus, gap closed | `plateau`, `gapclose` |
| every layout neighbourhood covered | `coverage`, `coverage2` |
| rounding of couplings | `rounding`, `geo` |
| read-out polarity | `polarity` |

## Why older files are still here

`PROOF.md` to `PROOF3.md` and the earlier scripts (`certify_local`, `layout` to `layout3`,
`farfield`, `compose_*` and others) are earlier steps. They are kept on purpose:

- later scripts import them, so deleting or moving them would break the reproduction;
- later texts cite their findings, including the errors they found and fixed;
- the record of what was tried and what failed is part of the evidence.

Nothing older is needed to read the current proof. Start with `PROOF4.md`.

# The inverter NAND(g, 1) under rule (R): full NAND and the 4-NAND XOR (8 December 2026)

Script: `compose_inv.py`. Output: `compose-inv-2026-12-08.txt`. Picture: `inv-xor.png`.
Setup as before: point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03,
E 1, R 1.4. This builds on `compose_sched.md` (rule (R), spacers, arrival P, lemmas L1 and L2)
and on the third round of `THEORY.md` (rule (G), condition (E), `race_events()`).

## The problem

Under rule (R) every gate output has spacer 1. A wire of parity π from a gate g carries the
value g ⊕ π and the spacer 1 ⊕ π. (R) asks that the input of a NAND that arrives last has
spacer 0. If that input comes from a gate, π = 1 and the input is ¬g. Value and spacer are
locked together by the wire parity, so a gate can only compute NAND(s, ¬y) = ¬s ∨ y, with y a
gate output. That set is not complete. `compose_sched.md` and `compose_fanout2.md` named the
fix, an inverter NAND(g, 1) with a late constant-1 input, but did not build it.

## Lemma (the constant chain breaks the lock)

Setting: inv = NAND(g', k). g' is an EVEN wire from a gate g (value g, spacer 1, arrival P(g')).
k is a chain from an island frozen at +1, with value 1, slot spacer 0, and P(k) ≥ P(g').

1. **(R) holds at inv.** The input that arrives last (or ties) is k, and k has spacer 0. So L1
   and L2 of `compose_sched.md` apply to inv unchanged.
2. **inv has spacer 1 and value ¬g.** Its spacer is NAND(sp(g'), sp(k)) = NAND(1, 0) = 1. By L1
   it shows 1 until k arrives, then NAND(g, 1) = ¬g, and it changes at most once. The negation
   comes from the constant, not from the wire parity, so the gate keeps spacer 1.
3. **An odd wire from inv carries g with spacer 0.** So it may arrive last at the next gate:
   x = NAND(s, odd wire from inv(y)) = NAND(s, y). This is the full NAND, and with it the gate
   set is complete. The depth at most doubles.

Each of the chain's two properties has a job:

- **Spacer 0 keeps inv's spacer at 1.** With spacer 1, inv's spacer is NAND(1, 1) = 0. Then the
  odd wire into x has spacer 1 and is x's late input, so (R) breaks at x. It also breaks at inv
  itself: a tie of two spacer-1 inputs.
- **Arriving no earlier than g' makes (R) hold at inv.** If k arrives early, the late input of
  inv is g' with spacer 1. Before g' arrives, inv then shows NAND(1, 1) = 0, not its spacer 1.
  When g' falls at its arrival (g = 0), inv was 0, so a reader next to g' pushes g' up just as
  it must fall: a race in the sense of (E). L2 excludes exactly this. L2 needs the input that
  has not yet arrived to show spacer 0, and the constant chain provides it by being late.

"After g" means: k arrives no earlier than the END of g's wire into inv. A tie is allowed, since
k has spacer 0. All three layouts below are ties, P(k) = P(g'). The chain length follows from
the arrival time: L_k is the smallest L with O(source class) + L ≥ P(g'). It grows linearly
with P(g'), which stays polynomial but costs area (see Limits).

## Designs

- **inv.** g = NAND(a, b) in class B. An even wire of 9 islands runs to inv (class C). k is a
  chain of 12 islands. The output is read through 6 hops. inv = ¬g = AND(a, b); the readout
  wire is odd, so the output island shows NAND(a, b).
- **full NAND.** u = NAND(a, b) and v = NAND(c, d), both in B. v runs over an even wire
  (6 islands) to inv (C), which has a 9-island constant chain. x (B) = NAND(even wire from u,
  14 islands; odd wire from inv, 13 islands) = NAND(NAND(a, b), NAND(c, d)). The output is
  read through 6 hops. The readout wire is odd, so the output island shows ¬x (the output file
  prints "o = NOT f"). All 16 inputs are checked.
- **XOR.** n = NAND(a, b) in B fans out through both of its readers into even wires of 6
  islands. They lead to p = NAND(a', n) and q = NAND(b', n), both in C. a' and b' are literal
  chains of 9 islands with spacer 0. They arrive no earlier than the n wires (a tie, P 11 = 11).
  This is the same trick as the inverter: a spacer-0 input that is not early lets the n wire
  stay even.
  - **This updates `compose_fanout2.md`.** There, fix 1 (reader next to the n input) was
    called structurally impossible under (R): the late n wire would have to be odd, but
    p = NAND(a', n) needs it even. Here q's reader sits next to the n wire (`wnq_5`), and q
    certifies at +0.0401 with 0 race events. The non-early spacer-0 literal removes that
    obstacle. q runs over an even wire (7 islands) to inv (B),
  which has a 17-island constant chain. x (C) = NAND(even wire from p, 5 islands; odd wire
  from inv, 9 islands) = NAND(p, q) = a XOR b. The layout is planar, with no crossing. See
  `inv-xor.png`.

Gates sit in classes B and C (rule (G)). In every design, the reader of inv and the reader of x
are placed next to the input that can fall: g' at inv, the early even wire at x. That is the
side where a race would hurt, so the controls can show it.

The constant source is an island frozen at +1. It is not an input of the problem:
`ClockedConst` keeps it out of `c.inputs` and writes it into every ideal trace.

## Certification

- **Float window.** `Clocked.certify()`, two-sided islands only.
- **Strict.** `certify_strict.strict_float`. Its thresholds are used for both simulations.
  This matters here: the first island of every constant chain has the same value at every
  evaluation, so it is a constant island (gap 1 of round 2). The old threshold of 0.9 E is
  not checked against its field. In the output file, the inverter's spacer-1 control (whole
  chain constant) is wrong for 4/4 inputs with the old thresholds and for 0/4 with the strict
  ones, while `certify()` is positive.
- **Exact.** Both `certify_exact.ExactCert` (old conditions) and `certify_strict.StrictExact`
  (dyadic, constant islands included). The table reports StrictExact. ExactCert gives the
  same window and η in all three designs.
- **Wrong own.** Every field step is compared with the ideal trace.
- **Wrong flatspin.** Final state only.
- **Race.** `race_events()` totals as (falls, other).

| design | islands | float window | strict ok (min slack) | wrong own / flatspin | exact window (StrictExact) | max η | race events |
| --- | ---: | ---: | --- | --- | ---: | ---: | --- |
| inv = NAND(g, 1), g = NAND(a, b) | 38 | +0.0392 | yes (+0.0196) | 0/4, 0/4 | +0.039162 | 0.0166 | (0, 0) |
| control: chain cut after 1 island (k early) | 27 | −0.0063 | no (−0.0032) | 4/4, 3/4 | | | (1, 0) |
| control: chain with spacer 1 (same geometry) | 38 | +0.0392 | yes (+0.0196) | 0/4, 0/4 | | | (1, 0) |
| full NAND x = NAND(NAND(a,b), NAND(c,d)) | 69 | +0.0348 | yes (+0.0174) | 0/16, 0/16 | +0.034829 | 0.0150 | (0, 0) |
| control: chain cut after 1 island | 61 | −0.0121 | no (−0.0060) | 16/16, 8/16 | | | (8, 0) |
| control: chain with spacer 1 | 69 | −0.0063 | no (−0.0032) | 3/16, 0/16 | | | (8, 0) |
| 4-NAND XOR with shared n, x = NAND(p, inv(q) by an odd wire) | 90 | +0.0177 | yes (+0.0088) | 0/4, 0/4 | +0.017678 | 0.00718 | (0, 0) |
| control: chain cut after 1 island | 74 | −0.0101 | no (−0.0050) | 4/4, 4/4 | | | (2, 0) |
| control: chain with spacer 1 | 90 | −0.0097 | no (−0.0049) | 2/4, 2/4 | | | (2, 0) |

What the rows show:

- **Rule-abiding designs.** (R) has no violation. The measured L1 shows 0 multiple changes,
  0 pre-arrival values other than the spacer, and 0 late changes. The race counter is 0. The
  start state is the same for all inputs. The ideal output is the intended function for all
  inputs.
- **Exact check.** StrictExact holds at η = 0, and max η is re-verified exactly.
- **Arrival ties.** k and g' tie in all three designs: P = 14/14, 11/11 and 19/19.
- **Tightest island in the XOR.** It is n, the fan-out gate (+0.0177): both of its readers
  sit next to its inputs. The inverter and x have +0.042 and +0.043.
- **Truncation control.** It keeps the geometry, minus the removed chain islands. The chain's
  second island becomes the frozen source, so k arrives at P 1 or 2, before g'. (R) breaks at
  inv, and races appear at inv's reader and, downstream, at x's reader. The tightest islands
  are exactly those two reader-side inputs: −0.0054/−0.0121 in the full NAND, and
  −0.0062/−0.0101 in the XOR. All three designs fail in the own simulation; flatspin, which
  checks only the final state, misses some.
- **Spacer-1 control.** (R) breaks at inv (a tie of two spacer-1 inputs) and at x (a late
  odd wire with spacer 1). It fails downstream at x in the full NAND (−0.0063, 3/16) and in
  the XOR (−0.0097, 2/4).
  - **Inverter alone.** It counts one race fall but stays certified (+0.0392, 0/4). With
    spacer 1 the whole constant chain is constant, so inv shows 0 before g' arrives, and its
    reader never holds the "inv = 1" value while g' = 1. The evaluation sequences behind this
    and the next point were measured separately; they are not in the output file. The race pushes against a fall that
    nothing else opposes: one-sided, not a hostile pair (`compose_buffer.reader_sides`).
  - **Truncation, by contrast.** The structural start state gives inv the spacer 1 while
    the early k makes it compute 0. inv starts at 1, drops to 0, and its reader pushes from
    both sides.
  - **What a race count means.** A race event is necessary for this failure, not sufficient.
    The failure needs the pair to be hostile.

## Reproduce

```
cd theory
python compose_inv.py inv nand xor exact > compose-inv-2026-12-08.txt   # about 25 min, mostly flatspin
python compose_inv.py picture                                           # inv-xor.png
```

The searches stop on a count (`max_cert`) or a window (`want`), never on the clock, so a re-run
rebuilds the same layouts. The XOR search certifies 4 candidates and keeps the best (+0.0177);
the picture run rebuilt the same layout.

## Limits

- **Small circuits.** One inverter per design, depth up to 4 gates. The construction is a
  lemma on the ideal traces. The physical part rests on the trace certificate for these
  layouts, not on the memoryless tile certificate of open step 1. The far field beyond the
  layout is not included.
- **The constant chain grows with arrival time.** L_k is 12, 9 and 17 islands for P(g') = 14,
  11 and 19. In a deep circuit every inverter needs a chain about as long as its input's
  arrival in hops. That is polynomial (area O(size × depth)), but it costs area and adds far
  field. Folding the chain, or sharing one long constant trunk between inverters through
  fan-out, is not tried.
- **Non-early literals.** In the XOR, the literals a' and b' are long chains (9 islands) so
  that they arrive with the n wires. This is the same device and the same cost.
- **One start state.** It is the spacer state, which is part of the design.
- **The constant source** is one more frozen island at +1, like the input sources.
- **The crossing is not in this XOR.** The XOR is planar. The native crossing
  (`compose_fanout2.md`) and the inverter are not yet combined in one layout.
- **flatspin checks the final state only.** The own simulation checks every field step, with
  the strict thresholds.
- **The timing controls change the layout slightly** (8 to 16 chain islands are removed). The
  spacer controls keep it exactly.

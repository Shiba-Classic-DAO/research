# Fan-out and the native crossing in one circuit (8 December 2026)

Script: `compose_fanout.py`, output `compose-fanout-2026-12-08.txt`, picture `fanout-xor.png`.
Setup: point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03, E 1, R 1.4.

## What was built

- n = NAND(a, b) in class B. Its output fans out to two gates, one reader each:
  p = NAND(a', n) and q = NAND(b', n), both in class C.
- The wire of p enters the u port of the native crossing (`crossover.BEST`, 20 islands).
  The wire of q enters the v port.
- Design 1 reads both crossing outputs out.
- Design 2 closes the circuit with x = NAND(p, q), which gives a XOR b.
- The 4-NAND XOR is planar. The crossing is placed on purpose, so that two computed signals
  pass through it inside a layout.

The crossing is off-lattice, so its four ports lie on different cosets of the hop lattice. Each
port is joined to a lattice wire by an adapter: one free island between the wire end and the
port. Couplings in the shown layout:
- p to u: -1.07 and -1.07 alpha.
- q to v: +1.11 and +1.12 alpha.

Wires come from `compose_buffer.chain_in` and `wires_dir`. Rule (G) uses `reader_rule`. Rule
(E) uses `race_events`.

## Result

No variant certifies. **The crossing is not what fails.** Every crossing island keeps a positive
window inside the circuit. What fails is the literal input of p and q next to its gate's reader.

| design | islands | float window | wrong own / flatspin | exact window | max eta | race falls |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| 1 strict: strong literal hop required | no layout | | | | | |
| 1 relaxed: literal chain as `chain_in` finds it | 104 | -0.0114 | 4/4, 1/4 | -0.011367 | none | 0 |
| 1 frozen: literals frozen at the slot | 86 | -0.0228 | 4/4, 1/4 | -0.022837 | none | 0 |
| 2 strict (XOR) | no layout | | | | | |
| 2 relaxed (XOR, search capped at 600 s) | no layout passes (E) | | | | | |
| control: first XOR layout rejected by (E) | 118 | -0.0117 | 4/4, 1/4 | not run | | 5 |

Standalone crossing (`crossover.py`): window +0.0214.

**Which islands fail, and why (couplings):**

- **1 relaxed.**
  - The negative windows are at qin (-0.0114) and pin (-0.0013).
  - The hop into each literal is a NOT hop of 0.0375. The gate's copy reader pushes on the
    literal with the same 0.0375. The margin is 2|J_true| - 2|J_reader| = 0 before the far
    field, and the far field makes it negative.
  - No race fall occurs: the literal never falls against the reader. This is a coupling tie,
    not a race.
  - Crossing islands: smallest Xu3 +0.0114 and Xv3 +0.0133 (standalone +0.0226 and +0.0214).
  - The largest coupling from outside onto a crossing island is 0.0072 (`wuo_0` and `wvo_0`,
    1.73 away from `Xuout1` and `Xvout1`).
- **1 frozen.** The literal no longer evaluates. Now the reader fails: `wpu_0` -0.0228 and
  `wqv_0` -0.0058. The frozen literal, 1 away, pushes on the reader with a fixed sign.
- **1 strict (gate-local geometry, `strong_slot_geometry`).**
  - The only strong hop into the literal slot is the copy hop of 0.0525 (class C gate). In a
    class B gate it is the NOT hop of 1.75 alpha.
  - In both classes its source lies 1.414 from the (G) reader, below the 1.7 clearance.
  - So no p/q pair gets a strong literal chain (`chains` = 0).
- **2 (XOR).**
  - Strict: blocked by the same literal chains as design 1.
  - Relaxed: 1.1 M x placements, 7798 x_ok, 2291 failed the audit. All 620 layouts that passed
    the audit had race falls at a reader, so none reached the certificate.
  - The control layout (118 islands, longest path 67 hops) shows the race at x: input `wvx_16`
    falls 5 times against the reader `wxo_0` (true input J +0.0401, reader +0.0375). Its window
    there is -0.0026. The literals fail as in design 1 (qin -0.0117, pin -0.0012).
  - Crossing islands in the control: Xu3 +0.0097, Xv3 +0.0129.

## Reproduce

```
cd theory
python compose_fanout.py      # about 34 min; writes the .txt and the .png
```

## Limits

- **The scope was cut.** The run went well past the 40-minute budget.
- **No passing layout, so no moved-island control.** A control that breaks a passing design
  cannot be run. `moved_control()` stays in the script, unused. The controls are the failing
  variants themselves, plus the XOR layout that rule (E) rejected.
- **One crossing translation.** Only one translation t ≈ (5.36, -9.23) admits wires to both
  input ports. Most p wire candidates run through the gadget.
- **Three adapters are free islands.** Their couplings (1.07 to 1.34 alpha) are not standard
  hops.
- **Not tried:**
  - Placing the (G) reader next to the n input of p and q instead of the literal.
  - Letting the strong-hop source sit 1.414 from the reader.
  - Rotations of the gadget.
- **Untested beyond this run.** The far field beyond the computed layout and other flip
  schedules were not checked.

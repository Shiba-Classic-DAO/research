# Fan-out and the native crossing: the literal/reader tie fixed (8 December 2026)

Script: `compose_fanout2.py`, output `compose-fanout2-2026-12-08.txt`, picture `fanout2-xor.png`.
Setup: point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03, E 1, R 1.4.
This follows `compose_fanout.md`. There, the circuit failed only at the literal input of p and q,
next to the (G) reader: the hop into the literal and the reader both couple with 0.0375 (a tie).

`compose_fanout2.py` reuses the search of `compose_fanout.py` by source transformation. It reads
the function text, replaces exact substrings (each one asserted to occur), and executes the
result in a copy of the module namespace. `compose_fanout.py` itself is unchanged.

## The circuit

- n = NAND(a, b) in class B fans out through two readers to p = NAND(a', n) and q = NAND(b', n),
  both in class C.
- The wires of p and q cross once in the native crossing (`crossover.BEST`).
- Both crossing outputs are read out: the p output reads NOT p, the q output reads NOT q.
- Each crossing port is joined to its lattice wire by one free adapter island. Couplings:
  p to u +1.43 / -1.45 alpha, q to v +1.20 / -1.17 alpha.

## Results

The fixes were tried in the given order. The run stopped at the first one that certifies.

| design | islands | float window | wrong own / flatspin | exact window | max eta | race falls |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| fix 1: reader at the n input, (E) + strong | no layout | | | | | |
| fix 1 relaxed: (E) only | no layout | | | | | |
| **fix 2: strong literal hop, source 1.414 from the reader** | **89** | **+0.0105** | **0/4, 0/4** | **+0.010495** | **0.00433** | **0** |
| control: fix 2 with crossing island Xv2 moved by 0.2 | 89 | -0.1247 | 4/4, 3/4 | | | 0 |
| fix 3: gadget rotations | not run | | | | | |

Fix 3 was not run because fix 2 already certifies.

**Fix 2 details.**
- The exact check (`certify_exact.ExactCert`, dyadic) holds for every condition at eta = 0.
  Max eta 0.00433 is re-verified exactly, and the check fails at eta + 2 units.
- The tightest island is the reader `wpu_0` (+0.0105). Next come the crossing islands Xv3
  (+0.0137) and Xu3 (+0.0161); standalone they are +0.0214 and +0.0226.
- The waived pair is (`pin_1`, `wpu_0`) and (`qin_1`, `wqv_0`), at 1.414. Both are class A and
  couple with +0.636 alpha = +0.0191.
- That pair costs reader slack, but the literal now enters with 0.0525 against the reader's
  0.0375, so the tie is gone.
- The control breaks it: moving Xv2 by 0.2 gives -0.1247 at Xv2, and 4/4 wrong in the own
  simulation.

**Fix 1 fails twice in every layout, for a structural reason.**
- Counts: 856 + 108 layouts at p, 964 at q.
- Rule (E): the n input next to the reader falls against it (`wnp_5` and `wnq_5`).
- Tie: the hop into the n input is -0.0375, the same as the reader's -0.0375.
- Why the fall cannot be avoided: for (a, b) = (1, 1), n first shows its spacer 1 and then
  falls to 0. The literal a' = 1 has already arrived, so the reader sees the fall.
- Rule (R) would need the late n wire to be odd (spacer 0). But p = NAND(a', n) needs it even.

## The XOR under rule (R)

`enumerate_R()` tries all 256 choices: literals l1, l2 and parities n→p, n→q, p→x, q→x in
x = NAND(p ^ f1, q ^ f2).
- Only the all-even choice computes XOR/XNOR (with l1, l2 = a, b or b, a).
- Under (R), the late input of x must arrive over an odd path, because p and q have spacer 1.
  Then no choice computes XOR.
- So the 4-NAND XOR with a shared n cannot be scheduled by (R) as it stands. It needs the
  inverter of `compose_sched.md` (NAND(g, 1) with a delayed constant chain) on one path. That
  inverter is not built here.
- This matches the first round: all 620 XOR layouts that passed the audit had a race fall at x.

## Reproduce

```
cd theory
python compose_fanout2.py        # about 19 min; stops at the first fix that certifies
```

## Limits

- **Only design 1.** The certified circuit has fan-out and crossing, but no gate after the
  crossing. The XOR closure is not built.
- **Two rules bent for fix 2.** The 1.7 clearance is waived for the two (literal source, reader)
  pairs at 1.414; the certificate judges them. Two free adapter islands use non-standard
  couplings.
- **Searches were capped at 300 s each** (the first round used 1500 s).
- **Fix 3 untested.** Gadget rotations were implemented and checked: 0 and 180 degrees
  reproduce the hop functions exactly, and ±60/±120 change 12 to 14 of them. They were not
  searched, because fix 2 stopped the run.
- **Not checked:** the far field beyond the layout and other flip schedules. The own simulation
  and flatspin cover the four inputs from one start state.

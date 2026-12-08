# Gate tiles for the snap-together catalogue (8 December 2026)

Script: `tiles_gate.py`, output `tiles-gate-2026-12-08.txt`. Model, grid and ports as in `tiles.md`:
point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03, E 1, R 1.4, all
pairs coupled; cell S = 5L = 13.66 (L = 1 + sqrt 3), tracks at 2L, every port island class A.
Rule (R), spacers and arrival P as in `compose_sched.md`; the inverter idea as in
`compose_inv.md`. Budget about 90 minutes, overrun (about 2.5 hours including the long
composition runs); the cuts are listed under "Limits".

## The NAND tile (one cell)

**Search.** The search of `tiles.py` failed for two reasons, both fixed here:

- Most target points are not reachable by clean single-hop paths (non-consecutive islands at
  least 1.7 apart) within 10 to 16 hops. `tiles_gate.reach()` enumerates the clean reach set of
  each port (backwards for the output), and a gate site is tried only where the three sets meet.
- The strong hop next to the reader is a different hop kind per gate class. For a class C gate
  (slots class B) it is the copy hop A -> B (+0.0525). For a class B gate (slots class A) it is
  the NOT hop C -> A (-0.0525), not a copy hop as `tiles.md` assumed. Both are searched.

All 16 variants (gate class B or C, reader on either side, late input W or S, output E or N)
were searched, within hop budgets of 11 (early path), 14 (late path), 14 (output path) and at
most 80 gate sites per variant. Within these budgets only one family gives layouts with every
clearance at 1.7 or more, except the waived (strong-hop source, reader) pair at 1.414: **gate class C, reader on the + side, S late, W early, output N.**
The other 15 are "not found by this search", not "impossible".
Measured couplings at distance 1: copy A->B +0.0525, NOT A->B -0.0375 (C gate); NOT C->A
-0.0525, copy C->A +0.0375 (B gate).

| property | value |
| --- | --- |
| cells, islands | 1 cell, 31 islands (gate at (7.33, 5.96) in cell coordinates) |
| gate | class C (rule (G)); slots g -/+ (1, 0) in class B |
| reader | copy reader, class A, at g + d(60), next to the late (E) slot; reader on that slot: J = -0.0375 |
| late input | port **S**, 13 hops to its slot, path parity 0; last hop the strong copy A -> B (J = +0.0525) from g + (1.866, 0.5), **1.414 from the reader** (the waived pair of `compose_fanout2.md` fix 2) |
| early input | port **W**, 7 hops to its slot, path parity 0 |
| output | port **N**, gate -> port 10 hops, parity 1 (port value = g XOR 1) |
| interface | standard track macro out of each input port and into the output port; self clearance 1.732 (core pairs exempt); cross-tile clearance 1.732 in every harness |

**Port convention (rule (R) at tile level, in tile-local hop offsets).**

- P(W slot) = P(W port) + 7, P(S slot) = P(S port) + 13, P(gate) = max of the two + 1,
  P(N port) = P(gate) + 10. All port islands are class A, so these are whole cycles apart.
- The S slot must carry **spacer 0** and arrive **no earlier** than the W slot:
  P(S port) + 13 >= P(W port) + 7, i.e. **P(S port) >= P(W port) - 6**.
- The W slot carries spacer 1 when it comes from a gate over an even path, anything when it
  comes from a source.
- The gate output has spacer 1, so the N port has spacer 0 (parity 1).
- Consequence for the layout: from a NAND tile's N port into the **S** port of the next NAND tile
  the path is odd (parity 1 + the S path's 0): value NOT g, spacer 0, the correct late input.
  Into the **W** port of the next tile the path must be even: one odd tile (a vertical wire)
  between them, for example N -> wire S->N -> turn S->E -> W.

**Why the reader goes next to the late slot.** Under (R) the late input shows spacer 0 and then
its final value, so it only rises. Condition (E) needs the input next to the reader to fall. So
(E) holds at this tile whatever the timing of the early input, as long as the late input obeys
L1 with spacer 0. That is a local argument (argued, checked on the traces below), not a proof.

## The inverter: NAND tile + constant-source column

The constant-source tile is the S->N wire tile whose S port holds a frozen island (label `one`
or `zero`, chosen so that the late slot sees 1). It is **chain-able**: n_k - 1 plain S->N wire
tiles go between it and the NAND tile, each adding 15 hops (5 cycles). The frozen island is
class A (P = 1), so P(S port) = 1 + 15 n_k and the tile condition gives

    n_k = max(1, ceil((P(W port) - 7) / 15)).

A later constant is allowed (it only delays the output). In the harness n_k = 1; in the
composition below P(W port) = 55, so n_k = 4. The chain length grows linearly with the arrival
time of g', as in `compose_inv.md` (area O(size x depth)). The inverter's latency from its S
port is 13 + 1 + 10 = 24 hops (8 cycles).

## Results (from `tiles-gate-2026-12-08.txt`)

Harness as in `tiles.py`: the tile at cell (1, 1), straight wires on its input and output sides,
spectator wires (one shared label) in the other edge cells. Every computed island starts in its
spacer value (spacer state of `compose_sched`); the W source chain gets slot spacer 1, the S chain
slot spacer 0. Float: `Clocked.certify` window (two-sided islands); strict: `certify_strict`
(constant islands checked against their thresholds), whose thresholds drive the own simulation
of every field step for all inputs; exact: `certify_strict.StrictExact`, dyadic geometry, max eta
re-verified.

| design | islands | inputs | float window | strict (min slack) | wrong own | exact window | max eta | (R) / race / L1 |
| --- | ---: | --- | ---: | --- | --- | ---: | ---: | --- |
| NAND tile, harness (flatspin 0/8) | 94 | a, b, spec | +0.0221 | ok (+0.0110) | 0/8 | +0.022096 | 0.0094 | 0 / (0, 0) / (0, 0, 0) |
| NAND tile, late input +15 hops | 109 | a, b, spec | +0.0219 | ok (+0.0109) | 0/8 | +0.021856 | 0.00939 | 0 / (0, 0) / (0, 0, 0) |
| inverter (NAND tile + constant tile, n_k = 1) | 94 | a, spec | +0.0223 | ok (+0.0111) | 0/4 | +0.022264 | 0.0094 | 0 / (0, 0) / (0, 0, 0) |
| control: NAND, spacers swapped (late slot spacer 1) | 94 | a, b, spec | +0.0144 | ok (+0.0072) | 0/8 | | | 1 / (2, 0) / (52, 104, 0) |
| control: inverter, constant early (no column) | 95 | a, spec | +0.0227 | ok (+0.0113) | 0/4 | | | 1 / (0, 0) / (52, 104, 0) |
| control: inverter, constant with spacer 1 | 94 | a, spec | +0.0274 | ok (+0.0137) | 0/4 | | | 1 / (0, 0) / (0, 52, 0) |

- The tightest island of every tile is the reader `r` (+0.022). It pays for the waived 1.414
  pair, as in `compose_fanout2.md`. Next come the gate (+0.042) and the output path (+0.047).
- Arrival in the harness: early slot P 23, late slot P 29 (44 with the extra wire); the gate
  has spacer 1.
- The inverter reads out NOT a for both spectator values.
- **The three (R) controls above do not fail.** Each breaks (R) (one violation; L1 is violated
  on 52 to 104 island-input pairs). In the spacer-swap control the race happens: 2 falls at the
  late slot `il9`, and `reader_sides` calls the pair (il9, r) **hostile** (pushes of both signs
  while il9 = 0 and while il9 = 1). It survives because of the **strong hop**: the true input
  enters with 0.0525 against the reader's 0.0375, and 2 x (0.0525 - 0.0375) = 0.030 minus the
  rest of the field leaves +0.0144 at il9. So the tile tolerates a broken (R) because of the
  strong hop, not because of the reader placement. The inverter controls show no race at all
  (the constant never falls).

**Controls that fail (2 x 2 on the tile, plus a geometry mutation).** Mutation 1 moves the source
of the late slot's last hop away along the hop, from distance 1 to 1.1187, so that it couples with
+0.0375, the same as the reader (the tie of `tiles.md`).

| design | float window | strict | wrong own | (R) / race |
| --- | ---: | --- | --- | --- |
| strong hop, (R) kept (the tile) | +0.0221 | ok | 0/8 | 0 / (0, 0) |
| strong hop, spacers swapped | +0.0144 | ok | 0/8 | 1 / (2, 0) |
| weak hop (mutation 1), (R) kept | +0.0270 | ok | 0/8 | 0 / (0, 0) |
| **weak hop (mutation 1), spacers swapped** | **-0.0156** | **fails** | **8/8** | 1 / (2, 0) |
| **mutation 2: reader moved by (0.2, 0), (R) kept** | **-0.0221** | **fails** | **8/8** | 0 / (0, 0) |

Mutation 1 is a control, not a catalogue alternative: its source sits off the Q(sqrt 3) macro
lattice and it has a float certificate only. Under (R) its reader slack is higher (+0.0270
against +0.0221), because the waived 1.414 pair costs the reader about 0.005. An on-lattice
weak-hop tile might therefore carry a wider window under (R), with no tolerance to a broken (R);
that is an open lead, not a result.

Two levers, each sufficient here: rule (R) alone certifies the tile even with the weak hop (the
tie of `tiles.md` is harmless once the start state is the spacer state and the late input only
rises); the strong hop alone tolerates the broken (R) at this gate. Only with both removed does
the tile fail, at the late slot il9, for all 8 inputs. The certificate also fails on a plain
geometry mutation (the reader moved by 0.2).

## Composition by snapping only: x = NAND(NAND(a, b), NAND(c, d))

Every cell holds a catalogue tile, assembled by `snap()` with no search (cells (column, row)):

- u = NAND tile at (1, 1), sources a (W) and b (S). Its N port -> wire S->N (1, 2) -> turn S->E
  (1, 3, from `tiles.py`) -> wire W->E (2, 3) -> **x**'s early port W. Parity 1 + 1 + 0 + 0 + 0
  = even: x's W slot carries u, spacer 1.
- v = NAND tile at (2, 0), sources c (W) and d (S). N port -> wire S->N (2, 1) -> turn S->E
  (2, 2) -> the **inverter**'s early port W: v, spacer 1.
- Inverter = NAND tile at (3, 2) + constant column (3, 1), (3, 0), (3, -1), (3, -2): three S->N
  wires and the constant-source tile, n_k = 4 from the formula (P(W port) = 55).
- The inverter's N port feeds x's late port S directly (parity 1 + 0): NOT inv = v, spacer 0.
- x = NAND tile at (3, 3); read out through a wire S->N at (3, 4).
- Slot spacers given by the designer: only the four source slots (W 1, S 0) and the constant
  (0); everything else follows from structure.

Arrival P of the slots: u and v 8 / 14 (early / late), inverter 62 / 74, x 77 / 98. (R) holds at
all four gates.

| design | islands | inputs | cycles | float window | strict (min slack) | wrong own | exact window | max eta | (R) / race / L1 |
| --- | ---: | --- | ---: | ---: | --- | --- | ---: | ---: | --- |
| **full NAND by snapping** | 279 | a, b, c, d | 45 | **+0.0218** | ok (+0.0109) | **0/16** | **+0.021821** | **0.00924** | 0 / (0, 0) / (0, 0, 0) |
| control: constant early (frozen 'one' at the inverter's S port) | 219 | a, b, c, d | 41 | +0.0143 | ok (+0.0072) | 0/16 | | | 1 / (3, 0) / (278, 800, 0) |
| **control: constant early, every NAND tile with the weakened hop** | 219 | a, b, c, d | 41 | **-0.0157** | **fails (-0.0078)** | **16/16** | | | 1 / (3, 0) / (278, 800, 0) |
| control: constant with spacer 1 (n_k = 1, so also early) | 234 | a, b, c, d | 41 | +0.0143 | ok (+0.0072) | 0/16 | | | 2 / (3, 0) / (0, 104, 0) |

- The ideal read-out equals x = NAND(NAND(a, b), NAND(c, d)) for all 16 inputs
  (`0001000100011111`); the start state is the same for all inputs.
- The tightest islands are the readers of the inverter, of x and of u (+0.0218, +0.0219,
  +0.0225): embedding costs the tile about 0.0003 against its harness (+0.0221).
- Cross-tile clearance 1.732. Run times: float + strict + own simulation 1764 s, StrictExact
  566 s.
- The spacer-1 control was run with n_k = 1 (the `ctl` mode passes n_k = 1), so it changes the
  spacer and the timing at once; a spacer-only control at n_k = 4 was not run. It breaks (R) at
  the inverter and at x (both late inputs spacer 1) and still certifies, like the early one.
- **Controls.** With the constant early, (R) breaks at the inverter; its output glitches and
  the race moves downstream to x's late slot (3 falls). With the strong hop the circuit
  tolerates it (+0.0143). With the hop weakened to the reader's strength the same layout fails at
  x's late slot `t33_il9` (-0.0157), wrong for all 16 inputs in the own simulation. This is
  consistent with the broken schedule being the cause, since the weakened tile certifies under
  (R) in its harness (+0.0270, table above); the weakened composition with (R) intact was not
  run, so an embedding effect of the weak tile is not excluded.

## Reproduce

```
cd theory
python tiles_gate.py tiles exact        # NAND tile, late variant, inverter, tile controls (about 7 min)
python tiles_gate.py mut                # couplings, reader sides, the failing mutations (about 4 min)
python tiles_gate.py mut flat           # the same plus flatspin on the tile harnesses (slow, see Limits)
python tiles_gate.py comp               # full NAND by snapping, float + strict + own simulation (about 30 min)
python tiles_gate.py compx              # the same, StrictExact (about 10 min)
python tiles_gate.py ctl                # composition controls: constant early, constant spacer 1 (about 35 min)
python tiles_gate.py ctlw               # constant early with the weakened hop in every NAND tile (about 16 min)

Each run writes its own lines to tiles-gate-2026-12-08.txt (or to a path given as the last
argument). The committed output file is the concatenation of six parallel runs, in the order above.
```

The searches stop on a count, never on the clock, so a re-run rebuilds the same tile (the first
candidate of `search_gate("C", 1, "S", "W", "N", ...)`).

## Limits

- **One gate orientation.** The catalogue has one NAND tile: inputs W (early) and S (late),
  output N. Other orientations (inputs from N or E, output E) were not found by the search within
  its budgets; rotations by 90 degrees are not exact for the couplings (`tiles.md`). A layout
  therefore reaches a gate from the west and the south and leaves it to the north, using the
  wire and turn tiles of `tiles.py`.
- **Parity is a layout obligation.** The early (W) port needs an even path from the previous
  gate, the late (S) port an odd one. From the N port, the S port of the tile above is odd
  directly; the W port needs one vertical (odd) wire tile on the way (N -> S->N -> turn S->E -> W).
- **Arrival is a layout obligation.** P(S port) >= P(W port) - 6 at every NAND tile. Inputs from
  sources may be given any slot spacer; inputs from gates must follow the parity rule above.
  Padding the S path with whole tiles (15 hops) is the only delay used here; the delay tile
  of `tiles.py` (+3 hops, W->E only) was not used.
- **The constant column is long.** n_k grows linearly with the arrival time of the inverted
  signal (4 tiles already at depth 2). Sharing one constant trunk through fan-out is not tried.
- **Thresholds per design.** `certify_strict` synthesises hc for each design, so the tile in the
  harness and the same tile in the composition carry different thresholds (open point of
  `tiles.md`, still open).
- **Trace certificates from one start state** (the spacer state, part of the design), not the
  memoryless local certificate of `certify_local.md`. The far field beyond the assembled layout
  is not bounded here.
- **The waived pair.** The strong hop's source sits 1.414 from the reader (both class A, +0.019
  coupling); the 1.7 clearance is waived for this one pair per tile. The certificate judges it;
  the reader is the tightest island of every design.
- **flatspin only on the NAND tile harness:** 0/8 wrong (final state, strict thresholds,
  1059 s). The inverter harness run with flatspin had not finished when the output was
  assembled (marked in the file). The 279-island composition was not tried (the
  151-island composition of `tiles.md` did not finish in 20 minutes). The own simulation checks
  every field step for all inputs with the strict thresholds.

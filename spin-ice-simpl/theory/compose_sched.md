# A delay schedule for the reader race (E)

Code: `compose_sched.py`. Output: `compose-sched-2026-12-08.txt`. This builds on the third round
of `THEORY.md` (`compose_buffer.py`), which introduced rule (G), condition (E) and `race_events()`.

Reproduce (from `theory/`, about 24 min):

    python compose_sched.py tree ripple3 ripple4 exact > compose-sched-2026-12-08.txt

## The rule

Under the six-step clock only the start values of the **C** islands are ever read. A is
evaluated before anything reads it, and B is reset first. So the start state is a design choice,
and it alone decides what an island shows before real data reach it.

**Spacer.** Every computed island gets a spacer value, from structure alone:
- a NAND gate: NAND of its inputs' spacers (always 1 under (R));
- a wire island: its predecessor's spacer, inverted by a NOT hop;
- a chain from a frozen source: a spacer chosen at its slot island (the gate input), carried
  backwards along the chain.

The **spacer state** sets every C island with spacer 1 to +1 and everything else to −1.

**Arrival.** The phase position P is defined as follows:
- a frozen source of class C, A or B has P = 0, 1 or 2;
- a wire island has P = P(pred) + 1;
- a gate has P = max P(inputs) + 1.

The clock moves three hops per cycle, so island i is predicted to be final from its evaluation
number ⌈P(i)/3⌉ on. Both inputs of a gate have the same class, so comparing their P compares
their arrival cycles.

**Rule (R).** Start from the spacer state. Then, at every NAND gate:
- **the input that arrives last (larger P) must have spacer 0;**
- **on a tie, at least one input must have spacer 0.**

As a wire-length rule: if the late input of a gate comes from another gate (spacer 1), it must
arrive over a wire of **odd** parity. If it comes over an even wire, that wire must be the
shorter one, and an odd wire or a spacer-0 chain must arrive no earlier. A layout meets this by
padding the late wire with whole three-hop macros, one gate at a time in topological order.

Rule (G) (gates in class B or C, reader on the admissible side) is kept unchanged.

## Proof sketch (in evaluation cycles)

Write v_i(m) for the value of island i after the m-th evaluation of its class (m = 0 is the
start value, which is read only for C). A gate g in class B or C reads s(m) and t(m) from the
same cycle. When s evaluates at m+1, the reader of g holds f_r(g(m)).

**L1 (one change).** Island i shows its spacer for m < ⌈P(i)/3⌉, and its final value from then
on. The proof is by induction over P.
- A wire island copies or inverts its predecessor one hop later.
- A source chain shows its spacer only in the C start value, then reads the frozen source.
- A gate with s early and t late: before s arrives, both inputs show their spacers, so g shows
  NAND(spacers) = its spacer. Between the two arrivals, g = NAND(s_final, spacer of t) =
  NAND(·, 0) = 1, which is again its spacer. From t's arrival on, g is final.
- A tie is immediate.
- Nothing in this argument depends on the input values, or on the start values of A and B.

**L2 (E holds).** Suppose a race event: s(m+1) = 0 while the reader holds f_r(0), i.e.
g(m) = 0, so s(m) = t(m) = 1.
- By L1, the only change of s is at m+1 = a_s, so s has spacer 1.
- If t arrives no earlier than s, then t(m) is t's spacer. (R) forces it to be 0
  (late input, or a tie with s at spacer 1). That contradicts t(m) = 1.
- If t arrives earlier, s is the late input, so (R) forces s's spacer to 0. That contradicts
  spacer 1.
- Before g's first evaluation, the reader's start value is f_r(spacer of g) = f_r(1), so the
  "other" events cannot occur either.

So (R) gives (E) at every depth, for every input and for any reader side. Computing the start
state needs no gate evaluation: under (R) every gate has spacer 1. This keeps the start state
logspace.

**Corollaries.**
- **Equal path lengths alone are not enough.** A tie in which both inputs have spacer 1 gives the
  gate spacer 0, and it races. The round-3 8/8 control is this case.
- **A reader next to a spacer-0 input** cannot see a fall at all. Timing then matters only for
  keeping the gate glitch-free for the gates downstream.

**Gate set.** A gate-driven late input arrives over an odd wire, so a gate computes
g = NAND(s, ¬y) = ¬s ∨ y. Here y is a gate output and s is any literal. To get NAND(g1, g2),
put an inverter NAND(g2, 1) on the late path. Its constant-1 input is a source chain with
spacer 0, padded so that it arrives last. That gate set is complete, and the depth at most
doubles. **This construction is argued, not built.**

## Results (α = 0.03, E = 1, R = 1.4; every row is from the output file)

Column notes:
- "L1 viol." counts islands × inputs with more than one change.
- "race" is the total of (falls, other) from `race_events()` over all inputs.
- "wrong own" compares every field step against the ideal trace.
- "wrong flatspin" compares only the final state (the `certify_gates.report` convention).

| design | islands | float window | wrong own / flatspin | exact window | max η | race | L1 viol. |
| --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| tree x = NAND(NAND(a,b), ¬NAND(c,d)), x in B; u→x even 11 hops (reader side), v→x odd 14 | 50 | +0.036 | 0/16, 0/16 | +0.035742 | 0.0153 | (0, 0) | 0 |
| the same, x in C (u→x 12, v→x 15) | 52 | +0.025 | 0/16, 0/16 | +0.024885 | 0.0106 | (0, 0) | 0 |
| ripple depth 3, g(k+1) = NAND(chain, ¬g(k)), B C B | 32 | +0.035 | 0/16, 0/16 | +0.034809 | 0.0147 | (0, 0) | 0 |
| ripple depth 4, B C B C (g1: tie, reader next to its spacer-1 input) | 40 | +0.035 | 0/32, 0/32 | +0.035491 | 0.0152 | (0, 0) | 0 |
| control (timing), tree B: odd wire shorter (u→x 14, v→x 11), late input spacer 1 | 50 | −0.008 | 16/16, 0/16 | | | (1, 0) | 7 |
| control (timing), tree C: u→x 15, v→x 6 | 46 | −0.010 | 16/16, 9/16 | | | (1, 0) | 7 |
| control (spacer), tree B layout, v's chains at spacer 1 | 50 | −0.010 | 13/16, 1/16 | | | (12, 0) | 0 |
| control (spacer), tree C layout | 52 | −0.007 | 4/16, 0/16 | | | (12, 0) | 0 |
| control (spacer), ripple 3 layout, g1's chains at spacer 1 | 32 | −0.008 | 10/16, 4/16 | | | (23, 0) | 0 |
| control (spacer), ripple 4 layout | 40 | −0.009 | 25/32, 21/32 | | | (62, 0) | 0 |
| rule layout from the all-zero start: tree B / tree C | 50 / 52 | +0.036 / +0.025 | 0/16, 0/16 | | | (0, 0) | 212 / 280 |
| rule layout from the all-zero start: ripple 3 / ripple 4 | 32 / 40 | −0.008 / −0.010 | 16/16, 1/16 / 29/32, 4/32 | | | (8, 16) / (16, 64) | 94 / 292 |

What the table shows:
- In every rule-abiding design the measured lemmas hold for all inputs. L1 shows 0 multiple
  changes, 0 pre-arrival values other than the spacer, and 0 changes after the predicted
  arrival. ExactCert reports 0 evaluate steps that start at +1, and no constant islands.
- The start state is the same for all inputs.
- The window does not shrink from depth 3 to depth 4 (+0.0348, +0.0355).
- Every control breaks (R) at a named gate, shows race events, and has a negative window.
- The all-zero start happens to work for the two trees (no race, although islands change several
  times) and fails for both ripples. So the spacer state is needed: the all-zero start is not
  safe in general.

## Limits (honest)

- **Small circuits only.** The schedule is proved on paper, and checked on two trees of depth 2
  and two ripples of depth 3 and 4.
- **The ripple tests depth, not much logic.** Its function is an OR of literals: the output is
  1 for one input only, and it is read through an odd wire, so o = NOT f.
- In the ripples, the timing condition is met with large slack (source chains arrive long
  before the gate-driven wire). It binds only in the trees, and at the tie of ripple-4's g1.
- **The timing controls are other layouts.** At the passing gate positions, no wire pair with
  the odd wire shorter exists, so the controls use different positions. Only the spacer controls
  keep the geometry exactly.
- **Not built:** fan-out inside a layout, reconvergence, the inverter with a delayed constant
  chain (needed for completeness), and the crossing inside a layout.
- **The flatspin column is final-state only.** It misses wrong intermediate steps: the timing
  control of tree B shows 0/16 in flatspin and 16/16 in the own simulator.
- (R) and L1 are about the ideal traces. The physical part (does every island switch as the
  ideal trace says) rests on the trace certificate, as before. It is not yet in the memoryless
  tile form of open step 1, and the far field is not included.
- **The start state is part of the design.** A clock that starts from an arbitrary state is not
  covered. The tree's lucky all-zero run shows that only part of what (R) excludes actually
  fails.

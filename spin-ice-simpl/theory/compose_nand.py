"""One NAND whose two inputs are computed islands at the ends of chains from distant frozen
sources, with fan-out 2 into outward chains. The isolated-gate case of a spaced-out layout."""
import numpy as np
from certify_gates import new, d, report, NAND
from compose_xor import slots
from compose_core import chain_in, chain_out

def build(L_in, L_out, clearance):
    c = new()
    c.add("g", "B", (0.0, 0.0), fn=NAND, ins=["a", "b"])
    sa, sb = slots(c, np.zeros(2), "B")
    chain_in(c, sa, "A", L_in, "a", "a", np.zeros(2), clearance, "g")
    chain_in(c, sb, "A", L_in, "b", "b", np.zeros(2), clearance, "g")
    chain_out(c, "g", L_out, "o1", np.array([0.0, -3.0]), clearance)
    chain_out(c, "g", L_out, "o2", np.array([0.0, 3.0]), clearance)
    return c

if __name__ == "__main__":
    for L_in, L_out, cl in ((3, 3, 1.7), (5, 5, 1.7), (5, 5, 2.0), (8, 8, 2.0)):
        try:
            c = build(L_in, L_out, cl); c.finish(cycles=8)
        except (SystemExit, AssertionError) as e:
            print(L_in, L_out, cl, "layout failed:", e); continue
        report(f"NAND, computed inputs, in {L_in} out {L_out} cl {cl} ({len(c.nm)} isl)", c)
        print("   tightest:", [(k, round(float(v), 3)) for k, v in sorted(c.per_island.items(), key=lambda t: t[1])[:3]])

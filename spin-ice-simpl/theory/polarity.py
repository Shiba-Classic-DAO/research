"""polarity.py -- Lemma L9 (read-out polarity after normalisation) as a recorded run (referee item M3).

PROOF2/PROOF3 Lemma L9: after the normalisation of section 3.1 (drop the gates after the output gate o,
append NAND(o, o) as the new last gate and only output), the read-out port carries the circuit's
output with spacer 0, and the sink polarity printed by layout3.psinks is 1. The 60-circuit check of L9
was a one-off run. Here it is repeated with the unchanged layout4 (procedure 4, real catalogue) and
written to a file.

Per circuit (random NAND-CVP, n 2..6 inputs, m 5..30 gates, output o drawn from the circuit's outputs),
normalised, every input assignment up to 8 (random sample beyond):

  (a) layout4's own verdict (layout3 checks, S-spacer contract, strict S feeder) holds;
  (b) the output sink's polarity (psinks) is 1;
  (c) the raw value on the output bus equals the ORIGINAL output value of o (the bus carries NOT g_{m-1}
      = NOT NOT o);
  (d) the read-out with polarity applied, out_val, equals the normalised output NOT o.

Controls (must fail):
  C1 the appended NAND(o, o) is left out (output o, the last gate after dropping): check (c) must fail,
     because the bus then carries NOT o.
  C2 no normalisation at all (keep the gates after o, output o not last): the polarity of o's sink is
     1 XOR p and must differ from 1 for some circuits.

Every pre-existing file in theory/ (except PROOF4.md) is hashed before and after; the output is written
only if every check holds and both controls fail.

Run from theory/:  python polarity.py      writes polarity-2026-12-09.txt (about 1 min)
"""
import sys

sys.dont_write_bytecode = True

import hashlib
import itertools
import os
import random
import time

import layout4 as L4
import layout3 as L3
from layout2 import random_circuit, cvp_eval

L4.out = lambda s="": None
L4.save = lambda: None

OUTFILE = "polarity-2026-12-09.txt"
SKIP_HASH = {"PROOF4.md", OUTFILE, "polarity.md"}
LINES = []
N_CIRC = 60


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def hashes():
    res = {}
    for fn in sorted(os.listdir(".")):
        if fn in SKIP_HASH or not os.path.isfile(fn):
            continue
        with open(fn, "rb") as fh:
            res[fn] = hashlib.sha256(fh.read()).hexdigest()
    return res


def normalise(n, gates, o, append=True):
    """section 3.1: drop the gates after o, append NAND(o, o) as the only output"""
    g = list(gates[:o - n + 1])
    if append:
        g.append((o, o))
    return g, [n + len(g) - 1]


def out_sink(lay, res):
    """(polarity from psinks, raw bus value) of the single 'out' sink"""
    ks = [k for k in res["sink"] if k[0] == "out"]
    assert len(ks) == 1, ks
    key = ks[0]
    return key[2], res["sink"][key][0], key[1]


def inputs_of(rng, n):
    allx = [list(x) for x in itertools.product((0, 1), repeat=n)]
    return allx if len(allx) <= 8 else rng.sample(allx, 8)


def main():
    T0 = time.time()
    H0 = hashes()
    assert len(H0) > 100, len(H0)
    pc = L3.phys_cat()
    out(f"polarity.py: Lemma L9 (read-out after normalisation), layout procedure 4, real catalogue; "
        f"{time.strftime('%Y-%m-%d %H:%M')}")
    out(f"   pre-existing files hashed (sha256): {len(H0)}")
    out("")
    out(f"== {N_CIRC} random circuits, normalised (drop after o, append NAND(o, o))")
    st = dict(runs=0, verdict=0, pol1=0, raw_orig=0, outval=0, blocks=0, odd_o=0, sinks_other=0, other_pol={})
    c1 = dict(runs=0, raw_orig=0)
    c2 = dict(runs=0, pol_not1=0, circ_not1=0)
    for seed in range(N_CIRC):
        rng = random.Random(1000 + seed)
        n, m = rng.randrange(2, 7), rng.randrange(5, 31)
        gates, outs = random_circuit(rng, n, m)
        o = rng.choice(outs)
        gn, on = normalise(n, gates, o)
        g1, o1 = normalise(n, gates, o, append=False)
        circ_not1 = False
        for xs in inputs_of(rng, n):
            orig = cvp_eval(n, gates, xs)[o]
            # the normalised circuit
            lay, g, res = L4.run4(n, gn, on, xs, pc)
            st["runs"] += 1
            st["verdict"] += bool(L4.verdict4(res, len(gn), L3.nret_of(lay)))
            pol, raw, s = out_sink(lay, res)
            assert s == on[0]
            st["pol1"] += pol == 1
            st["raw_orig"] += raw == orig
            st["outval"] += res["out_val"][on[0]] == 1 - orig
            st["blocks"] += sum(1 for t, _ in g.values() if t == "CROSS2")
            st["odd_o"] += lay.cross_par(o, lay.Wlast + 1) if o >= n else 0
            for key in res["sink"]:
                if key[0] != "out":
                    st["sinks_other"] += 1
                    st["other_pol"][key[2]] = st["other_pol"].get(key[2], 0) + 1
            # C1: the appended NAND(o, o) left out
            lay1, g1_, res1 = L4.run4(n, g1, o1, xs, pc)
            pol1, raw1, _ = out_sink(lay1, res1)
            c1["runs"] += 1
            c1["raw_orig"] += raw1 == orig
            # C2: no normalisation (later gates kept, output o not last)
            lay2, g2_, res2 = L4.run4(n, gates, [o], xs, pc)
            pol2, raw2, _ = out_sink(lay2, res2)
            c2["runs"] += 1
            c2["pol_not1"] += pol2 != 1
            circ_not1 |= pol2 != 1
        c2["circ_not1"] += circ_not1
    R = st["runs"]
    out(f"   circuit x input runs: {R}; blocks in these layouts: {st['blocks']}; runs where the ORIGINAL output's bus "
        f"crosses an odd number of verticals in the normalised layout: {st['odd_o']}")
    out(f"   (a) layout4 verdict holds:                        {st['verdict']}/{R}")
    out(f"   (b) output sink polarity (psinks) = 1:            {st['pol1']}/{R}")
    out(f"   (c) raw output-bus value = original output of o:  {st['raw_orig']}/{R}")
    out(f"   (d) read-out (polarity applied) = NOT o:          {st['outval']}/{R}")
    out(f"   other sinks (unused buses ending at the last column; no claim attached): {st['sinks_other']}, polarities "
        f"{dict(sorted(st['other_pol'].items()))}")
    ok = R >= 200 and st["verdict"] == st["pol1"] == st["raw_orig"] == st["outval"] == R
    out("")
    out("== controls (each must fail)")
    f1 = c1["raw_orig"] < c1["runs"]
    out(f"   C1 appended NAND(o, o) left out: raw output-bus value = original output in {c1['raw_orig']}/{c1['runs']} "
        f"runs -> {'FAILS (as required)' if f1 else 'PASSES: control broken'}")
    f2 = c2["pol_not1"] > 0
    out(f"   C2 no normalisation: output sink polarity != 1 in {c2['pol_not1']}/{c2['runs']} runs ({c2['circ_not1']} of "
        f"{N_CIRC} circuits) -> {'FAILS (as required)' if f2 else 'PASSES: control broken'}")
    out("")
    H1 = hashes()
    changed = [fn for fn in H0 if H1.get(fn) != H0[fn]]
    out(f"== pre-existing files changed: {len(changed)} {changed[:5]}")
    allok = ok and f1 and f2 and not changed
    out(f"VERDICT: Lemma L9 {'HOLDS' if ok else 'FAILS'} on {N_CIRC} circuits / {R} runs; controls {int(f1) + int(f2)}/2 "
        f"fail as required -> {'CONFIRMED' if allok else 'NOT CONFIRMED'}")
    out(f"total time {time.time() - T0:.0f} s")
    if allok:
        with open(OUTFILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(LINES) + "\n")
    return allok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)

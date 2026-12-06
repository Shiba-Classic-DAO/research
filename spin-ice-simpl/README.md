# Spin Ice as a SIMPL System: a Simulation Study

**Label: Study in progress, not a paper.** As of 6 December 2026. Simulation only; nothing has
been built or measured in a lab, and nothing here has been reviewed by a third party. This is
not investment advice. Tracking issue: [#1](https://github.com/Shiba-Classic-DAO/research/issues/1).

## The question

A **SIMPL system** (Rührmair 2009, [IACR ePrint 2009/255](https://eprint.iacr.org/2009/255)),
also called a public PUF, is a physical object with a public description. Anyone may simulate
it, but only the holder of the object can answer a challenge fast enough. A signature then says:
"I had the right answer sooner than anyone could have computed it."

We ask whether an **artificial spin ice** array could be such an object: a grid of nanomagnets,
each a few hundred nanometres long. The challenge is a sequence of field pulses. The answer is
the pattern of magnets that switched. Manufacturing makes every island's switching field differ
a little, and that spread is the fingerprint.

No work using spin ice this way was found in a first literature search.

## Set-up

- Simulator: [flatspin](https://flatspin.gitlab.io/) 2.6 (point-dipole model, open source,
  [arXiv 2002.11401](https://arxiv.org/abs/2002.11401)). Square spin ice, closed edges,
  switching-field spread 5 %.
- Challenge: 8 in-plane field pulses, random angle, amplitude drawn from a band. Each pulse is
  followed by zero field.
- Answer: the final direction of every magnet.
- Three distances, each the fraction of magnets that differ from a reference answer of sample A
  at 300 K:
  - **warmth**: the same sample, another run of thermal noise (should be small);
  - **1 % model error**: sample A with every threshold off by 1 % (what an attacker with a
    slightly wrong model would answer; should be large);
  - **other sample**: another sample of the same design (should be large).
- Hardware: a consumer GPU (RTX 2060) through OpenCL, with `use_opencl=True`. A control run gave
  identical answers on CPU and GPU.

## Results so far

**1. There is a window.** For pulses of 75 to 80 mT, a 1 % model error moves the answer four to
five times more than thermal noise does. Outside the window, either almost nothing switches or
every sample answers alike. The ratio holds for 840, 1860 and 5100 magnets (10 challenges,
5 thermal repeats each; `results/gpu-sweep.jsonl`).

| magnets | band (mT) | warmth | 1 % model error | other sample |
| ---: | --- | ---: | ---: | ---: |
| 840 | 75–80 | 4.6 % | 17.0 % | 38.1 % |
| 1860 | 75–80 | 3.6 % | 16.5 % | 38.1 % |
| 5100 | 75–80 | 4.5 % | 16.7 % | 38.0 % |
| 5100 | 70–75 | 1.9 % | 10.6 % | 30.8 % |

Because the shares stay constant, the absolute gap grows with the array, so a verifier can
separate the two cases more reliably on larger arrays.

**2. Simulation cost grows about with the square of the array** (`results/gpu-bench.jsonl`).
flatspin flips one magnet per step and recomputes the fields after each flip:

| magnets | seconds per answer (GPU) | steps |
| ---: | ---: | ---: |
| 220 | 0.16 | 244 |
| 1 860 | 0.9 | 2 113 |
| 5 100 | 3.2 | 5 706 |
| 20 200 | 44 | 22 683 |

The GPU sits at a few percent load: the steps are sequential, each one is fast.

**3. A first learned attacker failed** (`results/surrogate-840.json`). A two-layer neural
network trained on up to 1 600 challenge/answer pairs of an 840-magnet sample predicted the warm
object no better than always guessing each magnet's most common state (38.3 % against 38.2 %
wrong). Its error was still falling with more data, so this is a weak attack, not a bound.

## What this does not show

- **The gap is against flatspin, not against all simulators.** A smarter simulator could update
  only the neighbours of a flipped magnet and run distant avalanches in parallel. Optimistic
  parallel simulation (Jefferson 1985, [doi:10.1145/3916.3988](https://doi.org/10.1145/3916.3988))
  and order-independent avalanche algorithms (Kuntz et al. 1999,
  [doi:10.1109/5992.774844](https://doi.org/10.1109/5992.774844)) are the known routes. Whether
  predicting a 2D frustrated avalanche is inherently sequential is open. For sandpiles it is
  P-complete in three or more dimensions and open in two (Moore and Nilsson 1999,
  [doi:10.1023/A:1004524500416](https://doi.org/10.1023/A:1004524500416)).
- **The holder's readout is the weak side.** The physics switches in nanoseconds, but reading
  thousands of nanomagnets with a magnetic force microscope takes minutes, which is longer than
  the GPU needs. A real key needs a fast readout of a small subset of magnets.
- **The verifier must simulate warm.** The exact 0 K simulation differs from the 300 K object by
  19 %, more than the 1 % model error. Verification therefore compares against a thermal
  distribution, not a single answer.
- **"1 % model error" is an assumption.** How well an attacker can measure a real array is not
  known.
- Point dipoles are a simplification of real islands. A micromagnetic check (MuMax3) is not done.

## Next steps

1. Does the flip order change the final state? (Shuffle simultaneous flips, compare answers.)
2. How far does an avalanche reach? This bounds a parallel speed-up.
3. Is a small readout subset (for example 64 magnets) still enough to separate warmth from model
   error?
4. A stronger attacker: more data, a local model per magnet, a convolutional network.

## Reproduce

```
pip install flatspin==2.6 scikit-learn
python scripts/simpl_gpu.py bench
python scripts/simpl_gpu.py sweep 20 0.075 0.080
python scripts/simpl_gpu.py gen 20 0.075 0.080 2000 data20.npz
python scripts/simpl_surrogate.py data20.npz
```

`scripts/simpl_pilot.py` is the first CPU pilot (`results/cpu-sweep-220.jsonl`), and
`scripts/simpl_record.py` records single runs flip by flip for visualisation.

Code in `scripts/` is under the code licence of this repository (`LICENSE-CODE`); the text is
under `LICENSE`.

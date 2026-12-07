# Spin Ice as a SIMPL System: a Simulation Study

**Label: Study in progress, not a paper.** As of 7 December 2026. Simulation only; nothing has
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

## Second round (7 December 2026)

**4. The flip order matters, and that cuts both ways** (`results/order-840.jsonl`, 840 magnets,
10 challenges, 0 K). flatspin flips the magnet furthest past its threshold first. Flipping a
random candidate first instead changes the final state by 21.5 % on average (8.8 % to 40 %);
flipping all candidates at once changes it by 21.8 %.

- Good for the idea: the avalanche cannot simply be computed all at once.
- Bad for the idea: the choice of update rule moves the answer more than a 1 % model error
  (15 %). In a real array the dynamics fix the order. A verifier using flatspin alone therefore
  cannot say reliably what the real array would answer. The study needs a model that follows the
  real dynamics (micromagnetic, such as MuMax3) or one calibrated on a real array.

**5. A small readout subset is enough** (`results/readout-subset-840.json`, 30 challenges,
300 K). The mean distances do not depend on how many magnets are read; only their spread grows.

| magnets read | warmth | 1 % model error | other sample | challenges per signature for an error rate of about 10⁻⁶ |
| ---: | ---: | ---: | ---: | ---: |
| 16 | 4.1 % | 15.0 % | 35.0 % | 53 |
| 64 | 4.0 % | 15.0 % | 34.3 % | 27 |
| 256 | 3.8 % | 15.0 % | 34.5 % | 21 |
| 840 | 3.9 % | 15.0 % | 34.5 % | 20 |

The last column assumes normally distributed distances and independent challenges, from only
30 challenges. It is an estimate.

**6. A stronger learned attacker gets better, but not close** (`results/surrogate-840-8000.json`).
A network with two layers of 512 units, trained on up to 7 000 pairs and tested on 1 000 other
challenges against the warm object:

| trained on | 1 000 pairs | 3 000 pairs | 7 000 pairs |
| --- | ---: | ---: | ---: |
| the attacker's 0 K simulation | 37.4 % | 29.4 % | 27.6 % |
| answers of the real object (as from past signatures) | 37.1 % | 28.0 % | 26.8 % |

For reference: majority guess 37.4 %, the exact 0 K simulation 18.9 %, the warm object against
itself about 4 %. The attacker is still far above the verifier's threshold, but its error keeps
falling with more data. Past signatures leak training data, so a key must limit how many
challenges it ever answers.

## Third round: micromagnetic check (in progress, 7 December 2026)

Because the update rule matters (result 4), the key measurements are repeated with
[MuMax3](https://mumax.github.io/) 3.12 (Vansteenkiste et al., AIP Advances 4, 107133 (2014)),
a GPU micromagnetic simulator that follows the real magnetisation dynamics instead of a flip
rule. Set-up (`scripts/mm_asi.py`, `scripts/mm_exp.py`): closed square ice of 4 x 4 cells,
40 permalloy ellipses of 220 x 80 x 25 nm, lattice spacing 300 nm, 5 nm cells, damping 0.02,
switching spread through Msat per island (5 %), 8 in-plane pulses of 0.5 ns each followed by
0.5 ns of zero field, then a relaxation. 0 K unless stated.

**7. MuMax3 shows a window at the same field** (`results/mumax-window-4x4.jsonl`, 4 challenges
per band, 0 K):

| band (mT) | islands switched | other sample | 1 % Msat error |
| --- | ---: | ---: | ---: |
| 60–70 | 4 % | 5 % | 2 % |
| 70–80 | 39 % | 31 % | 15 % |
| 80–90 | 63 % | 2 % | 2 % |
| 90–100 | 68 % | 6 % | 1 % |
| 100–110 | 73 % | 3 % | 2 % |

Above 80 mT the last pulses decide the answer and every sample answers alike. Only the
70–80 mT band carries the fingerprint. Four challenges are a small sample.

Run times and a few set-up findings are in `results/mumax-bench.jsonl`: one answer of the
40-island array takes about 31 s; three processes on one GPU are slower than running them in
a row; a single island switches at 130 mT (field 5 degrees off its axis) and does not switch
at all when the field lies exactly on the axis; thermal runs need a fixed time step.

**Running:** at 70–80 mT, 20 challenges, sample A against 1 % Msat error (3 seeds), other
samples (3), damping 0.01 instead of 0.02, 4 nm instead of 5 nm cells, and 1 ns instead of
0.5 ns pulses. The question: do things a verifier cannot pin down (damping, discretisation,
pulse length) move the answer less than a 1 % model error? If not, a micromagnetic verifier
hits the same wall as flatspin. Warmth is left out on purpose: MuMax3 covers nanoseconds,
real pulses last much longer, and thermally activated switching would be underestimated.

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

1. Repeat the key measurements with a micromagnetic model, since the update rule matters.
2. How far does an avalanche reach? This bounds a parallel speed-up.
3. A stronger attacker still: a local model per magnet, a convolutional network, more data.
4. How many challenges may one key answer before a learned model catches up?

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

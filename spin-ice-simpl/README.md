# Spin Ice as a SIMPL System: a Simulation Study

**Label: Study in progress, not a paper.** As of 9 December 2026. Simulation only; nothing has
been built or measured in a lab, and nothing here has been reviewed by a third party. This is
not investment advice. Tracking issue: [#1](https://github.com/Shiba-Classic-DAO/research/issues/1).

**Publication (decided 7 December 2026):** the study is published in this repository only, not
on arXiv or in a journal. The simulations, analyses and texts were produced with Claude
(Anthropic, Opus 5.5) in Claude Code; question, protocol and direction came from the
maintainer. arXiv does not accept an AI tool as an author, so this repository, with its
commit history, is the record of who did what.

**Report and review (7 December 2026):** the preprint-style report is [REPORT.md](REPORT.md).
A consistency review that recomputed the numbers of this log from the stored files is in
[review/consistency-2026-12-07.md](review/consistency-2026-12-07.md). Corrections it led to are
marked "Review" below; the log itself is otherwise unchanged.

**Theory, P-completeness (status 9 December 2026):** a complete proof draft that predicting a
clocked spin ice array is P-complete, with pictures and a reading guide in
[theory/README.md](theory/README.md). It has had one independent skeptical review, whose findings
are addressed. It has not been checked by an outside expert and is not machine-checked, so hardness
is not claimed as proven.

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

**8. A verifier cannot leave the damping open** (`results/mumax-nuisance-4x4-70-80mT.jsonl`,
raw answers in `results/mumax-nuisance-4x4-70-80mT.npz`). 20 challenges at 70–80 mT, 0 K,
2.6 h on the RTX 2060. On 10 of them fewer than 10 % of the islands switched; every variant
then gives almost the same answer, so they carry no information and are left out. Mean
distance to sample A over the other 10:

| change | mean | min | max |
| --- | ---: | ---: | ---: |
| 1 % Msat error (3 seeds) | 12 % | 0 % | 28 % |
| other sample (3) | 30 % | 13 % | 55 % |
| damping 0.01 instead of 0.02 | 25 % | 13 % | 43 % |
| 4 nm instead of 5 nm cells | 16 % | 3 % | 30 % |
| 1 ns instead of 0.5 ns pulses | 23 % | 5 % | 38 % |

- The fingerprint holds: on every one of the 10 challenges the other samples are further
  away than the 1 % error (per challenge 3–25 % against 21–43 %, mean over seeds). The closest
  case is 20 % against 25 %.
- **Damping moves the answer almost as far as another sample** — with 0.5 ns pulses. Damping
  is not known exactly for a given film, so a verifier that has to assume it cannot tell the
  device from a stranger. **Caveat (literature, 7 December):** measured permalloy damping is
  about 0.006–0.011, not 0.02, and every ASI experiment found uses quasi-static fields. The
  strong damping effect may be an artefact of the precessional, pulse-limited regime; this is
  tested next (`scripts/mm_exp.py regime`).
- **The 5 nm cells are not converged:** 4 nm moves the answer by 16 %, more than the 1 %
  error. Absolute numbers from this model need a finer mesh.
- Pulse length is part of the protocol and fixed by it, so its effect is no obstacle.
- Half the challenges in this band are empty. A protocol should draw challenges from a
  stronger band or reject empty ones.

**9. Calibrating the damping works, a free damping helps the attacker** (0.5 ns regime,
stopped early: 8 useful challenges, 4 for calibration and 4 for testing;
`results/mumax-calib-0.5ns-partial.*`, analysis `results/mumax-calib-0.5ns-analysis.json`).
The device has damping 0.013; the verifier tries 0.010, 0.0125, 0.015, 0.020 and 0.030.

| distance on the 4 test challenges | |
| --- | ---: |
| device vs verifier at the nominal 0.020 | 11.3 % |
| device vs verifier at the calibrated value (0.0125, found from 4 answers) | 5.6 % |
| attacker with 1 % model error, at the calibrated value | 10.6 % |
| other sample, at the calibrated value | 18.8 % |
| attacker naming the best damping per answer (lower bound) | 4.4 % |
| attacker with the best single damping for all answers | 6.9 % |

- Four calibration answers found the right grid point and halved the honest distance.
- **A damping the prover may name per answer is dangerous:** in the best case the attacker gets
  closer than the honest device. Even one fixed but freely chosen value brings it near. The
  damping must therefore be fixed at enrolment and published, never sent with the answer.
  This matches the gap left open by Majzoobi & Koushanfar 2011.
- Four test challenges are very few; the run was stopped because the literature showed the
  0.5 ns regime and damping 0.02 are unrealistic (next steps, item 1).

**Run time on a cloud GPU** (`results/mumax-cloud-l4-bench.jsonl`, scripts in
`scripts/cloud/`; one NVIDIA L4 spot machine, 15 minutes, 7 December 2026). Same 4 × 4 job and
same input file as the local benchmark:

| job (40 islands, 8 pulses) | RTX 2060 (local) | L4 (cloud) |
| --- | ---: | ---: |
| 0.5 ns pulses, damping 0.02 | 30.8 s | 12.5 s |
| 5 ns pulses, 1 ns off, damping 0.008 | not measured | 73.6 s |
| quasi-static (relax under field), damping 0.008 | not measured | 10.5 s |

- One L4 is about 2.5 times as fast as the RTX 2060.
- Running several jobs at once on one card does not help: 2, 4 and 8 parallel jobs took 32.6,
  66.5 and 134.2 s, i.e. more time per job than one after another. The gain has to come from
  more cards, one job each.
- The L4 gave the same answer as the RTX 2060 on the same input. This challenge flips every
  island the same way, so it shows only that nothing differs grossly between the two GPUs; a
  check with a mixed answer is still open.
- The quasi-static answer is the cheapest of the three, which matters for the protocol choice
  in next steps, item 1.

**10. With 5 ns pulses and measured damping, damping still matters as much as a 1 % model
error** (`results/mumax-modal-scan-regime-5ns.jsonl`, analysis
`results/mumax-modal-regime-5ns-analysis.json`; run on Modal, L4 GPUs, 7 December 2026;
script `scripts/cloud/modal_final.py`). 20 challenges at 70–80 mT, 8 pulses of 5 ns with 1 ns at
zero field, damping 0.008; 17 are useful (reference flips 10–90 % and is not plain saturation).

| distance to the reference answer (mean of 17) | |
| --- | ---: |
| damping 0.016 instead of 0.008 | 14.3 % |
| 1 % Msat model error (2 seeds) | 11.3 / 10.9 % |
| other sample (2) | 26.8 / 29.1 % |
| quasi-static answer at the same fields | 46.0 % |

- Doubling the damping moves the answer about as far as a 1 % model error, i.e. about half
  as far as another sample. Compared with result 8 (0.5 ns, damping 0.01 vs 0.02: 25 %) the
  effect is smaller but has not gone away.
- **At 70–80 mT the quasi-static answer flips almost nothing** (no island in 18 of the 20
  challenges, one island in the other two; Review, A3): its distance (46.0 %) is close to the
  share of islands the pulses flipped (46.3 %). With 5 ns pulses switching is still driven by
  the dynamics, not by the static field. 5 ns pulses are therefore not yet a "realistic"
  stand-in for the quasi-static experiments.
- A field scan with the quasi-static protocol (same file, `"test": "scan"`, 80–160 mT,
  4 challenges per 10 mT) shows where it carries information: 80–100 mT gives mixed states;
  from 110 mT every answer is saturation along some direction, the same for every sample.
  A first quasi-static run at 55–65 mT flipped nothing in 7 challenges and was stopped
  (`results/mumax-modal-qs-55-65mT-empty.jsonl`). Simulated switching fields at 0 K lie above
  the measured array coercivity (about 65 mT, literature search 2), as expected without
  thermal activation and edge roughness.
- Modal preempted single containers during the run; each was restarted and every challenge
  has exactly one result.

**11. Quasi-static: a usable fingerprint, but a 1 % model error is as large as the honest noise**
(`results/mumax-modal-qs-75-100mT.jsonl`, analysis `results/mumax-modal-qs-75-100mT-analysis.json`;
Modal, L4, 7 December 2026). 60 challenges, 15 per band 75–85, 80–90, 85–95 and 90–100 mT, each
8 fields relaxed under field and at zero field (no damping dependence by construction); 36 are
informative (reference flips 10–90 % and is not plain saturation). Distances to the response of
the reference sample at 5 nm cells:

| | intra: field jitter 0.5° / 1 mT (2) | 1 % Msat model error (3) | inter: other sample (2) | 4 nm cells | 2.5 nm cells |
| --- | ---: | ---: | ---: | ---: | ---: |
| all 36 | 9.0 / 10.1 % | 9.1 / 6.9 / 5.9 % | 25.6 / 26.4 % | 12.5 % | 9.9 % |
| 80–90 mT (10) | 3.0 / 3.5 % | 5.5 / 6.0 / 3.2 % | 22.0 / 21.7 % | 7.8 % | 8.2 % |

Symmetric comparison per challenge (mean over the seeds of each kind; extra numbers in
`results/mumax-modal-qs-75-100mT-symmetric.json`):

| mean of 36 | intra | 1 % model error | inter | 4 nm vs 2.5 nm |
| --- | ---: | ---: | ---: | ---: |
| all bands | 9.5 % | 7.3 % | 26.0 % | 5.7 % |
| 80–90 mT (10) | 3.3 % | 4.9 % | 21.9 % | 3.0 % |

- **Fingerprint:** the inter-distance is larger than the intra-distance in 83 % of the
  informative challenges. 80–90 mT is the best band (intra about 3 %, inter about 22 %); at
  90–100 mT the jitter grows to 9–16 %. (The intra-distance of about 3 % is corrected by
  result 16: about 10 %.)
- **Model error:** a 1 % model error moves the response about as far as the intra-distance:
  farther in 50 % of the challenges, 7.3 % against 9.5 % overall, 4.9 % against 3.3 % in the
  best band. Against the worst jittered repeat, the best of three error models was never
  farther (1.5 % against 12.8 %, a lower bound for the attacker as in result 9). So in this
  protocol a 1 % model error is not separable from honest noise. All of this is at the 5 nm
  mesh. What this means for each security model is in "Where this leaves the two models"
  below.
- **Mesh:** 5 nm cells are not converged: 4 nm and 2.5 nm change 12.5 % and 9.9 % of the
  response. 4 nm and 2.5 nm differ by 5.7 % (identical in 47 % of the challenges; 3.0 % at
  80–90 mT, the size of the intra-distance there). Whether 2.5 nm is converged is open; a
  2 nm comparison would show it. One run takes about 18 s at 5 nm, 24 s at 4 nm and 140 s at
  2.5 nm on an L4.
- About 40 % of random challenges carry no information (nothing flips, or every island
  saturates). A verifier has to choose challenges near the switching threshold of their
  direction rather than draw them at random.
- **Uncertainty** (bootstrap over the 36 challenges, 95 %): intra 9.5 % [6.0, 13.9], model error
  7.3 % [5.3, 9.4], inter 26.0 % [21.6, 30.9]; model error minus intra −2.2 % [−5.8, +0.7]. The
  data rule out that a 1 % model error is clearly farther than the honest repeat.
- **Uniqueness is limited:** the two other samples differ from each other by 20.1 %
  [16.5, 23.8], far from the 50 % of independent bits. Inter-distance grows with the share of
  flipped islands (correlation 0.59). 34 of 36 reference responses are distinct. Every island
  flips under jitter at least once (at most 17 % of repeats), so there are no fully stable
  bits to pick; a key needs error correction over all 40.
- All distances are at 0 K: thermal noise would add to the intra-distance.

**12. 2.5 nm is converged, and result 11 holds there** (`results/mumax-modal-mesh-80-90mT.jsonl`,
script `scripts/cloud/modal_next.py --mode mesh`; Modal, L4, 7 December 2026). The 10
informative 80–90 mT challenges of result 11 (seeds 4100–4114), compared with the 2.5 nm
response from result 11:

| mean of 10 | distance to the 2.5 nm response | share of flipped islands |
| --- | ---: | ---: |
| 5 nm | (result 11) | 31.5 % |
| 4 nm | (result 11) | 24.8 % |
| 3 nm | 11.5 % | 34.2 % |
| 2.5 nm | – | 24.2 % |
| 2 nm | 2.8 % | 25.5 % |

| at 2.5 nm (10 challenges, one seed each) | |
| --- | ---: |
| intra: field jitter | 3.8 % |
| 1 % model error | 4.2 % |
| inter: other sample | 20.2 % |

- **2 nm and 2.5 nm agree** in 6 of 10 challenges exactly (three more differ by one island;
  Review, A1: the log first said 7 of 10); the mean difference (2.8 %) is
  below the intra-distance, and most of it is one challenge (seed 4113, 20 %) that is also
  the most jitter-sensitive (27.5 %). 2.5 nm is taken as converged.
- 3 nm is worse than 4 nm (11.5 % against 3.0 % on the same 10 challenges; the 5.7 % of
  result 11 is over all 36; Review, A6): convergence is not monotonic,
  so a mesh must be checked against a finer one, not trusted by size.
- **Result 11 holds on the converged mesh:** intra 3.8 %, model error 4.2 %, inter 20.2 %,
  the same picture as at 5 nm. (The intra-distance is corrected by result 16.)
- The band moves a little with the mesh: 2 of the 10 challenges flip nothing at 2.5 and 2 nm
  although they did at 5 nm. Later runs use 2.5 nm and choose their band at 2.5 nm.
- Time per response on an L4: about 55 s at 3 nm, 140 s at 2.5 nm, 340 s at 2 nm.

**13. An off-the-shelf point-dipole model does not predict the micromagnetic responses**
(`results/flatspin-vs-mumax-literature-astroid.json`, script `scripts/fs_attack.py`; local CPU,
7 December 2026). Attacker model: flatspin 2.6, square ice 4 × 4, all dipole pairs, 0 K,
quasi-static (relax under each field and at zero field), each island's threshold scaled with its
public Msat. Fitted on the 2.5 nm MuMax3 responses of the even seeds of result 11 (32
challenges; Review, A2: the log first said 30; grid over threshold 70–150 mT, coupling
0–0.002 and two published astroid shapes), tested on the odd seeds (28 challenges, 15
informative).

| distance to the 2.5 nm MuMax3 response | all 28 | 15 informative |
| --- | ---: | ---: |
| fitted flatspin, island-specific thresholds | 48.1 % | 37.0 % |
| fitted flatspin, equal thresholds | 48.1 % | 37.0 % |
| predicting "nothing flips" | 26.5 % | 42.3 % |

- The fitted model is worse than the trivial guess overall and barely better on informative
  challenges; island-specific thresholds change nothing. The fit ends at the edge of the grid
  (threshold 140–150 mT), a sign that the model shape, not its parameters, is off.
- Example (seed 4100): MuMax3 keeps every horizontal island and flips a pattern of vertical
  ones; flatspin flips every horizontal island. A field at about 12° from the long axis with
  85 mT reverses an island in flatspin's published astroid but not in MuMax3 at 0 K.
- **This is not a bound on attackers.** It shows only that the published astroid parameters do
  not transfer to this protocol. Follow-up with the measured astroid: result 15.
- flatspin 2.6 needs about 1 s per response here (about 170 single flips, each step
  re-evaluating all switching energies in Python); a dedicated implementation would be orders
  of magnitude faster, so the step count, not this time, is the attacker's cost.

**14. Near-diagonal challenges are much less reproducible; masking unstable islands helps**
(`results/mumax-modal-stats-diagonal-80-90mT.jsonl`, analysis
`results/mumax-modal-stats-diagonal-analysis.json` and `…-masking.json`, scripts
`scripts/stats_analyse.py`, `scripts/mask_analyse.py`; Modal L4, 2.5 nm, quasi-static,
7 December 2026, 10.75 $). 30 challenges, each of 8 pulses at 80–90 mT with the field within
15° of a diagonal (like the experiments, which drive both sublattices near 45°). Per challenge:
sample 1, two repeats of sample 1 with field jitter (amplitude 1 mT, angle 0.5° per pulse), and
samples 2–6 (15 sample pairs).

| | all 30 | 26 informative |
| --- | ---: | ---: |
| intra-distance (reference vs jittered repeat), mean | 11.1 % [8.0, 14.3] | 10.7 % [7.4, 14.0] |
| intra-distance, worst single repeat | 42.5 % | 42.5 % |
| inter-distance, mean over 15 sample pairs | 25.0 % [21.3, 28.6] | 26.7 % [23.2, 30.5] |
| challenges where both repeats are closer than the closest of all 15 sample pairs | 13 % | 12 % |
| challenges where both repeats are closer to the reference than every other sample is (Review, A4) | 23 % | 19 % |

- **Intra-distance is about three times that of results 11 and 12** (3.3–3.8 % with uniformly
  random field angles). The intra-distance is bimodal: in 15 of 26 informative challenges one
  repeat is identical, while others differ by 20–40 %. Fields near 45° sit near the array's
  coercive field, where a small change of angle decides an avalanche; Gilbert et al. 2015 saw
  the same in experiment (states do not repeat near the coercive field). (The comparison with
  results 11 and 12 and the role of the challenge class are withdrawn by result 16.)
- The share of '-' over all bits is 31 %; 41 % of the island positions show the same value in
  all 6 samples of a challenge. A per-bit entropy estimate from 6 samples (0.48 bit) is crude
  and only an indication.
- **Without masking, no key:** 40 × (0.48 − h₂(0.107)) ≈ −0.5 bit per response, i.e. the
  error correction would consume all the entropy (a sketch, not a bound).
- **Dark-bit masking with a held-out repeat:** enrolment measures a challenge twice and keeps
  only islands that agree; the third measurement checks it (all three rotations, 78 cases).
  On average 35.5 of 40 islands are kept; the held-out error is 6.5 % mean, 0 % median (0 in
  54 % of cases); the inter-distance on the kept islands is 21.3 %; the error is below that
  inter-distance in 91 % of cases. Masking is the standard remedy in PUFs and works here, but
  the tail (a few challenges with large error) remains.
- ~~Consequence: the challenge class matters more than expected.~~ **Withdrawn by result 16:**
  random-angle challenges measured the same way are no more reproducible (12.3 % intra).

**15. With the measured astroid, the point-dipole model is still further off than another
sample** (`results/mumax-single-island-astroid-2.5nm.jsonl`, `…-astroid-fit.json`,
`results/flatspin-vs-mumax-fitted-astroid.json`; scripts `scripts/astroid.py`,
`scripts/astroid_fit.py`, `scripts/fs_attack_fitted.py`; local RTX 2060 and CPU,
7 December 2026). One isolated island, 2.5 nm, 0 K, field raised in 1 mT steps with `Relax()`
at angles 2.5–80° to the long axis against the magnetisation.

| angle | 2.5° | 10° | 20° | 30° | 45° | 60° | 70° | 80° |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MuMax3 switching field (mT) | 156 | 132 | 116 | 108 | 101 | 105 | 114 | 133 |
| flatspin published astroid (mT) | 76 | 73 | 71 | 70 | 73 | 82 | 93 | 113 |

- The published astroid (h_k 0.186 T, b 0.41, β 1.5, γ 3.9) switches at about half the field
  near the long axis. That explains result 13. At exactly 0° the island does not reverse up to
  200 mT at 0 K (no torque on a symmetric state); this point is left out.
- flatspin's generalised Stoner-Wohlfarth form fits the MuMax3 curve to 0.6 % (rms of the log):
  parallel 167 mT, perpendicular 195 mT, β 2.11, γ 3.44 (fit on 2.5–80°, used for the attack).
  The run finished later with 85° (151 mT) and 90° (no reversal up to 200 mT, field
  transverse). Refitting with 85° gives parallel 166 mT, perpendicular 205 mT, β 2.04, γ 3.81,
  same rms (`…-astroid-fit-with-85deg.json`). The shape near 45°, where the challenges act,
  hardly moves; the attack was not rerun.
- **The isolated island needs at least 101 mT, yet in the array islands flip at 80–90 mT.**
  The neighbours supply the difference.
- Attack with the fitted astroid (same split as result 13; threshold 150–240 mT, coupling
  0–0.003 T, point-dipole estimate about 0.0011 T):

| distance to the 2.5 nm MuMax3 response | all 28 | 15 informative |
| --- | ---: | ---: |
| fitted astroid, island-specific thresholds | 19.6 % | 32.3 % |
| fitted astroid, equal thresholds | 18.7 % | 34.3 % |
| published astroid (result 13) | 48.1 % | 37.0 % |
| predicting "nothing flips" | 26.5 % | 42.3 % |
| for comparison: another sample (result 12) | 20.2 % | |
| for comparison: intra-distance (result 12) | 3.8 % | |

**Review, A5:** the two comparison rows come from result 12, that is from 10 other challenges
at 80–90 mT, and the 3.8 % is corrected by result 16. On the test challenges themselves (other
samples exist there only at 5 nm) another sample differs by 20.4 % over all 28 and by 28.2 %
over the 15 informative ones; a jittered repeat differs by 6.2 % and 11.1 %. On informative
challenges the fitted model (32.3 %) is therefore about as far off as another sample (about
28 %), not clearly further; with 15 challenges the difference is inside the scatter.

- The right astroid removes most of the gross error. On informative challenges the model is
  still 32 % off, which is further than another sample (about as far, see the note above). The
  best coupling is 0, at the edge of
  the grid: point-dipole coupling does not improve the prediction at 300 nm spacing. The
  flatspin paper reports the same; agreement degrades below about 450 nm.
- **Again not a bound on attackers.** A model that captures the near-field interaction
  (micromagnetic, or a surrogate trained on many CRPs) is the real test; that is the learning
  curve of next step 6. For SIMPL this means the attacker's cheap model is not flatspin as
  published. The question becomes the cost of the cheapest model that reaches the
  intra-distance.

**16. The intra-distance is about 10 % for both challenge classes; authentication needs about
16 challenges** (`results/mumax-modal-stats-random-80-90mT.jsonl`, `…-random-analysis.json`,
`…-random-masking.json`, `results/authentication-rates-pooled.json`; script
`scripts/auth_estimate.py`; Modal L4, 2.5 nm, 7 December 2026, 3.33 $). Same set-up as result
14 with uniformly random field angles (the class of results 11 and 12), 12 challenges, 8 of them
informative.

| informative challenges | random angles (8) | near-diagonal (26, result 14) |
| --- | ---: | ---: |
| intra-distance, mean | 12.3 % [6.2, 19.4] | 10.7 % [7.4, 14.0] |
| inter-distance, mean | 29.9 % [21.0, 39.2] | 26.7 % [23.2, 30.5] |
| held-out error after masking | 6.4 % (median 1.2 %) | 6.5 % (median 0 %) |
| inter-distance on kept islands | 24.4 % | 21.3 % |

- **Correction of results 11 and 12:** their intra-distance of 3.3–3.8 % is too optimistic.
  It came from one jitter draw per challenge on 10–15 challenges, partly pre-selected as
  informative. Over 34 informative challenges with two jitter draws each, the intra-distance
  without masking is 9.6 % (first draw) and 12.6 % (second draw). The inter-distance (about
  22–27 %) stands. The challenge class is not the cause (withdraws the consequence drawn in
  result 14).
- **Authentication with masking** (pooled 34 informative challenges; enrolment = two
  measurements, only agreeing islands kept; genuine = third measurement; impostor = one of
  samples 2–6 throughout; k challenges summed, best threshold):

| challenges k | genuine | impostor | threshold | false reject | false accept |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8.3 % | 22.5 % | 5.5 % | 39 % | 9 % |
| 4 | 8.2 % | 22.5 % | 14 % | 13 % | 12 % |
| 8 | 8.2 % | 22.4 % | 14.5 % | 3.3 % | 6.6 % |
| 16 | 8.2 % | 22.4 % | 13.5 % | 0.2 % | 0.5 % |

- The rates fall quickly with k: about 16 challenges (16 × 8 pulses) separate the genuine
  sample from another one at the 0.5 % level. Only 5 impostor samples and 34 challenges are
  behind this (at k = 16 the draws overlap heavily); rates below 0.1 % cannot be measured from
  this data, and real targets (10⁻⁶) need more samples or a model of the distributions.
  **Review, C5:** the 0.5 % comes from drawing 16 of only 34 challenges without replacement.
  Drawn with replacement, the rates at k = 16 are a few percent (false reject 1.9 %, false
  accept 2.6 %) and about 0.4 % at k = 32. A later run with 13 other samples on 10 of the
  challenges is in `results/authentication-rates-13-impostors.json` (script
  `scripts/auth_imp.py`, data `results/mumax-modal-impostors-80-90mT.jsonl`; Modal L4, 2.5 nm,
  3.24 $; total Modal spend in December 2026: 26.73 $); it is described in
  [REPORT.md](REPORT.md), section 4.4, with its caveats (Review, C6).
- **Key:** a crude sketch with masking gives 35.5 × (0.5 − h₂(0.065)) ≈ 5 bits per challenge
  (per-bit entropy from 6 samples, correlations ignored, so an upper estimate). A 128-bit key
  would need on the order of 25 or more challenges, if they are independent, which is not yet
  shown. Authentication is the realistic use of a 40-island array; a key needs larger arrays.
  **Review, C8:** with the measured entropy of the kept islands the sketch gives 3.7 to 4.6
  bits per challenge, and between 0.2 and 7.4 bits depending on which measurement is held
  out. It is not a bound in either direction.

## Where this leaves the two models (7 December 2026, after result 11)

**Private model (strong PUF, CRPs from enrolment kept secret): works in simulation.**
- Inter-distance (about 22 % at 80–90 mT) is well above intra-distance, so a verifier holding
  enrolment CRPs tells the genuine sample from another one. **Corrected by result 16:** the
  intra-distance is about 10 %, not 3 %; with dark-bit masking it is about 6.5 %, and about
  16 challenges reach false-reject and false-accept rates near 0.5 % (a few percent when the
  challenges are drawn with replacement; Review, C5).
- The model-error result hardly hurts here: an attacker would need a 1 %-accurate model of
  this particular sample, i.e. the sample in hand and every island characterised. Without it,
  the generic model is as far off as another sample. (Measured for the point-dipole model in
  results 13 and 15: 34.3 % with equal thresholds against about 28 % for another sample on the
  same informative challenges; Review, A5.)
- Uses: authentication of an object (anti-counterfeiting) and, through a fuzzy extractor with
  helper data, a key. Limits: 40 islands, about 20 % between samples and no fully stable bit
  give few secure key bits; larger arrays are needed (the uniqueness run, next steps 3a,
  estimates how many). (Results 14 and 16 gave distances and masking, not an array size;
  Review, B3.)
- Not new as a product: SRAM PUFs and secure elements (also with certified ML-DSA) already
  do this, and NFC chips cover anti-counterfeiting at €2–3 (literature search 5).

**Public model (SIMPL): open, and the question is time only.**
- With a public description the attacker has an accurate model anyway. SIMPL never relied on
  models being inaccurate; its only protection is that the physical answer comes faster than
  any (parallel) simulation, t_Pred ≥ 2·t_Lat + k·t_Meas (literature search 3). An earlier
  summary in this session said SIMPL fails at the model error as well; that was wrong.
- The model-error result is good news for the verifier: the public description need not be
  perfect for genuine samples to pass.
- The time gap is inverted with a magnetic force microscope (minutes). Faster readouts
  (literature search 2, section 5, re-checked 7 December): magnetoresistance distinguishes
  *global* ASI states (Hu et al. 2023, abstract); anomalous Hall readout of perpendicular Co/Pt
  magnets gives a fast global signal, and per-island readout of 25 magnets is so far only a
  COMSOL proposal (Kurenkov et al., arXiv:2408.12182). No experiment reads individual in-plane
  islands electrically and fast. A fast per-island readout is therefore still an open
  engineering question, and it may require perpendicular magnets instead of our ellipses.
- With an electrical readout in milliseconds, three questions decide SIMPL:
  1. the device's total time (quasi-static fields plus readout);
  2. the attacker's cheapest simulation that is still accurate enough: the micromagnetic one
     takes about 18 s per response on an L4, but a point-dipole model (flatspin) is orders of
     magnitude faster (18 s is the 5 nm mesh; the converged 2.5 nm mesh takes 140–195 s, and
     flatspin took 0.4–1.1 s on a CPU in results 13 and 15; Review, A7);
  3. whether that cheap model is accurate enough. Result 11 suggests approximate models may
     pass, which would force large arrays where even the cheap model on many GPUs is slower
     than the device; result 5 (a small readout subset is enough) helps there. (Tested for
     the point-dipole model in results 13 and 15: it does not pass.)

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
- Point dipoles are a simplification of real islands. The micromagnetic check (third round)
  covers 40 islands at 0 K with a mesh that is not yet converged. (Since result 12 the mesh
  is converged in the plane at 2.5 nm; the thickness is still one cell, Review, D2.)

## Next steps

In order. Items 1 to 5 are needed before a first draft. Literature notes are in `literature/`.

1. **Pulse regime** (done, results 10 and 11). 5 ns pulses are still dynamic; the quasi-static
   protocol gives a fingerprint (intra about 3 %, inter about 22 % at 80–90 mT; the
   intra-distance is corrected to about 10 % by result 16) but no window
   between intra-distance and a 1 % model error. Later runs use the quasi-static protocol and
   challenges chosen near the switching threshold. Main line: none (maintainer, 7 December
   2026). Both models stay open. The study is published as groundwork that others can
   reproduce and build on; items 4 and 6 to 9 are open to anyone.
2. **Damping calibration** (result 9). Not needed in the quasi-static protocol, which does not
   depend on damping. Only relevant again if a fast (pulsed) readout is pursued.
3. **Mesh convergence** (done, result 12): 2.5 nm is converged; result 11 holds there (its intra-distance corrected by result 16).
3a. **Uniqueness with targeted challenges** (done, result 14): near-diagonal challenges give
   intra about 11 %, inter about 26 %; dark-bit masking brings the held-out error to 6.5 %.
   Random angles (result 16) are no better; authentication needs about 16 challenges (more
   when challenges are drawn with replacement; Review, C5).
   Next: more impostor samples (rates below 0.1 %), a model of the distance distributions,
   and a concrete code (repetition or BCH) for a key, written down with formulas and a script
   that recomputes every number. Modal budget left in December: about 3.27 $ (26.73 $ of 30 $ spent).
3b. **Cheap attacker model** (done for flatspin, results 13 and 15: 32 % off on informative challenges even with the measured astroid; SIMPL, question 2 and 3 above): the same samples and challenges in
   flatspin (point dipoles) against MuMax3. If flatspin stays within the intra-distance, the
   attacker has a fast model; measure its time per response against the device's.
3c. **Electrical readout papers** (done, literature search 2, section 5): global signals are
   fast; per-island electrical readout is not yet shown in experiment.
4. **A larger micromagnetic array** (8 x 8 cells, 144 islands), compared with the published
   clocking amplitudes for the same islands (75–76.5 mT).
5. **Both security models, side by side** (decided 7 December 2026). With a public description (SIMPL) an attacker
   can generate unlimited training pairs offline, so a challenge budget protects nothing and a
   key derived from responses is not secret: only time-bounded authentication remains, and the
   object must answer faster than any parallel simulation (t_Pred ≥ 2·t_Lat + k·t_Meas,
   Rührmair 2022). With a private description it is a strong PUF; then a Lockdown-style budget
   (Yu et al. 2016) applies and the learning curve of item 6 sets it.
6. **Attacker learning curve** (private model only): 1 000 to 50 000 pairs, tied to a target
   error rate, plus the reservoir-computing separability metrics (kernel quality,
   generalisation).
7. Avalanche reach: use published bounds (Chern et al. 2014) after converting our disorder,
   instead of a new study.
8. Realistic pulse lengths with thermal effects: kinetic Monte Carlo (Hotspice) rather than
   micromagnetics.
9. **Proofs instead of runs** (ideas, not started; no compute budget needed). (a) Is predicting
   the response of a designed array in the point-dipole model P-complete? The open part is a
   wire crossing in the plane, which the long-range dipolar coupling might allow; this would
   say the avalanche cannot be parallelised well (unless NC = P), which is what the public
   model needs, though only in the worst case and only asymptotically. Check the nanomagnetic
   logic literature first. (b) Hoeffding-type bounds on FRR and FAR as a function of the
   number of challenges, under stated independence assumptions (see the review, C5 and C7).
   Both could be machine-checked in Lean.
   (b) done 7 December 2026: [theory/frr_far.md](theory/frr_far.md). FRR and FAR are bounded by
   exp(-k KL) and exp(-2k m^2 (tau-p)^2) under stated assumptions (independent challenges, FAR per
   impostor sample). The bounds hold against every measured rate but are loose by one to three
   orders of magnitude, and with 34 challenges the estimated means leave no rigorous gap between
   genuine and impostor: no guaranteed challenge count follows from the data yet.
   (a) complete draft 9 December 2026: [theory/README.md](theory/README.md). P-completeness in
   the parallel-threshold (budrikis) switching model, for designed arrays with three island
   orientations, positions on a fixed lattice and a six-step field clock, by a logspace
   reduction from NAND circuit value, including a planar wire crossing. One independent review,
   findings addressed; not externally checked, not machine-checked, not claimed as proven. A Lean
   formalisation waits for outside feedback on the model.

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

# Artificial Spin Ice as a Physical Unclonable Function: a Micromagnetic Simulation Study

**Report, 7 December 2026.** Published in this repository only. This is a simulation study at
0 K. Nothing was built and nothing was measured in a laboratory. The report has not been
reviewed by a third party. The running log with every intermediate result and every correction
is [README.md](README.md). This report is its summary in the form of a preprint. A consistency
review that recomputed the numbers from the stored files is in
[review/consistency-2026-12-07.md](review/consistency-2026-12-07.md).

**Authorship.** Question, protocol and direction came from the maintainer of this repository.
The scripts, the runs, the analyses and the text were produced with Claude (Anthropic) in
Claude Code. arXiv does not accept an AI tool as an author, so the study is published in this
repository only, and the commit history is the record of who did what. The consistency review
was also produced with Claude, in a separate session. It is not an independent review.

## Abstract

We ask whether an artificial spin ice, a lattice of nanomagnets coupled by their stray fields,
can serve as a physical unclonable function (PUF, private model) or as a SIMPL system (public
model). The study is a simulation at 0 K. A challenge is a sequence of eight in-plane fields of
80–90 mT, applied quasi-statically. The response is the final direction of each of 40 permalloy
islands (ellipses of 220 × 80 × 25 nm, square ice, 300 nm spacing). Manufacturing spread enters
as a 5 % spread of the saturation magnetisation per island. In MuMax3 with 2.5 nm cells and on
34 informative challenges, the response of the reference sample differs from that of five other
samples in 24.5 % of the islands (95 % interval 21.4–27.7 %) and from its own repeat under
field jitter (1 mT, 0.5°) in 11.1 % (7.6–14.9 %). The repeat distance is zero for 21 of 68
repeats and 30 % or more for 9. Masking the islands on which two enrolment measurements
disagree lowers the error of a third measurement to 6.5 % on average, but 11 of 102 cases stay
at 20 % or more. With mismatches summed over 16 challenges, a threshold separates the reference
sample from the five others with error rates of 2–3 % when challenges are drawn with
replacement. The 0.2–0.5 % of an earlier estimate came from drawing 16 of only 34 challenges
without replacement. In a second run none of 13 other samples is accepted when all 10 of its
challenges are used, which bounds the false-accept rate only below 21 %. A point-dipole model
(flatspin) with a switching astroid fitted to the micromagnetic island is about as far from the
micromagnetic response as another sample is (32 % against 28 % on informative challenges). All
impostors are other samples that present their own response. No attack that learns from
challenge–response pairs was run on micromagnetic data. For the public model the time to read
single islands is open. In simulation the data support authentication with a 40-island array.
They do not support a cryptographic key.

## 1. Introduction

### 1.1 The question

A physical unclonable function (PUF) is a physical object that answers a challenge with a
response, and the response depends on manufacturing variation that nobody controls. Two
security models exist.

- **Private model (strong PUF).** At enrolment a verifier records challenge–response pairs
  (CRPs) of a sample and keeps them secret. Later the verifier sends a challenge to the prover,
  who holds the sample, and compares the response with the stored one. This needs three
  properties. Responses of one sample repeat (small intra-distance). Responses of different
  samples differ (large inter-distance). Nobody can predict a response without the sample (no
  accurate model).
- **Public model (SIMPL system, or public PUF; Rührmair 2009 [1]).** The description of the
  sample is public and anyone may simulate it. Security rests on time only: the sample answers
  faster than any simulation. The survey by Rührmair (2022) [3] gives the condition
  t_Pred ≥ 2·t_Lat + k·t_Meas and lets the adversary spread the simulation over k computers.
  Our notes record the inequality but not the definitions of its three times
  ([literature/03](literature/03-simpl-attacks-protocols.md)), so this report does not use it
  numerically.

An artificial spin ice is a lithographic array of single-domain nanomagnets ("islands") that
interact through their stray fields. Under an applied field the islands switch in avalanches.
Fabrication makes the switching field of each island differ by a few percent (section 1.2).
The idea tested here: the challenge is a sequence of in-plane fields, the response is the final
direction of every island, and the spread of the switching fields is the fingerprint.

The questions are: do responses repeat, do samples differ, can a cheap model predict a
response, and what would each security model need beyond that?

### 1.2 Related work

The notes in [`literature/`](literature/) are reports of automated searches made on 7 December
2026. They have not been re-checked by hand. Each source carries a mark there: VERIFIED (the
page was opened and the claim seen) or UNVERIFIED (search snippet only). The reference list in
section 9 repeats the marks. An UNVERIFIED statement is a lead, not a fact.

**SIMPL systems and public PUFs.** Rührmair [1] defines SIMPL systems: any digital simulation
must be detectably slower than the real system. A later paper [2] asks for a gap of a constant
factor (abstract VERIFIED, body UNVERIFIED). The survey [3] puts parallel simulation into the
adversary model, tolerates errors by relaxing the decision rule, and notes that CRPs
pre-simulated for the verifier create new secrets. Beckmann and Potkonjak [5] proposed the
first public PUF from XOR circuits (UNVERIFIED). Rührmair et al. [4] proposed electrical SIMPL
systems, among them cellular non-linear networks, which are coupled non-linear lattices like
the one studied here. Potkonjak and Goudar [6] name stability under supply noise, temperature
and ageing as the main open problem of public PUFs. Majzoobi and Koushanfar [7] built
time-bounded authentication on FPGAs in which the prover sends temperature and voltage readings
with the response; the self-reported reading is not treated as attacker-controlled. For SIMPL
candidates our notes found analytical estimates only, no hardware results
([literature/05](literature/05-purposes-and-alternatives.md), section C).

**Magnetic PUFs.** Kehayias et al. [8] use an array of micromagnets with random static
polarities, read by NV magnetometry. Zhang et al. [9] switch a 15 × 15 array of independent
CoFeB dots stochastically by current and report an inter-distance of 0.508. Finocchio et al.
[10] and Wang et al. [11] use SOT-MRAM cells, Huber and Bandyopadhyay [14] simulate defects in
STT-MRAM micromagnetically, and Spasojevic et al. [15] use magneto-ionic dots. Domain-wall
memory PUFs [12, 13] are the closest analogue in concept: a pulse challenge and pinning from
process variation, but in nanowires. None of these uses coupled islands with field challenges.
No published work was found that uses artificial spin ice, or any dipolar-coupled nanomagnet
array driven by field challenges, as a PUF or as a SIMPL system
([literature/01](literature/01-prior-art-magnetic-pufs.md)). The search has a gap: IACR ePrint
and IEEE Xplore full text and Google Scholar were not searched systematically.

**Artificial spin ice.** Gilbert et al. [16] studied permalloy islands of 220 × 80 × 25 nm at
360 nm spacing. A Gaussian coercivity spread of 5 % of the mean fits their reversal curve. With
the field at 45° ± 0.5° the array coercivity is about 65 mT. Just above the coercive field
several training loops are needed before a state repeats, and the overlap between loops stays
below 1; the authors attribute this to the ±0.5° alignment. Bingham et al. [18] find a random
field of about 4.5 % of the switching field (the percentage is arithmetic in our notes).
Budrikis et al. [17] give a Gaussian switching-field disorder model. Kohli et al. [19] report
an edge roughness of 4.3 nm and need the real island shapes to get the angular dependence of
the coercive field. Chern et al. [20] give avalanche statistics and a critical disorder for
square ice. Jensen et al. [23] drive arrays of stadium-shaped islands of the same size with
clock fields of 62–76.5 mT in experiment and simulation. Reservoir computing with spin ice
[24, 25] also uses field protocols as input. No source in our notes quantifies how differently
two nominally identical arrays respond
([literature/04](literature/04-asi-computing-and-methods.md)). For computing that difference is
noise. Here it is the signal.

**Simulation methods.** flatspin [26] is a GPU point-dipole simulator with a generalised
Stoner–Wohlfarth switching astroid. Its authors report that agreement with MuMax3 degrades
below about 450 nm spacing. Paterson et al. [27] find that point-dipole models reverse square
ice in 2–5 cascades where MuMax3 needs 10–14. Hotspice [28] is a kinetic Monte Carlo code with
a dumbbell model that corrects point-dipole errors. The MuMax3 paper [29] recommends cells of
0.25–0.5 exchange lengths, about 1.3–2.5 nm for permalloy. No mesh-convergence study for
artificial spin ice was found.

**Modelling attacks and error correction.** Strong PUFs fall to models that learn from CRPs
[33, 35]. Linear optical PUFs are learnable, and non-linear structures are required [41].
Charlot et al. [42] capture the chaotic transient of a hybrid Boolean network (N = 256,
inter-distance 0.40, intra-distance 0.05), which is close in spirit to a response taken from a
non-linear dynamical system. Becker [34] shows that repeated noisy readings reveal how close a
response bit is to its decision boundary (UNVERIFIED). Yu et al. [36] limit the number of CRPs
an attacker can collect with a lockdown protocol. Fuzzy extractors [37] derive a stable key
from a noisy response with public helper data. Helper data can leak [38] (UNVERIFIED), and
enrolling the same source several times needs reusable constructions [39, 40].

**Readout.** Magnetic force microscopy images every island at remanence, and XMCD-PEEM has
imaged 5 100 magnets ([literature/02](literature/02-measured-parameters.md), section 5). Our
notes found no acquisition times. Hu et al. [30] distinguish global spin-ice states by
magnetoresistance. Kurenkov et al. [31] read perpendicular Co/Pt magnets by the anomalous Hall
effect; reading 25 individual states is a COMSOL simulation there, not an experiment. Vanstone
et al. [32] read population-level information from ferromagnetic-resonance spectra. That NV
imaging [8] reads up to 10⁴ micromagnets in a few seconds is an UNVERIFIED snippet. No
experiment was found that reads individual in-plane islands electrically and fast.

**Existing products.** A secure element with ML-DSA validated under NIST CAVP exists
(ST33K1M5, certificate A8937, VERIFIED). NFC tags authenticate objects at about €2.31 per tag
(NXP NTAG 424 DNA, VERIFIED). SRAM PUFs as key storage are commercial (UNVERIFIED). A spin-ice
PUF in the private model would therefore not be new as a product. Verification without a
trusted manufacturer or a secret database is the one use that nothing deployed covers
([literature/05](literature/05-purposes-and-alternatives.md)).

A further note,
[`literature/pq-lattice-attack-2026-12.md`](literature/pq-lattice-attack-2026-12.md), records
news reports on a lattice-cryptanalysis result. It rests on news pages, not on the primary
papers. Nothing in this report depends on it.

### 1.3 Scope and conventions

- **What is reported.** Section 3 summarises the earlier rounds (point-dipole model, short
  pulses) and why the protocol became micromagnetic and quasi-static. Section 4 gives the
  results for that protocol. Section 5 holds the interpretations; sections 3 and 4 hold none.
- **"Measurement"** always means one simulation run. A **sample** is one simulated array with
  its own disorder. Sample 1 is the reference sample throughout.
- **Distances** are fractions of islands that differ, in percent of 40 islands or of the
  islands that a mask keeps.
- **Sources.** Every quantitative statement names its source. A file name in `code` type is a
  file in this repository. **RC** `key` is a key in
  [`review/recompute-2026-12-07.json`](review/recompute-2026-12-07.json), which
  `review/recompute.py` writes from the files in `results/` (section 8).
- **Intervals** in square brackets are 95 % bootstrap intervals that resample challenges.

## 2. Model and protocol

### 2.1 The simulated sample

| quantity | value |
| --- | --- |
| simulator | MuMax3 3.12 [29] on a GPU, 0 K |
| lattice | closed square ice of 4 × 4 cells: 40 islands, 20 horizontal and 20 vertical, 16 of them on the outer edge |
| island | ellipse, 220 × 80 nm, 25 nm thick |
| lattice spacing | 300 nm |
| material | permalloy: Msat 860 kA/m, exchange stiffness 13 pJ/m |
| disorder | Msat of island i in sample s is 860 kA/m × (1 + 0.05·g), g standard normal, seeded by s |
| mesh | cells of 2.5 × 2.5 × 25 nm (608 × 608 × 1); 5 nm in the plane in the earlier runs |

Source: [`scripts/mm_asi.py`](scripts/mm_asi.py) (lines 18–19 and 39–53). The experiments are
in [`scripts/mm_exp.py`](scripts/mm_exp.py), the cloud runs in [`scripts/cloud/`](scripts/cloud/).

- The exchange length √(2A / μ₀Msat²) is 5.3 nm for these values, so a 2.5 nm cell is 0.47
  exchange lengths. That is inside the 0.25–0.5 recommended in [29]. The thickness is one cell.
- The material values are the literature values used in [19]. Our notes suggest that an
  effective Msat of 790–830 kA/m or lower would be safer
  ([literature/02](literature/02-measured-parameters.md), last section).
- The 5 % spread matches two fits for islands of this size: 5 % in [16], and 5 % assumed and
  4 % fitted in [23]. Here the spread is put on Msat. For an island whose anisotropy comes from
  its shape the switching field scales with Msat, so the switching fields should spread by
  about 5 % as well; this was not computed separately. The notes say that the real spread
  behaves like edge-shape disorder.
- The disorder is the only difference between samples.

### 2.2 Challenge, response and protocol

A **challenge** is a list of 8 in-plane fields, each with an amplitude and an angle, generated
from an integer seed.

- Amplitude: uniform in a band, 80–90 mT in the main runs.
- Angle, two classes. *Random-angle*: uniform on the full circle (`scripts/mm_asi.py:86-88`).
  *Near-diagonal*: within ±15° of one of the four diagonals
  (`scripts/cloud/modal_next.py:51-56`), because the experiments apply fields near 45° [16].

The **protocol** for one challenge (`scripts/mm_asi.py:52-66`):

1. Reset. Every island starts magnetised along its long axis in the positive direction. The
   reset is assumed to be perfect.
2. For each of the 8 fields: set the field to its full value, minimise the energy (`Relax()`),
   set the field to zero, minimise again.
3. Read. The **response** is the sign of each island's mean magnetisation along its long axis:
   40 bits, '+' for an island that kept its direction and '−' for one that reversed
   ("flipped").

"Quasi-static" in this report means exactly this: a field step followed by an energy
minimisation. There is no ramp and no precession, so the damping constant has no effect.

A **repeat** is the same sample and challenge with field jitter: every amplitude changed by a
normal deviate of 1 mT and every angle by one of 0.5°. The 0.5° is the alignment tolerance of
[16]. The 1 mT has no source in our notes.

A **parameter error** ("1 % model error" in the log) is the reference sample with every Msat
multiplied by 1 + 0.01·g′, g′ standard normal.

An **informative challenge** is one whose reference response flips between 10 % and 90 % of
the islands. The log uses three variants of this rule (review, C3). Results 10 and 11 also
exclude plain saturation (exactly one sublattice reversed) and test the 5 nm response. Results
13 and 15 test the 2.5 nm response without the saturation rule. Results 14 and 16 and section
4.4 test the 2.5 nm reference; none of their informative challenges is plain saturation.

### 2.3 Terms

The log grew its own words in the first rounds. This report uses the usual PUF terms.

| term in the log | term in this report | meaning |
| --- | --- | --- |
| answer | response | the 40 island directions after a challenge |
| challenge/answer pair | challenge–response pair (CRP) | a challenge with the response of one sample |
| object, device, chip, key (the thing) | sample | one array with its own disorder; the prover holds it, the verifier checks it |
| warmth (results 1–6) | thermal intra-distance | the same sample with another realisation of thermal noise (flatspin only) |
| field jitter (results 11–16) | intra-distance | the same sample, the challenge repeated with field jitter |
| other sample | inter-distance | another sample, the same challenge; reference against the others unless stated |
| 1 % model error | parameter error | the right model with every Msat or threshold off by 1 % |
| cheap model (results 13, 15) | model of another class | a point-dipole model in place of the micromagnetic one |
| useful, informative | informative challenge | see section 2.2 |
| mask, dark-bit masking | helper data | per CRP, the 40-bit list of islands kept at enrolment |
| key sketch | code-offset secure sketch | one half of a fuzzy extractor [37] |
| signature | identification, authentication | a SIMPL system gives time-bounded identification, not a signature |
| false accept | false accept of a zero-effort impostor | another sample of the design that presents its own response |

Authentication and key generation are separate uses. Authentication decides whether a
presented sample is the enrolled one, and it tolerates errors through a threshold. Key
generation must reproduce every bit of a secret, so it needs error correction with helper
data. This report gives numbers for the first and a rough sketch for the second. Nothing here
encrypts data.

### 2.4 Statistical methods

- **Bootstrap.** Percentile intervals, 95 %, from resampling challenges; the repeats of one
  challenge stay together. The log resampled single repeats for the intra-distance, which
  treats the two repeats of a challenge as independent. The intervals here are a little wider.
- **Masking with a held-out measurement.** Each challenge has three measurements of the
  reference sample: the reference and two repeats. Two of them form the enrolment and define
  the mask (the islands on which they agree). The third is the test. All three rotations are
  used, so there are 3 cases per challenge.
- **Authentication rates.** For k challenges the mismatches on the kept islands are summed and
  divided by the number of kept islands. The attempt is accepted if this fraction is at or
  below a threshold. The false-reject rate (FRR) is the share of genuine attempts above the
  threshold, the false-accept rate (FAR) the share of impostor attempts at or below it. The
  threshold is the value on a 0.5 % grid that minimises (FRR + FAR)/2 on the same draws, unless
  stated. The stored files use 20 000 random draws of k challenges without replacement. RC
  adds draws with replacement (200 000), exact enumeration of all subsets where that is
  possible, and thresholds chosen on other data than they are tested on.
- **Zero events.** With 0 events in n independent trials the 95 % upper bound on the rate is
  1 − 0.05^(1/n).
- **Entropy.** Plug-in binary entropy per island position over the six samples of a challenge,
  averaged. With six samples this estimator is biased low: a fair bit gives 0.865 on average
  (RC `masking.entropy`).
- **Independent bits.** p(1 − p) divided by the variance of the fractional inter-distance,
  where p is its mean, gives the number of independent bits that would have the same spread.
- **Tests.** Mann–Whitney, Fisher's exact test, permutation tests, and an F test in the
  two-way layout of challenge × sample. They are used to describe, not to decide.

## 3. Preliminary studies and the path to the protocol

This section summarises results 1–10 of the log. They did not use the final protocol. They are
reported because they explain why the final protocol is micromagnetic and quasi-static.

### 3.1 Point-dipole round (results 1–6)

Set-up: flatspin 2.6 [26] with its default switching astroid, square ice with closed edges, a
switching-field spread of 5 %, 300 K. A challenge was 8 field pulses with a random angle and an
amplitude from a band, each followed by zero field. Three distances to a reference response of
one sample were computed: the same sample with other thermal noise, the same sample with every
threshold off by 1 %, and another sample.

**A field window (result 1).** At 75–80 mT a 1 % threshold error moves the response about four
times as far as thermal noise does.

| magnets | band | thermal repeat | 1 % threshold error | other sample | error / thermal |
| ---: | --- | ---: | ---: | ---: | ---: |
| 840 | 75–80 mT | 4.6 % | 17.0 % | 38.1 % | 3.7 |
| 1 860 | 75–80 mT | 3.6 % | 16.5 % | 38.1 % | 4.5 |
| 5 100 | 75–80 mT | 4.5 % | 16.7 % | 38.0 % | 3.8 |

Source: `results/gpu-sweep.jsonl` (10 challenges, 5 thermal repeats each); RC
`flatspin_round.result1_model_error_over_thermal`.

**Simulation time (result 2).** One response took 0.16 s for 220 magnets, 0.9 s for 1 860,
3.2 s for 5 100 and 44 s for 20 200 on an RTX 2060 (`results/gpu-bench.jsonl`). flatspin flips
one magnet per step and needs 1.1–1.2 steps per magnet. Time grows with the number of magnets
with an exponent of 1.24 over the whole range. The exponent rises from 0.6 between the two
smallest arrays to 2.2 between the two largest (RC `flatspin_round.result2_time_exponent`). The
log's "about with the square" holds only for the largest arrays.

**The update rule matters (result 4).** flatspin flips the magnet furthest past its threshold
first. Flipping a random candidate first changes the final state by 21.5 % on average (8.8 % to
40.0 %). Flipping all candidates at once changes it by 21.8 % (`results/order-840.jsonl`, 840
magnets, 10 challenges, 0 K; RC `flatspin_round.result4_update_rule`). That is more than the
effect of a 1 % threshold error. A flip-rule model therefore cannot say what a real array,
whose dynamics fix the order, would answer. This is the reason for the micromagnetic rounds.

**Reading a subset (result 5).** With 16, 64, 256 or all 840 magnets read, the mean distances
stay the same: thermal repeat 3.8–4.1 %, threshold error 15.0 %, other sample 34.3–35.0 %. Only
their spread grows (`results/readout-subset-840.json`, 30 challenges).

**Learned models (results 3 and 6).** A two-layer network trained on up to 1 600 CRPs of an
840-magnet sample was no better than guessing the most common state of each magnet: 38.3 %
against 38.2 % (`results/surrogate-840.json`, stored as 0.3834 and 0.3815; RC
`flatspin_round.result3_first_network`). A larger network (two layers of 512 units) was tested
on 1 000 held-out challenges against the sample at 300 K:

| trained on | 1 000 CRPs | 3 000 CRPs | 7 000 CRPs |
| --- | ---: | ---: | ---: |
| the attacker's own 0 K simulation | 37.4 % | 29.4 % | 27.6 % |
| responses of the sample at 300 K | 37.1 % | 28.0 % | 26.8 % |

Reference points in the same file: majority guess 37.4 %, the exact 0 K model 18.9 %. The
thermal repeat is about 4 % (result 5). Source: `results/surrogate-840-8000.json`; RC
`flatspin_round.result6_second_network`. The error was still falling with more data.

Two things carry over from this round. A learned model improves with the number of CRPs, so a
PUF in the private model needs a challenge budget. And the exact 0 K model is 18.9 % away from
the sample at 300 K. That number comes from flatspin's thermal model, a random field without
physical time [26]. No thermal micromagnetic run exists (section 6).

A later finding qualifies this round. flatspin's default astroid has its lowest switching field
at 75.7 mT (RC `astroid.parameter_sets`), so the window at 75–80 mT sits just above it. The
default astroid is of the type that fits stadium-shaped islands, not the ellipses simulated in
the later rounds (section 4.5).

### 3.2 Short pulses in the micromagnetic model (results 7–9)

Set-up: MuMax3 3.12, the 40-island array of section 2.1 with 5 nm cells, damping 0.02, 8 pulses
of 0.5 ns with 0.5 ns of zero field after each, then a relaxation, 0 K.

**Window (result 7).** With 4 challenges per band, only the 70–80 mT band showed a dependence
on the sample: 39 % of the islands switched, another sample differed by 31 % and a 1 % Msat
error by 15 %. At 80–110 mT every sample gave nearly the same response (other sample 2–6 %).
Source: `results/mumax-window-4x4.jsonl`.

**Nuisance parameters (result 8).** 20 challenges at 70–80 mT. On 10 of them fewer than 10 % of
the islands switched; these were left out. Mean distance to the reference over the other 10:

| change | mean distance |
| --- | ---: |
| 1 % Msat error (3 seeds) | 11.6 % |
| other sample (3) | 30.3 % |
| damping 0.01 instead of 0.02 | 24.7 % |
| 4 nm instead of 5 nm cells | 15.5 % |
| 1 ns instead of 0.5 ns pulses | 22.7 % |

Source: `results/mumax-nuisance-4x4-70-80mT.jsonl`; RC `pulsed_rounds.result8`. With 0.5 ns
pulses the damping constant moves the response almost as far as another sample does. The mesh
was not converged.

**Calibrating the damping (result 9).** The sample had damping 0.013 and a verifier tried five
values. On 4 test challenges the distance between sample and verifier fell from 11.3 % (nominal
0.020) to 5.6 % (calibrated, 0.0125). But a model with a 1 % Msat error that may name the best
damping for each response reached 4.4 %, below the honest 5.6 %. Source:
`results/mumax-calib-0.5ns-analysis.json` (8 useful challenges, 4 for calibration and 4 for the
test; the run was stopped early). A parameter that the prover may report with each response
therefore helps an attacker. This is the gap that [7] leaves open.

**What experiments do.** Measured permalloy damping is about 0.006–0.011, not 0.02 [21, 22].
Every spin-ice experiment in our notes applies quasi-static fields and images at zero field
([literature/02](literature/02-measured-parameters.md)). The 0.5 ns regime is not what a real
array would see.

### 3.3 Longer pulses and the quasi-static protocol (result 10)

20 challenges at 70–80 mT with pulses of 5 ns, 1 ns of zero field and damping 0.008. 17 are
informative.

| change | mean distance to the reference (17 challenges) |
| --- | ---: |
| damping 0.016 instead of 0.008 | 14.3 % |
| 1 % Msat error (2 seeds) | 11.3 % and 10.9 % |
| other sample (2) | 26.8 % and 29.1 % |
| quasi-static protocol at the same fields | 46.0 % |

Source: `results/mumax-modal-scan-regime-5ns.jsonl`,
`results/mumax-modal-regime-5ns-analysis.json`; RC `pulsed_rounds.result10`.

- Doubling the damping still moves the response as far as a 1 % Msat error does.
- At 70–80 mT the quasi-static protocol flips no island in 18 of the 20 challenges and one
  island in the other two. The 5 ns pulses flip 46.3 % of the islands. Switching under 5 ns
  pulses is driven by the dynamics, not by the static field.
- A quasi-static scan from 80 to 160 mT (4 challenges per 10 mT band, one sample) gives mixed
  states at 80–100 mT. Plain saturation appears in 0, 1 and 2 of the 4 challenges at 80–90,
  90–100 and 100–110 mT, and in all 4 from 110 mT on. A quasi-static run at 55–65 mT flipped
  nothing in 7 challenges (`results/mumax-modal-qs-55-65mT-empty.jsonl`).

**Why the protocol is quasi-static.** There are three reasons. Short pulses make the response
depend on the damping constant, which is not known exactly for a given film and which helps an
attacker if it is left open (results 8–10). The experiments on these arrays are quasi-static.
And at equal mesh the quasi-static response was the cheapest to simulate: 10.5 s against 73.6 s
for 5 ns pulses on an L4 GPU with 5 nm cells (`results/mumax-cloud-l4-bench.jsonl`). The price
is named in section 6: the protocol is a field step followed by an energy minimisation, not a
slow ramp with real dynamics.

## 4. Results

All results in this section use the quasi-static protocol of section 2.2 at 0 K.

### 4.1 Field band and mesh (results 11 and 12)

**Band.** 60 random-angle challenges, 15 in each of the bands 75–85, 80–90, 85–95 and
90–100 mT, were simulated with 5 nm cells. 36 are informative and 40 % are not: nothing flips,
or the response is plain saturation (`results/mumax-modal-qs-75-100mT.jsonl`; RC `result11`).
The log chose 80–90 mT for all later runs because the repeat distance at 5 nm was lowest there:
3.0 % and 3.5 % on 10 challenges, against 7–19 % in the other three bands
(`results/mumax-modal-qs-75-100mT-analysis.json`). Section 4.2 shows that the low value did not
hold up.

**Mesh.** The 10 informative challenges of the 80–90 mT band were repeated at other cell sizes.

| cell size in the plane | distance to the 2.5 nm response | median time per response (L4) |
| ---: | ---: | ---: |
| 5 nm | 8.25 % | 18 s |
| 4 nm | 3.0 % | 24 s |
| 3 nm | 11.5 % | 58 s |
| 2.5 nm | – | 142 s |
| 2 nm | 2.75 % | 342 s |

Source: `results/mumax-modal-mesh-80-90mT.jsonl`; for 5 nm, 4 nm and 2.5 nm
`results/mumax-modal-qs-75-100mT.jsonl`; RC `result12`, `result11.seconds_per_response_median`.

- 2 nm and 2.5 nm give the same response in 6 of the 10 challenges. Three differ in one
  island. One (seed 4113) differs in 8 islands; it also has the largest repeat distance
  (27.5 %).
- Convergence is not monotonic: 3 nm is further from 2.5 nm than 4 nm is.
- Over all 36 informative challenges of the band run, the 4 nm and the 2.5 nm responses differ
  by 5.7 % (`results/mumax-modal-qs-75-100mT-symmetric.json`), and the 5 nm and the 2.5 nm
  responses by 9.9 % (`results/mumax-modal-qs-75-100mT-analysis.json`).
- The band moves with the mesh. Two of the 10 challenges flip nothing at 2.5 nm although they
  did at 5 nm.

2.5 nm cells are used from here on. "Converged" refers to the cell size in the plane only.

### 4.2 Intra- and inter-distance (results 14 and 16)

Two runs at 2.5 nm and 80–90 mT give eight responses per challenge: the reference (sample 1 at
the nominal fields), two repeats of sample 1 with field jitter, and samples 2–6 at the nominal
fields. One run has 30 near-diagonal challenges, the other 12 random-angle challenges. 26 and 8
of them are informative.

| informative challenges | near-diagonal (26) | random-angle (8) | pooled (34) |
| --- | ---: | ---: | ---: |
| intra-distance: reference against a repeat | 10.7 % [7.1, 14.8] | 12.3 % [4.7, 21.7] | 11.1 % [7.6, 14.9] |
| the same for the first and the second repeat | 8.5 %, 12.9 % | 13.1 %, 11.6 % | 9.6 %, 12.6 % |
| largest distance of a single repeat | 42.5 % | 42.5 % | 42.5 % |
| inter-distance: reference against samples 2–6 | 23.5 % [20.4, 26.7] | 27.6 % [19.9, 36.1] | 24.5 % [21.4, 27.7] |
| inter-distance among samples 2–6 | 28.3 % | 31.0 % | 29.0 % |
| inter-distance over all 15 sample pairs (as in the log) | 26.7 % [23.2, 30.5] | 29.9 % [20.9, 39.4] | 27.5 % [24.0, 31.1] |
| challenges with both repeats closer to the reference than every other sample | 19 % | 25 % | 21 % |

Source: `results/mumax-modal-stats-diagonal-80-90mT.jsonl`,
`results/mumax-modal-stats-random-80-90mT.jsonl`; RC `statistics_runs`. The stored analysis
files (`results/mumax-modal-stats-diagonal-analysis.json`, `…-random-analysis.json`, script
[`scripts/stats_analyse.py`](scripts/stats_analyse.py)) hold the first and the sixth row; their
intervals for the intra-distance resample single repeats.

- **Shape of the repeat distance.** Of the 68 repeats on the 34 challenges, 21 are identical to
  the reference. 12 differ by 2.5–5 %, 9 by 7.5–10 %, 10 by 12.5–17.5 %, 7 by 20–27.5 % and 9
  by 30 % or more. 18 challenges have at least one identical repeat and 3 have two. The log
  calls this bimodal. It is a spike at zero with a long tail
  (RC `statistics_runs.pooled.informative_34.repeat_distance_histogram`).
- **Two jitter vectors.** Every first repeat in the study uses the same eight amplitude and
  angle offsets, and every second repeat uses one other fixed set
  (`scripts/cloud/modal_next.py:45-48`). Their rms amplitudes are 0.57 mT and 0.92 mT against a
  nominal 1 mT, their rms angles 0.38° and 0.41° against 0.5°
  (RC `statistics_runs.jitter_vectors`). The intra-distance is therefore an average over
  challenges for two perturbations, not an average over perturbations.
- **Uniqueness is limited.** An inter-distance of 24.5 % is half of what independent unbiased
  bits give; [9] reports 0.508 for independent dots. 40 % of the island positions carry the
  same value in all six samples of a challenge (RC `masking.entropy.pooled_34`). The spread of
  the inter-distance is that of about 16 independent bits, not 40. In 29 of the 34 challenges
  the six samples give six different responses, and 7 of 510 sample pairs are identical
  (RC `authentication_5_impostors.inter_distance_degrees_of_freedom`).
- **No difference between the two classes was detected** (Mann–Whitney p = 0.87 for the
  intra-distance per challenge). With 26 against 8 challenges a factor of two in either
  direction would not have been seen.
- **The filter looks at the reference only.** A challenge is dropped when the reference flips
  fewer than 10 % of the islands. Seed 6011 is dropped although both of its repeats flip 37.5 %
  of the islands. Over all 42 challenges the intra-distance is 10.3 % and the reference differs
  from the other samples by 22.1 % (RC `statistics_runs.pooled.all_42`,
  `statistics_runs.excluded_as_not_informative`).
- **Earlier, lower values.** The band run at 5 nm gave 3.0 % and 3.5 % on its 10 informative
  challenges at 80–90 mT. The mesh run at 2.5 nm gave 3.75 % on the same challenges with the
  first jitter vector; 8 of the 10 repeats were identical. With the same vector the 42
  challenges of the two statistics runs give 9.2 %, and 17 of 42 repeats are identical. A
  random 10 of the 42 give 3.75 % or less with probability 0.05. The log explains the low
  value by pre-selection of informative challenges. On the 7 of the 10 challenges that are
  informative at 2.5 nm the distance is 1.4 %, so pre-selection is not the cause. The 34
  challenges outweigh the 10. Whether the 10 were a lucky draw is not settled
  (RC `statistics_runs.results_11_12_low_intra`, `result12.on_those_mean_pct`).

### 4.3 Masking unstable islands (results 14 and 16)

Enrolment takes two measurements of a challenge and keeps the islands on which they agree.
This mask is helper data: 40 bits per CRP. A third measurement is the test.

| informative challenges | near-diagonal | random-angle | pooled |
| --- | ---: | ---: | ---: |
| cases (challenges × 3 rotations) | 78 | 24 | 102 |
| islands kept, mean (smallest) | 35.5 (20) | 35.5 (23) | 35.5 (20) |
| held-out error, mean (median) | 6.5 % (0 %) | 6.4 % (1.2 %) | 6.5 % (0 %) |
| the same comparisons without a mask | 9.9 % | 12.6 % | 10.6 % |
| held-out error for each rotation | 9.3 %, 5.0 %, 5.1 % | 4.4 %, 6.1 %, 8.8 % | 8.1 %, 5.3 %, 5.9 % |
| cases with zero error | 54 % | 50 % | 53 % |
| error at the 90th and 95th percentile, largest | 20.0 %, 29.1 %, 38.5 % | 15.8 %, 27.6 %, 37.8 % | 19.8 %, 29.4 %, 38.5 % |
| cases with an error of 20 % or more (challenges) | 9 (7) | 2 (2) | 11 (9) |
| inter-distance on the kept islands | 21.3 % | 24.4 % | 22.0 % |
| error below the mean of the five other samples | 91 % | 96 % | 92 % |
| error below the closest of the five other samples | 54 % | 54 % | 54 % |

Source: the two statistics files of section 4.2; RC `masking`. The stored files
(`results/mumax-modal-stats-diagonal-masking.json`, `…-random-masking.json`, script
[`scripts/mask_analyse.py`](scripts/mask_analyse.py)) hold the means of rows 1 to 3, 6, 9 and
10 for their class. The first rotation enrols the reference and the first repeat and tests the
second repeat. It is the one that section 4.4 uses.

- **Masking helps, and less than the log says.** The log compares 6.5 % with the unmasked
  10.7 %. On the same held-out comparisons the unmasked error is 9.9 % (near-diagonal) and
  10.6 % (pooled).
- **A tail remains.** 11 of 102 cases, on 9 of the 34 challenges, keep an error of 20 % or
  more.
- **Two measurements find fewer than half of the unstable islands.** An island that differed
  between the two enrolment measurements differs in the test with probability 0.54 (70 of
  130). An island that agreed differs with probability 0.08 (101 of 1 230). So 59 % of the
  test errors sit on islands that the mask kept (RC `masking.island_level`; first rotation).
- **The enrolment does not predict the test at the level of the challenge.** After an
  identical enrolment pair the test repeat is identical in 23 % of the challenges (13
  challenges). After a differing pair it is identical in 24 % (21 challenges). Keeping only
  challenges whose enrolment pair agrees on all 40 islands gives a held-out error of 11.3 % on
  13 challenges, against 5.9 % on the rejected ones (RC `masking.challenge_level`).
- **Errors come in groups.** In the 16 challenges in which both repeats differ from the
  reference, 59 % of the islands that differ in the one repeat with fewer differences also
  differ in the other. Independent islands would give 21 %.
- **The mask removes the most sample-specific islands.** The plug-in entropy over six samples
  is 0.456 bit per kept island and 0.795 bit per dropped island (pooled; RC
  `masking.entropy`).

**A sketch for a key.** The log estimates what a code-offset sketch could keep as n·(H − h₂(e))
with n kept islands, entropy H per island and error rate e. Without masking this is negative:
40 × (0.48 − h₂(0.107)) ≈ −0.5 bit per response
(`results/mumax-modal-stats-diagonal-analysis.json`). With masking the log gets 35.5 × (0.5 −
h₂(0.065)) ≈ 5 bits per challenge. With the entropy of the kept islands (0.451 and 0.473 bit)
it is 3.7 bits (near-diagonal) and 4.6 bits (random-angle). For the three rotations it is 0.2,
5.7 and 5.6 bits (near-diagonal) and 7.4, 5.0 and 1.6 bits (random-angle). At the mean values
128 bits would need 35 (near-diagonal) or 28 (random-angle) independent challenges (RC
`masking.code_offset_sketch_bits_per_challenge`). Section 5.2 says why this is not a bound in
either direction.

### 4.4 Authentication rates (result 16 and the impostor run)

The decision rule is the one of section 2.4. Enrolment uses the reference and the first repeat
of each challenge. The genuine attempt is the second repeat of sample 1. An impostor attempt is
the response of another sample of the same design to the same challenge. This is a zero-effort
impostor, not an attacker with a model.

**Five other samples, 34 challenges.** On the kept islands the genuine distance is 8.2 % and
the impostor distance 22.3 %, both pooled over the 34 challenges. The five other samples are
at 21.3, 29.8, 20.0, 22.5 and 18.0 %. The genuine distance is zero on 14 of the 34 challenges
and 15 % or more on 8 (RC `authentication_5_impostors`).

| challenges k | threshold | FRR, FAR: stored file, drawn without replacement | FRR, FAR: drawn with replacement |
| ---: | ---: | ---: | ---: |
| 1 | 5.5 % | 38.9 %, 9.1 % | 38.3 %, 8.8 % |
| 2 | 13.0 % | 22.8 %, 18.8 % | 22.8 %, 19.1 % |
| 4 | 14.0 % | 13.0 %, 12.1 % | 13.6 %, 13.1 % |
| 8 | 14.5 % | 3.3 %, 6.6 % | 6.8 %, 6.7 % |
| 16 | 13.5 % | 0.18 %, 0.53 % | 1.9 %, 2.6 % |
| 32 | – | – | 0.37 %, 0.42 % |

Source: threshold and stored columns `results/authentication-rates-pooled.json` (script
[`scripts/auth_estimate.py`](scripts/auth_estimate.py)); last column RC
`authentication_5_impostors.draws_of_k_challenges` (thresholds there: 5.5, 13.0, 14.0, 14.0,
14.0 and 13.5 %).

- **Why the two columns differ.** The stored estimate draws k of only 34 challenges without
  replacement. At k = 16 two draws share 47 % of their challenges on average, and the variance
  of the sum is cut by the factor (34 − 16)/(34 − 1) = 0.55. Drawing with replacement
  estimates what fresh challenges of the same kind would give. It still rests on these 34
  challenges and on one genuine measurement of each.
- **The threshold is chosen on the data it is tested on.** With the threshold from one half of
  the challenges and the rates from the other half (200 random splits), k = 8 gives FRR 10.1 %
  and FAR 7.7 %, against 2.4 % and 4.5 % on the half that set the threshold. The FRR ranges
  from 0 to 47 % between the 5th and the 95th percentile of the splits
  (RC `authentication_5_impostors.threshold_from_one_half_rates_on_the_other`).
- **One sample carries the false accepts.** At k = 16 with replacement, sample 6 is accepted in
  10.2 % of its draws and no other sample in more than 2.0 %. The spread between the five
  samples is 4.1 % against a residual of 10.7 % per challenge and sample (F test p = 0.0001;
  RC `authentication_5_impostors.impostor_distance_variance_components`). Five samples cannot
  show the tail of that distribution.
- **All 34 challenges together.** The genuine distance is 8.2 % and the closest sample is at
  18.0 %. None of 5 is accepted. From 0 of 5 the 95 % upper bound on the false-accept rate is
  45 % (RC `authentication_5_impostors.all_34_challenges_together`).
- **Extrapolation.** With normal distributions and independent challenges the equal error rate
  would be 0.9 % at k = 16; 10⁻³ would need 28 challenges and 10⁻⁶ would need 65
  (RC `authentication_5_impostors.normal_approximation_independent_challenges`). This is a
  model, not a result. Section 4.3 shows that the errors are not normally distributed.

**Thirteen other samples, 10 challenges.** A second run simulated samples 7–14 on 10 of the 34
challenges: six near-diagonal ones (seeds 6001, 6004, 6008, 6012, 6017, 6021) and four
random-angle ones (7000, 7002, 7007, 7008), one response each at the nominal fields. Together
with samples 2–6 this gives 13 impostors. The masks keep 36 to 40 islands. The genuine
distance is 17.5, 20.0, 12.5, 5.0, 0, 2.6, 0, 0, 0 and 5.4 % on the ten challenges: zero on 4,
and 12.5 % or more on 3. Pooled it is 6.4 %. The 13 samples are at 15.9 % (sample 4) to 29.8 %
(sample 14), with a mean of 21.9 %.

| challenges k | threshold | FRR, FAR: stored file | FRR, FAR: all subsets, exact | FAR of samples 7–14, threshold from samples 2–6 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 5.5 % | 30.6 %, 10.9 % | 30.0 %, 10.8 % | 8.8 % |
| 2 | 13.0 % | 6.7 %, 13.7 % | 6.7 %, 13.3 % | 10.6 % |
| 3 | 13.0 % | 3.1 %, 8.7 % | 3.3 %, 8.6 % | 5.9 % |
| 4 | 13.0 % | 1.2 %, 5.6 % | 4.3 %, 2.5 % (threshold 11.5 %) | 1.1 % (threshold 11.0 %) |
| 5 | 12.0 % | 0.37 %, 1.8 % | 0.40 %, 1.8 % | 1.0 % |
| 6 | 11.0 % | 0, 0.34 % | 0, 0.29 % | 0.12 % |
| 7 | 9.5 % | 0, 0 | 0, 0 | 0 |
| 8 | 8.5 % | 0, 0 | 0, 0 | 0 |
| 9 | 7.5 % | 0, 0 | 0, 0 | 0 |
| 10 | 6.5 % | 0, 0 | 0, 0 | 0 |

Source: `results/mumax-modal-impostors-80-90mT.jsonl` (80 rows) with the two statistics files;
threshold and stored columns `results/authentication-rates-13-impostors.json` (script
[`scripts/auth_imp.py`](scripts/auth_imp.py), 20 000 random draws); other columns RC
`authentication_13_impostors.exact_over_all_subsets`. The exact columns use the same threshold
as the stored file except where stated.

The stored file carries a note with caveats. They are stated here together with what the
recomputation adds.

- **Ten challenges only.** For k ≥ 6 the random draws come from at most 210, 120, 45, 10 and 1
  subsets. The subsets overlap and share one genuine measurement per challenge. The exact
  enumeration gives the same picture as the random draws.
- **The threshold is chosen on the same data**, except in the last column. There the unseen
  samples 7–14 are not accepted more often than samples 2–6.
- **Zero means "none observed".** With all 10 challenges the genuine distance is 6.4 % and the
  closest sample is at 15.9 %. None of 13 is accepted. From 0 of 13 the 95 % upper bound on
  the false-accept rate is 21 % (RC `authentication_13_impostors.all_10_challenges_together`).
- **With replacement** the same data give FRR 1.1 % and FAR 1.6 % at k = 10, 0.2 % and 0.6 % at
  k = 16, and 0.01 % and 0.05 % at k = 32. The closest sample (sample 4) is accepted in 9.7 %
  of its draws at k = 10 and in 4.8 % at k = 16
  (RC `authentication_13_impostors.challenges_drawn_with_replacement`).
- **The range 15.9–29.8 % is what 10 challenges give by chance.** The spread between the 13
  samples is 1.7 % against a residual of 10.8 % per challenge and sample (F test p = 0.27).
  Sample 4 is at 15.9 % on these 10 challenges and at 20.0 % on all 34. The two estimates of
  the spread between samples, 4.1 % above and 1.7 % here, are both imprecise.
- **A single challenge does not authenticate.** In 5 of the 130 pairs of challenge and sample
  the other sample equals the reference on every kept island. In 15 of 130 it is at or below
  the genuine distance of that challenge.
- **The 10 challenges are not a random subset of the 34.** All of them keep at least 36
  islands; a random 10 of the 34 do so with probability 0.008. The three challenges with the
  largest genuine distance (29–38.5 %) are not among them. The mean genuine distance per
  challenge is 6.3 % on the 10 and 8.9 % on the other 24; samples 2–6 are at 20.1 % and
  23.6 %. The rule by which the 10 were chosen is not recorded
  (RC `authentication_13_impostors.selection_of_the_10_challenges`).

**Read together.** With masking and 8 to 16 challenges, the reference sample is told from
another sample of the design with error rates between a few tenths of a percent and a few
percent, depending on the challenge set and on the estimator. Rates below about 1 % are not
established by these data. Nothing here concerns an attacker with a model.

### 4.5 Can a point-dipole model predict the responses? (results 13 and 15)

A point-dipole simulator is the obvious cheap model. The test: flatspin 2.6 [26] with the same
geometry, all dipole pairs, 0 K and the quasi-static protocol. Each island's threshold is
scaled with its Msat, which the public description would contain. Global parameters are fitted
on the 2.5 nm MuMax3 responses of sample 1 to 32 challenges of the band run (even seeds) and
tested on the other 28 (odd seeds). 15 of the 28 are informative by the rule of results 13 and
15. They lie at 80–90 mT (3), 85–95 mT (6) and 90–100 mT (6), and 2 of them are plain
saturation.

**The switching astroid of one island.** One isolated island was simulated in MuMax3 with
2.5 nm cells at 0 K. The field was raised in 1 mT steps with `Relax()` at a fixed angle to the
long axis, against the magnetisation ([`scripts/astroid.py`](scripts/astroid.py)).

| angle | 2.5° | 10° | 20° | 30° | 45° | 60° | 70° | 80° | 85° |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| switching field of the simulated ellipse (mT) | 156 | 132 | 116 | 108 | 101 | 105 | 114 | 133 | 151 |
| astroid with h_k 0.186 T, b 0.41, β 1.5, γ 3.9 (mT) | 76 | 73 | 71 | 70 | 73 | 82 | 93 | 113 | 131 |

Source: `results/mumax-single-island-astroid-2.5nm.jsonl`,
`results/mumax-single-island-astroid-fit-with-85deg.json`. The island does not reverse up to
200 mT at exactly 0° and at 90°. flatspin's generalised Stoner–Wohlfarth form fits the curve
from 2.5° to 80° with an rms error of 0.6 % in the logarithm of the field: parallel threshold
167 mT, perpendicular 195 mT, β 2.11, γ 3.44 (`results/mumax-single-island-astroid-fit.json`,
script [`scripts/astroid_fit.py`](scripts/astroid_fit.py)). The ratio b of the two thresholds
is 0.856.

**The attack.**

| prediction of the 2.5 nm response of sample 1 | all 28 test challenges | 15 informative |
| --- | ---: | ---: |
| "nothing flips" | 26.5 % | 42.3 % |
| point-dipole model, astroid shapes with b ≈ 0.4 (result 13) | 48.1 % | 37.0 % |
| point-dipole model, fitted astroid, thresholds scaled with each island's Msat (result 15) | 19.6 % | 32.3 % |
| the same with equal thresholds | 18.7 % | 34.3 % |
| the same with the thresholds of another sample | 21.0 % | not stored |
| for comparison: another sample (5 nm against 5 nm) | 20.4 % | 28.2 % |
| for comparison: a jittered repeat (5 nm against 5 nm) | 6.2 % | 11.1 % |
| for comparison: the same sample with 5 nm cells | 8.4 % | 12.0 % |

Source: `results/flatspin-vs-mumax-literature-astroid.json`,
`results/flatspin-vs-mumax-fitted-astroid.json` (scripts
[`scripts/fs_attack.py`](scripts/fs_attack.py),
[`scripts/fs_attack_fitted.py`](scripts/fs_attack_fitted.py)); first row and comparison rows RC
`cheap_model_test_set`. Other samples and repeats exist on these challenges only at 5 nm.

- **Result 13.** The grid covered thresholds h_k of 70–150 mT, couplings of 0–0.002 T and two
  astroid shapes of the b ≈ 0.4 type: b 0.41, β 1.5, γ 3.9, the defaults of flatspin 2.6, and
  b 0.38, β 1.5, γ 3.2 from [26]. Every one of the 72 grid points is 48–52 % off on the
  calibration challenges, and the best points lie at the two highest thresholds of the grid.
  The model is worse than predicting that nothing flips. An astroid of this shape with h_k
  0.186 T switches at 70–76 mT between 2.5° and 50°, where the simulated ellipse needs
  101–156 mT. With the thresholds of the grid it switches lower still
  (RC `cheap_model_test_set.attack_result13.grid`).
- **Result 15.** With the fitted astroid the gross error goes away. The grid covered thresholds
  of 150–240 mT and couplings of 0–0.003 T around the point-dipole estimate of 0.0011 T. On
  informative challenges the model is 32.3 % off, about as far as another sample of the design
  (28.2 %). The stored files hold no predictions per challenge, so the difference has no
  interval; with 15 challenges it is inside the scatter. The log's "further off than another
  sample" compared with a number from other challenges (review, A5).
- **The best fit has no coupling.** The best grid point has coupling 0 and a threshold of 0.87
  times the single-island value. It is a model of independent islands with every threshold
  lowered by 13 %. The fit is coarse. The lowest calibration error at thresholds of 160, 170
  and 180 mT is 24.0 %, 17.4 % and 21.0 %, and at 170 mT coupling 0 beats the next value,
  0.0005 T, by 0.7 points on 32 challenges (RC `cheap_model_test_set.attack_result15`,
  `astroid.attack_threshold_over_single_island_fit`).
- **The model makes no use of the sample's disorder.** Island-specific thresholds, equal
  thresholds and the thresholds of the wrong sample give 19.6 %, 18.7 % and 21.0 %.
- **An isolated island needs at least 101 mT, yet islands in the array flip at 80–90 mT.**
- **Speed.** flatspin 2.6 took 0.4–1.1 s per response on a CPU for the 40 islands
  (`ms_per_response_cpu` in the two files).

**Island shape.** The simulated islands are ellipses (`scripts/mm_asi.py:48`). The table of
astroid parameters that ships with flatspin 2.6 lists, for 220 × 80 nm islands, b = 0.367 for a
stadium of 25 nm thickness and b = 1.02 to 1.04 for ellipses of 5 to 20 nm. The stadium entry
has its lowest switching field at 70.7 mT. The islands of [23] are stadia. The astroid sets of
[26] and [23] have b = 0.38 to 0.4. The four values that the log calls "the published astroid"
are not one published set: b, β and γ are the defaults of the flatspin software, where the
default threshold is 0.2 T (RC `astroid.flatspin_package_table_220x80nm`,
`astroid.flatspin_package_defaults`, `astroid.parameter_sets`; review, D1).

This test does not bound an attacker. It covers one model class with a coarse fit.

### 4.6 A 1 % parameter error against the field jitter (results 11 and 12)

| distance to the reference | repeat with jitter | 1 % Msat error | other sample |
| --- | ---: | ---: | ---: |
| 5 nm, 36 informative challenges, bands 75–100 mT | 9.5 % [5.9, 13.9] | 7.3 % [5.4, 9.4] | 26.0 % [21.5, 30.8] |
| 2.5 nm, 10 challenges at 80–90 mT | 3.75 % | 4.25 % | 20.25 % |

Source: `results/mumax-modal-qs-75-100mT.jsonl`,
`results/mumax-modal-qs-75-100mT-symmetric.json`, `results/mumax-modal-mesh-80-90mT.jsonl`; RC
`result11`, `result12`. First row: two repeats, three error seeds and two other samples per
challenge. Second row: one of each, and the repeat distance there is the low value discussed
in section 4.2.

The parameter error minus the repeat distance is −2.2 % [−5.8, 0.7] at 5 nm. The parameter
error is the larger of the two in 50 % of the challenges. In this protocol a model of the
right kind with a 1 % parameter error is as close to the reference as the sample's own repeat.
The two other samples of the band run differ from each other by 20.1 % [16.5, 23.8].

### 4.7 What the responses depend on

- **Position.** On the 34 informative challenges the 16 edge islands flip in 49.8 % of the
  reference responses and the 24 interior islands in 21.8 %. Edge islands differ from the
  reference in 13.3 % of the repeats, interior islands in 9.6 %. Per island this share ranges
  from 0 to 19.1 %; 3 islands never differ in the 68 repeats. Islands that are less stable
  also differ more between samples (correlation 0.48 over the 40 islands; RC
  `authentication_5_impostors.per_island`).
- **Disorder.** For each island and sample, take the share of challenges in which the island
  flips, minus the island's mean over the samples. This excess correlates with the island's
  Msat deviation at −0.39 for 14 samples on 10 challenges (95 % range under shuffled sample
  labels: ±0.10) and at −0.49 for 6 samples on 34 challenges (none of the 265 derangements of
  the labels is below −0.05). An island with a lower Msat flips more often
  (RC `disorder_and_response`). The Msat values were regenerated from the sample seeds for
  this test.
- **Overall activity.** On the 10 challenges of the impostor run the 14 samples flip between
  16.0 % and 35.0 % of their islands; sample 1 flips 30.5 %. The less a sample flips, the
  larger its distance to sample 1 (correlation −0.59, p = 0.035, 13 samples). The link between
  a sample's mean Msat deviation and its flipped share has the expected sign but is not
  established (−0.45, p = 0.12).
- **Share of flipped islands.** With the 34 challenges split at 25 % flipped islands in the
  reference, the 10 challenges below have a genuine distance of 3.8 % and an impostor distance
  of 17.6 % on the kept islands. The 24 above have 10.0 % and 24.6 %
  (RC `authentication_5_impostors.by_flipped_share_of_the_reference`). The split was chosen
  after looking at the data.
- **Strings.** Islands flip together in lines. In seed 4107 of
  `results/mumax-modal-mesh-80-90mT.jsonl` both outer rows of four horizontal islands flip as
  a whole in the responses `ref3` and `oth2_2.5`. In seed 4108 four of the five columns of
  vertical islands flip as a whole in the 2.5 nm reference (`cell2.5` in
  `results/mumax-modal-qs-75-100mT.jsonl`). The count of about 16 independent bits in section
  4.2 is the summary of this.

### 4.8 Time and cost per response

| quantity | value | source |
| --- | --- | --- |
| MuMax3, 5 nm cells, L4 GPU | 18 s (median) | RC `result11.seconds_per_response_median` |
| MuMax3, 4 nm cells | 24 s | the same |
| MuMax3, 2.5 nm cells | 142 s, 143 s, 149 s, 167 s, 194 s in five runs | RC `result11`, `result12`, `time_and_cost`, `authentication_13_impostors` |
| MuMax3, 2 nm cells | 342 s | RC `result12` |
| flatspin 2.6, 40 islands, CPU | 0.4–1.1 s | section 4.5 |
| recorded simulation time in the seven cloud files | 31.9 GPU-hours | RC `time_and_cost.all_modal_files` |
| cost of the two statistics runs and the impostor run | 10.75 $, 3.33 $, 3.24 $ for 240, 96 and 80 responses | README, maintainer |
| cost per response at 2.5 nm | 0.035–0.045 $ | RC `time_and_cost` |
| total Modal spend, December 2026 | 26.73 $ | maintainer |

The costs are not in any data file. They are consistent with the recorded time: 31.9 hours at
the 0.82 $ per recorded hour of the three costed runs are 26.2 $. Running several jobs on one
card does not help: 2, 4 and 8 parallel jobs took 32.6, 66.5 and 134.2 s where one took 12.5 s
(`results/mumax-cloud-l4-bench.jsonl`; 0.5 ns pulses, 5 nm cells). No time exists for a
device, because no readout is simulated.

## 5. Discussion

Everything in this section is interpretation. Each part names the results it rests on, what it
claims, and which data would confirm or refute it. None of the runs proposed here has been
done.

### 5.1 Challenge selection

*Rests on:* the shape of the repeat distance (section 4.2), the grouped errors and the missing
link between enrolment and test (section 4.3), the strings (section 4.7).

*Interpretation.* The unit of failure is the challenge, not the island. A challenge is unstable
when one of its eight fields brings some island to within the jitter of its switching
condition. If that island switches, a string of neighbours follows; if not, nothing changes.
That gives the spike at zero and the long tail. Three consequences follow.

1. Reliability has to be managed by selecting challenges. Masking islands treats the symptom.
2. Two enrolment measurements cannot select: an identical pair says nothing about the next
   measurement (23 % against 24 %). A verifier needs many repeats per challenge at enrolment,
   or a margin test: enrol at deliberately offset fields, for example ±2 mT and ±1°, and keep
   the challenges whose response does not change.
3. Challenges that flip few islands may be the better ones (3.8 % against 17.6 %, compared
   with 10.0 % against 24.6 %). That split is exploratory.

Selection has a cost that was not examined. Challenges with a margin are far from every
threshold. They may be easier to predict with a coarse model, and they shrink the challenge
space.

*Would confirm:* a run with at least 10 independent jitter draws per challenge on about 30
challenges, with the jitter seeded by challenge and repeat. If most challenges then fail in
under 2 % of the draws and a few in over 20 %, and a margin test finds the few, selection
works. That is about 300 responses, 10 to 14 $ at the cost of section 4.8.
*Would refute:* every challenge fails now and then at a similar rate. Then only more
challenges per authentication help.

### 5.2 Helper data and keys

*Rests on:* section 4.3.

*Interpretation.*

1. Two measurements are too few for a mask. They find 41 % of the later errors.
2. The mask is helper data. In the private model the verifier stores it with the CRP, so it
   stays secret and costs nothing. For a key the mask must be available to the device, so it
   is public. It then tells an attacker which islands of this sample are marginal for this
   challenge. Marginal islands are those near their threshold, and the thresholds follow Msat
   (section 4.7). This is the kind of leakage that [34] and [38] describe (both UNVERIFIED in
   our notes).
3. Masking costs entropy here more than in a PUF with independent cells, because the unstable
   islands are the sample-specific ones (0.80 against 0.46 bit; correlation 0.48).
4. The sketch of section 4.3 is not a bound in either direction. It depends on the rotation
   (0.2 to 7.4 bits per challenge). The plug-in entropy from six samples is biased low. The
   correlations between islands bias it high: the responses behave like about 16 independent
   bits, not 40. A fuzzy extractor needs min-entropy, which is at most the Shannon entropy.
   And the errors come in bursts: 8 of the 34 challenges have a held-out distance of 15 % or
   more, where a code sized for the mean of 6.5 % fails.

The data do not support a key from a 40-island array.

*Would confirm or refute:* responses of 50 or more samples to the same 30 challenges, for an
entropy estimate that does not rest on six samples (1 500 responses, about 50 to 70 $), and a
concrete code tested on held-out repeats from the run of section 5.1.

### 5.3 Point-dipole models of artificial spin ice

*Rests on:* section 4.5.

*Interpretation.*

1. Result 13 is mainly a shape mismatch. Astroids with b near 0.4 describe stadium-shaped
   islands; the simulated islands are ellipses with b near 0.86. The result says little about
   point-dipole models of the islands they were calibrated for.
2. Even with the right single-island astroid, a point-dipole model with one coupling constant
   does not predict which islands flip at 300 nm spacing. In the working band every flip
   needs the neighbours, because the applied field is below the 101 mT that an isolated
   island needs. The best fit replaces the neighbours by a uniform lowering of all thresholds.
   This agrees with the degraded agreement below about 450 nm in [26] and with the cascade
   counts in [27]. The general point for spin-ice modelling: a point-dipole model calibrated on
   one island should not be used to predict microstates of closely spaced arrays. Its
   parameters have to be fitted on array data, and then they absorb the near field as a
   threshold shift.
3. The simulated band (80–100 mT) lies above the coercivity of about 65 mT in [16] and above
   the clock fields of 62–76.5 mT in [23]. The log attributes this to missing thermal
   activation and edge roughness. The island shape may account for much of it: 101 mT for the
   ellipse against 70.7 mT for the stadium entry of flatspin's table. Our notes do not record
   the island shape of [16].

*Would confirm:* the single-island sweep of `scripts/astroid.py` with a stadium of the same
size, giving a minimum near 71 mT and b near 0.37 (points 1 and 3). The test of section 4.5
on an array with 450 nm spacing or more, with the fitted model inside the repeat distance
(point 2). The same test with a dumbbell model such as Hotspice [28].
*Would refute:* a stadium in MuMax3 that also gives b near 0.86, or a fitted point-dipole
model that stays near 30 % at 450 nm.

### 5.4 What an attacker learning curve would need

*Rests on:* sections 3.1, 4.4, 4.5, 4.7 and 4.8.

*Interpretation.* The private model stands or falls with the number of CRPs a learner needs.
Nothing in section 4 addresses that. A useful learning curve needs the following.

- **Target.** The acceptance threshold on the kept islands, about 11–14.5 % for 4 to 16
  challenges in section 4.4. The measure should be the acceptance rate of the model at a fixed
  k, not its mean error.
- **Baselines.** "Nothing flips": 26.5 % on all test challenges and 42.3 % on informative
  ones. Another sample: 20–28 %. The fitted point-dipole model: 32 % on informative
  challenges.
- **Test set.** At least 50 held-out informative challenges with repeats of the genuine
  sample, so that the threshold comes from the same set.
- **Cost.** A micromagnetic CRP costs 0.035–0.045 $ and 140–195 s on an L4. 1 000 CRPs are 35
  to 45 $ and 40 to 55 GPU-hours. 50 000 CRPs are 1 750 to 2 250 $.
- **Attacker classes.** A black-box learner, as in section 3.1. A physics-informed model with
  one threshold per island and a few coupling constants, fitted to CRPs: the responses follow
  the disorder (section 4.7), so every CRP carries information about 40 numbers. A reliability
  attack in the sense of [34], if the attacker sees repeated responses.
- **Use.** The number of CRPs at which the best model passes sets the challenge budget of a
  lockdown protocol [36]. Our notes found no PUF paper that fits and extrapolates a learning
  curve, so the extrapolation would be a method of its own.

*Would show the private model to be weak:* a physics-informed model that passes the threshold
after fewer than about 1 000 CRPs. *Would support it:* no model class passing after 50 000.

A coarser mesh is also a model. The 4 nm response differs from the 2.5 nm response by 5.7 %,
and the 5 nm response by 8.4–12.0 %, at 24 s and 18 s instead of 142 s or more (sections 4.1
and 4.5). Both are inside or near the repeat distance. In the public model the attacker's time
is therefore the time of the coarsest mesh that still passes, not the time of the converged
one.

### 5.5 Why a 1 % parameter error looks like honest noise

*Rests on:* section 4.6 and the disorder result of section 4.7.

*Interpretation.* The equality follows from the jitter that was chosen. 1 mT on 80–90 mT
changes the drive by 1.1–1.25 %. A 1 % error of Msat changes each threshold by about 1 %. Both
shift the ratio of field to threshold by about 1 %, so they should move the response equally
far. The statement that the data support is: a model is indistinguishable from the sample once
its threshold error is below the relative field tolerance of the reader. It is not a property
of the array that 1 % is the limit.

For the public model this means that a verifier who accepts honest samples must accept every
model of the right kind with a parameter error of about 1 %. Security then rests on time
alone, as the definition says. For the private model it means that an attacker needs every
island's threshold to about 1 %.

*Would confirm:* runs with jitter of 0.25, 0.5 and 2 mT and with parameter errors of 0.25, 0.5
and 2 %, in which equal relative shifts give equal distances. *Would refute:* distances that
do not scale together, for example a parameter error whose effect stays the same while the
jitter is reduced.

### 5.6 What the inter-distance consists of

*Rests on:* section 4.7 (overall activity) and section 4.2 (uniqueness).

*Interpretation.* Part of the distance between two samples is a difference in how much they
flip at all, not in which islands flip. One number per sample describes that part. It is a
weak fingerprint: a verifier could normalise it away, and an attacker could match it. In the
simulation its only possible source is the sample's 40 Msat values. Whether it follows their
mean, which spreads by 0.8 % between samples, is not established (section 4.7). In a real
process the mean of a sample may vary more, from wafer to wafer, or less.

*Would confirm:* the inter-distance between samples with the same share of flipped islands is
clearly below 24.5 %, or a run in which every sample's mean Msat is forced to the same value
lowers the inter-distance. *Would refute:* neither changes it.

### 5.7 Which security model the data favour

This report takes no decision between the two models, and the maintainer chose none (7 December
2026): the study is groundwork for others to reproduce and build on. The data give the
following picture.

**Private model: nearer, with one decisive gap.** In the simulation the samples differ
(24.5 %) more than a sample differs from itself (11.1 %; with a mask 22.0 % against 6.5 %).
The one cheap model that was tried does not predict the responses. Authentication against
other samples works at error rates of a few percent with 8 to 16 challenges. The gap is the
learning attack of section 5.4. Thermal noise, the reset, real disorder and rates below 1 %
are open as well (section 6). As a product, an authentication tag of this kind competes with
chips that cost a few euros (section 1.2).

**Public model: open on time, not on anything found here.** Three points each decide it.

1. *Readout.* No experiment in our notes reads individual in-plane islands fast. That a
   magnetic force microscope needs minutes for an array is an assumption of the log; the
   notes found no acquisition times.
2. *Time gap.* The attacker's time for 40 islands is that of the coarsest sufficient mesh,
   about 20 s on one GPU (section 5.4), and the adversary may use many computers [3]. A
   40-island array leaves no plausible gap. Larger arrays would be needed. How the
   micromagnetic time grows with the array was not examined; for the point-dipole model the
   exponent was 1.2 overall (section 3.1). Whether an avalanche in a frustrated
   two-dimensional lattice is inherently sequential is open. The log names optimistic
   parallel simulation [43] and order-independent avalanche algorithms [44] as routes for a
   simulator, and a complexity result for sandpiles: P-complete in three or more dimensions,
   open in two [45].
3. *Tolerance.* The verifier must accept a distance of about 10 %, so approximate models pass
   (section 5.5).

*Would move the picture:* the learning curve of section 5.4 for the private model; a sourced
readout time and the scaling of the simulation time with the array size for the public model.

## 6. Limitations

1. **Simulation only, at 0 K.** No thermal noise enters the micromagnetic results. The only
   thermal number, 18.9 % between the 0 K model and the sample at 300 K, comes from flatspin's
   random-field model (section 3.1). Thermal noise would add to the intra-distance.
2. **One geometry and one size.** Ellipses of 220 × 80 × 25 nm at 300 nm spacing, 40 islands.
   The island shape differs from the stadia of the closest experiment in our notes [23]
   (section 4.5).
3. **One disorder model.** A 5 % spread of Msat. Real spread behaves like edge-shape disorder
   (section 2.1). Msat of 860 kA/m is at the upper end.
4. **The thickness is one cell.** The only run with layers (4 nm cells in the plane, eight
   layers) reverses between 125 and 130 mT at 5° (`results/mumax-single-island-sweep.txt`);
   the one-layer run with 2.5 nm cells reverses at 146 mT. The two runs differ in other
   settings too, so the difference cannot be assigned (review, D2).
5. **"Quasi-static" is a field step followed by an energy minimisation.** Whether this ends
   in the state that a slowly ramped field with real dynamics reaches was not tested. Result
   10 shows that the path matters. No training loops are simulated, although [16] needs
   several near the coercive field (review, D3).
6. **A perfect reset is assumed** before every challenge.
7. **Two jitter vectors** serve the whole study (section 4.2). The amplitude of 1 mT has no
   source. The reference is the response at the exact nominal fields, which no real enrolment
   would have (review, C1).
8. **One genuine sample.** All genuine distances are those of sample 1.
9. **Few other samples:** 5 on 34 challenges and 13 on 10 challenges. Rates below about 1 % are
   not established. Products aim at about 10⁻⁶.
10. **Zero-effort impostors only.** No learning attack on micromagnetic data. The cheap-model
    test covers one model class with a coarse fit (section 4.5).
11. **Selections.** The informative filter looks at the reference only. The 10 challenges of
    the impostor run are not a random subset, and their selection rule is not recorded
    (sections 4.2 and 4.4).
12. **Numerical repeatability.** No informative challenge was simulated twice with identical
    input. The only replicates are of a challenge that flips every horizontal island
    (`results/mumax-cloud-l4-bench.jsonl`). If runs near a switching threshold are not
    reproducible bit for bit, part of the intra-distance is numerical (review, D9).
13. **Readout.** No readout is simulated. The response is read from the simulation state
    without error.
14. **Literature.** The notes are reports of automated searches and were not re-checked by
    hand. Three sources carry different marks in different notes (section 9).
15. **Costs** are stated by the maintainer and are in no data file.
16. **Review.** The study, this report and the consistency review were produced with an AI
    system. No third party has checked them.

## 7. Conclusion

**Measured, in simulation at 0 K.**

- A 40-island artificial spin ice under quasi-static field challenges gives responses that
  depend on the sample. The reference sample differs from other samples in 24.5 % of the
  islands and from its own repeat under field jitter in 11.1 %.
- Reproducibility is the weak side. About a third of the repeats are identical to the
  reference and about an eighth differ by 30 % or more. A mask from two enrolment
  measurements lowers the mean error to 6.5 % but finds fewer than half of the unstable
  islands.
- Against other samples of the design, authentication with 8 to 16 challenges reaches error
  rates between a few tenths of a percent and a few percent, depending on the estimator. No
  rate below about 1 % is established. No attacker with a model was tested.
- A point-dipole model with a fitted single-island astroid is about as far from the
  micromagnetic response as another sample is. A micromagnetic model with a 1 % parameter
  error, or with a coarser mesh, is inside or near the repeat distance.

**Interpretation (section 5).**

- Failures come per challenge, so reliability should be managed by selecting challenges, and
  two enrolment measurements are too few for that.
- The data do not support a cryptographic key from 40 islands.
- The point-dipole test says more about the island shape and the spacing than about
  attackers. It does not bound them.
- For the private model the missing piece is a learning attack. For the public model the open
  points are the readout time and the time gap, which this study did not address. Which model
  to pursue is not decided here.

**Proposed runs, in order of cost.** Five informative challenges repeated unchanged. A
single-island sweep of a stadium. Jitter seeded per challenge and repeat, with 10 repeats on
30 challenges. Scaled jitter and parameter errors. A learning curve on 1 000 CRPs.

## 8. Reproducibility

**Recompute every number from the stored files** (CPU, no simulator):

```
pip install flatspin==2.6 scikit-learn
python review/recompute.py
```

The script needs numpy and scipy, which the first line installs. flatspin itself is used only
to read its table of astroid parameters; without it that part is skipped. The script reruns
the six analysis scripts below on the stored data and compares their output with the stored
analysis files. It then recomputes the numbers marked RC, writes
`review/recompute-2026-12-07.json` and exits 1 if one of its 40 checks fails. The local run
used Python 3.13.6 and numpy 2.5.5; the cloud runs used numpy 1.26.4. Both give the same
challenges and the same disorder (review, H3 and H4).

**The analysis scripts** (each reads files in `results/` and writes one JSON file):

```
python scripts/stats_analyse.py results/mumax-modal-stats-diagonal-80-90mT.jsonl out.json
python scripts/stats_analyse.py results/mumax-modal-stats-random-80-90mT.jsonl out.json
python scripts/mask_analyse.py results/mumax-modal-stats-diagonal-80-90mT.jsonl out.json
python scripts/mask_analyse.py results/mumax-modal-stats-random-80-90mT.jsonl out.json
python scripts/auth_estimate.py results/mumax-modal-stats-diagonal-80-90mT.jsonl \
    results/mumax-modal-stats-random-80-90mT.jsonl out.json
python scripts/auth_imp.py results/mumax-modal-stats-diagonal-80-90mT.jsonl \
    results/mumax-modal-stats-random-80-90mT.jsonl \
    results/mumax-modal-impostors-80-90mT.jsonl out.json
python scripts/astroid_fit.py results/mumax-single-island-astroid-2.5nm.jsonl out.json
```

**The simulations** need MuMax3 3.12 and a GPU (set `MUMAX3_EXE`), and flatspin 2.6 for the
point-dipole parts.

| part | scripts | data in `results/` |
| --- | --- | --- |
| point-dipole round (results 1–6) | `scripts/simpl_gpu.py`, `simpl_pilot.py`, `simpl_subset.py`, `simpl_surrogate.py`, `simpl_surrogate2.py` | `gpu-sweep.jsonl`, `gpu-bench.jsonl`, `cpu-sweep-220.jsonl`, `order-840.jsonl`, `readout-subset-840.json`, `surrogate-840.json`, `surrogate-840-8000.json` |
| short pulses (results 7–9) | `scripts/mm_asi.py`, `mm_exp.py`, `calib_analyse.py`, `mumax-single-island.mx3` | `mumax-bench.jsonl`, `mumax-single-island-sweep.txt`, `mumax-window-4x4.jsonl`, `mumax-nuisance-4x4-70-80mT.*`, `mumax-calib-0.5ns-*` |
| GPU comparison | `scripts/cloud/vm_bench.sh`, `cmp.py` | `mumax-cloud-l4-bench.jsonl` |
| 5 ns pulses, field scan, band run (results 10, 11) | `scripts/cloud/modal_final.py`, `final_analyse.py` | `mumax-modal-scan-regime-5ns.jsonl`, `mumax-modal-regime-5ns-analysis.json`, `mumax-modal-qs-55-65mT-empty.jsonl`, `mumax-modal-qs-75-100mT*` |
| mesh, statistics and impostor runs (results 12, 14, 16) | `scripts/cloud/modal_next.py` (modes `mesh`, `stats`, `statsr`, `imp`) | `mumax-modal-mesh-80-90mT.jsonl`, `mumax-modal-stats-*-80-90mT.jsonl`, `mumax-modal-impostors-80-90mT.jsonl` |
| single-island astroid (result 15) | `scripts/astroid.py`, `astroid_fit.py` | `mumax-single-island-astroid-*` |
| point-dipole attack (results 13, 15) | `scripts/fs_attack.py`, `fs_attack_fitted.py` | `flatspin-vs-mumax-*.json` |

Known obstacles (review, E1 to E3). The two cloud scripts expect `mm_asi.py` and `mm_exp.py`
in their own folder, where they are not. `scripts/fs_attack_fitted.py` reads
`astroid-fit.json` from the working directory. Some docstrings use working file names. No
stored script writes `results/mumax-modal-qs-75-100mT-symmetric.json`; `review/recompute.py`
reproduces its numbers. Whether the cloud script in this repository is the code that produced
the impostor run could not be checked.

**Compute.** A local RTX 2060 for results 1–9 and for the single-island astroid of result 15;
a local CPU for the point-dipole attacks of results 13 and 15; a cloud L4 spot machine for 15
minutes of benchmarks; Modal L4 GPUs for results 10–12, 14 and 16 and for the impostor run. The
total Modal spend in December 2026 was 26.73 $, of which 10.75 $, 3.33 $ and 3.24 $ went to the
two statistics runs and the impostor run (figures from the maintainer).

**Licence.** Code is under the code licence of this repository (`LICENSE-CODE` in the
repository root); texts and data are under `LICENSE`.

## 9. References

Identifiers are those in [`literature/`](literature/) and in the README. The mark after each
entry is the one in the notes; the number in brackets names the search report (1 to 5). Where
two reports disagree, both marks are given. Entries [43] to [45] are cited in the README
without a mark.

**SIMPL systems and public PUFs**

- [1] Rührmair 2009, "SIMPL Systems", IACR ePrint 2009/255. VERIFIED (1); VERIFIED, abstract
  (3).
- [2] Rührmair 2011, "SIMPL Systems as a Keyless Cryptographic and Security Primitive", IACR
  ePrint 2011/189. Abstract VERIFIED, body UNVERIFIED (3).
- [3] Rührmair 2022, "Secret-free security: a survey and tutorial", J. Cryptographic
  Engineering 12:387–412, doi:10.1007/s13389-021-00283-6. VERIFIED, full text (3).
- [4] Rührmair et al. 2010, electrical SIMPL systems, WISTP 2010, IACR ePrint 2009/278.
  UNVERIFIED (1); VERIFIED, abstract (3).
- [5] Beckmann, Potkonjak 2009, public PUFs, Information Hiding, LNCS 5806,
  doi:10.1007/978-3-642-04431-1_15. UNVERIFIED (1, 3).
- [6] Potkonjak, Goudar 2014, "Public Physical Unclonable Functions", Proc. IEEE
  102(8):1142–1156, doi:10.1109/JPROC.2014.2331553. VERIFIED (3).
- [7] Majzoobi, Koushanfar 2011, "Time-Bounded Authentication of FPGAs", IEEE TIFS
  6(3):1123–1135, doi:10.1109/TIFS.2011.2131133. VERIFIED (3).

**Magnetic PUFs**

- [8] Kehayias et al. 2020, J. Appl. Phys. 127(20), doi:10.1063/5.0005335, arXiv:2002.07952.
  VERIFIED, abstract (1).
- [9] Zhang et al. 2022, Sci. China Inf. Sci. 65, 122405, doi:10.1007/s11432-021-3270-8.
  VERIFIED, full text (1).
- [10] Finocchio et al. 2020, J. Appl. Phys., doi:10.1063/5.0013408, arXiv:1910.12464.
  VERIFIED, abstract (1).
- [11] Wang et al. 2025, arXiv:2508.16405. VERIFIED, abstract (1).
- [12] Iyengar, Ramclam, Ghosh 2014, IEEE HOST, doi:10.1109/HST.2014.6855587. VERIFIED,
  abstract (1).
- [13] Iyengar, Ghosh et al. 2016, ACM JETC, doi:10.1145/2809781. UNVERIFIED (1).
- [14] Huber, Bandyopadhyay 2026, AIP Advances 16, 025216, doi:10.1063/9.0000966,
  arXiv:2510.02574. VERIFIED, abstract (1).
- [15] Spasojevic et al. 2025, arXiv:2507.14213. VERIFIED, abstract (1).

**Artificial spin ice and permalloy**

- [16] Gilbert et al. 2015, Phys. Rev. B 92, 104417, arXiv:1508.06330. VERIFIED (1, 2).
- [17] Budrikis, Politi, Stamps 2012, Phys. Rev. Lett. 109, 037203, arXiv:1111.6491.
  UNVERIFIED (1); VERIFIED (2).
- [18] Bingham et al. 2021, Phys. Rev. Lett. 127, 207203, arXiv:2110.03596. VERIFIED (2).
- [19] Kohli et al. 2011, Phys. Rev. B 84, 180412(R), arXiv:1106.1394. VERIFIED (2).
- [20] Chern, Reichhardt, Reichhardt 2014, New J. Phys. 16, 063051, arXiv:1401.4805.
  VERIFIED (4).
- [21] Zhao et al. 2016, Sci. Rep. 6, 22890, arXiv:1602.07325. VERIFIED (2).
- [22] Nembach et al. 2013, Phys. Rev. Lett. 110, 117201, arXiv:1210.8118. VERIFIED (2).
- [23] Jensen et al. 2024, "Clocked dynamics in artificial spin ice", Nat. Commun. 15, 964,
  doi:10.1038/s41467-024-45319-7, arXiv:2306.07388. VERIFIED (2, 4).
- [24] Gartside et al. 2022, Nat. Nanotechnol. 17, 460–469, doi:10.1038/s41565-022-01091-7.
  UNVERIFIED (1); VERIFIED, abstract (4).
- [25] Stenning et al. 2024, Nat. Commun. 15, 7377, doi:10.1038/s41467-024-50633-1.
  VERIFIED (4).

**Simulation methods**

- [26] Jensen et al. 2022, flatspin, Phys. Rev. B 106, 064408, arXiv:2002.11401. VERIFIED,
  abstract (1); VERIFIED (2, 4).
- [27] Paterson, Macauley, Macêdo 2021, Adv. Theory Simul., doi:10.1002/adts.202100109,
  arXiv:2103.14643. VERIFIED (2, 4).
- [28] Maes et al. 2025, Hotspice, Comput. Phys. Commun. 313, 109643, arXiv:2409.05580.
  VERIFIED (4).
- [29] Vansteenkiste et al. 2014, MuMax3, AIP Advances 4, 107133. VERIFIED (2, 4).

**Readout**

- [30] Hu et al. 2023, "Distinguishing artificial spin ice states using magnetoresistance
  effect for neuromorphic computing", Nat. Commun., doi:10.1038/s41467-023-38286-y. VERIFIED,
  abstract only (2).
- [31] Kurenkov et al. 2024, "Perpendicular-anisotropy artificial spin ice with spontaneous
  ordering", arXiv:2408.12182 (journal doi:10.1038/s44172-025-00499-y). VERIFIED, full text
  (2).
- [32] Vanstone et al. 2022, New J. Phys., doi:10.1088/1367-2630/ac608b, arXiv:2106.04406.
  VERIFIED, abstract (1, 2).

**Modelling attacks, protocols and error correction**

- [33] Rührmair et al. 2010, "Modeling Attacks on Physical Unclonable Functions", CCS 2010,
  IACR ePrint 2010/251. VERIFIED, abstract (3).
- [34] Becker 2015, CHES, doi:10.1007/978-3-662-48324-4_27. UNVERIFIED (3).
- [35] Wisiol et al. 2021, IACR ePrint 2021/555. VERIFIED, abstract (3).
- [36] Yu et al. 2016, "A Lockdown Technique to Prevent Machine Learning on PUFs", IEEE TMSCS,
  doi:10.1109/TMSCS.2016.2553027. VERIFIED (3).
- [37] Dodis, Ostrovsky, Reyzin, Smith, fuzzy extractors, IACR ePrint 2003/235. VERIFIED,
  abstract (3).
- [38] Delvaux et al. 2015, helper data algorithms, IEEE TCAD 34(6),
  doi:10.1109/TCAD.2014.2370531. UNVERIFIED (3).
- [39] Boyen 2004, reusable fuzzy extractors, CCS. UNVERIFIED (3).
- [40] Canetti et al. 2016, reusable fuzzy extractors for low-entropy distributions,
  Eurocrypt, IACR ePrint 2014/243. VERIFIED, abstract (3).
- [41] Rührmair et al. 2013, "Optical PUFs Reloaded", IACR ePrint 2013/215. VERIFIED,
  abstract (3).
- [42] Charlot et al. 2021, Hybrid Boolean Networks as PUFs, IEEE Access 9:44855,
  doi:10.1109/ACCESS.2021.3066948, arXiv:1907.12542. VERIFIED, abstract (3).

**Parallel simulation of avalanches** (from the README, no mark)

- [43] Jefferson 1985, doi:10.1145/3916.3988.
- [44] Kuntz et al. 1999, doi:10.1109/5992.774844.
- [45] Moore, Nilsson 1999, doi:10.1023/A:1004524500416.

**Products** (search report 5): STMicroelectronics ST33K1M5, NIST CAVP certificate A8937
(VERIFIED); NXP NTAG 424 DNA, about €2.31 per tag at retail (VERIFIED); SRAM PUF IP
(UNVERIFIED). The links are in
[literature/05](literature/05-purposes-and-alternatives.md).

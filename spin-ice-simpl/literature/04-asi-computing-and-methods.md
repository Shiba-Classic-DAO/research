# Literature search 4: ASI computing, simulation methods, avalanches, fast simulation

**Status:** report of an automated search (7 December 2026), not yet re-checked by hand.
VERIFIED = paper or full-text HTML opened and claim seen; UNVERIFIED = snippet or secondary.

## 1. ASI reservoir computing

- **Jensen et al. 2024, "Clocked dynamics in artificial spin ice", Nat. Commun. 15, 964,
  doi:10.1038/s41467-024-45319-7, arXiv:2306.07388.** VERIFIED. Same islands (220×80×25 nm Py
  stadia), pinwheel arrays 50×50 and 30×30, XMCD-PEEM. flatspin fit: b = 0.38, c = 1, β = 1.3,
  γ = 3.6, h_k = 0.2 T, coupling 0.0013 (theory 0.0025), k_disorder 4 %. Clock fields ±22°
  (10°–35° work), amplitude must be within 3–4 mT: 76.5 mT simulated, 75.8/75.9 mT fitted,
  62 mT and 75 mT in experiment. About one layer of magnets switches per pulse. No repeated runs
  or disorder statistics.
- **Jensen & Tufte 2020, "Reservoir computing in artificial spin ice", ALIFE 2020,
  doi:10.1162/isal_a_00268.** UNVERIFIED (403). Input bits in the field angle; kernel quality K,
  generalisation G, capacity Q = K − G on 220 sequences of 100 bits. A reusable separability
  metric.
- **Gartside et al. 2022, Nat. Nanotechnol. 17, 460–469, doi:10.1038/s41565-022-01091-7.**
  VERIFIED (abstract). History-dependent fading memory under field cycles, FMR readout.
- **Stenning et al. 2024, Nat. Commun. 15, 7377, doi:10.1038/s41467-024-50633-1.** VERIFIED.
  Minor-loop inputs in field windows of 35–42 mT (square) and others; ~300 FMR channels per input;
  only software repeats, no same-sample or device-to-device numbers.
- **Taniguchi 2025, arXiv:2503.12957.** VERIFIED. 72-cell honeycomb, LLG with α = 0.01, 5 ns
  pulses; memory capacity peaks at 5.69.
- **Gap:** no source quantifies how differently two nominally identical arrays respond. For
  computing that is noise; for us it is the signal.

## 2. Point dipole vs micromagnetics vs experiment

- **flatspin, Phys. Rev. B 106, 064408 (2022), arXiv:2002.11401.** VERIFIED. Generalised
  Stoner–Wohlfarth astroid; square 220×80×25 nm: b = 0.4, β = γ = 3, h_k = 0.186; MuMax3-matched
  set b = 0.38, β = 1.5, γ = 3.2 (MuMax3 cell size and damping not reported). Update rule:
  deterministic, the spin furthest past threshold flips first. A simpler criterion gave a "very
  different" reversal in pinwheel ASI: published context for our 21 % update-rule effect.
  Thermal model is a random field without physical time.
- **Paterson, Macauley, Macêdo 2021, Adv. Theory Simul., doi:10.1002/adts.202100109,
  arXiv:2103.14643.** VERIFIED. Point dipole vs Stoner–Wohlfarth dipole vs MuMax3 (470×170×10 nm,
  A = 13 pJ/m, Ms = 800 kA/m, α = 0.02, 10 µT field steps, relax until torque < 4 mT). Square ice:
  point-dipole models reverse in 2–5 cascades, MuMax3 in 10–14. Point-dipole models need 3–5 %
  disorder to match MuMax3; island end states act as intrinsic disorder.
- **Hotspice, Maes et al. 2025, Comput. Phys. Commun. 313, 109643, arXiv:2409.05580.** VERIFIED.
  Néel–Arrhenius kinetic Monte Carlo (ν₀ = 10¹⁰ Hz, barriers from mumax3), covers µs to s pulses,
  which micromagnetics cannot beyond a few µs. Dumbbell model fixes point-dipole errors.
- **MuMax3 paper, Vansteenkiste et al. 2014, AIP Advances 4, 107133.** VERIFIED. Cell sizes
  0.25–0.5 l_ex (≈ 1.3–2.5 nm for Py); exchange needs neighbour angles below ~20–30°. Our 5 nm
  cells are outside this rule; 4 nm is marginal. No ASI mesh-convergence study was found.

## 3. Avalanches

- **Chern, Reichhardt, Reichhardt 2014, NJP 16, 063051, arXiv:1401.4805.** VERIFIED. Square ice
  critical disorder r_c = σ/H̄_c ≈ 0.0145, τ ≈ 1.31; below r_c system-spanning avalanches, above
  it a cutoff s_m ~ (r − r_c)^(−0.72). Dipolar cutoff 50 lattice constants.
- **Budrikis et al. 2012** (see search 2): chains nucleate at weak sites, cascade, pin.
- Clocking: about one layer per pulse. Strings are 1D, parallel to the field, start at edges.
- Disorder measures are not interchangeable (h_k vs H_c vs a 45° coercive field): convert before
  comparing with r_c.

## 4. Attacker toolkit

- flatspin: ~10⁸ field evaluations per second on a V100 above ~200k spins. VERIFIED.
- Hotspice multi-switching: magnets at least r apart flip together, with a published bound on r
  and the interaction error; GPU convolution for fields. A published parallel local update.
  VERIFIED.
- No ML surrogate for field-driven ASI found.

## What this changes in our plan

- **Mesh convergence stays**, target ≤ 2.5 nm; use the three published astroids for
  220×80×25 nm as a reference.
- **144-island array:** reuse Paterson's quasi-static MuMax3 protocol; compare our window with
  the clocking paper's 75–76.5 mT.
- **Damping:** switching in flatspin and Hotspice is quasi-static, so damping should matter
  mainly with short pulses. For realistic pulse lengths use kinetic Monte Carlo (Hotspice)
  rather than more damping sweeps. Budget training loops near the coercive field.
- **Attacker:** reuse the K/G/Q protocol and memory capacity; take flatspin throughput and the
  Hotspice parallel bound as the attacker's realistic cost.
- **Avalanche reach:** published bounds exist; convert our disorder to Chern's r instead of a
  fresh study.

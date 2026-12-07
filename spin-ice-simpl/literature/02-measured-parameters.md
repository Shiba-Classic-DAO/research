# Literature search 2: measured parameters to calibrate the simulation

**Status:** report of an automated search (7 December 2026), not yet re-checked by hand.
VERIFIED = page or full text opened and number seen; UNVERIFIED = snippet only; "(calc)" = our
arithmetic. No published experiment uses ~0.5 ns pulses on 220 × 80 × 25 nm islands: every ASI
experiment found applies quasi-static fields, returns to zero field and then images.

## 1. Switching-field spread

| Source | Islands | Spread | Check |
| --- | --- | --- | --- |
| Gilbert et al. 2015, PRB 92, 104417, arXiv:1508.06330 | Ni81Fe19 220×80×25 nm, 360 nm spacing, MFM | Gaussian coercivity σ = 5 % of mean fits the reversal curve | VERIFIED |
| Bingham et al. 2021, PRL 127, 207203, arXiv:2110.03596 | Ni80Fe20 220±11 × 80±8 nm, 15 nm, a = 320 nm | random field 19.2 ± 1.0 Oe around 426.6 Oe, ≈ 4.5 % (calc), includes interaction randomness | VERIFIED |
| Kohli et al. 2011, PRB 84, 180412(R), arXiv:1106.1394 | 220×80×25 nm, a = 320–880 nm | edge roughness 4.3 nm; in OOMMF ±80 Oe coercivity spread for one island | VERIFIED |
| Budrikis et al. 2012, PRL 109, 037203, arXiv:1111.6491 | 280×85×30 nm, a = 400 nm | ≈ 17 % (calc); cites Pollard 60 Oe on 320 Oe ≈ 19 % | VERIFIED |
| Daunheimer et al. 2011, PRL 107, 167201, arXiv:1108.6071 | patterned alloy magnets | up to 6 %; 3.3 % connected kagome | VERIFIED (abstract) |
| flatspin / Jensen et al. 2024 (clocking, Nat. Commun. 15, 964) | 220×80×25 nm | k_disorder 5 % (flatspin), 4 % fitted to PEEM | VERIFIED |

## 2. Gilbert damping of permalloy

| Source | Sample | α | Check |
| --- | --- | --- | --- |
| Zhao et al. 2016, Sci. Rep. 6, 22890, arXiv:1602.07325 | sputtered Py, 30 nm / 3 nm | 0.0064 ± 0.0001 (30 nm, 300 K); 0.0126 (3 nm); bulk 0.0055; α rises ~1/d | VERIFIED |
| Nembach et al. 2013, PRL 110, 117201, arXiv:1210.8118 | Ta/Py 10 nm/Si3N4, ellipses 480–120 nm | film 0.0074; intrinsic 0.0050; nanomagnets up to +40 % by mode and size | VERIFIED |
| Taniguchi 2025, arXiv:2503.12957 (simulation) | honeycomb ASI | used α = 0.01, 5 ns pulses | VERIFIED |
| Paterson et al. 2021, arXiv:2103.14643 (simulation) | 470×170×10 nm | used α = 0.02 | VERIFIED |

Net: a 25 nm film is about 0.006–0.008; patterned islands up to ~1.4× that, roughly
0.007–0.011. No α was found measured on 220 × 80 × 25 nm islands, and no paper extracts α from a
few switching measurements.

## 3. Msat, anisotropy, thermal stability

- Zhao 2016: 4πM_eff ≈ 10.4 kG at 300 K (30 nm), M_s ≈ 830 kA/m (calc). VERIFIED.
- Kohli 2011 simulations: M_s = 860 kA/m, A = 13 pJ/m as literature values. VERIFIED.
- Koraltan et al. 2020, PRB 102, 064410, arXiv:2006.03828: M_s = 790 kA/m; string-method barriers
  up to 35 % lower than mean-barrier estimates. VERIFIED.
- Gilbert 2015: 220 × 80 × 25 nm islands are frozen at room temperature. VERIFIED.
- Jensen et al. 2024: fitted dipolar coupling 0.0013 vs 0.0025 in theory, likely oxidation, so the
  effective moment is below nominal. VERIFIED.

## 4. Repeatability of the same field protocol on the same sample

- Gilbert 2015: field at 45° ± 0.5°, array coercivity ≈ 65 mT. Overlap between consecutive
  loops saturates near (never at) 1.0 after a few loops; several training loops are needed just
  above the coercive field; away from it the state repeats after one loop. The authors blame the
  ±0.5° alignment; deliberate misalignment lowers the overlap. VERIFIED.
- Bingham 2021: avalanches along 1D columns, consistent with the 1D random-field Ising model over
  10 arrays. VERIFIED.

## 5. Readout

- MOKE: ensemble loop only (50 µm spot ≈ 40 000 islands). VERIFIED.
- MFM: per-island state at remanence, whole arrays (L ≤ 100) in one image. VERIFIED.
- XMCD-PEEM with in-situ fields: 5 100 magnets. VERIFIED.
- Remanence FMR "spectral fingerprinting" (Vanstone et al. 2022, NJP, arXiv:2106.04406):
  population-level only. VERIFIED (abstract).
- Electrical (re-checked 7 December 2026; the earlier one-line summary overstated both):
  - **Hu et al. 2023, "Distinguishing artificial spin ice states using magnetoresistance effect
    for neuromorphic computing", Nat. Commun., doi:10.1038/s41467-023-38286-y, PMC10160026.**
    VERIFIED (abstract only; full text not retrievable). Tri-axial ASI on a permalloy base layer
    with a Cu spacer; lateral transport resolves *different global spin states*. Not a
    per-island readout; no readout time in the abstract.
  - **Kurenkov et al., "Perpendicular-anisotropy artificial spin ice with spontaneous
    ordering", arXiv:2408.12182 (2024; journal DOI 10.1038/s44172-025-00499-y).** VERIFIED
    (full-text PDF). Out-of-plane Co/Pt nanomagnets (disks, 140–800 nm), not in-plane
    permalloy ellipses. Anomalous Hall readout on Hall bars: a 5 × 5 lattice shows 25 binary
    steps in a field sweep (global signal). **Reading all 25 individual states is a COMSOL
    simulation** with 5 electrode pairs per side, not an experiment. The authors say the
    average magnetisation can be tracked with nanosecond resolution, while per-island
    quantities "may be slower"; their transport measurements ran on timescales of tens of
    seconds, at room temperature.
  - Conclusion: no experiment found yet that reads individual in-plane islands electrically
    and fast. A fast global signal exists; per-island electrical readout is a proposal, and for
    perpendicular magnets.
- No per-image acquisition times found.

## 6. Point dipole vs micromagnetics, mesh

- flatspin (PRB 106, 064408): square ice 220×80×25 nm h_k = 0.186 T, b = 0.4, β = γ = 3,
  k_disorder 5 %. Against MuMax3 (4 × 4 square ice, 44°) switching order agrees well at weak
  coupling and degrades below ~450 nm spacing; flatspin at 300 nm best matches MuMax3 at 380 nm.
  VERIFIED.
- Kohli 2011: OOMMF cells 5 × 5 × 5 nm, real SEM shapes needed for the angular dependence of
  H_c. VERIFIED.
- MuMax3 paper (Vansteenkiste 2014): cell 0.25–0.5 l_ex, i.e. about 1.3–2.5 nm for permalloy.
  VERIFIED.

## Consequences for our assumptions

- **5 % spread:** right for this island (4–5 % from two independent fits). Sweep 3–10 %. The
  spread behaves like edge-shape disorder, so per-island shape or anisotropy disorder may be more
  faithful than an Msat spread.
- **α = 0.02 is too high.** Use ~0.008–0.01 and sweep 0.006–0.015.
- **0.5 ns pulses are probably the real problem.** Experiments are quasi-static. Our strong
  damping dependence is a sign of a precessional, pulse-limited regime that real samples never
  see. Relaxing under field after each pulse, or pulses of 5–10 ns and longer, should reduce it.
- **Field:** 70–110 mT fits a field near 45° (array coercivity ≈ 65 mT).
- **0 K is fine for the final state**, but model field-angle and amplitude jitter (≈ 0.5°, ≈ 1 mT)
  and expect a few training loops near the coercive field.
- **Effective M_s** about 790–830 kA/m or lower is safer than 860 kA/m.

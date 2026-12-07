# Literature search 3: SIMPL / public PUF theory, modelling attacks, protocols

**Status:** report of an automated search (7 December 2026), not yet re-checked by hand.
VERIFIED = opened and claim seen; UNVERIFIED = snippet or abstract listing only. Several primary
PDFs (ePrint 2009/255, 2011/189, HAL) could not be read; the 2022 JCE survey was used instead.

## 1. SIMPL and public PUFs

- **Rührmair 2009, ePrint 2009/255.** VERIFIED (abstract). Any digital simulation must be
  detectably slower than the real system. Nothing on model accuracy, noise or calibration.
- **Rührmair 2011, "SIMPL Systems as a Keyless Cryptographic and Security Primitive", ePrint
  2011/189.** Abstract VERIFIED, body UNVERIFIED: unclonability plus the cost of simulation; a gap
  of a constant factor c > 1 (c = 2 as example), assuming the simulation cannot be parallelised.
- **Rührmair 2022, "Secret-free security: a survey and tutorial", J. Cryptographic Engineering
  12:387–412, doi:10.1007/s13389-021-00283-6.** VERIFIED (full text). The best single citation.
  - The adversary gets the full internal state and the simulator.
  - Identification is secure only if t_Pred ≥ 2·t_Lat + k·t_Meas; the adversary may spread the
    simulation over k computers, so parallelism is part of the model.
  - Errors are tolerated by relaxing the decision rule. Pre-simulating CRPs for the verifier
    creates new secrets.
  - Ideal: responses fast to verify (e.g. a differential-equation residual) but slow to compute;
    called hard and a would-be breakthrough. An energy-minimum check of a spin-ice state fits.
  - Lists 12–24 SIMPL/PPUF candidates; nothing on calibrating model parameters.
- **Rührmair et al. 2010, electrical SIMPL, WISTP 2010, ePrint 2009/278.** VERIFIED (abstract).
  SRAM skew and cellular non-linear networks; the CNN is our closest analog precedent.
- **Beckmann, Potkonjak 2009, Information Hiding, doi:10.1007/978-3-642-04431-1_15.**
  UNVERIFIED. Delay-based PPUF.
- **Potkonjak, Goudar 2014, "Public Physical Unclonable Functions", Proc. IEEE 102(8):1142–1156,
  doi:10.1109/JPROC.2014.2331553.** VERIFIED. First-generation PPUFs needed ultra-accurate timing;
  both sides need seconds of computation. Open problem "stability": supply noise, temperature and
  ageing are hard to model and must not erode the gap.
- **Majzoobi, Koushanfar 2011, "Time-Bounded Authentication of FPGAs", IEEE TIFS 6(3):1123–1135,
  doi:10.1109/TIFS.2011.2131133.** VERIFIED. **The direct precedent for sending conditions with
  the answer:** the prover sends on-chip temperature and voltage readings first, the challenge is
  calibrated linearly, the verifier holds a characterised public delay model and accepts only
  answers inside a time bound. Per-chip calibration costs too much test time, so coefficients are
  averaged over sample devices; threshold 0.15; tested at 10 °C / 0.9 V against 37 °C / 1 V. The
  self-reported sensor value is not treated as attacker-controlled.
- No dedicated paper on why PPUFs failed was found; the critique is the proposers' own open
  problems.

## 2. Modelling attacks and challenge budgets

- **Rührmair et al. 2010, "Modeling Attacks on Physical Unclonable Functions", CCS 2010, ePrint
  2010/251.** VERIFIED (abstract). LR and ES break arbiter and RO PUFs of any size; XOR,
  lightweight and feed-forward PUFs up to a size. Extended: IEEE TIFS 8(11), 2013 (UNVERIFIED).
- **Becker 2015, CHES, doi:10.1007/978-3-662-48324-4_27.** UNVERIFIED. Reliability attack:
  repeated noisy readings reveal closeness to the decision boundary; a commercial RFID PUF cloned
  with under 200 ms of measurement. Our repeated noisy readouts leak the same kind of information.
- **Wisiol et al. 2021, ePrint 2021/555.** VERIFIED (abstract). Neural networks need far fewer
  CRPs than LR.
- **Wisiol et al. 2020, "Splitting the Interpose PUF", TCHES 2020(3).** UNVERIFIED.
- **Ganji, Tajik, Seifert 2016, PAC learning of arbiter PUFs, JCE 6:249–258.** UNVERIFIED.
  Provable sample-size bounds.
- **Yu et al. 2016, "A Lockdown Technique to Prevent Machine Learning on PUFs", IEEE TMSCS,
  doi:10.1109/TMSCS.2016.2553027.** VERIFIED. The model for a challenge budget: challenges from a
  counter, never repeated; the device releases its answer only after the server proves knowledge
  of the first half; authentications d = R_limit / (L(r1) + L(r2)). Example: an 8-XOR 128-stage
  PUF breaks at ~300 000 CRPs, fewer than 150 authentications at 1 000 bits per side. R_limit set
  empirically or by PAC bounds.
- No PUF paper fitting and extrapolating learning curves was found: the budget must be tied to a
  target error rate (the fuzzy extractor's correction capacity), and the extrapolation method
  would be our own contribution.

## 3. Protocols

- **Dodis, Ostrovsky, Reyzin, Smith 2004/2008, fuzzy extractors, ePrint 2003/235.** VERIFIED
  (abstract).
- **Boyen 2004, reusable fuzzy extractors, CCS.** UNVERIFIED: standard fuzzy extractors are
  insecure when the same source is enrolled several times.
- **Canetti et al. 2016, reusable fuzzy extractors for low-entropy distributions, Eurocrypt,
  ePrint 2014/243.** VERIFIED (abstract). Fits "a new key per use from fresh challenges".
- **Delvaux et al. 2015, helper data algorithms, IEEE TCAD 34(6), doi:10.1109/TCAD.2014.2370531.**
  UNVERIFIED. Helper-data leakage and manipulation.
- **Herder et al. 2014–2016, trapdoor computational fuzzy extractors, ePrint 2014/938.** VERIFIED
  (abstract). Security from LPN; stateless PUF.
- **Gassend et al. 2002, controlled PUFs, ACSAC.** UNVERIFIED. Challenges and responses hashed.
- **Kursawe et al. 2009, reconfigurable PUFs, HOST, doi:10.1109/HST.2009.5225058.** UNVERIFIED.
- **Rührmair, van Dijk 2013, PUFs in security protocols, IEEE S&P.** UNVERIFIED. Bad-PUF and
  reuse attack models.

## 4. Physical dynamical systems as PUFs

- **Pappu et al. 2002, Physical One-Way Functions, Science 297:2026.** UNVERIFIED.
- **Rührmair et al. 2013, "Optical PUFs Reloaded", ePrint 2013/215.** VERIFIED (abstract). Linear
  optical PUFs are learnable; non-linear structures are required.
- **Charlot et al. 2021, Hybrid Boolean Networks as PUFs, IEEE Access 9:44855,
  doi:10.1109/ACCESS.2021.3066948, arXiv:1907.12542.** VERIFIED (abstract). Response captured
  during a chaotic transient; N = 256, μ_inter 0.40, μ_intra 0.05; no independent attack found.
- Nanomagnetic PUFs (Kehayias 2020; Zhang 2022): static random states, see search 1.

## What the study must address

1. **The defining requirement is currently violated:** the physical answer must be faster than
   any (parallel) simulation, t_Pred ≥ 2·t_Lat + k·t_Meas. Minutes of MFM against seconds of GPU
   inverts it. Show a credible fast readout, or present the object as a strong PUF.
2. **A challenge budget does not bound a SIMPL attacker.** With a public description, the
   attacker can generate unlimited training pairs offline with the simulator. Budgets only limit
   pairs taken from the device. Choose one model and state it:
   - public model → time-bounded authentication only, no long-term key;
   - private model → a conventional strong PUF, where a Lockdown-style budget applies.
3. **Cite Majzoobi & Koushanfar 2011 for calibration**, and add what they leave out: a
   self-reported temperature or fitted damping is an input the prover controls. Cite Potkonjak &
   Goudar 2014: stability under environmental variation is the main open problem; our "1 % model
   error vs thermal noise" result quantifies it.
4. **Repeated noisy readouts and helper data leak:** Becker 2015, Delvaux 2015; for per-use keys,
   reusable fuzzy extractors (Boyen 2004, Canetti 2016) or Herder et al.
5. **Tie the budget to a target error rate**, state the extrapolation method as our own, and
   report how nonlinear the system is.

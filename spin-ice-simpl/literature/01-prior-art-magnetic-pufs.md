# Literature search 1: prior art on magnetic and nanomagnetic PUFs

**Status:** report of an automated search (7 December 2026), not yet re-checked by hand.
Each source is marked VERIFIED (the page was opened and the claim seen) or UNVERIFIED (search
snippet only). Treat UNVERIFIED numbers as leads, not facts.

## Verdict on novelty

No published work was found that uses artificial spin ice, or any dipolar-coupled nanomagnet
array driven by field-pulse challenges, as a PUF or as a SIMPL / public PUF.

Searched: arXiv API (`abs:"spin ice" AND abs:security` → 0; "spin ice" with unclonable, PUF,
authentication, cryptographic or security → 0; `abs:PUF` with magnet, spintronic, skyrmion,
domain wall, magnonic or spin wave → 22 hits, all checked, none relevant;
`abs:unclonable AND abs:magnetic` → 6, listed below) and about 15 web searches.

**Gap:** IACR ePrint and IEEE Xplore full text were not searched systematically (several
publisher pages answered 403), and conference abstracts (APS March Meeting, Intermag) only in
part. Still to do: Google Scholar for "spin ice" with PUF or unclonable, IEEE Xplore for
"nanomagnet" with PUF.

Closest hits:
- **Kehayias et al. 2020:** micromagnet array as fingerprint, but static random polarities read
  by NV imaging. No coupling, no field challenges.
- **Zhang et al. 2022:** 15 × 15 nanomagnet array, but independent magnets switched
  stochastically by current. No interaction, no field sequence.
- **Domain-wall memory PUFs (Iyengar, Ghosh 2014–2016; USF patent):** pulse challenge,
  pinning from process variation, nonlinear response. The closest conceptual analogue, but in
  nanowires, not a frustrated 2D lattice.
- **ASI physics (Gilbert 2015; Budrikis 2012):** not about security, but the physics we rely
  on: reproducible microstates after field cycling, and switching-field disorder.

No magnetic public PUF / SIMPL candidate was found at all.

## Sources

| # | Source | What | Numbers | For us | Check |
| --- | --- | --- | --- | --- | --- |
| 1 | Rührmair 2009, SIMPL Systems, IACR ePrint 2009/255 | definition; no implementation | – | must cite | VERIFIED |
| 2 | Beckmann, Potkonjak 2009, public PUFs, Information Hiding, LNCS 5806 | first PPUF, XOR circuits, execution–simulation gap | critiques: needs very high clock resolution | must cite | UNVERIFIED |
| 3 | Rührmair et al. 2009/2010, electrical SIMPL, WISTP 2010, ePrint 2009/278 | SRAM skew designs, cellular non-linear networks | – | must cite; CNN = coupled nonlinear lattice | UNVERIFIED |
| 4 | Kehayias et al. 2020, J. Appl. Phys. 127(20), doi:10.1063/5.0005335, arXiv:2002.07952 | random micromagnet bars read by NV magnetometry | none in abstract | closest magnetic-array PUF; readout method | VERIFIED (abstract) |
| 5 | Zhang et al. 2022, Sci. China Inf. Sci. 65, 122405, doi:10.1007/s11432-021-3270-8 | 15 × 15 CoFeB dots, stochastic current switching, Hall readout | inter-HD 0.508; over 100 reconfigurations 0.449–0.541; intra-HD only estimated ≈ 0 | must cite; entropy from switching, not fabrication | VERIFIED (full text) |
| 6 | Finocchio et al. 2020, J. Appl. Phys., doi:10.1063/5.0013408, arXiv:1910.12464 | SOT-MRAM PUF, 16 × 16 simulated | none in abstract | must cite | VERIFIED (abstract) |
| 7 | Wang et al. 2025, arXiv:2508.16405 | reconfigurable PUF on fabricated SOT-MRAM chips | 1 Kbit chip (news release) | state of the art | VERIFIED (abstract); size UNVERIFIED |
| 8 | Iyengar, Ramclam, Ghosh 2014, IEEE HOST, doi:10.1109/HST.2014.6855587 | domain-wall memory PUF | up to 10× lower power than SRAM PUF | closest analogue | VERIFIED (abstract) |
| 9 | Iyengar, Ghosh et al. 2016, ACM JETC, doi:10.1145/2809781 | DWM PUFs vs ML and magnetic-field attacks | ~50 % inter-HD, 10–20 % intra-HD | field-attack framing | UNVERIFIED |
| 10 | US patent 9,859,018 (2017), DWM PUF | shift-pulse challenge, pinning sets velocity | – | patent prior art on pulse-parameter challenges; check claims | UNVERIFIED |
| 11 | Huber, Bandyopadhyay 2026, AIP Advances 16, 025216, doi:10.1063/9.0000966, arXiv:2510.02574 | micromagnetic simulation, defects set STT-MRAM write time | inter-HD 0.479 (snippet) | closest in method: simulation only, defects as fingerprint | VERIFIED (abstract); number UNVERIFIED |
| 12 | Spasojevic et al. 2025, arXiv:2507.14213 | magneto-ionic FeCoN dots, Kerr readout, RNG and PUF | – | magnetic dot-array PUF, uncoupled | VERIFIED (abstract) |
| 13 | Edwards et al. 2025, IEEE TCAD 44(1), doi:10.1109/TCAD.2024.3434362 | logic locking with nanomagnet logic | – | optional | VERIFIED (metadata) |
| 14 | Gilbert et al. 2015, Phys. Rev. B 92, 104417, arXiv:1508.06330 | reproducible ASI microstates after field cycling | several training cycles needed near the coercive field | evidence for low intra-HD; conditioning needed | VERIFIED |
| 15 | Budrikis, Politi, Stamps 2012, PRL 109, 037203, arXiv:1111.6491 | Gaussian switching-field disorder model | related paper arXiv:1401.4805: critical disorder σ/⟨H_c⟩ ≈ 0.0145 for square ice | disorder model and range | UNVERIFIED |
| 16 | Jensen et al. 2022, flatspin, Phys. Rev. B 106, 064408, arXiv:2002.11401 | GPU point-dipole simulator | – | our simulator; also the attacker's | VERIFIED (abstract) |
| 17 | Vanstone et al. 2022, New J. Phys., doi:10.1088/1367-2630/ac608b, arXiv:2106.04406 | microstate readout by remanence FMR spectra | – | candidate fast readout | VERIFIED (abstract) |
| 18 | Gartside et al. 2022, Nat. Nanotechnol. 17, 460–469, doi:10.1038/s41565-022-01091-7 | field-protocol inputs, spin-wave readout, reservoir computing | – | reviewers will ask how a PUF differs from a reservoir; a good reservoir is learnable | UNVERIFIED |

Also relevant: Libal et al. 2011, return-point memory in ASI (arXiv:1108.3584); Priyanka et
al. 2025, memory of topologically constrained disorder in Shakti ASI (arXiv:2512.21767),
reported to find sequence-dependent memory absent in square ice (VERIFIED from arXiv
summaries). Both bear on how much the order of a challenge sequence matters in a square
lattice.

## Gaps this study would fill

- No magnetic PUF above reports a modelling-attack result or field-pulse CRP statistics.
- No source gives intra-HD under thermal noise for coupled nanomagnets.
- The exposure: a realistic open simulator (flatspin) is also the attacker's tool.

## Re-check, 7 December 2026 (evening)

Two further web searches ("artificial spin ice" with "physical unclonable function"; nanomagnet
array PUF with dipolar coupling and field challenges, 2025–2026). Still no work using artificial
spin ice or a dipolar-coupled nanomagnet array with field challenges as a PUF. New leads:
- Phys. Rev. Applied, doi:10.1103/zk8l-5173: interacting Fe3O4 nanoparticle assemblies after
  field conditioning as magnetic tags. Adjacent (collective magnetic state used as a tag), not
  a lattice with CRPs. UNVERIFIED (search snippet).
- Kehayias et al. 2020 (source 4): NV-diamond readout of up to 10^4 micromagnet states in a few
  seconds. UNVERIFIED (search snippet). Relevant for the readout time of a SIMPL device.
The IEEE Xplore and Google Scholar gap named above remains.

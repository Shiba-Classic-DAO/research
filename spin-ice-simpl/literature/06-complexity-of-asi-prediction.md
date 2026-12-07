# Literature search 6: computational complexity of predicting spin ice and related systems

**Status:** report of an automated search (7 December 2026), not re-checked by hand. Read levels:
ABSTRACT = abstract or publisher/arXiv listing read; FULL = text read (first pages only where
noted); SUMMARY = read through an automatic page summary, not the PDF; CITING = only seen as
attributed in another paper. Almost nothing was read in full. Used by
[theory/THEORY.md](../theory/THEORY.md).

## Result of the search

No paper was found that proves P-completeness, P-hardness, NP-hardness or PSPACE-hardness for
predicting artificial spin ice, nanomagnetic logic (NML), magnetic QCA or dipolar nanomagnet
arrays. The search was targeted (ASI, NML and QCA together with complexity, P-complete,
NP-hard, PSPACE, Turing, universal, crossing), not exhaustive.

## 1. Spin ice, NML, QCA

- Placement and routing of field-coupled nanocomputing circuits (QCA included) is NP-complete
  (Walter, Wille, Drechsler et al., ACM JETC 2019). A layout result, not a dynamics result.
  CITING (PDF listed, not opened).
- Floreen & Orponen, "On the computational complexity of analyzing Hopfield nets", Complex
  Systems 3 (1989) 577–587: counting stable states is #P-complete; the size of an attraction
  domain is NP-hard. FULL (first pages).

## 2. Threshold and majority automata networks

- Goles & Montealegre, "Computational complexity of threshold automata networks under different
  updating schemes", TCS 559 (2014) 3–19, doi:10.1016/j.tcs.2014.09.010. ABSTRACT; that
  sequential and synchronous update are P-complete is CITING. Whether the hardness uses
  symmetric weights is unverified.
- Goles & Montealegre, "The complexity of the majority rule on planar graphs", Adv. Appl. Math.
  64 (2015) 111–123, doi:10.1016/j.aam.2014.11.005. ABSTRACT (reduction from a special case of
  monotone CVP); "P-complete on planar graphs" is CITING.
- Goles, Montealegre, Perrot, Theyssier, "On the complexity of two-dimensional signed majority
  cellular automata", JCSS 91 (2018) 1–32, doi:10.1016/j.jcss.2017.07.010. ABSTRACT:
  non-uniform symmetric signed majority on the 2D grid is Turing universal with a P-complete
  prediction problem. Closest known result to frustrated spin ice.
- Montealegre & Ríos-Wilson, "The Two-Dimensional Majority Rule is P-Complete",
  arXiv:2610.04311 (October 2026). ABSTRACT and SUMMARY of the introduction: synchronous
  majority on the 2D torus is P-complete; crossing by temporal encoding.
- Goles, Montealegre-Barba, Todinca, TCS 504 (2013) 73–82: freezing strict majority in NC for
  maximum degree ≤ 4, P-complete for ≥ 5. CITING (threshold unverified).
- Goles, Montealegre, Salo, Törmä, "PSPACE-completeness of majority automata networks", TCS 609
  (2016) 118–128, arXiv:1501.03992: PSPACE-complete under block-sequential update. CITING.
- Goles & Montealegre, Information and Computation 274 (2020) 104537: asynchronous majority
  prediction in NC on the 2D von Neumann lattice, NP-complete for d ≥ 3. CITING.
- Freezing automata (Goles, Maldonado, Montealegre, Ollinger 2017 and 2020; Goles, Maldonado,
  Montealegre, Ríos-Wilson 2021; Concha-Vega, Goles, Montealegre, Perrot, arXiv:2509.16065;
  Goles, Montealegre, Perrot, arXiv:2101.04204). CITING or ABSTRACT.

## 3. Sandpiles

- Moore & Nilsson, "The computational complexity of sandpiles", J. Stat. Phys. 96 (1999)
  205–224, arXiv:cond-mat/9808183: in NC for d = 1, P-complete for d ≥ 3, d = 2 open. ABSTRACT.
- Gajardo & Goles, "Crossing information in two-dimensional sandpiles", TCS 369 (2006)
  463–469: no crossing in the von Neumann 2D sandpile; with radius 2, crossing and P-complete.
  ABSTRACT via a citing source.
- Nguyen & Perrot, arXiv:1709.00464 (crossing for scaled continuous neighbourhoods). ABSTRACT.
- Formenti & Perrot, survey, Fundamenta Informaticae 171 (2020) 189–219, arXiv:1909.12150:
  the 2D BTW sandpile is still open. ABSTRACT.
- Goles & Martin, arXiv:1010.1416: avalanche prediction in the 2D Kadanoff sandpile P-complete.
  ABSTRACT.
- Concha-Vega, Loubière, Perrot, arXiv:2606.26943 (2026): non-uniform and weighted crossing
  gates in 2D sandpiles; the 2D case stays open. ABSTRACT.

## 4. Circuit value problem

- Goldschlager, "The monotone and planar circuit value problems are log space complete for P",
  SIGACT News 9(2) (1977) 25–29. Title checked in a bibliography only (CITING). Planar CVP with
  negation and monotone CVP are P-complete.
- Ladner, SIGACT News 7(1) (1975) 18–20: CVP is P-complete. CITING.
- Planar monotone CVP is in NC: Delcher & Kosaraju, SIAM J. Comput. 24(2) (1995) 369–375
  (CITING); Yang 1991 (CITING, venue unverified); Ramachandran & Yang, Algorithmica (layered,
  ABSTRACT) and SIAM J. Comput. 25(2) (1996) 312–339 (CITING).

## 5. Hopfield networks and Ising dynamics

- Moore, "Majority-vote cellular automata, Ising dynamics, and P-completeness", J. Stat. Phys.
  88 (1997) 795–805, arXiv:cond-mat/9701118: P-complete in d ≥ 3. ABSTRACT.
- Haken & Luby (1988): planar Hopfield network with exponential convergence time. CITING, venue
  unverified.
- Parberry & Tseng, NIPS 1996: polynomial convergence with polynomially bounded weights.
  ABSTRACT and SUMMARY.
- Schäffer & Yannakakis, SIAM J. Comput. 20(1) (1991): stable state of a Hopfield network
  PLS-complete; the optimum reached by the standard algorithm PSPACE-complete (pivot rule
  unverified). CITING.
- Godbeer (1987) and Lipscomb, Godbeer, Luby (1988) on stable configurations. Reference lists
  only.
- Random-field Ising avalanches (Sethna et al.): no complexity result found.

## 6. Hysteresis networks

- No complexity result found. van Hecke, arXiv:2107.06556, and Teunisse & van Hecke,
  arXiv:2404.11344: transition graphs of interacting hysterons. ABSTRACT.

## 7. Logic, crossings and clocking in spin ice and NML (no complexity results)

- Jensen, Folven, Tufte, "Computation in artificial spin ice", ALIFE 2018. ABSTRACT.
- Jensen et al., "Clocked dynamics in artificial spin ice", Nat. Commun. 15, 964 (2024),
  arXiv:2306.07388: astroid clocking with a global field. ABSTRACT.
- Gypens, Leliaert, Van Waeyenberge, "Balanced magnetic logic gates in a kagome spin ice",
  Phys. Rev. Applied 9, 034004 (2018): NAND/NOR from 19 magnets, simulated. ABSTRACT.
- Arava et al., "Computational logic with square rings of nanomagnets", Nanotechnology 29,
  265205 (2018): experimental chains and NAND/NOR prototype. ABSTRACT.
- Caravelli & Nisoli, "Logical gates embedding in artificial spin ice", New J. Phys. 22 (2020)
  103052: reprogrammable gates; chaining limited by degeneracy. ABSTRACT.
- Pulecio & Bhanja, J. Appl. Phys. 107, 034308 (2010): experimental coplanar wire crossing in
  magnetic cellular automata. ABSTRACT.
- Imre et al. (Science 2006), magnetic QCA majority gate. CITING, details unverified.

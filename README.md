# Shiba Classic research

Concept papers from the Shiba Classic community, published in the open.

Each paper gets its own folder: the text, its sources, and any proof-of-concept code. Every
figure in a paper is checked at its source before it is published here. A short blog post on
[shibaclassic.io](https://shibaclassic.io/en/blog/) introduces each paper in six languages.

Terms such as qubit, ML-DSA or zero-day are explained in the
[glossary](https://shibaclassic.io/en/glossary/).

## Papers

- [Rotating Shares, Stable Address](rotating-shares/README.md): proactive secret sharing for
  a wallet whose address stays stable while the key shares rotate. Concept paper with a
  proof of concept.
- [Physics-Bound Keys](physics-bound-keys/README.md): a key derived or wrapped by chip
  physics (a PUF), paired with the post-quantum signature ML-DSA, and the limits of the idea.
  Concept paper.
- [One Key, One Use](hash-based-signatures/README.md): hash-based signatures (XMSS, LMS)
  as one-time sub-keys under a stable public key, the cost of keeping state, and where chains
  stand. Concept paper.
- [PQ-Hardened, Not PQ-Safe](pq-hardened-wallets/README.md): which parts of a wallet can use
  post-quantum methods today, and an architecture that makes a later migration an update.
  Concept paper.
- [DAO Treasury with M-of-N Approval](dao-treasury/README.md): a treasury no single member
  can empty, built on the Squads v4 multisig, with approvals also signed with ML-DSA. Concept
  paper with the public reference code
  [keymesh-treasury](https://github.com/Shiba-Classic-DAO/keymesh-treasury).
- [Physics Instead of Math](physics-instead-of-math/README.md): two visions that replace the
  key's mathematical link with physics (a key in a qubit, entanglement as a bridge), why each
  fails as stated, and what research comes closest. Vision, not a design.
- [Post-Quantum Readiness of a Community Token](pq-readiness/README.md): every contract and
  program of Shiba Classic, measured on chain: which can move to post-quantum signatures later,
  which must change before they are deployed, and a roadmap whose steps start when their
  preconditions are met. Inventory and concept paper.
- [The Structure-Hiding Problem for Algebraic Lattices](structure-hiding/README.md)
  asks whether fast private module arithmetic can coexist with public equations that look dense.
  The preprint gives proofs, executable checks and results for 24 candidate families.

## Studies in progress

- [Spin Ice as a SIMPL System](spin-ice-simpl/README.md): can a grid of nanomagnets act as a
  public PUF, an object anyone may simulate but only its holder can answer fast enough? GPU
  simulations with flatspin, first results and open questions. Not yet a paper. Its theory part
  is a complete but externally unchecked proof draft that predicting such an array is
  P-complete ([overview with pictures](spin-ice-simpl/theory/README.md)).

## Licence

- **Texts, figures and data**: [Creative Commons Attribution 4.0 International](LICENSE)
  (CC BY 4.0). You may share and adapt them, also commercially, as long as you credit
  Shiba Classic and link the source.
- **Code**: [Apache License 2.0](LICENSE-CODE).

A paper is a concept, not an audit and not investment advice. Code in this repository is a
proof of concept and has not been audited.

## Contact

Questions and corrections: open an issue in this repository.

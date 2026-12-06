# Physics Instead of Math: two visions and their limits

**Label: Vision, not a design. Nothing here can be built today.** As of 6 December 2026. Ideas
no. 10 and 11 from the Shiba Classic idea collection "Quantum, AI and crypto". This is a thought
experiment. Nothing here has been built, measured or reviewed by a third party. This is not
investment advice.

## In short

Both ideas share one sentence: Shor's algorithm works only because a public mathematical
relation links the public key to the private key. Replace that relation with physics, and no
algorithm has a point of attack.

This paper follows two visions built on that sentence:

- **Vision 10: hide the key in a qubit.** The private key sits in superposition. It is
  "anything", except at the moment it is used.
- **Vision 11: entanglement as the bridge.** The address lives in "our dimension", the private
  key in another. Only an entangled qubit shows which belong together.

Both fail as stated, for basic physical reasons: measurement, no-cloning, no-signalling and
decay. A blockchain needs data that thousands of strangers copy and check. Related research
shows one trade-off. Where physics alone carries the security, only a few parties can verify.
Where anyone can verify, mathematical assumptions come back. The honest bridge for today is
small: quantum key distribution (QKD) between a few custody parties, and post-quantum
signatures such as ML-DSA on chain, once chains accept them.

## 1. Where Shor attacks

A wallet has a [private key](https://shibaclassic.io/en/glossary/#private-key) and a
[public key](https://shibaclassic.io/en/glossary/#public-key). On Bitcoin and Ethereum the
public key is computed from the private key by multiplication on an elliptic curve. Going
forward is easy. Going back is the discrete logarithm problem.

[Shor's algorithm](https://shibaclassic.io/en/glossary/#shors-algorithm) solves discrete
logarithms in polynomial time on a large enough
[quantum computer](https://shibaclassic.io/en/glossary/#quantum-computer) [1]. Proos and Zalka
showed how to run it for elliptic curves over prime fields [2].

Shor needs only the public key and the fixed relation between the keys. It never touches the
private key or its device. So both visions rightly aim at the link, not at the storage. The
question is whether physics can be the link.

## 2. Vision 10: the key in a qubit

A [qubit](https://shibaclassic.io/en/glossary/#qubit) can be in a superposition of 0 and 1. The
vision: put the private key in superposition. Then it is not one fixed value, and an attacker
finds nothing to compute against.

### Why it does not work like that

**Shor attacks the public key.** The public key must be readable and fixed, or nobody could check
a signature. If it is a classical number on a chain, Shor runs on that number. Where the private
key "sits" does not enter the attack.

**Superposition is Shor's tool, not a protection.** Shor's algorithm is a quantum algorithm. It
computes on qubits in superposition. A key in superposition is the kind of object the attacker
already works with, not a hiding place from him.

**Every measurement makes the value classical again.** To sign, the owner must output a classical
signature. Getting a classical result out of a quantum state means measuring it. A joint position
paper of four European security agencies states the rule: a quantum state changes if there is
any non-trivial interaction with it [3]. So the owner disturbs the key just as an attacker would.

**Quantum states cannot be copied.** Wootters and Zurek showed in 1982 that a single unknown
quantum state cannot be cloned [4]. A blockchain is the opposite: every node holds a full copy. A
key that cannot be copied cannot be backed up, and it cannot be part of a replicated ledger.

### How long a qubit holds

The idea list said that qubits hold for micro- to milliseconds. Primary sources show that this
is too short for some platforms:

| system | measured | source |
| --- | --- | --- |
| superconducting transmon, tantalum | lifetime and coherence time with dynamical decoupling above 0.3 ms, 17 devices | Place et al., March 2021 [5] |
| superconducting transmon | T1 median 425 µs, maximum 666 ± 33 µs; echo dephasing T2 median 541 µs, maximum 1057 ± 138 µs | Tuokkola et al., July 2025 [6] |
| one trapped ¹⁷¹Yb⁺ ion | about 5500 s, an exponential fit to measurements that ran up to 960 s | Wang et al., January 2021 [7] |
| nuclear spins in europium-doped yttrium orthosilicate (a memory, not a computing qubit) | six hours | Zhong et al., January 2015 [8] |

The conclusion stands anyway. A wallet key must live for years, and longer coherence does not
touch the other two problems: the owner's own measurement, and the copies a chain needs.

## 3. Vision 11: entanglement as the bridge

The address sits firmly in "our dimension". The private key sits in another. Only an entangled
qubit shows which belong together. The link is then a physical state, not a function, and no
algorithm can invert a state.

In physics, the "dimension" has a concrete meaning: the measurement basis. A qubit can be
measured in different bases, and the wrong basis gives random results. (This sentence is our
plain summary; we could not read the full texts of [9] and [10].) QKD uses this effect. The
BB84 abstract says that an eavesdropper on a quantum channel would likely disturb the
transmission and be detected [9].

### Why it does not work like that

**Entanglement alone transmits no information.** Measuring one half of an entangled pair gives a
random result. Nothing the first party does changes the statistics at the other end. Ghirardi,
Rimini and Weber gave a general argument against superluminal transmission through quantum
measurement in 1980 [11]. So an entangled qubit cannot "show" a verifier anything on its own.
The two sides must compare results over a classical channel. That is ordinary data again.

**Thousands of verifiers, one state.** On a chain, every node checks every signature. If the link
between address and key is a quantum state, each verifier needs its own copy or its own
entangled half. No-cloning forbids making copies from one original [4]. The key holder would
have to prepare a pair for each verifier in advance. That works for a few parties. It does not
work for an open network that anyone may join later.

**The state must survive.** The long-distance experiments below do not store entanglement at
all: the photons are measured when they arrive [12]. Quantum repeaters,
which would store and extend entanglement, are still fundamental research and not practical [3].
The idea list said entanglement lasts "milliseconds to seconds" today. We found no primary
source for that range and leave it out.

**An address must be public data.** A chain names an account by a short classical value that
anyone can read and compare. A quantum state cannot do that, because reading it changes it. If
the address stays classical, something must connect it to the quantum key. That connection is
exactly the public relation the vision wanted to remove.

## 4. What research does exist

### Wiesner's quantum money

Wiesner's "Conjugate coding" appeared in ACM SIGACT News in 1983 [10]. As Aaronson and
Christiano describe it, Wiesner proposed quantum money, and in his setting only the bank that
printed a note can verify it [13].

Aaronson and Christiano proposed public-key quantum money that anyone can verify [13]. They also
give a private-key scheme that stays unconditionally secure. Their public-key scheme is
unconditionally secure only in a black-box version with classical oracles. The concrete version
rests on a hardness assumption about hidden subspaces. In 2022 Bilyk, Doliskani and Gong gave a
polynomial-time quantum algorithm for that underlying problem [14]. Public verification brought
back a mathematical assumption, and that assumption fell.

### One-shot signatures

Amos, Georgiou, Kiayias and Zhandry defined one-shot signatures at STOC 2020 (ePrint 2020/107)
[15]. The public key is classical. The secret key is quantum and can sign exactly one message.
Then it is used up. Classically this is impossible, since a classical key can always be copied.
Their listed applications include quantum money with classical communication and a
"blockchain-less" cryptocurrency [15]. This is the closest living relative of vision 10. But it
does not remove the math:

- Amos et al. argued security relative to a classical oracle. Their ePrint page now reports a bug
  in that proof, pointed out by another researcher. The authors add that this does not indicate
  an actual attack, and that the construction remains plausibly secure [15].
- Shmueli and Zhandry (CRYPTO 2025) call the bug fatal. They give the first standard-model
  one-shot signature, based on sub-exponential indistinguishability obfuscation (iO) and Learning
  With Errors (LWE). Their unconditional result holds only relative to a classical oracle, an
  idealised model [16].
- Huang, Shmueli, Vaikuntanathan and Zhandry (CRYPTO 2026) shrink the quantum secret key, in some
  cases to asymptotically optimal size. Their abstract calls quantum memory costly and fragile
  [17].
- Thirteen authors gave a circuit-level implementation before obfuscation (arXiv 2606.23612,
  accepted at ACM PQQS 2026). They state that a secure instantiation still needs a modified key
  generation and a security proof for the obfuscated construction [18].

So verification stays classical, and security rests on assumptions such as iO and LWE. The
quantum part adds what math cannot: a key that cannot be copied. That key must stay coherent
until it is used, which brings back the numbers of section 2.

### Quantum digital signatures

Gottesman and Chuang proposed quantum digital signatures in 2001 [19]. Their abstract claims
unconditionally secure signatures, based on fundamental principles of quantum physics. This is
the closest relative of vision 11.

The price is in the same abstract. The public key is a set of quantum states known exactly only
to the signer. Each recipient holds a copy. Only a limited number of copies may circulate, or the
scheme becomes insecure. Signing uses up quantum bits for each recipient [19]. That fits a known,
limited group. It does not fit an open ledger.

### Quantum key distribution: BB84 and E91

QKD signs nothing. It lets two parties agree on a secret key. BB84 (Bennett and Brassard, 1984)
carries bits on single quantum systems such as polarised photons [9]. E91 (Ekert, 1991) bases
quantum cryptography on Bell's theorem [20]. Yin et al. note that entanglement-based QKD has
inherent source-independent security [12].

QKD has left the lab:

- In 2020, Yin et al. ran entanglement-based QKD between two ground stations 1,120 km apart, via
  the Micius satellite. The secret-key rate was 0.12 bits per second, with no trusted relays
  [12].
- In 2021, Chen et al. reported a network of more than 700 fibre QKD links and two
  satellite-to-ground links, spanning up to 4,600 km. On the ground it uses trusted relays [21].

The four agencies (ANSSI, BSI, NLNCSA, Swedish NCSA, January 2024) see QKD as usable only in
niche cases [3]. It needs costly special hardware. Commercial fibre systems reach about 100 km;
beyond that, trusted nodes break end-to-end security. Each eavesdropping attempt becomes a
denial of service. QKD still needs classical authentication, by pre-shared keys or post-quantum
signatures. Their priorities are post-quantum cryptography and/or symmetric keying.

## 5. The pattern

This section is our own reasoning, not a result from the sources.

| scheme | security from physics alone? | who can verify |
| --- | --- | --- |
| private-key quantum money [10][13] | yes, for the private-key scheme in [13] | only the bank |
| Gottesman–Chuang signatures [19] | yes, per its abstract | a limited set of recipients |
| QKD [3][9][20] | in theory, yes | two parties per link |
| public-key quantum money [13] | no: a hardness assumption, since attacked [14] | anyone |
| one-shot signatures [15][16][17] | no: iO and LWE, or an oracle model | anyone |

Public verification needs public, classical data that anyone can copy. Copyable data can be fed
to an algorithm. So once anyone can verify, something mathematical stands between the public
data and the secret. Physics can add what math cannot, such as an uncopyable key. In our sources
it never replaces the math. We know of no proof that it never can.

## 6. The honest bridge for today

**Between a few fixed parties: QKD.** A custody setup has a small, known set of parties, for
example the holders of a [multisig](https://shibaclassic.io/en/glossary/#multisig). A QKD link
between them can agree keys that encrypt and authenticate approval messages. This is the
realistic form of vision 11: a physical channel between named parties, not a physical link inside
a public key. The limits of section 4 apply in full, including the classical authentication step
[3]. For most setups, post-quantum cryptography or pre-shared symmetric keys are the cheaper
answer, as the agencies recommend.

**On chain: post-quantum signatures.** The chain stays classical. Its protection against Shor
must come from a signature scheme with no known quantum shortcut.
[ML-DSA](https://shibaclassic.io/en/glossary/#ml-dsa) is the NIST standard for that (FIPS 204,
August 2024), "believed to be secure, even against adversaries in possession of a large-scale
quantum computer" [22]. This is still math. Chains do not verify it natively today:

- Ethereum: EIP-8051 proposes ML-DSA verification precompiles at NIST level II (ML-DSA-44)
  only (Draft, created October 2025) [23]. EIP-8355 proposes precompiles for ML-DSA-44, -65
  and -87 (Draft, created July 2026) [24].
- Bitcoin: BIP-360 (P2MR) is a draft and does not itself introduce post-quantum signatures [25].

The buildable part is [Physics-Bound Keys](../physics-bound-keys/): a chip fingerprint (a PUF)
guards an ML-DSA key at rest. There, physics protects the storage and math protects the link.
How to prepare a wallet for the switch is [PQ-Hardened, Not PQ-Safe](../pq-hardened-wallets/).
Spreading a key over rotating shares is [Rotating Shares, Stable Address](../rotating-shares/).

## 7. Open questions

- Is there a proof that any scheme with classical, publicly verifiable keys must rest on a
  computational assumption? Or a counterexample?
- A one-shot signature key must stay coherent from key generation to its single use. What is the
  smallest key, in qubits and in time, that a useful scheme needs?
- If quantum repeaters arrive, does the picture change for consensus among a fixed set of
  validators?

Corrections and ideas are welcome as issues in this repository.

## Sources

All links checked on 6 December 2026. Where only metadata or the abstract was read, this is
noted.

1. P. W. Shor, *Polynomial-Time Algorithms for Prime Factorization and Discrete Logarithms on a
   Quantum Computer*, arXiv quant-ph/9508027, 1995 (journal version 1997).
   <https://arxiv.org/abs/quant-ph/9508027>
2. J. Proos, C. Zalka, *Shor's discrete logarithm quantum algorithm for elliptic curves*,
   Quantum Information and Computation 3(4), 2003, pp. 317–344.
   <https://arxiv.org/abs/quant-ph/0301141> (abstract read)
3. ANSSI, BSI, NLNCSA, Swedish NCSA, *Position Paper on Quantum Key Distribution*, January
   2024. <https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Crypto/Quantum_Positionspapier.html>
   (full text read)
4. W. K. Wootters, W. H. Zurek, *A single quantum cannot be cloned*, Nature 299, 1982,
   pp. 802–803. <https://doi.org/10.1038/299802a0> (metadata only; full text not read)
5. A. P. M. Place et al., *New material platform for superconducting transmon qubits with
   coherence times exceeding 0.3 milliseconds*, Nature Communications 12, 1779, 19 March 2021.
   <https://doi.org/10.1038/s41467-021-22030-5> (abstract read)
6. M. Tuokkola et al., *Methods to achieve near-millisecond energy relaxation and dephasing
   times for a superconducting transmon qubit*, Nature Communications 16, 5421, 8 July 2025.
   <https://doi.org/10.1038/s41467-025-61126-0> (abstract read)
7. P. Wang et al., *Single ion qubit with estimated coherence time exceeding one hour*, Nature
   Communications 12, 233, 11 January 2021. <https://doi.org/10.1038/s41467-020-20330-w>
   (abstract read)
8. M. Zhong et al., *Optically addressable nuclear spins in a solid with a six-hour coherence
   time*, Nature 517, 177, January 2015. <https://doi.org/10.1038/nature14025> (abstract read)
9. C. H. Bennett, G. Brassard, *Quantum cryptography: Public key distribution and coin tossing*,
   Proc. International Conference on Computers, Systems & Signal Processing, Bangalore, December
   1984; reprinted in Theoretical Computer Science 560, 2014, pp. 7–11.
   <https://arxiv.org/abs/2003.06557> (abstract read)
10. S. Wiesner, *Conjugate coding*, ACM SIGACT News 15(1), 1983, pp. 78–88.
    <https://doi.org/10.1145/1008908.1008920> (metadata only; full text not read)
11. G. C. Ghirardi, A. Rimini, T. Weber, *A general argument against superluminal transmission
    through the quantum mechanical measurement process*, Lettere al Nuovo Cimento 27(10), 1980,
    pp. 293–298. <https://doi.org/10.1007/BF02817189> (metadata only; full text not read)
12. J. Yin et al., *Entanglement-based secure quantum cryptography over 1,120 kilometres*, Nature
    582, 501, 15 June 2020. <https://doi.org/10.1038/s41586-020-2401-y> (abstract read)
13. S. Aaronson, P. Christiano, *Quantum Money from Hidden Subspaces*, STOC 2012.
    <https://arxiv.org/abs/1203.4740> (abstract read)
14. A. Bilyk, J. Doliskani, Z. Gong, *Cryptanalysis of Three Quantum Money Schemes*, arXiv
    2205.10488, 2022. <https://arxiv.org/abs/2205.10488> (abstract read)
15. R. Amos, M. Georgiou, A. Kiayias, M. Zhandry, *One-shot Signatures and Applications to Hybrid
    Quantum/Classical Authentication*, STOC 2020; Cryptology ePrint Archive 2020/107 (with the
    authors' note on the proof bug). <https://eprint.iacr.org/2020/107>
16. O. Shmueli, M. Zhandry, *On One-Shot Signatures, Quantum vs Classical Binding, and
    Obfuscating Permutations*, CRYPTO 2025; Cryptology ePrint Archive 2025/486.
    <https://eprint.iacr.org/2025/486> (abstract read)
17. A. Huang, O. Shmueli, V. Vaikuntanathan, M. Zhandry, *Uncloneable Cryptography in Linear
    Quantum Memory*, CRYPTO 2026; Cryptology ePrint Archive 2026/1210 (supersedes ePrint 2025/1906
    and 2025/2056). <https://eprint.iacr.org/2026/1210> (abstract read)
18. G. Muraleedharan et al. (13 authors), *A quantum algorithm for one-shot signatures*, arXiv
    2606.23612, June 2026, accepted at ACM PQQS 2026. <https://arxiv.org/abs/2606.23612>
    (abstract read)
19. D. Gottesman, I. Chuang, *Quantum Digital Signatures*, arXiv quant-ph/0105032, 2001.
    <https://arxiv.org/abs/quant-ph/0105032> (abstract read)
20. A. K. Ekert, *Quantum cryptography based on Bell's theorem*, Physical Review Letters 67(6),
    5 August 1991, pp. 661–663. <https://doi.org/10.1103/PhysRevLett.67.661> (metadata only; full
    text not read)
21. Y.-A. Chen et al., *An integrated space-to-ground quantum communication network over 4,600
    kilometres*, Nature 589, 214, 6 January 2021. <https://doi.org/10.1038/s41586-020-03093-8>
    (abstract read)
22. NIST, FIPS 204, *Module-Lattice-Based Digital Signature Standard*, 13 August 2024.
    <https://csrc.nist.gov/pubs/fips/204/final>
23. EIP-8051, *Precompile for ML-DSA signature verification* (status: Draft).
    <https://eips.ethereum.org/EIPS/eip-8051>
24. EIP-8355, *Precompiles for ML-DSA Verification* (status: Draft).
    <https://eips.ethereum.org/EIPS/eip-8355>
25. BIP-360, *Pay-to-Merkle-Root (P2MR)* (status: Draft).
    <https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki>

Terms are explained in the [Shiba Classic glossary](https://shibaclassic.io/en/glossary/). The
blog series "Quantum, AI and crypto" is on [shibaclassic.io](https://shibaclassic.io/en/blog/).

## Licence

Text: [CC BY 4.0](../LICENSE). Credit Shiba Classic and link this page.

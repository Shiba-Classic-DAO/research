# Physics-Bound Keys: an oscillator key from a PUF and ML-DSA

**Label: Concept, not an audit.** As of 6 December 2026. Idea no. 12 from the Shiba Classic
idea collection "Quantum, AI and crypto". Nothing here has been built, measured or reviewed by a
third party. This is not investment advice.

## In short

A chip can carry a fingerprint that nobody wrote into it. Tiny differences from manufacturing
make each chip answer a fixed question in its own way. This is called a
**physical unclonable function (PUF)**.

The idea: let the key come from that fingerprint. Then the key is not stored on the device. It
is rebuilt from the physics when it is needed, used, and erased again.

On its own, a PUF only makes the key harder to steal and the chip harder to copy. It does
nothing against a quantum computer. That part has to come from the signature scheme. So we pair
the PUF with [ML-DSA](https://shibaclassic.io/en/glossary/#ml-dsa), the lattice-based signature
standard FIPS 204 [1].

The result is **PQ-hardened**, not "quantum-safe" (see the
[glossary](https://shibaclassic.io/en/glossary/#pq-hardened-pq-safe)). Today's chains still verify
their own classical signatures. And as the limits below show, the PUF adds new ways to fail.

## 1. What a PUF is

A PUF turns uncontrollable manufacturing variation into bits. You give it a challenge, and it
returns a response that differs from chip to chip [2][3].

Two common kinds:

- **Ring-oscillator PUF (RO PUF).** Many identical loops of inverters oscillate. Because of
  manufacturing variation, each loop runs at a slightly different frequency. The circuit counts
  cycles of two loops and compares them. Which one is faster gives one bit [2]. With N
  oscillators, pairwise comparisons can give at most log2(N!) independent bits. Suh and Devadas
  give examples: 128 oscillators give 716 bits, 1024 give 8769 bits [2]. This is the
  "oscillator you can excite" from the original idea.
- **SRAM PUF.** Each memory cell settles to 0 or 1 when the power comes on. The pattern is random
  but repeatable and unique to the chip. NXP describes this for its LPC55Sxx microcontrollers
  [4]. Synopsys sells PUF IP that uses SRAM power-up values in the same way [5].

Researchers also split PUFs by size of the challenge space [3]:

- A **weak PUF** is an array. Each cell gives a bit or a few. The total number of bits grows with
  the chip area. SRAM PUFs are of this kind.
- A **strong PUF** takes a long challenge (for example 128 bits) and gives a short response. The
  number of challenge-response pairs is huge, but the pairs are strongly correlated.

## 2. From a noisy response to a stable key

A PUF response is not perfectly repeatable. Transistor noise flips some bits. Temperature and
supply voltage make it worse. The bits are also not perfectly random: there is bias and
correlation [3].

A key must be exactly the same every time. The standard tool for this is a
**fuzzy extractor** [6]. It has two steps:

1. **Enrolment, once.** Read the response. Compute public **helper data** from it, for example
   the syndrome of an error-correcting code. Store the helper data. Store nothing secret.
2. **Reconstruction, at every use.** Read the response again. It is close to the first one, but
   not equal. Use the helper data to correct the flipped bits. Then hash the corrected response
   down to a uniform key.

Suh and Devadas show this for the RO PUF with a BCH code and a public syndrome. They also select
only oscillator pairs that are far apart in frequency, because those flip less often [2]. In
their example, a BCH(127,64,21) code corrects 10 errors in 127 bits. The chance that the key
cannot be rebuilt is below 5 × 10⁻¹¹ [2]. Note that this example yields a **64-bit** secret.
That is far too short for the use here. A real design needs many more PUF bits (see section 6).

Products work the same way. NXP's LPC55Sxx PUF turns SRAM start-up data plus an
"activation code" into a device-unique 256-bit key-encryption key. NXP states a reconstruction
failure probability below 10⁻⁹ in the worst case [4]. AMD's Zynq UltraScale+ MPSoC, in its
PUF boot-header mode, stores PUF helper data together with an encrypted ("black") user key in the
boot header [7].

## 3. How it pairs with ML-DSA

ML-DSA key generation (FIPS 204) starts from a 32-byte seed called ξ. The internal key-generation
function expands this seed into the full key pair. FIPS 204 even allows storing only the seed
instead of the full private key [1].

That makes a clean link possible:

```
PUF response
  -> error correction with helper data (fuzzy extractor)
  -> master secret (exists only in RAM)
  -> key derivation per address and epoch (e.g. HKDF [8])
  -> 32-byte ML-DSA seed  ->  ML-DSA key pair  ->  sign  ->  erase
```

Sizes from FIPS 204, Table 2, in bytes [1]:

| parameter set | private key | public key | signature |
| --- | --- | --- | --- |
| ML-DSA-44 | 2560 | 1312 | 2420 |
| ML-DSA-65 | 4032 | 1952 | 3309 |
| ML-DSA-87 | 4896 | 2592 | 4627 |

### A conflict with the standard

FIPS 204 says the seed ξ "shall" be a fresh value from an **approved random bit generator**
(SP 800-90A/B/C). For ML-DSA-65, that generator needs at least 192 bits of security strength
[1, section 3.6.1]. FIPS 204 also says the internal key-generation interface should not be
offered to applications, except for testing [1, section 6]. A seed taken from a PUF is neither.

So there are two honest variants:

- **Variant A: the PUF *is* the seed.** The seed is derived from the PUF response, as described
  above. This is the original idea. It is outside FIPS 204 as written. It also needs enough PUF
  entropy to leave at least the target strength after the helper data has leaked what it leaks.
  Nothing is stored except helper data. But nothing can be backed up either.
- **Variant B: the PUF *wraps* the seed.** A seed ξ comes from an approved random bit generator,
  as FIPS 204 requires. A key derived from the PUF encrypts it. Only the encrypted seed is stored.
  This is the pattern NXP calls a "key code" and AMD a "black key" [4][7]. It stays within the
  standard. But now a wrapped seed sits in storage, and FIPS 204 says a stored seed needs the same
  safeguards as a private key [1, section 3.6.3]. Deriving many per-address seeds from one wrapped
  master by a KDF raises the same conformance question as variant A. Wrapping one random seed per
  address avoids it, at the cost of more storage.

Either way, FIPS 204 asks that sensitive intermediate values are destroyed as soon as they are no
longer needed [1, section 3.6.3]. "Rebuild, sign, erase" is therefore a requirement, not a bonus.

## 4. What it protects against

- **Key extraction from storage.** In variant A there is no secret in flash or fuses to read out.
  Delvaux et al. note that classic non-volatile key storage tends to be vulnerable to physical
  attacks [3]. In variant B, the stored seed is useless without the same chip.
- **Cloning by copying memory.** A copied flash image or copied helper data does not give the key
  on another chip. The other chip answers differently [2][3].
- **Harvest now, forge later.** Signatures come from ML-DSA. FIPS 204 describes ML-DSA as
  "believed to be secure, even against adversaries in possession of a large-scale quantum
  computer" [1]. This is a property of the math, not of the PUF.

What the PUF does **not** do: it does not remove the mathematical link between public and private
key. ML-DSA still has one. The PUF guards the key at rest. Any protection against
[Shor's algorithm](https://shibaclassic.io/en/glossary/#shors-algorithm) comes from ML-DSA alone.

## 5. Limits

### Noise and ageing

PUF bits flip with temperature and voltage [2][3]. Transistors also age (NBTI, PBTI, HCI). The
reference response is fixed at enrolment, so the error rate is expected to rise over the years
[3], citing Maes and van der Leest [9]. The error correction needs margin for the end of life,
not only for day one. In variant A, a PUF that drifts too far means the key is gone.

### Helper-data leakage and manipulation

Helper data is public, but it is not free. Suh and Devadas already note that a b-bit syndrome can
reveal up to b bits of the response [2]. Delvaux et al. go further [3]:

- The leakage of soft-decision coding had been underestimated.
- Bit-selection schemes (like the "pick the far-apart pair" mask) do leak, contrary to the
  intuitive assumption.
- An attacker who can **write** the helper data can test guesses about the key by watching
  whether reconstruction fails. Divide-and-conquer attacks of this kind exist for several
  constructions.

Countermeasures exist, for example detecting manipulated helper data before use [3]. They must be
part of the design, not an afterthought.

### Modelling attacks

Rührmair et al. used machine learning on challenge-response pairs to build software models of
several PUFs. Their list includes ring-oscillator PUFs "of arbitrary sizes" [10]. Such an attack
needs access to many challenge-response pairs. A key-generating design that never exposes raw
responses gives less to learn from. But Delvaux et al. warn that reliability information in
helper data can still help modelling when a strong PUF is used [3]. A weak PUF used only for key
generation is the safer choice. This is our assessment, not a proof.

### Physical cloning and side channels

"Unclonable" is a goal, not a law. Helfmeier et al. built a physical clone of a proof-of-concept
SRAM PUF with a focused-ion-beam circuit edit. The clone gave the same responses as the original
[11, abstract]. That is a lab attack, but it is a real one.

The key-rebuilding hardware leaks too. Delvaux et al. report that side-channel analysis has been
applied successfully to a code-offset secure sketch and a Toeplitz hash [3], citing Merli et al.
[12]. ML-DSA signing itself needs side-channel care. FIPS 204's default "hedged" signing exists in
part for that reason [1, section 3.6.1].

### The device is a single point of failure

In variant A the key exists only in one piece of silicon. If the chip dies, burns or is lost, the
key is gone. There is no seed phrase to write down. This is a
[single point of failure](https://shibaclassic.io/en/glossary/#single-point-of-failure).

Ways around it, each with a cost:

- **Several devices, M of N.** Each device holds its own ML-DSA key. An action needs M of N
  signatures, like a [multisig](https://shibaclassic.io/en/glossary/#multisig). Lose one device,
  and the others still sign. FIPS 204 defines no threshold variant of ML-DSA [1], so today M of N
  with ML-DSA means separate keys. This fits idea no. 9 of the series, a DAO treasury where
  approvals are also signed with ML-DSA.
- **One share of a split key.** Idea no. 5 ([Rotating Shares, Stable Address](../rotating-shares/)) splits one key
  into shares that are renewed each epoch. There, a PUF device could hold one share and wrap it as
  in variant B. Whether shares of an ML-DSA key can be split and rotated that way is outside FIPS
  204 and open.
- **Variant B with an offline backup.** The random seed can be backed up once, at creation, before
  it is wrapped. Then the backup is the weak point, as with any
  [hardware wallet](https://shibaclassic.io/en/glossary/#hardware-wallet).

Keys per epoch do not help here. They limit what one *leaked* key can sign. In variant A every
epoch key comes from the same chip, so a *lost* chip takes all of them.

### On-chain signatures stay classical for now

Chains verify only the schemes their rules allow. Bitcoin verifies Schnorr
signatures over [secp256k1](https://shibaclassic.io/en/glossary/#secp256k1) (BIP-340, status
Deployed) [13]. Ethereum accounts use [ECDSA](https://shibaclassic.io/en/glossary/#ecdsa) [14].
None of these sources names ML-DSA.

BIP-360 ([P2MR](https://shibaclassic.io/en/glossary/#p2mr)) is a draft. It proposes a new output
type and states that it does not itself introduce post-quantum signature schemes [15].

Until a chain supports a PQ scheme, an ML-DSA key from this design can sign off-chain
statements: approvals, attestations, records that must still be verifiable in the future. If the
same device also derives a classical chain key, that key is better protected at rest. It remains
exposed to Shor once its public key is known.

## 6. Open questions

- How many PUF bits are needed so that, after helper-data leakage, at least 192 bits (ML-DSA-65)
  or 256 bits (ML-DSA-87) of entropy remain?
- Can a PUF-based entropy source be part of an approved random bit generator, so that variant A
  becomes conformant? That is a question for SP 800-90B, outside this paper.
- How does the design behave after ten years of ageing, at the edge of its temperature range?
- Which recovery path (separate keys M of N, a share, a backup) fits a community treasury, and who holds which
  device?

A proof of concept would start with an RO PUF on an FPGA, as in [2], and a published, audited
ML-DSA implementation. No such build exists in this repository.

In the series, this paper sits between idea no. 5 ([keys spread over shares](../rotating-shares/)) and idea no. 11, a
vision in which the link between the keys is itself a physical state. This paper keeps the math
and adds physics around it. Idea no. 11 asks what would happen if physics replaced the math.

## Prior work

We do not claim this combination is new. Known work:

- **US patent 12481982 B2**, "Wallet application instantiation, keys derivation for signing
  blockchain transactions using a PUF device". Assignee nChain Licensing AG; inventors Craig
  Steven Wright and Jack Owen Davies; priority 12 May 2021; filed 12 April 2022; granted
  25 November 2025. Its description summarises a wallet that uses a seed derived from a PUF
  response and derives child keys to sign blockchain transactions [16]. We have not analysed its
  claims and make no statement about its scope.
- **Cambou et al. (2021)**, "Post Quantum Cryptographic Keys Generated with Physical Unclonable
  Functions". They generate seeds from PUF positions selected in a handshake with a server, and
  compute lattice and code-based key pairs from those seeds plus random numbers [17].
- **Aghapour et al. (2025)**, "PUF-Dilithium". They propose a design that uses PUFs to strengthen
  the physical security of CRYSTALS-Dilithium, the predecessor of ML-DSA, benchmarked on ARM
  processors [18]. We have read the abstract only.
- **Products.** NXP LPC55Sxx (SRAM PUF, key codes) [4], AMD Zynq UltraScale+ MPSoC (PUF black
  key storage) [7], Synopsys PUF IP [5]. Synopsys acquired the PUF IP vendor Intrinsic ID in
  March 2024 [19].

## Sources

All links checked on 6 December 2026.

1. NIST, FIPS 204, *Module-Lattice-Based Digital Signature Standard*, 13 August 2024.
   <https://csrc.nist.gov/pubs/fips/204/final> ·
   PDF: <https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.204.pdf> (sections 3.6.1, 3.6.3, 6,
   Table 2, Algorithm 6)
2. G. E. Suh, S. Devadas, *Physical Unclonable Functions for Device Authentication and Secret Key
   Generation*, DAC 2007. <https://doi.org/10.1145/1278480.1278484> · author copy:
   <https://www.csl.cornell.edu/~suh/papers/dac07.pdf>
3. J. Delvaux, D. Gu, D. Schellekens, I. Verbauwhede, *Helper Data Algorithms for PUF-Based Key
   Generation: Overview and Analysis*, IEEE TCAD 34(6), 2015.
   <https://doi.org/10.1109/TCAD.2014.2370531> · author copy:
   <https://lirias.kuleuven.be/retrieve/334181>
4. NXP, AN12324, *LPC55Sxx Usage of the Physically Unclonable Function and Hash Crypt to AES
   Coding*, Rev. 2, 22 September 2023.
   <https://www.nxp.com/docs/en/application-note/AN12324.pdf>
5. Synopsys, *PUF IP*.
   <https://www.synopsys.com/designware-ip/security-ip/cryptography-ip/puf/security-puf-ip.html>
6. Y. Dodis, R. Ostrovsky, L. Reyzin, A. Smith, *Fuzzy Extractors: How to Generate Strong Keys
   from Biometrics and Other Noisy Data*, SIAM J. Comput. 38(1), 2008 (preliminary version
   Eurocrypt 2004). <https://arxiv.org/abs/cs/0602007>
7. AMD, UG1209 *Embedded Design Tutorial*, "Using the PUF" (Zynq UltraScale+ MPSoC).
   <https://docs.amd.com/r/en-US/ug1209-embedded-design-tutorial/Using-the-PUF>
8. H. Krawczyk, P. Eronen, RFC 5869, *HMAC-based Extract-and-Expand Key Derivation Function
   (HKDF)*, 2010. <https://www.rfc-editor.org/rfc/rfc5869>
9. R. Maes, V. van der Leest, *Countering the effects of silicon aging on SRAM PUFs*, HOST 2014,
   pp. 148–153. <https://doi.org/10.1109/HST.2014.6855586> (cited via [3]; not read in full)
10. U. Rührmair, F. Sehnke, J. Sölter, G. Dror, S. Devadas, J. Schmidhuber, *Modeling Attacks on
    Physical Unclonable Functions*, ACM CCS 2010. <https://eprint.iacr.org/2010/251> (abstract
    read; full text not read)
11. C. Helfmeier, C. Boit, D. Nedospasov, J.-P. Seifert, *Cloning Physically Unclonable
    Functions*, IEEE HOST 2013. <https://doi.org/10.1109/HST.2013.6581556> (abstract read via an
    index copy; full text not read)
12. D. Merli, D. Schuster, F. Stumpf, G. Sigl, *Side-Channel Analysis of PUFs and Fuzzy
    Extractors*, TRUST 2011, LNCS 6740, pp. 33–47. <https://doi.org/10.1007/978-3-642-21599-5_3>
    (cited via [3]; not read in full)
13. BIP-340, *Schnorr Signatures for secp256k1* (status: Deployed).
    <https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki>
14. ethereum.org, *Ethereum accounts*. <https://ethereum.org/en/developers/docs/accounts/>
15. BIP-360, *Pay-to-Merkle-Root (P2MR)* (status: Draft).
    <https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki>
16. US 12481982 B2. <https://patents.google.com/patent/US12481982B2/en>
17. B. Cambou et al., *Post Quantum Cryptographic Keys Generated with Physical Unclonable
    Functions*, Applied Sciences 11(6), 2801, 2021. <https://doi.org/10.3390/app11062801>
18. S. Aghapour, K. Ahmadi, M. Anastasova, R. Azarderakhsh, M. Mozaffari Kermani,
    *PUF-Dilithium: Design of a PUF-Based Dilithium Architecture Benchmarked on ARM Processors*,
    ACM TECS 24(2), 2025. <https://doi.org/10.1145/3715328>
19. Synopsys, *Synopsys Expands Semiconductor IP Portfolio With Acquisition of Intrinsic ID*,
    20 March 2024.
    <https://news.synopsys.com/2024-03-20-Synopsys-Expands-Semiconductor-IP-Portfolio-with-Acquisition-of-Intrinsic-ID>

Terms are explained in the [Shiba Classic glossary](https://shibaclassic.io/en/glossary/). The
blog series "Quantum, AI and crypto" is on [shibaclassic.io](https://shibaclassic.io/en/blog/).

## Licence

Text: [CC BY 4.0](../LICENSE). Credit Shiba Classic and link this page.

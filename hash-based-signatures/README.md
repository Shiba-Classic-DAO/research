# One Key, One Use: hash-based signatures as rotating sub-keys

**Label: Concept, not an audit.** As of 6 December 2026. Idea no. 6 from the Shiba Classic idea
collection "Quantum, AI and crypto". Nothing here has been built or reviewed by a third party.
This is not investment advice.

## In short

"A key that keeps changing behind a stable address" already exists as a standard. XMSS [1] and
LMS [2] build a tree of one-time keys. The root is the public key, and it never changes. Each
signature uses up one leaf, its own one-time sub-key.

The security rests only on [hash functions](https://shibaclassic.io/en/glossary/#hash-function).
[Shor's algorithm](https://shibaclassic.io/en/glossary/#shors-algorithm) does not apply to them.
NIST approved both schemes in SP 800-208 [3]. The Quantum Resistant Ledger (QRL) has run XMSS on
its mainnet since June 2018 [10].

The price is state. The signer must remember which leaves are used. If one leaf signs two
different messages, an attacker can forge signatures [3]. The stateless variant,
[SLH-DSA](https://shibaclassic.io/en/glossary/#slh-dsa), needs no state, but its signatures are
several times larger [5].

Neither Solana nor Ethereum verifies these signatures as a built-in account type today (section 8).

## 1. A one-time signature in plain words

Start with a hash chain. Pick a random secret and hash it 15 times in a row. The secret is the
start of the chain. The last value is public.

To sign a 4-bit digit `d` (0 to 15), reveal the value after `d` steps. The verifier hashes it the
remaining `15 − d` times. If the result equals the public end, the digit is proven.

A message digest is split into many digits, one chain each. This is the Winternitz idea; WOTS+ is
the version in RFC 8391 [1].

Anyone can hash forward, so anyone could turn a revealed digit 3 into a 5. A checksum, signed with
its own chains, closes this gap. Raising a message digit lowers the checksum, and lowering a
checksum digit would need a step backwards through the hash.

With a 32-byte hash and chains of length 16, RFC 8391 uses 64 message chains and 3 checksum chains.
A WOTS+ signature is therefore 67 × 32 = 2,144 bytes [1].

Why "one-time"? A second signature with the same key reveals other points on the same chains.
NIST: two signatures from one one-time key make it "computationally feasible" to forge signatures
on arbitrary messages [3, section 1.2].

## 2. From one-time keys to a stable public key

Merkle proposed the fix in 1979: a hash tree [1]. Each leaf is the hash of one one-time public key.
Each inner node is the hash of its two children. The root is the long-term public key.

```
                    root  = public key (never changes)
                  /                    \
            H(n0 | n1)              H(n2 | n3)
            /       \                /       \
          n0         n1            n2         n3     n = hash of a WOTS+ public key
       (used)     (used)        (next)     (unused)
```

A signature with leaf `n2` contains the leaf index (2), the WOTS+ signature made with leaf 2, and
the authentication path `n3` and `H(n0 | n1)`. The verifier rebuilds the WOTS+ public key from the
signature, hashes it into `n2`, and climbs to the root. If it reaches the public key, the signature
is valid [1].

A tree of height `h` has `2^h` leaves, so one key signs at most `2^h` messages. The private key
holds an index to the next unused leaf. An implementation "MUST NOT output the signature before the
private key is updated" [1, section 4.1.9].

So the public key stays stable while every signature uses fresh secret material.

## 3. The standards

**XMSS, RFC 8391 (May 2018).** It specifies WOTS+, single-tree XMSS and multi-tree XMSS^MT [1]. The
RFC states that XMSS relies only on properties of the hash function, and stays secure even if the
hash's collision resistance is broken. For post-quantum security the hash output must be twice the
classical size, because of Grover's algorithm [1, section 9.3]. The SHA2-256 sets are labelled
"256 bit classical security, 128 bit post-quantum security" [1, appendix B].

**LMS and HSS, RFC 8554 (April 2019).** Leighton-Micali signatures follow the same pattern with
their own one-time scheme, LM-OTS [2]. HSS stacks up to eight levels of trees. Upper trees only
sign the roots of lower trees, and only the bottom tree signs messages. Key generation is much
faster, because only the active trees must exist [2]. RFC 9858 (October 2025) adds SHAKE256 and
192-bit parameter sets, which it says cut signatures by 35-40% [4].

Both RFCs carry the same warning: "If a secret key state is used twice, no cryptographic security
guarantees remain" [1][2].

**NIST SP 800-208 (October 2020).** NIST approved LMS, HSS, XMSS and XMSS^MT with SHA-256 or
SHAKE256 at 192 or 256 bits. It approves only some of the RFC sets and defines new ones [3]. Of the
RFC 8391 sets, only the SHA2-256 ones are approved [3, section 5.1]. The conditions are strict:

- Key and signature generation only in hardware modules validated to FIPS 140 Level 3 or higher
  [3, section 8.1].
- No export of private keying material, "even in encrypted form" [3, section 1].
- The incremented leaf index goes to non-volatile memory before a signature leaves the module
  [3, section 8.1].
- Hardware monotonic counters "may be very helpful" [3, section 9.1].

NIST calls these schemes "not suitable for general use", because state management is hard to
assure. Its example of a good fit is firmware updates for long-lived devices [3, section 1.1]. A
revision "that would enable key export" is in work [6]. We found no published draft.

## 4. Real sizes

All numbers in bytes. "Computed" means we applied a length formula from the standard, which does
not print that number itself.

| scheme | parameter set | signatures per key | public key | signature | source |
| --- | --- | --- | --- | --- | --- |
| XMSS | XMSS-SHA2_10_256 | 2^10 | 68 (computed) | 2,500 | [1] Table 3 |
| XMSS | XMSS-SHA2_20_256 | 2^20 | 68 (computed) | 2,820 | [1] Table 3 |
| XMSS^MT | XMSSMT-SHA2_20/2_256 | 2^20 | 68 (computed) | 4,963 | [1] Table 5 |
| XMSS^MT | XMSSMT-SHA2_60/12_256 | 2^60 | 68 (computed) | 27,688 | [1] Table 5 |
| LMS | H10, LM-OTS W8 | 2^10 | 56 (computed) | 1,452 (computed) | [2] 4.1, 5.4.2 |
| HSS | 20/10, W8 | 2^30 | 60 (computed) | 3,332 | [2] Table 3 |
| SLH-DSA | SLH-DSA-SHA2-128s | up to 2^64 | 32 | 7,856 | [5] Table 2 |
| SLH-DSA | SLH-DSA-SHA2-128f | up to 2^64 | 32 | 17,088 | [5] Table 2 |
| SLH-DSA | SLH-DSA-SHA2-256s | up to 2^64 | 64 | 29,792 | [5] Table 2 |
| ML-DSA (lattice) | ML-DSA-44 | — | 1,312 | 2,420 | [7] Table 2 |

How the computed values arise: the XMSS public key is a 4-byte identifier plus root and seed,
4 + 2 × 32 [1, section 4.1.7]. The LMS public key is 24 + m bytes with m = 32 [2, sections 5.3,
5.4.2]. HSS adds a 4-byte level count [2, section 6.1]. An LMS signature is 12 + n(p+1) + m·h
bytes, with p = 34 for W8 [2, sections 4.1, 5.4.2].

The HSS row was measured on a 3.3 GHz Xeon, where key generation for 20/10 took 3 minutes
[2, section 6.4].

Hash-based public keys are tiny; signatures are about 1 to 50 kilobytes. A Solana transaction was
limited to 1,232 bytes [17] until 15 September 2026, when the transaction v1 format raised the
limit to 4,096 bytes [26]. The smallest LMS signature with RFC 8554's 256-bit sets (height 5, W8)
is 1,292 bytes (computed): too large for the old limit, inside the new one. With RFC 9858's
192-bit sets it is 780 bytes (computed, p = 26) [4].

## 5. The stateless alternative: SLH-DSA

SPHINCS+ removes the state. NIST standardised it as SLH-DSA in FIPS 205 on 13 August 2024 [5]. It
uses a huge hypertree of XMSS trees and a few-time scheme called FORS. Part of a randomized message
digest selects the FORS key, not a counter. FORS "allows each key pair to safely sign a small
number of messages" [5, section 3].

Nothing must be remembered. A key can be copied and restored from any backup. Each parameter set
is rated for up to 2^64 signatures per key [5, section 11].

The trade-off is size. The smallest SLH-DSA signature is 7,856 bytes, about three times an XMSS
signature at a comparable level. The "s" sets aim at small signatures, the "f" sets at fast
signing [5, section 11].

On 13 April 2026 NIST published a draft, SP 800-230. It adds six SLH-DSA parameter sets limited to
2^24 signatures per key, in exchange for smaller signatures [8]. We read only the announcement, so
we give no sizes for it.

## 6. In production: QRL

The Quantum Resistant Ledger launched its mainnet in June 2018 with XMSS [10]. Its documentation
says:

- **Addresses.** 39 bytes, built from a descriptor, a SHA2-256 hash of the public key and a
  checksum [11].
- **Leaves.** The wallet's default tree height is 10, so 1,024 one-time keys per address. The
  height cannot be changed later [12].
- **Reuse.** "The QRL network nodes will reject any transaction that uses a duplicate OTS key
  index." An address whose key was exposed more than once "should be considered compromised" [12].
- **Running out.** When all leaves are used, funds are locked [12].
- **Slave trees.** A master address can authorise extra trees on-chain with a `RelaySlaveTxn`.
  Funds stay in the master address [13]. This resembles HSS, at the protocol level.

So the chain holds part of the state: it refuses a reused index. But it can only refuse what it
sees. A second signature made off-chain still leaks key material.

QRL's successor moves away from XMSS. QRL 2.0 (Project Zond) uses ML-DSA-87 for accounts and
validators. Testnet V2 shipped in Q1 2026. No mainnet date is set; SLH-DSA is planned for after
mainnet [14][15]. We draw no verdict on XMSS from this switch.

QRL's docs describe XMSS as NIST-approved [10]. SP 800-208 approval applies only inside the
hardware profile of section 3. A software wallet that signs is outside that profile.

## 7. The catch: state

Ethereum's draft EIP-8310 names three habits that are safe for ordinary keys and unsafe for
"consumable" keys like XMSS [18]:

1. **Immutability.** An XMSS key changes with every signature.
2. **Free copying.** Two copies that sign independently will reuse leaves.
3. **Restore-safety.** A stale backup rolls back the index and invites reuse.

The low-level trap is storage. A file write may sit in a cache [2, section 9.2]. If the module
crashes after a signature left but before the write reached the disk, the index can be used again
after the restart [3, section 9.1].

RFC 8554 offers a trick for HSS: keep the second-level private key in RAM only and generate a new
one at every start. A crash is then "automatically accommodated" [2, section 9.2].

## 8. On-chain support today (December 2026)

**Native level.** As far as we could check, neither chain used by this project verifies XMSS, LMS,
SLH-DSA or WOTS signatures as an account type, precompile or syscall.

- **Solana.** SIMD-0152 describes the signature precompiles: Ed25519 and secp256k1, with
  secp256r1 proposed at the time [16]. A proposal for a Falcon syscall (SIMD-0461) was closed
  without merge on 17 June 2026 [19].
- **Ethereum.** Accounts use [ECDSA](https://shibaclassic.io/en/glossary/#ecdsa) [20]. The last
  upgrade on mainnet, Fusaka (3 December 2025), added a secp256r1 precompile and no post-quantum
  one [25]. Glamsterdam (EIP-7773), now in testing, lists none either [21]. EIP-8051,
  an ML-DSA precompile, is a Draft [22].

**Application level.** A program can verify hash-based signatures itself. The open-source Solana
Winternitz Vault does this for WOTS [23]. Each vault is a program address derived from a WOTS
public key. A spend closes the vault, and the README advises a new vault for the rest. Hashes are
truncated to 224 bits to fit Solana's limits [23]. It is one key per vault, not a stable address.
Its README mentions no audit, and we did not check whether it is deployed. SIMD-0296 raises the
transaction size to 4,096 bytes and names "untruncated Winternitz one-time signatures" as one use
[17]. The Solana Foundation reports that this format went live on 15 September 2026 [26]; the
SIMD file itself still reads "status: Review" (checked 6 December 2026). An Ethereum contract could in principle verify such signatures; we
did not look for one.

**Consensus level.** Ethereum drafts target validators, not user accounts. EIP-8530 (created
3 December 2026) proposes XMSS instead of BLS for consensus signatures [24]. EIP-8310 defines the
keystore [18]. Both are Drafts. In its "synchronized mode" the leaf follows from the slot, so
"never reuse a leaf" and "never double-sign a slot" become one rule [18].

## 9. Where it fits, and where it does not

**Good fits:**

- **Firmware and release signing.** NIST's own example [3, section 1.1].
- **Infrequent treasury signatures.** A DAO treasury that signs a few hundred actions a year fits
  in a tree of height 10 (1,024 leaves) for a few years. One signing device with a monotonic
  counter keeps the state.
- **Long-lived off-chain records.** Approvals or attestations that must stay verifiable after a
  quantum computer exists.
- **Redundancy by subtrees.** A top-level tree signs the roots of bottom trees, each held by a
  different module. Create all bottom trees up front, because the top-level module is a
  [single point of failure](https://shibaclassic.io/en/glossary/#single-point-of-failure)
  [3, section 7].

**Poor fits:**

- **One key on many devices.** A phone and a laptop sharing one wallet will reuse leaves unless they
  coordinate perfectly. Separate subtrees per device are the only safe pattern we found.
- **Backups that clone state.** A [seed phrase](https://shibaclassic.io/en/glossary/#seed-phrase)
  restores the key but not the index. The wallet must then learn the last used index elsewhere, for
  example from the chain. Off-chain signatures leave no trace there. This is our assessment.
- **High-frequency signing.** Bots and hot wallets drain leaves fast.
- **Anything a chain must verify natively today** (section 8).
- **Threshold signing.** None of the standards read here defines a threshold variant. Subtrees in
  separate modules are not the same thing.

## 10. Relation to "Rotating Shares, Stable Address"

[Rotating Shares, Stable Address](../rotating-shares/) (idea no. 5) chases the same goal: a stable
identity while the secret material changes. The two papers get there in opposite ways.

| | Rotating shares | Hash-based tree |
| --- | --- | --- |
| What stays | the secret key | the public key (the root) |
| What changes | the shares of the key | which one-time key signs |
| A stolen old piece | useless after the next rotation | a used leaf is spent; a stolen seed signs all remaining leaves |
| Against Shor | nothing, with an ECDSA key | holds, if the hash holds |
| Hard part | private channels, deleting old shares | never reusing a leaf |

The two could stack: the tree's seed split into rotating shares. Signing would then need a
multi-party protocol that also advances one shared counter. We found no standard for that.

## 11. Open questions

- Can several parties hold shares of an XMSS or LMS key, sign without rebuilding it, and agree on
  one counter?
- What does it cost to verify a full XMSS or LMS signature in a Solana program or an EVM contract?
- How should a wallet recover its index after a restore, if some signatures were never published?

Corrections and ideas are welcome as issues in this repository.

## Sources

All links checked on 6 December 2026.

1. A. Huelsing, D. Butin, S. Gazdag, J. Rijneveld, A. Mohaisen, RFC 8391, *XMSS: eXtended Merkle
   Signature Scheme*, May 2018. <https://www.rfc-editor.org/rfc/rfc8391.html> (sections 1, 4.1,
   5, 9.3, appendix B, Tables 1, 3, 5)
2. D. McGrew, M. Curcio, S. Fluhrer, RFC 8554, *Leighton-Micali Hash-Based Signatures*, April
   2019. <https://www.rfc-editor.org/rfc/rfc8554.html> (sections 1, 4.1, 5.3, 5.4.2, 6.1, 6.4, 9.2,
   Tables 1-3)
3. D. Cooper et al., NIST SP 800-208, *Recommendation for Stateful Hash-Based Signature Schemes*,
   October 2020. <https://csrc.nist.gov/pubs/sp/800/208/final> · PDF:
   <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-208.pdf> (sections 1, 1.1,
   1.2, 5.1, 7, 8.1, 9.1)
4. S. Fluhrer, Q. Dang, RFC 9858, *Additional Parameter Sets for HSS/LMS Hash-Based Signatures*,
   October 2025. <https://www.rfc-editor.org/rfc/rfc9858.html> (Tables 1, 2, section 7)
5. NIST, FIPS 205, *Stateless Hash-Based Digital Signature Standard*, 13 August 2024.
   <https://csrc.nist.gov/pubs/fips/205/final> · PDF:
   <https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf> (sections 1, 3, 11, Table 2)
6. NIST CSRC, *Stateful Hash-Based Signatures* (project page).
   <https://csrc.nist.gov/Projects/stateful-hash-based-signatures>
7. NIST, FIPS 204, *Module-Lattice-Based Digital Signature Standard*, 13 August 2024.
   <https://csrc.nist.gov/pubs/fips/204/final> · PDF:
   <https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.204.pdf> (Table 2)
8. NIST CSRC, *NIST Releases Initial Public Draft (IPD) SP 800-230, Additional SLH-DSA Parameter
   Sets for Limited Signature Use Cases*, 13 April 2026.
   <https://csrc.nist.gov/News/2026/nist-releases-draft-sp-800-230> (announcement only)
9. Shiba Classic glossary. <https://shibaclassic.io/en/glossary/>
10. QRL, *Celebrating 8 years*, 26 June 2026. <https://www.theqrl.org/blog/celebrating-8-years/> ·
    QRL docs, *What is QRL*. <https://docs.theqrl.org/what-is-qrl>
11. QRL docs, *Address Scheme*. <https://docs.theqrl.org/build/address/address-scheme>
12. QRL docs, *OTS Keys*. <https://docs.theqrl.org/build/fundamentals/ots-keys>
13. QRL docs, *Slave Keys*. <https://docs.theqrl.org/build/address/slave-keys>
14. QRL, *Roadmap*. <https://www.theqrl.org/roadmap>
15. QRL, *QRL 2.0 (Codenamed Project Zond)*. <https://www.theqrl.org/2/>
16. SIMD-0152, *Precompiles* (status: Activated).
    <https://github.com/solana-foundation/solana-improvement-documents/blob/main/proposals/0152-precompiles.md>
17. SIMD-0296, *Larger Transaction Size* (status: Review).
    <https://github.com/solana-foundation/solana-improvement-documents/blob/main/proposals/0296-larger-transactions.md>
18. EIP-8310, *Post-Quantum Keystore for Stateful Keys* (status: Draft).
    <https://eips.ethereum.org/EIPS/eip-8310>
19. SIMD-0461, *enabling falcon signature verification as a syscall* (pull request, closed).
    <https://github.com/solana-foundation/solana-improvement-documents/pull/461>
20. ethereum.org, *Ethereum accounts*. <https://ethereum.org/en/developers/docs/accounts/>
21. EIP-7773, *Hardfork Meta - Glamsterdam* (status: Last Call).
    <https://eips.ethereum.org/EIPS/eip-7773>
22. EIP-8051, *Precompile for ML-DSA signature verification* (status: Draft).
    <https://eips.ethereum.org/EIPS/eip-8051>
23. *Solana Winternitz Vault* (README). <https://github.com/blueshift-gg/solana-winternitz-vault>
24. EIP-8530, *Post-Quantum Consensus Signatures* (status: Draft).
    <https://eips.ethereum.org/EIPS/eip-8530>
25. EIP-7607, *Hardfork Meta - Fusaka* (status: Final). <https://eips.ethereum.org/EIPS/eip-7607>
26. Solana Foundation, *Solana Is Going Post-Quantum: Lands on Mainnet by March 2027*,
    3 December 2026. <https://solana.com/news/solana-is-going-post-quantum>

Terms are explained in the [Shiba Classic glossary](https://shibaclassic.io/en/glossary/). The
blog series "Quantum, AI and crypto" is on [shibaclassic.io](https://shibaclassic.io/en/blog/).

## Licence

Text: [CC BY 4.0](../LICENSE). Credit Shiba Classic and link this page.

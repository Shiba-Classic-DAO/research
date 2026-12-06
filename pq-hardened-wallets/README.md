# PQ-Hardened, Not PQ-Safe: Honest Wording and a Migration-Ready Wallet

**Label: Concept, not an audit.** As of 6 December 2026. Ideas no. 7 and 8 from the Shiba Classic
idea collection "Quantum, AI and crypto". The worked example is unaudited proof-of-concept code.
Nothing here has been reviewed by a third party. This is not investment advice.

## In short

Neither Solana nor Ethereum lets an ordinary account sign its transactions with a post-quantum
scheme on mainnet today. Solana verifies Ed25519. Ethereum accounts use ECDSA. Both plan to
change this (section 5).

But a wallet also stores data, keeps recovery material and records approvals. All of that is
under its own control, and all of it can use post-quantum cryptography today.

Two points follow:

1. **Wording.** A wallet that protects everything it controls with post-quantum methods, but signs
   on-chain with the chain's classical scheme, is
   [PQ-hardened](https://shibaclassic.io/en/glossary/#pq-hardened-pq-safe), not "quantum-safe".
   Whoever uses the stronger word should say which part is meant.
2. **Architecture.** Whether the later switch is an update or a nightmare is decided now, by the
   abstractions in the code. We show this on the open-source
   [keymesh-treasury](https://github.com/Shiba-Classic-DAO/keymesh-treasury) SDK, including where
   it does not yet do what it promises.

## 1. Two threats with two different clocks

A large quantum computer running [Shor's algorithm](https://shibaclassic.io/en/glossary/#shors-algorithm)
can compute a private key from its public key. This breaks both encryption that relies on
elliptic curves and signatures that rely on them. But the damage arrives on different clocks.

### Encryption: harvest now, decrypt later

An attacker can copy encrypted data today and decrypt it once he has a quantum computer. NIST's
transition report IR 8547 calls this "harvest now, decrypt later" (HNDL). It says this makes
acting now necessary, above all for data with long-term sensitivity [1, section 3].

For a wallet: an encrypted backup, a recovery share sent to a co-signer, or a synced copy of the
local database can be harvested today. Switching schemes next year does not help the copy already
taken. So anything a wallet encrypts must be post-quantum **at the moment of encryption**. That
moment is now.

### Signatures: no retroactive harvest

The same report states that signatures are not vulnerable to HNDL attacks [1, section 3]. For
blockchains, the reason is this:

- What an attacker harvests is the **public key**. A recorded signature only reveals or confirms it.
- With the private key, he can produce **new** signatures. He cannot make a confirmed block say
  something else. History is protected by consensus, which is a separate topic.
- The danger lies in new transactions that move whatever the exposed key still controls.

So signatures have a deadline, not a backlog. Control must move to a post-quantum key **before**
a quantum attacker exists. After that, he can sign the transfer just as well as the owner.

When is a public key exposed? It depends on the chain. On Solana, an ordinary account address
*is* an Ed25519 public key [2]. It is exposed from the first day. On Ethereum, an account address
is the last 20 bytes of the Keccak-256 hash of the public key [3]. ethereum.org states that the
public key is exposed for any account that has sent a transaction [4].

### The case in between: signed records off-chain

Approvals and attestations are relied on for years. If they are signed with ECDSA or Ed25519, a
future quantum attacker can forge an "old" approval that nobody can tell from a genuine one. That
is the honest reason to sign long-lived off-chain records with a post-quantum scheme today.

## 2. The standards

NIST published both standards used here on 13 August 2024.

**FIPS 203, ML-KEM** [5], a key-encapsulation mechanism. FIPS 203 states that ML-KEM "is believed
to be secure, even against adversaries who possess a quantum computer". Sizes in bytes (Table 3):

| parameter set | security category | encapsulation key | decapsulation key | ciphertext | shared secret |
| --- | --- | --- | --- | --- | --- |
| ML-KEM-512 | 1 | 800 | 1632 | 768 | 32 |
| ML-KEM-768 | 3 | 1184 | 2400 | 1088 | 32 |
| ML-KEM-1024 | 5 | 1568 | 3168 | 1568 | 32 |

**FIPS 204, ML-DSA** [6], a signature scheme. Sizes in bytes (Table 2):

| parameter set | security category | private key | public key | signature |
| --- | --- | --- | --- | --- |
| ML-DSA-44 | 2 | 2560 | 1312 | 2420 |
| ML-DSA-65 | 3 | 4032 | 1952 | 3309 |
| ML-DSA-87 | 5 | 4896 | 2592 | 4627 |

For comparison: an Ed25519 public key is 32 bytes and a signature 64 bytes (RFC 8032 [7]). An
ML-DSA-65 signature is about fifty times larger. That is one reason chains need protocol changes
first (section 5).

**AES-256.** Symmetric encryption is a different case. The relevant quantum attack,
[Grover's algorithm](https://shibaclassic.io/en/glossary/#grovers-algorithm), is a generic search.
NIST's FAQ says it "will provide little or no advantage in attacking AES", and notes that its
steps must run in series [8]. NIST IR 8547 places AES-128 in security category 1 and
[AES-256](https://shibaclassic.io/en/glossary/#aes-256) in category 5, the highest [1, Table 6].
So AES-256-GCM is a sound choice for data at rest, today and after Q-day.

## 3. Which part of a wallet can be PQ today

| part of the wallet | can be PQ today? | how | what limits it |
| --- | --- | --- | --- |
| local storage at rest | yes | AES-256-GCM | the passphrase or root key that protects it |
| backups and recovery shares | yes | ML-KEM-768 wraps a fresh AES-256 key | quality of the implementation |
| messages between co-signers | yes | ML-KEM to the recipient, then AES-256-GCM | both sides must support it |
| approvals and attestations off-chain | yes | ML-DSA-65 signatures | they record intent; they do not move funds |
| key derivation | yes | HKDF-SHA-256 | NIST rates approved symmetric primitives as far less exposed [1, section 4.1.3] |
| on-chain transaction signature | no | the chain's scheme: Ed25519 (Solana), ECDSA (Ethereum) | the chain must change first |
| control over the funds | no | whoever holds the on-chain key | the chain must change first |

The last two rows are the point of the word "hardened". An ML-DSA approval gives a post-quantum
**audit trail**, not post-quantum **control** of the funds. If the account that executes the
transfer is an Ed25519 key or multisig member, an attacker who breaks Ed25519 skips the ML-DSA
layer and signs on-chain directly.

## 4. A migration-ready architecture

A wallet that calls `ed25519.sign()` in forty places needs forty changes and a data migration on
the day its chain switches. A wallet that routes every operation through a few interfaces needs
one new implementation.

### The worked example

keymesh-treasury is an Apache-2.0 proof of concept for a DAO treasury on Solana. Its README states
that the Lit Protocol signing layer is obsolete and is being rebuilt on Squads v4, and that the
post-quantum layer, `SecureStorage` and the abstractions remain valid [9]. We look at three files
on `main`.

[`abstractions.ts`](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/packages/sdk/src/abstractions.ts)
defines three interfaces. Every signature goes through one:

```ts
type SigningScheme = 'ecdsa-secp256k1' | 'ed25519' | 'ml-dsa-65' | 'hybrid-ed25519-ml-dsa-65';

interface SigningProvider {
  capabilities(): SigningCapabilities;  // scheme, threshold, postQuantum, schemeVersion
  sign(message: Uint8Array): Promise<Uint8Array>;
  verify(message: Uint8Array, signature: Uint8Array): Promise<boolean>;
  publicKey(): Uint8Array;
}
```

Every encryption goes through an `EncryptionProvider`, every chain through a `ChainAdapter`
(`address()`, `balance()`, `buildTransfer()`, `submit()`). A generic wrapper covers anything stored
or sent:

```ts
interface VersionedArtifact<T> { schemeVersion: number; scheme: string; payload: T; createdAt: number }
```

[`pq-crypto.ts`](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/packages/sdk/src/pq-crypto.ts)
implements the primitives: ML-KEM-768 and ML-DSA-65 from `@noble/post-quantum`, AES-256-GCM from
WebCrypto. `sealToRecipient()` encapsulates a shared secret to the recipient's ML-KEM key, derives
an AES key with HKDF-SHA-256, and encrypts. The result describes itself:

```ts
interface PqEnvelope {
  v: number; kem: 'ml-kem-768'; cipher: 'aes-256-gcm'; kdf: 'hkdf-sha256';
  kemCiphertext: string; iv: string; ciphertext: string; info: string;
}
```

[`secure-storage.ts`](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/packages/sdk/src/secure-storage.ts)
encrypts the local IndexedDB with AES-256-GCM, one HKDF-derived key per domain. Each record
carries a version field `v`.

### Schema versions: what they must do

A version field only helps if old data stays readable after the scheme changes. The rule we
propose:

- Every stored object names its scheme and version. A reader never guesses.
- A decoder for every version ever written stays in the code for good.
- Read old, write new: re-encrypt under the current scheme on the next write, or in one pass.
- An unknown version is an error, never a silent fallback.

### What the example does not do yet

- **Versions are detected, not yet decoded.** `openEnvelope()` throws "unsupported envelope version
  …; migration required" for any version other than the current one. `SecureStorage.get()` does
  the same. The field is in place; the second decoder is not.
- **Three version fields.** `VersionedArtifact.schemeVersion`, `PqEnvelope.v` and the storage
  record's `v` are separate counters. One registry would be easier to migrate.
- **Hybrids are declared, not built.** `hybrid-x25519-ml-kem-768` and `hybrid-ed25519-ml-dsa-65`
  exist as type names only. The envelope uses ML-KEM alone.
- **The passphrase is the weak link.** `deriveRootKeyFromPassphrase()` is a marked placeholder
  (100,000 rounds of SHA-256); the code says production must use Argon2id [10]. A weak passphrase
  falls to a classical computer long before Grover matters.
- **The library is young.** The SDK depends on `@noble/post-quantum` `^0.4.0`, whose README states
  it "has not been independently audited yet" [11].
- **The address is tied to the key.** `ChainAdapter.address()` is documented as "derived from the
  signing provider's public key". That blocks a stable address over a changing signer (section 5).

## 5. Transfer of control: what the chain must offer

The migration is simple to describe. The old key signs one message: "control now belongs to this
new post-quantum key." The chain records it. From then on, only the new key counts. For the user,
this can be one click. It works under three conditions:

1. **Before Q-day.** A transfer signed by the old key means something only while only the owner
   can produce that signature.
2. **The account is not its key.** If the address *is* the public key, nothing can be
   transferred. All funds must move to a new address, and every counterparty must learn it.
3. **The old key is switched off afterwards.** If the chain still accepts it, a quantum attacker
   can use it.

### Solana

An ordinary Solana account address is an Ed25519 public key [2]. Its key cannot be rotated.
Program-controlled accounts are different. In Squads v4, funds sit in a vault whose address is a
program-derived address from the seeds "multisig", the multisig account, "vault" and an index [12].
It does not depend on any member's key. Members can be swapped with the config actions
`AddMember` and `RemoveMember`, and the threshold with `ChangeThreshold` [12]. So the vault address
can stay while the signers change. The signers themselves are still Ed25519 keys. For keymesh on
Squads, `ChainAdapter.address()` should therefore return the vault, not a key.

An opt-in alternative has existed since January 2025: the Solana Winternitz Vault, which guards
funds with hash-based one-time signatures. Its README warns that a key must not be reused, and
that funds stay exposed if the program's update authority is an ordinary keypair [13].

At the protocol level, the Solana Foundation announced on 3 December 2026 that core developers
target 31 March 2027 for "post-quantum asset security" on mainnet [14]. As stated there:

- A new native program, planned for Q1 2027, lets users pre-register recovery keys under several
  post-quantum schemes (the post lists Falcon-512, ML-DSA-44 and SLH-DSA-128s). If a scheme
  breaks, the network stops accepting it and moves to a key the user still holds.
- Owners of seed-derived keys can prove ownership even after a curve break, with a zero-knowledge
  proof called Ed25519-PoKoS. For keys imported without a seed, a path "will be detailed soon".
- Squads successfully added post-quantum signatures in a test on 13 October 2026.

These are targets and reports, not mainnet features today. An earlier Anza post (27 April 2026)
notes that such a migration stays secure after Q-day only "provided legacy Ed25519 signing has
been disabled" [15]. That is condition 3 above.

### Ethereum

An ordinary Ethereum account (EOA) is controlled by whoever holds its private key [3]. EIP-7702,
Final and shipped in the Pectra upgrade, lets an EOA delegate to contract code [16][17]. It is not
a post-quantum path. The delegation is set by a signature of the EOA's own key, and that key can
clear it again [16]. The ECDSA key stays in charge.

A real transfer of control needs a contract account with no ECDSA key behind it. EIP-8141, "Frame
Transaction", lets the account define its own validation. Its motivation calls this an off-ramp
from elliptic-curve cryptography to post-quantum systems. Its status is Draft [18]. ethereum.org
lists it for the Hegotá upgrade as "Scheduled for inclusion", with no dates set [19]. Its
post-quantum page, updated a week later, still says "being considered", and gives about 2029 for
core post-quantum infrastructure [4].

## 6. Limits

- **Hardened is not safe.** While the on-chain key is classical, a quantum attacker who sees it
  controls the funds. The PQ rows of section 3 protect data, not money.
- **"One click" hides a deadline.** The click must happen before Q-day, and the chain must then
  reject the old key. Neither is in the wallet's hands.
- **Standards are not implementations.** A leaky implementation, a reused AES-GCM nonce or a poor
  random number generator can undo a correct algorithm.
- **Bigger keys cost.** On-chain verification of a 3309-byte signature needs room and compute.
  Solana raised its maximum transaction size from 1,232 to 4,096 bytes in September 2026 [14].
- **Abstractions do not migrate data.** Someone still has to write the old decoders, test them,
  and re-encrypt what was stored.

## 7. A checklist for honest wording

Before calling a wallet "quantum-safe" or "post-quantum", answer these:

1. Which scheme signs the on-chain transaction? If it is Ed25519 or ECDSA, the word is
   "PQ-hardened".
2. Which parts are post-quantum? Name them, with parameter sets: "ML-KEM-768", not "lattice".
3. Which library, which version, audited or not?
4. Does a weaker step sit in front of the PQ part, such as a short passphrase or an X25519 key
   exchange?
5. Is there a transfer-of-control path when the chain switches, and does the address stay?
6. Do old stored objects stay readable after a scheme change, and is that tested?
7. Is the claim dated? A statement about chains is true "as of" a day.

A sentence that passes: "Your backups and approvals use ML-KEM-768 and ML-DSA-65. Your on-chain
signatures are Ed25519, because Solana requires it today."

## 8. Open questions

- Can a multisig require an ML-DSA approval inside the program, once the chain can verify it at an
  acceptable cost?
- Should recovery material use a hybrid KEM (X25519 plus ML-KEM) during the transition?
- Who decides when a chain stops accepting the old scheme, and what happens to keys that never
  moved?

In the series, this paper follows idea no. 5 ([Rotating Shares, Stable Address](../rotating-shares/)),
which shows that rotating key shares does nothing against Shor while the key is classical. It also
connects to idea no. 12 ([Physics-Bound Keys](../physics-bound-keys/)), which pairs ML-DSA with a
chip-bound key. Corrections and ideas are welcome as issues in this repository.

## Sources

All links checked on 6 December 2026.

1. NIST IR 8547, *Transition to Post-Quantum Cryptography Standards*, October 2026.
   <https://csrc.nist.gov/pubs/ir/8547/final> · PDF:
   <https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf> (section 3, section 4.1.3,
   Tables 1 and 6)
2. Solana Docs, *Accounts*. <https://solana.com/docs/core/accounts>
3. ethereum.org, *Ethereum accounts*. <https://ethereum.org/en/developers/docs/accounts/>
4. ethereum.org, *Post-quantum cryptography on Ethereum* (page updated 23 October 2026).
   <https://ethereum.org/roadmap/security/quantum-resistance/>
5. NIST, FIPS 203, *Module-Lattice-Based Key-Encapsulation Mechanism Standard*, 13 August 2024.
   <https://csrc.nist.gov/pubs/fips/203/final> · PDF:
   <https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.203.pdf> (Table 3, section 8)
6. NIST, FIPS 204, *Module-Lattice-Based Digital Signature Standard*, 13 August 2024.
   <https://csrc.nist.gov/pubs/fips/204/final> · PDF:
   <https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.204.pdf> (Table 2)
7. S. Josefsson, I. Liusvaara, RFC 8032, *Edwards-Curve Digital Signature Algorithm (EdDSA)*,
   January 2017. <https://www.rfc-editor.org/rfc/rfc8032> (section 5.1)
8. NIST, *Post-Quantum Cryptography FAQs*.
   <https://csrc.nist.gov/projects/post-quantum-cryptography/faqs>
9. Shiba Classic DAO, keymesh-treasury, README and ARCHITECTURE.md (`main`).
   <https://github.com/Shiba-Classic-DAO/keymesh-treasury> ·
   <https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/ARCHITECTURE.md>
10. A. Biryukov, D. Dinu, D. Khovratovich, S. Josefsson, RFC 9106, *Argon2 Memory-Hard Function
    for Password Hashing and Proof-of-Work Applications*, September 2021.
    <https://www.rfc-editor.org/rfc/rfc9106>
11. paulmillr, noble-post-quantum (README, section "Security").
    <https://github.com/paulmillr/noble-post-quantum>
12. Squads Protocol v4: README,
    [`config_transaction.rs`](https://github.com/Squads-Protocol/v4/blob/main/programs/squads_multisig_program/src/state/config_transaction.rs),
    [`seeds.rs`](https://github.com/Squads-Protocol/v4/blob/main/programs/squads_multisig_program/src/state/seeds.rs),
    [`vault_transaction_execute.rs`](https://github.com/Squads-Protocol/v4/blob/main/programs/squads_multisig_program/src/instructions/vault_transaction_execute.rs).
    <https://github.com/Squads-Protocol/v4>
13. D. Little, solana-winternitz-vault (README; first commit 3 January 2025).
    <https://github.com/deanmlittle/solana-winternitz-vault>
14. Solana Foundation, *Solana Is Going Post-Quantum: Lands on Mainnet by March 2027*,
    3 December 2026. <https://solana.com/news/solana-is-going-post-quantum>
15. M. Resnick, S. Kim (Anza), *Securing Solana Against a Powerful Quantum Adversary*,
    27 April 2026. <https://www.anza.xyz/blog/securing-solana-against-a-powerful-quantum-adversary>
16. EIP-7702, *Set Code for EOAs* (status: Final). <https://eips.ethereum.org/EIPS/eip-7702>
17. EIP-7600, *Hardfork Meta - Pectra* (status: Final). <https://eips.ethereum.org/EIPS/eip-7600>
18. EIP-8141, *Frame Transaction* (status: Draft, created 29 January 2026).
    <https://eips.ethereum.org/EIPS/eip-8141>
19. ethereum.org, *Hegotá* (page updated 16 October 2026). <https://ethereum.org/en/roadmap/hegota/>

Terms are explained in the [Shiba Classic glossary](https://shibaclassic.io/en/glossary/), for
example [harvest now, decrypt later](https://shibaclassic.io/en/glossary/#harvest-now-decrypt-later),
[ML-KEM](https://shibaclassic.io/en/glossary/#ml-kem) and
[Q-Day](https://shibaclassic.io/en/glossary/#q-day). The blog series "Quantum, AI and crypto" is on
[shibaclassic.io](https://shibaclassic.io/en/blog/).

## Licence

Text: [CC BY 4.0](../LICENSE). Credit Shiba Classic and link this page. Code excerpts from
keymesh-treasury are under its [Apache-2.0 licence](https://github.com/Shiba-Classic-DAO/keymesh-treasury/blob/main/LICENSE).

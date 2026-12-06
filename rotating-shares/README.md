# Rotating Shares, Stable Address

**Type:** concept paper · **Status:** first draft, December 2026 · **Licence:** text
[CC BY 4.0](../LICENSE), code [Apache-2.0](../LICENSE-CODE)

> This is a concept, not an audit and not investment advice. The code in [`poc/`](poc/) is
> an unaudited proof of concept. Do not use it for real keys or real funds.

## Summary

Can a wallet keep the same address while its secret keeps changing? Yes, in one sense. The
key itself stays the same, but nobody holds it. It is split into shares, and the shares are
replaced on a schedule. A thief who steals one share today and another share tomorrow holds
nothing useful. He must steal every share inside the same time window.

This idea is called proactive secret sharing. It is about thirty years old. This paper
explains it in plain words, shows a small working demo, and says clearly where it stops
helping. The most important limit: rotation does nothing against a quantum computer as long
as the public key is an ECDSA key.

This is the first paper in this repository. It belongs to the blog series "Quantum, AI and
crypto" on [shibaclassic.io](https://shibaclassic.io/en/blog/). The question behind it came
up in May 2026: can a third party in the chain keep changing the private key? Terms are
explained in the [glossary](https://shibaclassic.io/en/glossary/).

## 1. The problem: a key lives for years

A wallet's [private key](https://shibaclassic.io/en/glossary/#private-key) usually lives as
long as the wallet. Funds stay on the address for years, and so the key must stay safe for
years. Every day the key exists, a device can be hacked, a backup can leak, or an insider can
copy it.

Classic [secret sharing](https://doi.org/10.1145/359168.359176) (Shamir, 1979) splits a
secret into pieces. Several pieces are needed to rebuild it. This removes the
[single point of failure](https://shibaclassic.io/en/glossary/#single-point-of-failure). But
the pieces also live for years. An attacker can take one piece this year and the next piece
next year. Over a long enough time, he can collect enough of them.

## 2. Proactive secret sharing

Herzberg, Jarecki, Krawczyk and Yung addressed exactly this attacker, who breaks into holders
step by step over time, at CRYPTO '95
([LNCS 963, pp. 339–352](https://doi.org/10.1007/3-540-44750-4_27)). Earlier work by
Ostrovsky and Yung, [How to withstand mobile virus attacks](https://doi.org/10.1145/112600.112605)
(PODC '91), had already taken up attacks of this kind. The answer for secret sharing:

- The shares are renewed at regular intervals. The secret itself does not change.
- What an attacker learned before a renewal is useless after it.
- To learn the secret, the attacker must break enough holders within one period.
- Their scheme also detects shares that were damaged and restores them in secret.

Their scheme is a k-of-n threshold scheme: any k of n holders can act together. The demo in
this paper uses a simpler N-of-N form, which is easier to show and to follow.

## 3. How the proof of concept works

The code is in [`poc/`](poc/). It is a small browser app (Vite, React, TypeScript) built on
the [`@noble/curves`](https://github.com/paulmillr/noble-curves) library. The cryptography
is in one file, [`poc/src/lib/crypto.ts`](poc/src/lib/crypto.ts).

**Key and shares.** The private key `d` is a number modulo `n`, the order of the
[secp256k1](https://shibaclassic.io/en/glossary/#secp256k1) group. It is split into `N`
additive shares. The first `N − 1` shares are random. The last share is chosen so that the
sum is `d`:

```
d_1 + d_2 + ... + d_N  ≡  d  (mod n)
```

Any `N − 1` shares are just random numbers. They say nothing about `d`.

**Refresh.** At each rotation, random deltas `δ_1 … δ_N` are drawn so that they add up to
zero modulo `n`. Each share gets its delta added:

```
d_i'  =  d_i + δ_i        with   δ_1 + ... + δ_N  ≡  0  (mod n)
```

The sum of the new shares is still `d`. So the public key is the same, and so is the
address. But every single share is now a fresh random value.

**Epochs.** Each rotation starts a new epoch. In the demo the epoch is a counter in the app
state ([`poc/src/state/store.ts`](poc/src/state/store.ts)). It can rotate by click or on a
timer.

**Signing.** The demo adds up all shares, rebuilds `d` and signs with
[ECDSA](https://shibaclassic.io/en/glossary/#ecdsa). The
[signature](https://shibaclassic.io/en/glossary/#signature) verifies against the same public
key in every epoch.

**Attacker view.** You can "capture" a share in one epoch, rotate, and then combine the old
share with the current ones. The result is a different number and a different address. This
shows the property. It is not a proof: swapping in any wrong value would change the sum.

### What the demo simplifies

These shortcuts make the idea visible. Each one would be a hole in a real wallet.

| Demo | Real system |
| --- | --- |
| Signing rebuilds `d` in one place. | A threshold signature protocol signs from the shares. Nobody ever holds `d`. |
| One function draws all deltas, so one place knows them all. | Each party draws its own zero-sum vector and sends the parts over private channels, as in Herzberg et al. |
| N-of-N: one lost share loses the key. | k-of-n, with detection and repair of bad shares. |
| All "parties" live in one browser tab. | Separate devices, operators and locations. |
| The address is the first 20 bytes of `sha256(publicKey)`. | A real Bitcoin or Ethereum address uses that chain's own format. |
| No secure deletion of old shares. | Old shares must be erased after each refresh. |

### Measured: one smoke-test run

On 6 December 2026 we ran `smoketest.ts` once on a fresh copy of this code (Node 26.13.1,
`npm ci`, `tsx` 4.19.2 via `npx`). It used 4 parties and 3 rotations. Results:

- The rebuilt secret was the same before and after the 3 rotations.
- The share of party 2 had a different value in each epoch.
- A signature made with the rotated shares verified against the original public key.
- The captured epoch-0 share, combined with the current shares, gave a different secret.

The TypeScript type check (`tsc --noEmit`) passed without errors. This is one run of a demo
script, not a test suite.

## 4. What it protects against

- **Slow, step-by-step theft.** An attacker who breaks into one holder after another, over
  months, gains nothing unless he holds all needed shares from the same epoch.
- **Old leaks.** A leaked backup of a share is worthless after the next rotation, as long as
  the old share was deleted everywhere.
- **The address stays.** Users, contracts and exchanges keep one address. Nothing on the
  chain has to change when shares rotate.

## 5. What it does not protect against

- **Quantum computers (see section 6).** This is the most important limit.
- **An attacker inside one epoch.** If he gets all needed shares before the next rotation, he
  has the key.
- **Missing deletion.** If a stolen device still keeps its old shares, the attacker gets all
  of them at once.
- **Visible deltas.** If an attacker holds an old share `d_i` and sees the delta `δ_i` on its
  way, he can compute the new share himself. Private channels between the parties are a
  must.
- **A bad signer.** If the signing step rebuilds the key, as in the demo, the machine that
  signs sees everything. Rotation helps only if signing also works on shares.
- **Loss.** In N-of-N, one lost share means the funds are gone. Threshold schemes trade some
  of this risk for the rule that any k holders can sign.
- **People.** Phishing, a fake transaction shown on screen, or holders who work together are
  outside of what any key-sharing scheme can fix.

## 6. Quantum computers: why rotation alone does not help

[Shor's algorithm](https://shibaclassic.io/en/glossary/#shors-algorithm) computes discrete
logarithms in polynomial time on a large enough quantum computer
([Shor, 1997](https://arxiv.org/abs/quant-ph/9508027)). With it, an attacker computes the
private key directly from the [public key](https://shibaclassic.io/en/glossary/#public-key).
He does not need a single share.

And the public key is exactly what rotation keeps stable. That is the whole point of a stable
address. Once the wallet has signed a transaction on the chain, its public key is visible or
can be computed. Our post
[Q-Day: how close are quantum attacks on crypto wallets?](https://shibaclassic.io/en/blog/how-close-is-q-day/)
explains when that happens on Bitcoin, Ethereum and Solana.

So: as long as the key is an ECDSA key on secp256k1, rotating shares protects against
classical thieves only. Against a quantum attacker on a visible public key, it does nothing.

## 7. What a post-quantum scheme underneath would change

Rotation becomes useful against quantum attackers only if the signature scheme under it is
itself [post-quantum](https://shibaclassic.io/en/glossary/#post-quantum-cryptography). Then
the two layers cover different threats. The post-quantum scheme protects the public key
against Shor. Rotation protects the shares against slow theft.

The options, and why it is not simple:

- **ML-DSA.** [ML-DSA](https://shibaclassic.io/en/glossary/#ml-dsa) is the NIST standard for
  module-lattice-based signatures ([FIPS 204](https://csrc.nist.gov/pubs/fips/204/final),
  August 2024). It is the CRYSTALS-Dilithium algorithm under a new name
  ([NIST, August 2024](https://www.nist.gov/news-events/news/2024/08/nist-releases-first-3-finalized-post-quantum-encryption-standards)).
  Its keys are lattice objects, not a single number modulo `n`, so the simple additive trick
  of the demo does not carry over as it is. The demo's ML-DSA panel therefore uses one single
  key, with no shares.
- **Threshold Raccoon.** Del Pino, Katsumata, Maller, Mouhartem, Prest and Saarinen proposed
  a lattice threshold signature with up to 1024 signers and signatures of about 13 KiB
  ([ePrint 2024/184](https://eprint.iacr.org/2024/184), EUROCRYPT 2024). It rests on the same
  assumptions as Dilithium. The authors stress that it needs no heavy tools such as
  threshold fully homomorphic encryption, which shows how hard the problem was before. It is
  not ML-DSA, and its signatures are not FIPS 204 signatures. A chain would have to support
  it separately.
- **Hash-based signatures.** XMSS ([RFC 8391](https://www.rfc-editor.org/rfc/rfc8391.html),
  May 2018) builds a tree of one-time keys. Its public key is the root of that tree and stays
  stable, while each signature uses a new one-time key. The RFC states that hash-based
  signatures have so far withstood known quantum attacks. The catch: the signer must keep
  state, and reusing a one-time key breaks security. This is the topic of idea no. 6 in our
  collection, "One Key, One Use".

A stable address over a post-quantum key with rotating shares is therefore possible in
principle. But it needs a threshold version of the post-quantum scheme, and a chain that
accepts its signatures.

## 8. Prior work and how this differs

This paper claims no new cryptography. All of its building blocks are published.

- **Secret sharing:** Shamir, [How to share a secret](https://doi.org/10.1145/359168.359176),
  Communications of the ACM, 1979.
- **Mobile adversary:** Ostrovsky and Yung,
  [How to withstand mobile virus attacks](https://doi.org/10.1145/112600.112605), PODC 1991.
- **Proactive secret sharing:** Herzberg, Jarecki, Krawczyk and Yung,
  [Proactive Secret Sharing Or: How to Cope With Perpetual Leakage](https://doi.org/10.1007/3-540-44750-4_27),
  CRYPTO '95.
- **Threshold ECDSA:** Gennaro and Goldfeder,
  [Fast Multiparty Threshold ECDSA with Fast Trustless Setup](https://eprint.iacr.org/2019/114),
  ACM CCS 2018. Signing works from shares, with no dealer during key generation.
- **Threshold ECDSA with refresh:** Canetti, Makriyannis and Peled,
  [UC Non-Interactive, Proactive, Threshold ECDSA](https://eprint.iacr.org/2020/492), and
  the joint version with Gennaro and Goldfeder,
  [UC Non-Interactive, Proactive, Threshold ECDSA with Identifiable Aborts](https://eprint.iacr.org/2021/060),
  ACM CCS 2020. Both abstracts state a periodic refresh mechanism and proactive security. In
  other words: proactive refresh for ECDSA wallets is already published and specified.
- **MPC wallets in practice:** Fireblocks' open-source
  [mpc-lib](https://github.com/fireblocks/mpc-lib) states that it implements "MPC CMP" for
  ECDSA and links the CMP paper. Its README does not say whether key refresh is used.
- **Threshold Schnorr:** [RFC 9591](https://www.rfc-editor.org/rfc/rfc9591.html) (FROST,
  June 2024).
- **Lattice threshold signatures:** [Threshold Raccoon](https://eprint.iacr.org/2024/184).

What this paper adds is small and practical:

- a short explanation in plain language, as part of a public blog series,
- a demo you can run and watch: shares change, the address stays, a stolen old share fails,
- a clear statement of the limits, above all against quantum computers.

The demo is much weaker than the protocols above. It rebuilds the key for signing, has one
dealer for the deltas, and uses N-of-N. It is a teaching tool, not a wallet.

## 9. Open questions

- Can a threshold scheme for a standardised post-quantum signature (ML-DSA or SLH-DSA) carry
  a refresh step at a cost a wallet can live with?
- How often should shares rotate? Each rotation costs communication and adds a moment where
  parties must be online.
- How do you prove that old shares are really deleted on a device you do not control?

Corrections and ideas are welcome as issues in this repository.

## Sources

All links were opened on 6 December 2026.

1. A. Shamir, "How to share a secret", Communications of the ACM 22(11), 1979, pp. 612–613.
   <https://doi.org/10.1145/359168.359176>
2. R. Ostrovsky, M. Yung, "How to withstand mobile virus attacks", PODC '91, pp. 51–59.
   <https://doi.org/10.1145/112600.112605>
3. A. Herzberg, S. Jarecki, H. Krawczyk, M. Yung, "Proactive Secret Sharing Or: How to Cope
   With Perpetual Leakage", CRYPTO '95, LNCS 963, pp. 339–352.
   <https://doi.org/10.1007/3-540-44750-4_27>; abstract:
   <https://cris.biu.ac.il/en/publications/proactive-secret-sharing-or-how-to-cope-with-perpetual-leakage/>
4. P. W. Shor, "Polynomial-Time Algorithms for Prime Factorization and Discrete Logarithms
   on a Quantum Computer", arXiv quant-ph/9508027 (journal version 1997).
   <https://arxiv.org/abs/quant-ph/9508027>
5. R. Gennaro, S. Goldfeder, "Fast Multiparty Threshold ECDSA with Fast Trustless Setup",
   ACM CCS 2018. <https://eprint.iacr.org/2019/114>
6. R. Canetti, N. Makriyannis, U. Peled, "UC Non-Interactive, Proactive, Threshold ECDSA".
   <https://eprint.iacr.org/2020/492>
7. R. Canetti, R. Gennaro, S. Goldfeder, N. Makriyannis, U. Peled, "UC Non-Interactive,
   Proactive, Threshold ECDSA with Identifiable Aborts", ACM CCS 2020.
   <https://eprint.iacr.org/2021/060>
8. Fireblocks, mpc-lib (README). <https://github.com/fireblocks/mpc-lib>
9. D. Connolly, C. Komlo, I. Goldberg, C. A. Wood, RFC 9591, "The Flexible Round-Optimized
   Schnorr Threshold (FROST) Protocol for Two-Round Schnorr Signatures", June 2024.
   <https://www.rfc-editor.org/rfc/rfc9591.html>
10. NIST, FIPS 204, "Module-Lattice-Based Digital Signature Standard", 13 August 2024.
    <https://csrc.nist.gov/pubs/fips/204/final>
11. NIST, "NIST Releases First 3 Finalized Post-Quantum Encryption Standards", August 2024.
    <https://www.nist.gov/news-events/news/2024/08/nist-releases-first-3-finalized-post-quantum-encryption-standards>
12. R. del Pino, S. Katsumata, M. Maller, F. Mouhartem, T. Prest, M.-J. Saarinen,
    "Threshold Raccoon: Practical Threshold Signatures from Standard Lattice Assumptions",
    EUROCRYPT 2024. <https://eprint.iacr.org/2024/184>
13. A. Huelsing, D. Butin, S. Gazdag, J. Rijneveld, A. Mohaisen, RFC 8391, "XMSS: eXtended
    Merkle Signature Scheme", May 2018. <https://www.rfc-editor.org/rfc/rfc8391.html>
14. Shiba Classic, "Q-Day: how close are quantum attacks on crypto wallets?".
    <https://shibaclassic.io/en/blog/how-close-is-q-day/>
15. Shiba Classic glossary. <https://shibaclassic.io/en/glossary/>
16. paulmillr/noble-curves. <https://github.com/paulmillr/noble-curves>

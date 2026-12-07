# Literature search 5: what a spin-ice key would be for, and what exists today

**Status:** report of an automated search (7 December 2026), not yet re-checked by hand.
VERIFIED = page opened; UNVERIFIED = snippets or vendor news copies. No price is given where none
was found.

## A. A key share that cannot be copied out of hardware, with post-quantum signing

| Option | What | PQC | Open | Check |
| --- | --- | --- | --- | --- |
| STMicroelectronics ST33K1M5 (TPM / secure element) | NIST CAVP cert. A8937 (first 9 Sep 2026): ML-DSA KeyGen/SigGen/SigVer, ML-KEM, LMS SigVer | yes, certified | closed | VERIFIED: https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program/details?product=21804 |
| Yubico YubiKey next generation | ML-DSA, ML-KEM on a new secure element; PIV and passkeys | public beta since 3 Nov 2026, "not production use" | closed | VERIFIED: https://www.yubico.com/pqc-beta-program |
| Trezor Safe 7 (TROPIC01) | PQC for boot/updates (SLH-DSA-128 hybrid with Ed25519) and attestation (ML-DSA-44); no PQ transaction signing yet | partial | open firmware | VERIFIED: https://trezor.io/guides/trezor-devices/trezor-safe-7/going-quantum-our-choices-for-trezor-safe-7-s-quantum-readiness |
| Tropic Square TROPIC01 | most open secure element; TRNG, PUF, flash, OTP blocks closed | future version | mostly open | VERIFIED: https://tropicsquare.com/faqs |
| Ledger SDK | ML-DSA, ML-KEM in the developer SDK V1, no side-channel countermeasures | developer only | closed | VERIFIED: https://www.ledger.com/blog-post-quantum-cryptography-ledger-sdk |
| SEALSQ QS7001, Infineon OPTIGA TPM, OpenTitan, Keycard | various; OpenTitan ships SLH-DSA secure boot (VERIFIED: https://opensource.googleblog.com/2026/03/opentitan-shipping-in-production.html) | mixed | mixed | mostly UNVERIFIED |

Certified ML-DSA silicon exists (ST33K). Open plus PQC plus wallet-ready in one product does not
exist yet; Trezor/TROPIC01 and OpenTitan are closest.

## B. Proving that a physical object is authentic (merch)

- **Arx HaLo chips:** the chip makes its own secp256k1 key with no way to extract it; a wallet or
  contract checks the signature (ecrecover). VERIFIED:
  https://arx-docs.vercel.app/HaLo/specifications. Registry (ERS) is a permissioned alpha
  (UNVERIFIED).
- **NXP NTAG 424 DNA:** AES cryptogram plus counter per tap; needs a backend holding the AES key
  (secret database). About €2.31 per tag retail. VERIFIED:
  https://lectronz.com/products/ntag424-dna-nfc-tags-secure-authentication
- IYK, Infineon SECORA Blockchain, optical PUF tags: UNVERIFIED.

For merch the DAO is the issuer, so trusting the issuer is fine: an asymmetric chip whose public
key the DAO publishes on-chain removes the secret database and the vendor backend.

## C. Verification without trusting a manufacturer or a secret database

Nothing deployed does this. Everything in A and B ends in a vendor certificate, a vendor backend
or an issuer publishing keys. SIMPL systems and public PUFs exist only in the literature (see
search 3), with analytical estimates rather than measured hardware.

## D. Commercial PUFs

- Weak PUFs as key storage are mature: SRAM PUF IP (Intrinsic ID, now Synopsys; NXP LPC55Sxx key
  store). UNVERIFIED.
- Strong PUFs as challenge–response authenticators are largely broken by modelling and
  reliability attacks (Rührmair 2010; Becker 2015). UNVERIFIED.
- SRAM PUFs have been cloned with failure-analysis lab tools. UNVERIFIED.

## Where a spin-ice key would be new

- **A does not fit:** a SIMPL has no secret by design, so it cannot be a key share; private PUF
  key stores and certified ML-DSA silicon already exist.
- **B is covered** at €2–3 per tag by asymmetric NFC chips.
- **Only C is unique**, and the spin-ice version currently fails its conditions: enrolment of the
  public model is still a trusted step; the speed gap must hold against parallel GPU or ASIC
  simulation; a minutes-long readout leaves no gap; uncertain damping may reject genuine chips.
- So today it is a research question (can a fast, contact-free magnetic readout create a real,
  measurable speed gap?), not a product for the project.

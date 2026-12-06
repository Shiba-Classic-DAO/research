# keymesh: proactive share rotation (proof of concept)

> A wallet whose address never changes, but whose key shares do.

This folder holds the code for the paper [Rotating Shares, Stable Address](../README.md).
It is a small Vite + React + TypeScript app that shows proactive share rotation on screen.

**Do not use it for real keys or real funds.** This is an unaudited proof of concept. It
has no threshold signing, no constant-time guarantees, no secure deletion and no network
between the "parties". All parties live in one browser tab.

## Licence

Apache License 2.0, see [`../../LICENSE-CODE`](../../LICENSE-CODE).

## What it demonstrates

A private key `d` in `Z_n` (`n` is the order of the secp256k1 group) is split into `N`
additive shares:

```
d_1 + d_2 + ... + d_N  ≡  d  (mod n)
```

On each rotation, random deltas `δ_i` with `Σ δ_i ≡ 0 (mod n)` are added to the shares:

```
d_i'  =  d_i + δ_i
```

The sum stays `d`. The public key and the address stay the same. Each single share is a new
random value.

## What it simplifies

- **Signing reconstructs the key.** `signWithShares()` adds up all shares and signs with the
  full key in one place. A real system would use a threshold signature protocol, so that no
  one ever holds `d`.
- **One function makes all deltas.** `refreshShares()` draws every `δ_i` in one place. In a
  real refresh each party draws its own zero-sum vector and sends the parts over private
  channels.
- **N-of-N.** All shares are needed. Losing one share loses the key.
- **Toy address.** The address is the first 20 bytes of `sha256(publicKey)`. It is not a
  Bitcoin or Ethereum address.
- **Epochs are a UI counter.** The epoch number lives in the reducer (`src/state/store.ts`),
  not in the cryptography.
- The ML-DSA-65 panel is single-party. It only shows what a post-quantum signature looks
  like next to ECDSA.
- `index.html` loads fonts from Google Fonts, so the page makes requests to Google when it
  opens.

## Run it

Tested with Node 26.13.1.

```bash
npm ci
npm run dev        # http://localhost:5173
```

Type check:

```bash
npx tsc --noEmit -p .
```

Smoke test (`tsx` is not in `package.json`, `npx` fetches it):

```bash
npx tsx smoketest.ts
```

The smoke test prints ✓ or ✗ for each step. It does not set a failing exit code, so read
the output.

## Files

```
src/lib/crypto.ts          sharing, refresh, sign, verify, ML-DSA helpers
src/state/store.ts         reducer, epochs, captured shares, event log
src/components/*.tsx       panels: wallet, shares, attacker, signing, PQ, timeline, log
smoketest.ts               invariant check from the command line
```

## Roadmap (from the original project)

- Replace key-reconstruction signing with a real threshold ECDSA protocol.
- XMSS variant: a Merkle tree of one-time keys with a stable root as the address.
- Multi-tab demo: each browser tab holds one share, so the parties are really apart.

/**
 * keymesh: proactive share rotation over secp256k1 scalar field
 *
 * Core idea: a private key d ∈ Z_n is split into N additive shares
 *   d_1 + d_2 + ... + d_N ≡ d  (mod n)
 *
 * Periodically all parties exchange random "refresh deltas" δ_i with sum 0 (mod n).
 * Each party updates: d_i' = d_i + δ_i.  The reconstructed secret is invariant.
 *
 * Result: the wallet address (= H(pubkey)) is stable forever, but a snapshot of
 * any single share at epoch t is useless when combined with a share from epoch t+1.
 *
 * NOTE: this POC reconstructs the private key for signing for clarity. In
 * production you would use a threshold signature protocol (e.g. GG18/GG20/CMP)
 * so the secret is never assembled in one place.
 */

import { secp256k1 } from '@noble/curves/secp256k1';
import { ml_dsa65 } from '@noble/post-quantum/ml-dsa';
import { sha256 } from '@noble/hashes/sha2';
import { bytesToHex, hexToBytes, randomBytes } from '@noble/hashes/utils';

const N_ORDER = secp256k1.CURVE.n; // curve order — our scalar field modulus

// ──────────────────────────────────────────────────────────────────────────────
// scalar field arithmetic mod n
// ──────────────────────────────────────────────────────────────────────────────

function mod(a: bigint, m: bigint = N_ORDER): bigint {
  return ((a % m) + m) % m;
}

function randomScalar(): bigint {
  // rejection sampling for uniform distribution in [1, n-1]
  while (true) {
    const bytes = randomBytes(32);
    const s = BigInt('0x' + bytesToHex(bytes));
    if (s > 0n && s < N_ORDER) return s;
  }
}

function scalarToBytes(s: bigint): Uint8Array {
  return hexToBytes(s.toString(16).padStart(64, '0'));
}

export function scalarToHex(s: bigint): string {
  return s.toString(16).padStart(64, '0');
}

export function bytesToHexStr(b: Uint8Array): string {
  return bytesToHex(b);
}

// ──────────────────────────────────────────────────────────────────────────────
// shared wallet
// ──────────────────────────────────────────────────────────────────────────────

export interface SharedWallet {
  shares: bigint[];           // d_i  (parties hold these in production)
  publicKey: Uint8Array;      // compressed 33 bytes
  address: string;            // first 20 bytes of sha256(pubkey) hex — toy address
  parties: number;
  createdAt: number;
}

function addressFromPublicKey(pub: Uint8Array): string {
  const h = sha256(pub);
  return '0x' + bytesToHex(h.slice(0, 20));
}

export function generateWallet(parties: number): SharedWallet {
  if (parties < 2) throw new Error('need at least 2 parties');

  const d = randomScalar();
  const pub = secp256k1.getPublicKey(scalarToBytes(d), true);

  // additive split: random shares 1..N-1, last absorbs the remainder
  const shares: bigint[] = [];
  let running = 0n;
  for (let i = 0; i < parties - 1; i++) {
    const s = randomScalar();
    shares.push(s);
    running = mod(running + s);
  }
  shares.push(mod(d - running));

  return {
    shares,
    publicKey: pub,
    address: addressFromPublicKey(pub),
    parties,
    createdAt: Date.now(),
  };
}

/**
 * Proactive refresh: generate δ_1..δ_N with sum 0 (mod n), apply to each share.
 * The secret d = Σ d_i is invariant, but the individual shares are now fresh
 * random values that have no algebraic relationship to the pre-refresh shares.
 */
export function refreshShares(shares: bigint[]): { shares: bigint[]; deltas: bigint[] } {
  const n = shares.length;
  const deltas: bigint[] = [];
  let running = 0n;
  for (let i = 0; i < n - 1; i++) {
    const d = randomScalar();
    deltas.push(d);
    running = mod(running + d);
  }
  deltas.push(mod(-running)); // closes the zero-sum

  const newShares = shares.map((s, i) => mod(s + deltas[i]));
  return { shares: newShares, deltas };
}

/**
 * Reconstruct the private key by summing all shares.
 * In production this would be replaced by an MPC signing protocol — no party
 * ever sees the assembled secret.
 */
export function reconstructPrivate(shares: bigint[]): bigint {
  return shares.reduce<bigint>((acc, s) => mod(acc + s), 0n);
}

export interface SigningResult {
  signature: Uint8Array;
  messageHash: Uint8Array;
}

export function signWithShares(shares: bigint[], message: Uint8Array): SigningResult {
  const priv = reconstructPrivate(shares);
  const msgHash = sha256(message);
  const sig = secp256k1.sign(msgHash, scalarToBytes(priv));
  return { signature: sig.toCompactRawBytes(), messageHash: msgHash };
}

export function verifySignature(
  publicKey: Uint8Array,
  message: Uint8Array,
  signature: Uint8Array,
): boolean {
  const msgHash = sha256(message);
  try {
    return secp256k1.verify(signature, msgHash, publicKey);
  } catch {
    return false;
  }
}

/**
 * "Attacker model" helper: given a captured share at epoch t_capture and the
 * current shares at epoch t_now, demonstrate that the captured share is no
 * longer a valid share of the current secret.
 *
 * Returns the secret an attacker would compute if they substituted their stale
 * share into the current set — this will not equal the real private key.
 */
export function attackerReconstruction(
  staleShare: bigint,
  capturedIndex: number,
  currentShares: bigint[],
): bigint {
  const tampered = [...currentShares];
  tampered[capturedIndex] = staleShare;
  return reconstructPrivate(tampered);
}

// ──────────────────────────────────────────────────────────────────────────────
// post-quantum (ML-DSA / CRYSTALS-Dilithium) — for the talk
// ──────────────────────────────────────────────────────────────────────────────
//
// NIST FIPS 204 finalised this in 2024. The interface is drop-in for signing,
// but the secret key is no longer a single scalar in Z_n — it's a structured
// lattice element, and threshold sharing of it is an active research area
// (look up "Threshold Dilithium" / "Raccoon"). This panel intentionally
// generates a *single-party* PQ wallet so you can demo "this is what the
// quantum-safe primitive looks like, share-and-refresh of it is the next
// research frontier."

export interface PQWallet {
  publicKey: Uint8Array;
  secretKey: Uint8Array;
  publicKeyHash: string;
}

export function generatePQWallet(): PQWallet {
  const seed = randomBytes(32);
  const { publicKey, secretKey } = ml_dsa65.keygen(seed);
  return {
    publicKey,
    secretKey,
    publicKeyHash: '0x' + bytesToHex(sha256(publicKey).slice(0, 20)),
  };
}

export function signPQ(secretKey: Uint8Array, message: Uint8Array): Uint8Array {
  return ml_dsa65.sign(secretKey, message);
}

export function verifyPQ(
  publicKey: Uint8Array,
  message: Uint8Array,
  signature: Uint8Array,
): boolean {
  try {
    return ml_dsa65.verify(publicKey, message, signature);
  } catch {
    return false;
  }
}

// ──────────────────────────────────────────────────────────────────────────────
// formatting helpers for the UI
// ──────────────────────────────────────────────────────────────────────────────

export function shortHex(hex: string, head = 8, tail = 6): string {
  if (hex.length <= head + tail + 3) return hex;
  return `${hex.slice(0, head)}…${hex.slice(-tail)}`;
}

export function bytesPretty(b: Uint8Array): string {
  return bytesToHex(b);
}
